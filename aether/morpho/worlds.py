"""Test dünyaları ve parkurlar.

    A  flat      düz zemin
    B  rough     engebeli zemin (yükseklik alanı) + küçük engeller
    C  slope     eğimli düzlem (0°, 10°, 20°, 30°); hedef yokuş yukarı, fall line'a ±45°
    D  corridor  dar, kırık koridor + engeller. Robot bilinen bir haritadan rota planlayıcının
                 verdiği ara noktaları (kırık noktaları) sırayla izler; görev labirent çözmek
                 değil, dar alanda manevra ve engelden kaçınmadır.

Bir **parkur** (Course), dünya türü + parkur seed'i + değişkenlerden (sürtünme, sensör
gürültüsü, başlangıç yönü, hedef) oluşur ve tamamen seed'den belirlenir. Eğitim ve
değerlendirme parkurları ayrı seed aralıklarından üretilir (EXPERIMENT_PROTOCOL).

Model belirsizliği (Deney D) `Perturb` ile verilir: kütle ölçeği, sürtünme ölçeği,
motor/dişli verimi ölçeği, sensör gürültüsü ölçeği, kontrol gecikmesi.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field, replace

import numpy as np

KINDS = ("flat", "rough", "slope", "corridor")
WORLD_LETTER = {"flat": "A", "rough": "B", "slope": "C", "corridor": "D"}

# Parkur seed aralıkları (EXPERIMENT_PROTOCOL): eğitim ve değerlendirme AYRIK.
#   değerlendirme: 60 000 – 63 999      eğitim: 100 000 + 100·koşu_seed'i + i  (≥ 100 000)
TRAIN_SEED_BASE = 100_000
EVAL_SEED_BASE = 60_000


@dataclass(frozen=True)
class Perturb:
    mass_scale: float = 1.0  # bütün bileşen kütleleri (ve ataletleri) × ölçek
    friction_scale: float = 1.0  # zemin sürtünmesi × ölçek
    eta_scale: float = 1.0  # dişli verimi × ölçek
    noise_scale: float = 1.0  # sensör gürültüsü × ölçek
    latency_steps: int = 0  # kontrol gecikmesi (kontrol adımı, 20 ms)

    def is_nominal(self) -> bool:
        return self == Perturb()


@dataclass(frozen=True)
class Box:
    pos: tuple
    size: tuple  # yarım boyutlar
    yaw: float = 0.0
    kind: str = "obstacle"  # obstacle | wall


@dataclass(frozen=True)
class Course:
    kind: str
    seed: int
    friction: float = 0.8
    sensor_noise: float = 0.02  # m, ışın ölçüm gürültüsü (σ)
    start_yaw: float = 0.0  # rad, eğim düzleminde
    goal: tuple = (8.0, 0.0)  # düzlem koordinatlarında (eğimde: yamaç düzlemi içinde)
    slope_deg: float = 0.0
    t_max: float = 30.0
    goal_radius: float = 0.5
    boxes: tuple = ()
    hfield_amp: float = 0.0
    hfield_seed: int = 0
    corridor_width: float = 0.0
    corridor_path: tuple = ()  # orta çizgi kırık noktaları
    waypoints: tuple = ()  # rota planlayıcının verdiği ara noktalar (son = hedef); boşsa yalnız hedef
    tag: str = ""

    @property
    def letter(self) -> str:
        return WORLD_LETTER[self.kind]

    def name(self) -> str:
        s = f"{self.letter}-{self.kind}"
        if self.kind == "slope":
            s += f"{self.slope_deg:g}"
        return f"{s}#{self.seed}"

    def to_dict(self) -> dict:
        d = asdict(self)
        d["name"] = self.name()
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "Course":
        d = {k: v for k, v in d.items() if k != "name"}
        d["goal"] = tuple(d["goal"])
        d["boxes"] = tuple(Box(tuple(b["pos"]), tuple(b["size"]), b.get("yaw", 0.0), b.get("kind", "obstacle")) for b in d["boxes"])
        d["corridor_path"] = tuple(tuple(p) for p in d["corridor_path"])
        d["waypoints"] = tuple(tuple(p) for p in d.get("waypoints", ()))
        return cls(**d)

    # ---- eğik düzlem dönüşümü: düzlem koordinatı (u, v) → dünya
    def slope_rot(self) -> np.ndarray:
        """Yamaç düzlemi → dünya dönüşümü: x ekseni yokuş yukarı, θ kadar y ekseni etrafında."""
        th = math.radians(self.slope_deg)
        c, s = math.cos(th), math.sin(th)
        return np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]])

    def plane_to_world(self, u: float, v: float, h: float = 0.0) -> np.ndarray:
        return self.slope_rot() @ np.array([u, v, h])

    def normal(self) -> np.ndarray:
        return self.slope_rot() @ np.array([0.0, 0.0, 1.0])

    def goal_world(self) -> np.ndarray:
        return self.point_world(self.goal)

    def point_world(self, uv) -> np.ndarray:
        if self.kind == "rough":
            return np.array([uv[0], uv[1], 0.0])
        return self.plane_to_world(*uv)

    def route(self) -> list[np.ndarray]:
        """İzlenecek noktalar (dünya): ara noktalar + hedef."""
        return [self.point_world(p) for p in self.waypoints] + [self.goal_world()]


# ------------------------------------------------------------------ üreteçler
def _rng(kind: str, seed: int) -> np.random.Generator:
    return np.random.default_rng(np.random.SeedSequence([seed, KINDS.index(kind)]))


def make_course(kind: str, seed: int, slope_deg: float | None = None) -> Course:
    """Seed'den tam belirlenmiş parkur. Eğim dünyasında slope_deg verilmeli (0/10/20/30)."""
    if kind not in KINDS:
        raise ValueError(f"dünya: {KINDS}")
    r = _rng(kind, seed)
    mu = float(r.uniform(0.6, 1.0))
    noise = float(r.uniform(0.01, 0.04))
    yaw0 = float(r.normal(0.0, math.radians(10)))
    if kind == "flat":
        bearing = float(r.uniform(-math.pi / 2, math.pi / 2))
        d = float(r.uniform(6.0, 9.0))
        return Course(kind, seed, mu, noise, yaw0, (d * math.cos(bearing), d * math.sin(bearing)), t_max=20.0)
    if kind == "rough":
        bearing = float(r.uniform(-math.radians(30), math.radians(30)))
        d = float(r.uniform(6.0, 8.0))
        goal = (d * math.cos(bearing), d * math.sin(bearing))
        boxes = []
        while len(boxes) < 24:
            x, y = float(r.uniform(0.8, 9.0)), float(r.uniform(-4.5, 4.5))
            if math.hypot(x, y) < 1.2 or math.hypot(x - goal[0], y - goal[1]) < 1.0:
                continue
            h = float(r.uniform(0.015, 0.05))  # yarım yükseklik → 3–10 cm basamak
            sx, sy = float(r.uniform(0.05, 0.25)), float(r.uniform(0.05, 0.25))
            boxes.append(Box((x, y, h), (sx, sy, h), float(r.uniform(0, math.pi))))
        return Course(kind, seed, mu, noise, yaw0, goal, t_max=30.0, boxes=tuple(boxes), hfield_amp=0.05,
                      hfield_seed=int(r.integers(1 << 30)))
    if kind == "slope":
        if slope_deg is None:
            raise ValueError("eğim dünyası için slope_deg gerekli")
        psi = float(r.uniform(-math.radians(45), math.radians(45)))
        d = float(r.uniform(5.0, 7.0))
        return Course(kind, seed, mu, noise, yaw0, (d * math.cos(psi), d * math.sin(psi)), slope_deg=float(slope_deg), t_max=25.0)
    # koridor
    w = float(r.uniform(0.9, 1.3))
    pts = [(0.0, 0.0), (2.0, 0.0)]
    head = 0.0
    for _ in range(3):
        turn = float(r.choice([-1, 1]) * r.uniform(math.radians(30), math.radians(60)))
        head = float(np.clip(head + turn, -math.radians(75), math.radians(75)))
        ln = float(r.uniform(3.0, 4.0))
        x, y = pts[-1]
        pts.append((x + ln * math.cos(head), y + ln * math.sin(head)))
    boxes = list(_corridor_walls(pts, w))
    # engeller: 2. ve 3. bölümün ortasında, bir duvara dayalı (geçiş genişliği w − 0,2 m)
    for k in (1, 2):
        (x0, y0), (x1, y1) = pts[k], pts[k + 1]
        hd = math.atan2(y1 - y0, x1 - x0)
        side = float(r.choice([-1, 1]))
        off = side * (w / 2 - 0.1)
        cx, cy = (x0 + x1) / 2 - off * math.sin(hd), (y0 + y1) / 2 + off * math.cos(hd)
        boxes.append(Box((cx, cy, 0.15), (0.1, 0.1, 0.15), hd))
    end = pts[-1]
    return Course(kind, seed, mu, noise, yaw0, (end[0], end[1]), t_max=35.0, boxes=tuple(boxes), corridor_width=w,
                  corridor_path=tuple(pts), waypoints=tuple(pts[1:-1]))


