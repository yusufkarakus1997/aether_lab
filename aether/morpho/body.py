"""Genomdan fiziksel robot: bileşenler → kütle, ağırlık merkezi, atalet tensörü, kısıtlar.

Koordinatlar (şasi çerçevesi): orijin şasi geometrik merkezi = aks yüksekliği,
x ileri, y sol, z yukarı. Aks şasinin dikey ortasından geçer, bu yüzden yerden
yükseklik = r − H/2.

Bileşik atalet (paralel eksen teoremi). Her bileşen i için kütle mᵢ, kütle merkezi cᵢ,
kendi kütle merkezine göre atalet tensörü Iᵢ:

    m = Σ mᵢ,   c = Σ mᵢ cᵢ / m
    I = Σ [ Iᵢ + mᵢ ( (dᵢ·dᵢ) E − dᵢ dᵢᵀ ) ],   dᵢ = cᵢ − c

Kutu (a × b × h, kütle m): I = m/12 · diag(b² + h², a² + h², a² + b²)
Silindir (yarıçap r, boy h, ekseni z): I = diag(m(3r² + h²)/12, m(3r² + h²)/12, m r²/2)
Bu formüller MuJoCo'nun geometriden atalet hesabıyla aynıdır; test bunu karşılaştırır
(tests/test_morpho_body.py).

Kısıtlar g ≤ 0 biçimindedir; ihlal büyüklüğü max(0, g) metre (ya da birimsiz)
olarak raporlanır. Kısıt ihlali, görev başarısızlığından AYRI tutulur.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from aether.morpho import catalog as C
from aether.morpho.genome import decode


@dataclass
class Part:
    name: str
    shape: str  # "box" | "cyl"
    size: tuple  # box: (sx, sy, sz) tam boyutlar; cyl: (yarıçap, boy)
    pos: np.ndarray  # şasi çerçevesinde kütle merkezi
    mass: float
    axis: str = "z"  # silindir ekseni: "y" (motor, tekerlek) ya da "z" (direk)
    body: str = "chassis"  # "chassis" | "w_fl" | …
    cost: float = 0.0
    group: str = "structure"  # görsel ve BOM gruplaması
    collide: bool = False  # çarpışma geometrisi mi (yalnız dış kabuk, tekerlek, sensör, yük)

    def inertia(self) -> np.ndarray:
        return part_inertia(self)


def box_inertia(m: float, sx: float, sy: float, sz: float) -> np.ndarray:
    return m / 12.0 * np.diag([sy * sy + sz * sz, sx * sx + sz * sz, sx * sx + sy * sy])


def cyl_inertia(m: float, r: float, h: float, axis: str) -> np.ndarray:
    t = m * (3 * r * r + h * h) / 12.0
    a = 0.5 * m * r * r
    d = {"x": [a, t, t], "y": [t, a, t], "z": [t, t, a]}[axis]
    return np.diag(d)


def part_inertia(p: Part) -> np.ndarray:
    if p.shape == "box":
        return box_inertia(p.mass, *p.size)
    return cyl_inertia(p.mass, p.size[0], p.size[1], p.axis)


def composite(parts: list[Part]) -> tuple[float, np.ndarray, np.ndarray]:
    """(toplam kütle, kütle merkezi, kütle merkezine göre atalet tensörü)."""
    m = sum(p.mass for p in parts)
    if m <= 0:
        raise ValueError("toplam kütle sıfır")
    c = sum(p.mass * p.pos for p in parts) / m
    I = np.zeros((3, 3))
    for p in parts:
        d = p.pos - c
        I += p.inertia() + p.mass * (np.dot(d, d) * np.eye(3) - np.outer(d, d))
    return m, c, I


WHEELS = (("fl", 1, 1), ("fr", 1, -1), ("rl", -1, 1), ("rr", -1, -1))


@dataclass
class Robot:
    """Genomdan türetilmiş fiziksel robot."""

    genes: dict
    parts: list[Part]
    motor: C.Motor
    gear_ratio: float
    gear_eff: float
    gear_stages: int
    violations: dict = field(default_factory=dict)

    # --------------------------------------------------------- temel nicelikler
    @property
    def r(self) -> float:
        return self.genes["wheel_diameter"] / 2

    @property
    def wheel_width(self) -> float:
        return self.genes["wheel_width"]

    @property
    def wheelbase(self) -> float:
        return self.genes["wheelbase"]

    @property
    def track(self) -> float:
        return self.genes["track"]

    @property
    def battery_wh(self) -> float:
        return self.genes["battery_wh"]

    @property
    def feasible(self) -> bool:
        return not any(v > 0 for v in self.violations.values())

    @property
    def violation_total(self) -> float:
        return float(sum(max(0.0, v) for v in self.violations.values()))

    def mass_props(self, include_wheels: bool = True):
        ps = self.parts if include_wheels else [p for p in self.parts if p.body == "chassis"]
        return composite(ps)

    @property
    def mass(self) -> float:
        return float(sum(p.mass for p in self.parts))

    @property
    def cost(self) -> float:
        return float(sum(p.cost for p in self.parts))

    @property
    def wheel_mass(self) -> float:
        return next(p.mass for p in self.parts if p.body == "w_fl")

    @property
    def outer_width(self) -> float:
        return max(self.track + self.wheel_width, self.genes["chassis_width"])

    @property
    def outer_length(self) -> float:
        return max(self.genes["chassis_length"], self.wheelbase + 2 * self.r)

    # --------------------------------------------------------- motor ve tahrik
    @property
    def wheel_torque_max(self) -> float:
        """Tekerlek başına en büyük tork (akım sınırı ya da stall, hangisi küçükse), N·m."""
        i = min(self.motor.I_peak, self.motor.stall_current)
        return self.gear_eff * self.gear_ratio * self.motor.k * i

    @property
    def wheel_omega0(self) -> float:
        return self.motor.omega0 / self.gear_ratio

    @property
    def armature(self) -> float:
        """Rotor ataletinin tekerlek eksenine yansıması: G²·J (kg·m²)."""
        return self.gear_ratio**2 * self.motor.J

    @property
    def friction_torque(self) -> float:
        """Motorun iç sürtünmesi (boşta akım) × redüksiyon: G·k·I0 (N·m). Tekerlekte η ile çarpılır (MJCF)."""
        return self.gear_ratio * self.motor.k * self.motor.I0

    @property
    def power_static(self) -> float:
        """Sabit elektrik yükü: elektronik + sensör (W)."""
        return C.ELEC_POWER + C.sensor_power(self.genes["sensor_range"], self.genes["sensor_fov"])

    @property
    def battery_max_current(self) -> float:
        return C.battery_max_current(self.battery_wh)

    # --------------------------------------------------------- statik analiz
    def com_height(self) -> float:
        """Kütle merkezinin yerden yüksekliği (düz zemin, tekerlek dahil)."""
        _, c, _ = self.mass_props()
        return self.r + c[2]

    def static_tip_angles(self) -> dict:
        """Statik devrilme açıları (derece), rijit tekerlek, eğik düzlemde gövde düzleme paralel.

        Devrilme kenarı: ön/arka için aks altı temas çizgisi (x = ±L_aks/2); yanal için tekerleğin
        dış alt köşesi (y = ±(iz/2 + w/2)). tan θ = (kenara yatay uzaklık) / (KM'nin düzleme yüksekliği)."""
        _, c, _ = self.mass_props()
        h = self.r + c[2]
        half_wb, half_tr = self.wheelbase / 2, self.track / 2 + self.wheel_width / 2
        f = lambda d: math.degrees(math.atan2(d, h))  # noqa: E731
        return {"forward": f(half_wb - c[0]), "backward": f(half_wb + c[0]),
                "left": f(half_tr - c[1]), "right": f(half_tr + c[1]), "com_height": h}

    def wheel_static_loads(self) -> np.ndarray:
        """Düz zeminde statik tekerlek yükleri (N), sıra fl, fr, rl, rr (aks payı × sol/sağ payı)."""
        _, c, _ = self.mass_props()
        front, rear = self.axle_loads()
        tr = self.track
        lr = np.array([(tr / 2 + sy * c[1]) / tr for _, _, sy in WHEELS])
        return np.array([front, front, rear, rear]) * lr

    def axle_loads(self) -> tuple[float, float]:
        """Düz zeminde statik ön/arka aks yükü (N)."""
        m, c, _ = self.mass_props()
        w = m * C.G
        front = w * (self.wheelbase / 2 + c[0]) / self.wheelbase
        return front, w - front

    def max_slope_torque(self) -> float:
        """Motor torkunun taşıyabildiği en büyük eğim (derece): 4·τ_max/r ≥ m g (sin θ + C_rr cos θ).

        ÜST SINIRDIR: batarya akım sınırlayıcısını (küçük bataryada kalkış torku düşer), motorun iç
        sürtünmesini ve çekiş sınırını (tan θ ≤ μ) içermez."""
        m = self.mass
        F = 4 * self.wheel_torque_max / self.r
        crr = C.ROLLING_RESISTANCE_LEN / self.r
        # m g (sinθ + crr cosθ) = F  →  √(1+crr²) sin(θ + φ) = F/(m g), φ = atan(crr)
        k = F / (m * C.G) / math.sqrt(1 + crr * crr)
        if k >= 1:
            return 90.0
        return math.degrees(math.asin(k) - math.atan(crr))

    def top_speed_flat(self) -> float:
        """Düz zeminde tam dolulukta kararlı hız (m/s): tork(ω) = yuvarlanma + yatak + iç sürtünme."""
        m = self.mass
        G, eta, mot = self.gear_ratio, self.gear_eff, self.motor
        a = eta * G * mot.k * C.V_BUS / mot.R  # tork kazancı
        b = eta * G * G * mot.k * mot.k / mot.R + C.BEARING_DAMPING  # hız kaybı
        tau_load = C.ROLLING_RESISTANCE_LEN * m * C.G / 4 + self.friction_torque * eta  # MJCF frictionloss ile aynı
        w = max(0.0, (a - tau_load) / b)
        return w * self.r

    def summary(self) -> dict:
        m, c, I = self.mass_props()
        mc, cc, Ic = self.mass_props(include_wheels=False)
        fl, rl = self.axle_loads()
        return {
            "mass": m, "com": c.tolist(), "inertia": I.tolist(), "chassis_mass": mc, "cost": self.cost,
            "outer_length": self.outer_length, "outer_width": self.outer_width,
            "ground_clearance": self.r - C.CHASSIS_HEIGHT / 2, "motor": self.motor.name, "gear_ratio": self.gear_ratio,
            "gear_stages": self.gear_stages, "gear_eff": self.gear_eff, "wheel_torque_max": self.wheel_torque_max,
            "top_speed_flat": self.top_speed_flat(), "max_slope_torque_deg": self.max_slope_torque(),
            "tip_angles_deg": self.static_tip_angles(), "axle_loads_N": [fl, rl], "battery_wh": self.battery_wh,
            "battery_max_current": self.battery_max_current, "power_static_W": self.power_static,
            "violations": dict(self.violations), "feasible": self.feasible,
        }


def build_robot(x: np.ndarray | dict) -> Robot:
    """Normalleştirilmiş gen vektöründen (ya da kodu çözülmüş sözlükten) fiziksel robot."""
    g = decode(x) if not isinstance(x, dict) else dict(x)
    L, W, H, t = g["chassis_length"], g["chassis_width"], C.CHASSIS_HEIGHT, C.SHEET_T
    wb, tr, r, ww = g["wheelbase"], g["track"], g["wheel_diameter"] / 2, g["wheel_width"]
    mot = C.MOTORS[g["motor"]]
    G = g["gear_ratio"]
    n_st = C.gear_stages(G)
    eta = C.gear_efficiency(G)
    parts: list[Part] = []
    rho_a = C.AL_DENSITY * t  # kg/m² sac

    # --- şasi kabuğu: 6 levha (taban, tavan, yanlar, ön, arka)
    plates = [
        ("taban", (L, W, t), (0, 0, -H / 2 + t / 2)), ("tavan", (L, W, t), (0, 0, H / 2 - t / 2)),
        ("sol", (L, t, H - 2 * t), (0, W / 2 - t / 2, 0)), ("sağ", (L, t, H - 2 * t), (0, -W / 2 + t / 2, 0)),
        ("ön", (t, W - 2 * t, H - 2 * t), (L / 2 - t / 2, 0, 0)), ("arka", (t, W - 2 * t, H - 2 * t), (-L / 2 + t / 2, 0, 0)),
    ]
    for nm, sz, pos in plates:
        m = rho_a / t * sz[0] * sz[1] * sz[2]
        parts.append(Part(f"şasi-{nm}", "box", sz, np.array(pos, float), m, cost=m * C.CHASSIS_COST_PER_KG))

    # --- görev yükü (ortak)
    ps = C.PAYLOAD_SIZE
    parts.append(Part("görev-yükü", "box", ps, np.array([0, 0, H / 2 + ps[2] / 2]), C.PAYLOAD_MASS, group="payload",
                      collide=True))

    # --- motor + dişli kutusu (her aksta iki; ekseni y, yan duvardan içe)
    L_mg = mot.length + n_st * C.GEAR_STAGE_LEN
    m_mg = mot.mass + n_st * (C.GEAR_STAGE_MASS_FRAC * mot.mass + 0.02)
    c_mg = mot.cost * (1 + C.GEAR_STAGE_COST_FRAC * n_st)
    for nm, sx, sy in WHEELS:
        parts.append(Part(f"motor-{nm}", "cyl", (mot.diameter / 2, L_mg), np.array([sx * wb / 2, sy * (W / 2 - t - L_mg / 2), 0.0]),
                          m_mg, axis="y", cost=c_mg, group="drive"))

    # --- batarya: taban üstünde, motorların arasındaki orta bantta
    w_avail = W - 2 * t - 2 * L_mg - 2 * C.INNER_GAP
    w_b = max(w_avail, 1e-3)
    vol = C.battery_volume(g["battery_wh"])
    l_b = vol / (C.BATT_HEIGHT * w_b)
    x_b = (g["battery_x"] - 0.5) * max(L - 2 * t - l_b, 0.0)
    parts.append(Part("batarya", "box", (l_b, w_b, C.BATT_HEIGHT), np.array([x_b, 0, -H / 2 + t + C.BATT_HEIGHT / 2]),
                      C.battery_mass(g["battery_wh"]), cost=C.BATT_FIXED_COST + C.BATT_COST_PER_WH * g["battery_wh"], group="power"))

    # --- elektronik
    ex, ey, ez = C.ELEC_SIZE
    x_e = (g["electronics_x"] - 0.5) * max(L - 2 * t - ex, 0.0)
    parts.append(Part("elektronik", "box", C.ELEC_SIZE, np.array([x_e, 0, -H / 2 + t + ez / 2]), C.ELEC_MASS,
                      cost=C.ELEC_COST + 4 * C.DRIVER_COST_PER_A * mot.I_peak, group="power"))

    # --- sensör direği + sensör (yükün önünde, şasi ön ucuna kadar)
    sx_lo = ps[0] / 2 + C.MAST_RADIUS + C.INNER_GAP
    sx_hi = L / 2 - C.SENSOR_SIZE[0] / 2
    x_s = sx_lo + g["sensor_x"] * max(sx_hi - sx_lo, 0.0)
    hs = g["sensor_height"]
    if hs > 1e-3:
        parts.append(Part("sensör-direği", "cyl", (C.MAST_RADIUS, hs), np.array([x_s, 0, H / 2 + hs / 2]),
                          C.MAST_LIN_DENSITY * hs, cost=C.MAST_COST_PER_M * hs, group="sensor"))
    rng_s, fov = g["sensor_range"], g["sensor_fov"]
    parts.append(Part("sensör", "box", C.SENSOR_SIZE, np.array([x_s, 0, H / 2 + hs + C.SENSOR_SIZE[2] / 2]),
                      C.sensor_mass(rng_s, fov), cost=C.sensor_cost(rng_s, fov), group="sensor", collide=True))

    # --- tekerlekler (ayrı cisimler)
    m_w = C.WHEEL_DENSITY * math.pi * r * r * ww
    for nm, sx, sy in WHEELS:
        parts.append(Part(f"tekerlek-{nm}", "cyl", (r, ww), np.array([sx * wb / 2, sy * tr / 2, 0.0]), m_w, axis="y",
                          body=f"w_{nm}", cost=C.WHEEL_COST_FIXED + C.WHEEL_COST_PER_M * 2 * r, group="wheel", collide=True))

    # --- kısıtlar (g ≤ 0; pozitif değer = ihlal büyüklüğü)
    e_lo, e_hi = x_e - ex / 2, x_e + ex / 2
    b_lo, b_hi = x_b - l_b / 2, x_b + l_b / 2
    overlap = min(e_hi, b_hi) - max(e_lo, b_lo)
    v = {
        "tekerlek-şasi çakışması": (W / 2 + C.CLEARANCE) - (tr / 2 - ww / 2),
        "ön-arka tekerlek çakışması": (2 * r + C.CLEARANCE) - wb,
        "aks şasi dışında": (wb / 2 + mot.diameter / 2) - (L / 2 - t),
        "yerden yükseklik": C.GROUND_CLEARANCE_MIN - (r - H / 2),
        "motor şasiye sığmıyor (yükseklik)": mot.diameter - (H - 2 * t),
        "motorlar çakışıyor (genişlik)": 2 * L_mg + C.INNER_GAP - (W - 2 * t),
        "batarya bandı dar": 0.04 - w_avail,
        "batarya şasiden uzun": l_b - (L - 2 * t),
        "elektronik sığmıyor": ey - w_avail,
        "batarya-elektronik çakışması": overlap + C.INNER_GAP if overlap > -C.INNER_GAP else -1.0,
    }
    return Robot(genes=g, parts=parts, motor=mot, gear_ratio=G, gear_eff=eta, gear_stages=n_st,
                 violations={k: float(val) for k, val in v.items()})
