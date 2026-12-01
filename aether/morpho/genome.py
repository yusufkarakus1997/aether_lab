"""Morfoloji genomu (beyin genomundan ayrı).

Gösterim: [0, 1] aralığında normalleştirilmiş bir gen vektörü x. Her gen bir fiziksel
parametreye **kod çözme** (decode) ile eşlenir:

    doğrusal:   p = lo + x·(hi − lo)
    logaritmik: p = lo·(hi/lo)^x            (oran ve kapasite gibi ölçek genleri)
    ayrık:      i = min(⌊x·n⌋, n − 1)        (motor seçimi)

Kütle, ağırlık merkezi ve atalet momentleri gen DEĞİLDİR; bileşenlerden hesaplanır
(aether/morpho/body.py). Konum genleri şasiye göredir (kesirler); böylece bir
bileşen şasinin dışına taşamaz, yalnızca diğerleriyle çakışabilir (kısıt).

İlk aşamada topoloji sabittir: dört tekerlek, diferansiyel (kızaklı) sürüş.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field

import numpy as np

from aether.morpho.catalog import MOTORS

SCHEMA = "aether.morph/1"


@dataclass(frozen=True)
class Gene:
    name: str
    lo: float
    hi: float
    scale: str = "lin"  # lin | log | int
    unit: str = ""
    doc: str = ""

    def decode(self, x: float):
        x = float(min(max(x, 0.0), 1.0))
        if self.scale == "int":
            n = int(self.hi - self.lo + 1)
            return int(self.lo + min(int(x * n), n - 1))
        if self.scale == "log":
            return self.lo * (self.hi / self.lo) ** x
        return self.lo + x * (self.hi - self.lo)

    def encode(self, p) -> float:
        if self.scale == "int":
            n = int(self.hi - self.lo + 1)
            return (int(p) - self.lo + 0.5) / n
        if self.scale == "log":
            return math.log(p / self.lo) / math.log(self.hi / self.lo)
        return (p - self.lo) / (self.hi - self.lo)


GENES: tuple[Gene, ...] = (
    Gene("chassis_length", 0.25, 1.00, unit="m", doc="şasi uzunluğu"),
    Gene("chassis_width", 0.20, 0.80, unit="m", doc="şasi genişliği"),
    Gene("wheelbase", 0.15, 1.00, unit="m", doc="dingil mesafesi (ön–arka aks)"),
    Gene("track", 0.25, 1.10, unit="m", doc="tekerlek izi genişliği (sol–sağ tekerlek merkezleri)"),
    Gene("wheel_diameter", 0.10, 0.50, unit="m", doc="tekerlek çapı"),
    Gene("wheel_width", 0.03, 0.15, unit="m", doc="tekerlek genişliği"),
    Gene("motor", 0, len(MOTORS) - 1, scale="int", doc="katalogdan motor (dört tekerlekte aynı)"),
    Gene("gear_ratio", 3.0, 80.0, scale="log", doc="redüksiyon oranı (motor/tekerlek)"),
    Gene("battery_wh", 20.0, 600.0, scale="log", unit="Wh", doc="batarya kapasitesi (kütle ve hacim bundan)"),
    Gene("battery_x", 0.0, 1.0, doc="batarya konumu: şasi içinde arkadan (0) öne (1)"),
    Gene("electronics_x", 0.0, 1.0, doc="elektronik kutusu konumu: arkadan (0) öne (1)"),
    Gene("sensor_x", 0.0, 1.0, doc="sensör direği konumu: yükün önü (0) ile şasi ön ucu (1) arası"),
    Gene("sensor_height", 0.0, 0.40, unit="m", doc="sensör direği yüksekliği (şasi üstünden)"),
    Gene("sensor_range", 0.5, 8.0, unit="m", doc="fiziksel görüş mesafesi"),
    Gene("sensor_fov", 30.0, 270.0, unit="°", doc="görüş açısı (7 ışın bu açıya eşit dağılır)"),
)
GENE_INDEX = {g.name: i for i, g in enumerate(GENES)}
N_GENES = len(GENES)


def decode(x: np.ndarray) -> dict:
    x = np.asarray(x, dtype=float)
    if x.shape != (N_GENES,):
        raise ValueError(f"gen vektörü {N_GENES} boyutlu olmalı, {x.shape} geldi")
    return {g.name: g.decode(v) for g, v in zip(GENES, x)}


def encode(p: dict) -> np.ndarray:
    return np.array([g.encode(p[g.name]) for g in GENES], dtype=float)


# --------------------------------------------------------------- referans tasarımlar
# Gerçek ölçümleri olmayan VARSAYIMSAL referanslar (V0.5_TEKNIK_KARAR §5).
REFERENCE_CONVENTIONAL = {
    "chassis_length": 0.60, "chassis_width": 0.40, "wheelbase": 0.40, "track": 0.52, "wheel_diameter": 0.20,
    "wheel_width": 0.06, "motor": 1, "gear_ratio": 30.0, "battery_wh": 150.0, "battery_x": 0.5, "electronics_x": 0.0,
    "sensor_x": 1.0, "sensor_height": 0.15, "sensor_range": 4.0, "sensor_fov": 120.0,
}
REFERENCE_FARMERBOT_LIKE = {  # büyük tarım robotu benzeri parametrik şasi (gerçek Farmerbot ölçüleri DEĞİL)
    "chassis_length": 1.00, "chassis_width": 0.70, "wheelbase": 0.75, "track": 0.95, "wheel_diameter": 0.40,
    "wheel_width": 0.12, "motor": 3, "gear_ratio": 60.0, "battery_wh": 500.0, "battery_x": 0.5, "electronics_x": 0.0,
    "sensor_x": 1.0, "sensor_height": 0.30, "sensor_range": 6.0, "sensor_fov": 180.0,
}
REFERENCES = {"conventional": REFERENCE_CONVENTIONAL, "farmerbot_like": REFERENCE_FARMERBOT_LIKE}


# ----------------------------------------------------------------- operatörler
def random_genes(rng: np.random.Generator, n: int | None = None) -> np.ndarray:
    return rng.random((n, N_GENES)) if n else rng.random(N_GENES)


def mutate(x: np.ndarray, rng: np.random.Generator, sigma: float = 0.08, p_gene: float | None = None,
           p_discrete: float = 0.1) -> np.ndarray:
    """Gauss mutasyonu (normalleştirilmiş uzayda, sınırlarda yansıtma); ayrık gen p_discrete ile yeniden çekilir.

    p_gene: her sürekli genin mutasyon olasılığı (varsayılan 1/n)."""
    x = np.array(x, dtype=float)
    p_gene = 1.0 / N_GENES if p_gene is None else p_gene
    for i, g in enumerate(GENES):
        if g.scale == "int":
            if rng.random() < p_discrete:
                x[i] = rng.random()
        elif rng.random() < p_gene:
            x[i] = _reflect(x[i] + sigma * rng.standard_normal())
    return x


def crossover_uniform(a: np.ndarray, b: np.ndarray, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    m = rng.random(N_GENES) < 0.5
    return np.where(m, a, b), np.where(m, b, a)


def _reflect(v: float) -> float:
    v = abs(v) % 2.0
    return 2.0 - v if v > 1.0 else v


# --------------------------------------------------------------------- birey
@dataclass
class Individual:
    """Soy takibi olan birey: gövde genleri, (isteğe bağlı) kontrolcü parametreleri, ebeveynler."""

    id: int
    body: np.ndarray
    brain: np.ndarray | None = None
    parents: tuple[int, ...] = ()
    generation: int = 0
    op: str = "init"
    meta: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "schema": SCHEMA, "id": self.id, "generation": self.generation, "parents": list(self.parents), "op": self.op,
            "body_genes": [float(v) for v in self.body], "body": decode(self.body),
            "motor_name": MOTORS[decode(self.body)["motor"]].name,
            "brain": None if self.brain is None else [float(v) for v in self.brain], "meta": self.meta,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Individual":
        if d.get("schema") != SCHEMA:
            raise ValueError(f"bilinmeyen şema: {d.get('schema')}")
        return cls(id=int(d["id"]), body=np.array(d["body_genes"], dtype=float),
                   brain=None if d.get("brain") is None else np.array(d["brain"], dtype=float),
                   parents=tuple(d.get("parents", ())), generation=int(d.get("generation", 0)), op=d.get("op", "init"),
                   meta=d.get("meta", {}))

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=1)

    @classmethod
    def from_json(cls, s: str) -> "Individual":
        return cls.from_dict(json.loads(s))


class Lineage:
    """Soy kaydı: id → (ebeveynler, nesil, işlem). Çok ebeveynli (çaprazlama) soy ağacı."""

    def __init__(self):
        self.parents: dict[int, tuple[int, ...]] = {}
        self.generation: dict[int, int] = {}
        self.op: dict[int, str] = {}
        self._next = 0

    def new_id(self) -> int:
        i = self._next
        self._next += 1
        return i

    def add(self, ind: Individual) -> None:
        self.parents[ind.id] = tuple(ind.parents)
        self.generation[ind.id] = ind.generation
        self.op[ind.id] = ind.op
        self._next = max(self._next, ind.id + 1)

    def ancestors(self, i: int, depth: int = 50) -> list[int]:
        """Genişlik öncelikli atalar (kendisi hariç), en fazla `depth` kuşak."""
        out, frontier, seen = [], [i], {i}
        for _ in range(depth):
            nxt = []
            for j in frontier:
                for p in self.parents.get(j, ()):
                    if p not in seen:
                        seen.add(p)
                        out.append(p)
                        nxt.append(p)
            if not nxt:
                break
            frontier = nxt
        return out

    def to_dict(self) -> dict:
        return {str(k): {"parents": list(v), "generation": self.generation[k], "op": self.op[k]} for k, v in self.parents.items()}

    @classmethod
    def from_dict(cls, d: dict) -> "Lineage":
        lin = cls()
        for k, v in d.items():
            i = int(k)
            lin.parents[i] = tuple(v["parents"])
            lin.generation[i] = v["generation"]
            lin.op[i] = v["op"]
            lin._next = max(lin._next, i + 1)
        return lin