def _corridor_walls(pts, w, h=0.25, t=0.05):
    """Kırık koridor duvarları. Bir dönüşte DIŞ duvar köşeyi kapatacak kadar uzatılır, İÇ duvar
    iki iç duvarın kesiştiği noktaya kadar kısaltılır: d = (w/2 + t)·tan(|Δ|/2)."""
    n = len(pts) - 1
    heads = [math.atan2(pts[i + 1][1] - pts[i][1], pts[i + 1][0] - pts[i][0]) for i in range(n)]

    def corner(delta, side):  # side: +1 sol, −1 sağ; Δ > 0 sola dönüş → sol iç
        d = (w / 2 + t) * abs(math.tan(delta / 2))
        inner = (delta > 0 and side > 0) or (delta < 0 and side < 0)
        return -d if inner else d + t

    for i in range(n):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        hd = heads[i]
        ln = math.hypot(x1 - x0, y1 - y0)
        for side in (-1, 1):
            ext0 = 0.45 if i == 0 else corner(heads[i] - heads[i - 1], side)
            ext1 = 0.3 if i == n - 1 else corner(heads[i + 1] - heads[i], side)
            mid = (ln + ext1 - ext0) / 2
            half = (ln + ext0 + ext1) / 2
            off = side * (w / 2 + t)
            cx = x0 + mid * math.cos(hd) - off * math.sin(hd)
            cy = y0 + mid * math.sin(hd) + off * math.cos(hd)
            yield Box((cx, cy, h), (half, t, h), hd, "wall")
    # başlangıç arkası
    yield Box((pts[0][0] - 1.0, pts[0][1], h), (t, w / 2 + 2 * t, h), 0.0, "wall")


