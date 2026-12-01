"""Genom: kalıtılan bilgi (V0.3).

Genotip ve fenotip
------------------
Genom bir sayı vektörüdür (genotip). Canlının davranışı ve bedeni ise
fenotiptir. Bu modül genotipi saklar, kopyalar, mutasyona uğratır ve fenotipe
çevirir:

    genom değerleri  ──►  sinir ağı ağırlıkları   (beyin fenotipi)
                     ──►  Logic açlık eşiği θ      (yalnızca "logic" türünde)
                     ──►  görüş menzili, motor gücü, bazal metabolizma
                          (isteğe bağlı fiziksel genler, maliyetli)

Düzen (layout)
--------------
    [ beyin genleri (83) | θ (1) | fiziksel genler (0–3) ]

Strateji türü (instinct / logic / neural) ayrı, ayrık ve kalıtılan bir gendir.
Varsayılan olarak mutasyona uğramaz; böylece strateji ile soy kimliği ayrı
ölçülebilir.

Mutasyon (MATEMATIK_V03 §1–2)
-----------------------------
    maske_i ~ Bernoulli(p)                     her gen bağımsız
    çocuk_i = ebeveyn_i + maske_i · σ_i · ξ_i,    ξ_i ~ N(0, 1)

Beklenen değişen gen sayısı p·G, beklenen kare yer değiştirme p·Σσ_i².
Rastgele sayılar maskeden bağımsız olarak HER ZAMAN tam boy çekilir (G
uniform + G normal). Böylece p değişse de akış tüketimi aynı kalır.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from aether.brain.neural import init_params, layer_sizes, load_model, param_count
from aether.config import SimConfig

KIND_INSTINCT, KIND_LOGIC, KIND_NEURAL = 0, 1, 2
# V0.4: "signaler" = sabit anlamlı besin sinyali veren kural tabanlı KONTROL modeli;
# "cheater" = sosyal ağı olan ama ASLA enerji paylaşmayan strateji (Deney E).
KIND_SIGNALER, KIND_CHEATER = 3, 4
KIND_NAMES = ("instinct", "logic", "neural", "signaler", "cheater")
TRAITS = ("vision", "motor", "metabolism")
THETA_BOUNDS = (0.0, 1.5)
TRAIT_BOUNDS = (-1.0, 1.0)


def kind_code(name: str) -> int:
    return KIND_NAMES.index(name)


@dataclass(frozen=True)
class GenomeLayout:
    encoding: str = "proximity"
    hidden: tuple[int, ...] = (8,)
    traits: tuple[str, ...] = ()

    def __post_init__(self):
        for t in self.traits:
            if t not in TRAITS:
                raise ValueError(f"bilinmeyen fiziksel gen: {t}")

    @property
    def brain_sizes(self) -> tuple[int, ...]:
        return layer_sizes(self.encoding, self.hidden)

    @property
    def n_brain(self) -> int:
        return param_count(self.brain_sizes)

    @property
    def theta_index(self) -> int:
        return self.n_brain

    def trait_index(self, name: str) -> int:
        return self.n_brain + 1 + self.traits.index(name)

    @property
    def size(self) -> int:
        return self.n_brain + 1 + len(self.traits)

    def sigma_vector(self, brain_sigma: float, theta_sigma: float, trait_sigma: float) -> np.ndarray:
        s = np.full(self.size, brain_sigma)
        s[self.theta_index] = theta_sigma
        s[self.n_brain + 1 :] = trait_sigma
        return s

    def to_dict(self) -> dict:
        return {"encoding": self.encoding, "hidden": list(self.hidden), "traits": list(self.traits)}

    @staticmethod
    def from_dict(d: dict) -> "GenomeLayout":
        return GenomeLayout(d["encoding"], tuple(d["hidden"]), tuple(d["traits"]))


@dataclass
class Genome:
    """Bir bireyin genomu. `values` her zaman kendine ait bir kopyadır."""

    kind: int
    values: np.ndarray = field(repr=False)

    def __post_init__(self):
        self.values = np.array(self.values, dtype=np.float64, copy=True)  # bellek paylaşımı yok
        if not 0 <= self.kind < len(KIND_NAMES):
            raise ValueError(f"geçersiz tür: {self.kind}")

    def copy(self) -> "Genome":
        return Genome(self.kind, self.values)

    def brain(self, layout: GenomeLayout) -> np.ndarray:
        return self.values[: layout.n_brain]

    def theta(self, layout: GenomeLayout) -> float:
        return float(self.values[layout.theta_index])

    def to_dict(self, layout: GenomeLayout) -> dict:
        return {"kind": KIND_NAMES[self.kind], "layout": layout.to_dict(), "values": self.values.tolist()}

    @staticmethod
    def from_dict(d: dict) -> tuple["Genome", GenomeLayout]:
        layout = GenomeLayout.from_dict(d["layout"])
        g = Genome(kind_code(d["kind"]), np.asarray(d["values"], dtype=np.float64))
        if g.values.size != layout.size:
            raise ValueError("genom uzunluğu düzenle uyuşmuyor")
        return g, layout


def clip_genes(values: np.ndarray, layout: GenomeLayout) -> np.ndarray:
    """θ ve fiziksel genleri izinli aralığa kırpar (yerinde). Beyin genleri serbest."""
    values[layout.theta_index] = np.clip(values[layout.theta_index], *THETA_BOUNDS)
    if layout.traits:
        values[layout.n_brain + 1 :] = np.clip(values[layout.n_brain + 1 :], *TRAIT_BOUNDS)
    return values


def mutate(values: np.ndarray, p: float, sigma: np.ndarray | float, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """Bernoulli maskeli Gauss mutasyonu. Ebeveyn dizisi DEĞİŞMEZ.

    Dönüş: (çocuk değerleri, maske). p = 0 ⇒ çocuk == ebeveyn (bit düzeyinde).
    """
    child = np.array(values, dtype=np.float64, copy=True)
    u = rng.random(child.shape)
    xi = rng.standard_normal(child.shape)
    mask = u < p
    child[mask] += (np.broadcast_to(sigma, child.shape) * xi)[mask]
    return child, mask


def genome_distance(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.linalg.norm(np.asarray(a) - np.asarray(b)))


# ------------------------------------------------------------- kurucular
@dataclass(frozen=True)
class FounderSpec:
    """Kurucu grubu: `count` birey, aynı tür ve başlangıç kaynağı. Her kurucu AYRI bir soydur."""

    kind: str = "neural"
    count: int = 30
    source: str = "random"  # "random" ya da .npz model yolu
    theta: float = 0.75  # logic için başlangıç eşiği


def founder_genomes(specs, layout: GenomeLayout, rng: np.random.Generator) -> list[Genome]:
    """Kurucu genomları üretir. "random" kaynaklı her neural kurucu kendi LeCun çekilişini alır."""
    out: list[Genome] = []
    for spec in specs:
        code = kind_code(spec.kind)
        base = np.zeros(layout.size)
        base[layout.theta_index] = spec.theta
        model = None
        if spec.source != "random":
            m = load_model(spec.source)
            if (m["encoding"], tuple(m["hidden"])) != (layout.encoding, tuple(layout.hidden)):
                raise ValueError("model düzeni genom düzeniyle uyuşmuyor")
            model = m["params"]
        for _ in range(spec.count):
            v = base.copy()
            if code == KIND_NEURAL:
                v[: layout.n_brain] = model if model is not None else init_params(layout.brain_sizes, rng)
            out.append(Genome(code, clip_genes(v, layout)))
    return out


# ------------------------------------------------- fiziksel genler → fenotip
TRAIT_COSTS = {
    "vision": 0.2,  # c_s: bazal maliyete c_s·((R/R₀)² − 1)
    "motor": 0.3,  # c_m: bazal maliyete c_m·(a/a₀ − 1)
}
# Bazal maliyet tabanı: küçük organların "iadesi" bazal maliyeti metabolizma geninin kendi
# alt sınırının (c₀·e⁻¹ ≈ 0,37·c₀) altına indiremez. Tabansız köşe (tüm genler −1) 0,005·c₀
# verirdi: neredeyse bedava yaşam (sınırsız enerji açığı).
MIN_BASAL_FRAC = float(np.exp(-1.0))


def trait_phenotype(values: np.ndarray, layout: GenomeLayout, cfg: SimConfig) -> dict[str, float]:
    """Fiziksel genleri (g ∈ [−1, 1]) maliyetli fenotipe çevirir.

        algılama   : R = R₀·e^g,             bazal += c_s·((R/R₀)² − 1)    (alan ∝ R²)
        motor      : a = a₀·e^g, v_max ∝ a,   bazal += c_m·(a/a₀ − 1)
        metabolizma: c₀' = c₀·e^g,  a ×= e^g  (aerobik kapasite: düşük metabolizma ⇒ zayıf motor)

    Hiçbir gen bedava değildir: menzil, güç ve tutumluluk birbirine karşı takas edilir.
    Bazal maliyet en az c₀·e⁻¹ (MIN_BASAL_FRAC): organ küçültmek yaşamı bedava yapamaz.
    """
    g = {t: float(values[layout.trait_index(t)]) if t in layout.traits else 0.0 for t in TRAITS}
    R = cfg.vision_range * np.exp(g["vision"])
    a_scale = np.exp(g["motor"] + g["metabolism"])
    basal = cfg.basal_cost * np.exp(g["metabolism"])
    basal += TRAIT_COSTS["vision"] * ((R / cfg.vision_range) ** 2 - 1.0)
    basal += TRAIT_COSTS["motor"] * (np.exp(g["motor"]) - 1.0)
    return {
        "vision_range": float(R),
        "accel_limit": float(cfg.max_accel * a_scale),
        "speed_limit": float(cfg.max_speed * a_scale),
        "basal_rate": float(max(basal, MIN_BASAL_FRAC * cfg.basal_cost)),
    }


# ------------------------------------------------------------ dışa aktarım
def save_genomes(path: str | Path, genomes: list[Genome], layout: GenomeLayout, meta: dict | None = None) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = {"layout": layout.to_dict(), "meta": meta or {}, "genomes": [{"kind": KIND_NAMES[g.kind], "values": g.values.tolist()} for g in genomes]}
    path.write_text(json.dumps(data))
    return path


def load_genomes(path: str | Path) -> tuple[list[Genome], GenomeLayout, dict]:
    data = json.loads(Path(path).read_text())
    layout = GenomeLayout.from_dict(data["layout"])
    genomes = [Genome(kind_code(g["kind"]), np.asarray(g["values"], dtype=np.float64)) for g in data["genomes"]]
    for g in genomes:
        if g.values.size != layout.size:
            raise ValueError("genom uzunluğu düzenle uyuşmuyor")
    return genomes, layout, data.get("meta", {})