def hfield_data(c: Course, nrow: int, ncol: int, size_xy: tuple, center: tuple) -> np.ndarray:
    """Engebe yükseklik alanı [0, 1] (×hfield_amp). Başlangıç ve hedef çevresi düz (0)."""
    r = np.random.default_rng(c.hfield_seed)
    xs = center[0] + np.linspace(-size_xy[0], size_xy[0], ncol)
    ys = center[1] + np.linspace(-size_xy[1], size_xy[1], nrow)
    X, Y = np.meshgrid(xs, ys)
    Z = np.zeros_like(X)
    for _ in range(60):
        bx, by = r.uniform(xs[0], xs[-1]), r.uniform(ys[0], ys[-1])
        s = r.uniform(0.3, 1.2)
        Z += r.uniform(0.3, 1.0) * np.exp(-((X - bx) ** 2 + (Y - by) ** 2) / (2 * s * s))
    Z = Z / max(Z.max(), 1e-9)
    gx, gy = c.goal
    for px, py, rad in ((0.0, 0.0, 1.0), (gx, gy, 0.8)):
        d = np.hypot(X - px, Y - py)
        Z *= np.clip((d - rad) / 0.5, 0.0, 1.0)
    return Z


def course_set(kind: str, n: int, base: int, slope_deg: float | None = None) -> list[Course]:
    return [make_course(kind, base + i, slope_deg) for i in range(n)]


def with_perturb(c: Course, p: Perturb) -> Course:
    if p.is_nominal():
        return c
    return replace(c, friction=c.friction * p.friction_scale, sensor_noise=c.sensor_noise * p.noise_scale,
                   tag=f"{c.tag}|pert")


@dataclass(frozen=True)
class Environment:
    """Bir deney ortamı: dünya türü (+ eğim açısı). Eğitim/değerlendirme parkurlarını üretir."""

    kind: str
    slope_deg: float | None = None
    label: str = field(default="")

    @property
    def name(self) -> str:
        if self.label:
            return self.label
        return f"{WORLD_LETTER[self.kind]}{'' if self.slope_deg is None else int(self.slope_deg)}"

    def train(self, run_seed: int, n: int) -> list[Course]:
        """Koşuya özgü eğitim parkurları: TRAIN_SEED_BASE + 100·run_seed + i (n ≤ 100).

        Aynı koşu seed'ini kullanan modlar (beyin, gövde, birlikte) aynı eğitim parkurlarını görür
        (ortak rastgele sayılar; eşleştirilmiş karşılaştırma)."""
        if not 0 <= run_seed < 10**6 or n > 100:
            raise ValueError("run_seed [0, 10⁶), n ≤ 100")
        return course_set(self.kind, n, TRAIN_SEED_BASE + 100 * run_seed, self.slope_deg)

    def evaluation(self, n: int) -> list[Course]:
        """Ortak değerlendirme parkurları (hiçbir eğitimde kullanılmaz)."""
        if n > 100:
            raise ValueError("n ≤ 100")
        base = EVAL_SEED_BASE + 1000 * KINDS.index(self.kind) + (0 if self.slope_deg is None else 100 * int(self.slope_deg) // 10)
        return course_set(self.kind, n, base, self.slope_deg)


ENVIRONMENTS = {
    "A": Environment("flat"),
    "B": Environment("rough"),
    "C10": Environment("slope", 10.0),
    "C20": Environment("slope", 20.0),
    "C30": Environment("slope", 30.0),
    "C0": Environment("slope", 0.0),
    "D": Environment("corridor"),
}
