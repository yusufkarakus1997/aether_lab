"""NeuralBrain — 6-8-3 çok katmanlı algılayıcı (MLP).

    x ∈ ℝ⁶  ──W₁,b₁──►  h = tanh(W₁x + b₁) ∈ ℝ⁸  ──W₂,b₂──►  y = W₂h + b₂ ∈ ℝ³

Parametre sayısı: (6+1)·8 + (8+1)·3 = 56 + 27 = 83.

Girdi temsili ("proximity", varsayılan)
---------------------------------------
    x₀ = E / E_max                         ∈ [0, 1]   enerji
    x₁ = 1 − d_besin/R   (görülmezse 0)    ∈ [0, 1]   besin YAKINLIĞI
    x₂ = α_besin/(φ/2)   (görülmezse 0)    ∈ [−1, 1]  besin açısı
    x₃ = 1 − d_komşu/R   (görülmezse 0)    ∈ [0, 1]   komşu yakınlığı
    x₄ = α_komşu/(φ/2)   (görülmezse 0)    ∈ [−1, 1]  komşu açısı
    x₅ = v / v_max                         ∈ [0, 1]   hız

"Hiçbir şey görülmedi" = 0 ("yokluk = sessizlik"). Neden?
  • Sürekli: nesne menzil sınırına yaklaştıkça sinyal 0'a yumuşakça iner.
    Bedeli: "menzil kenarında, tam önde" ile "yok" aynı girdiye düşer
    (algısal örtüşme) — ama sürekli olduğu için zararsız.
  • Nötr: 0 girdisi katkı vermez (w·0 = 0). Sıfır bias'lı başlatma ve L2
    ağırlık sönümü "yok olanı yok say" çözümüne doğal olarak yakındır.

Alternatifler (ablasyon: docs/V0.2_RAPOR.md):
  "distance" : d/R, görülmezse 1.0 (nöbetçi)
  "degrees"  : açı derece cinsinden (normalizasyonsuz, ±60)
  "masked"   : proximity + açık "görüldü" bitleri (8 girdi)

ÖNEMLİ: "distance" ve "degrees", proximity'nin AFİN dönüşümleridir:
    x_dist = 1 − x_prox  (görülmeyen durum dahil: 1 = 1 − 0)
    x_deg  = 60 · x_prox_açı
İlk katman bunu tam olarak telafi edebilir (W' = −W, b' = b + W·1 ya da
W' = W/60) → TEMSİL GÜCÜ AYNIDIR. Fark yalnızca OPTİMİZASYONDADIR: izotropik
ES gürültüsü σ, sıfır başlangıç bias'ı ve L2 sönümü ölçeklemeye değişmez
değildir. "masked" ise gerçekten yeni bilgi ekler (görüldü biti girdilerin
afin fonksiyonu değildir).

Çıktılar
--------
    itki  = a_max · σ(y₀)           ∈ (0, a_max)      σ(z) = 1/(1+e^{−z})
    dönüş = ω_max · tanh(y₁)        ∈ (−ω_max, ω_max)
    ye    = [y₂ > 0]                bool (temas yoksa etkisiz)

NeuralBrain'de açlık eşiği YOKTUR: "ne zaman yemeli" kararı tamamen
ağırlıklardan gelir. Ağ deterministiktir (gürültü yok); keşif, öğrenme
sırasında parametre uzayında yapılır (bkz. aether/learning/es.py).
"""

from __future__ import annotations

import json
from functools import partial
from pathlib import Path

import numpy as np

from aether.brain.base import Action
from aether.config import SimConfig
from aether.creatures import Population
from aether.sensors import Perception

_BASE_LABELS = ("E", "B·yak", "B·α", "K·yak", "K·α", "v")
ENCODINGS: dict[str, tuple[str, ...]] = {
    "proximity": _BASE_LABELS,
    "distance": ("E", "B·mes", "B·α", "K·mes", "K·α", "v"),
    "masked": _BASE_LABELS + ("B·var", "K·var"),
    "degrees": ("E", "B·yak", "B·α°", "K·yak", "K·α°", "v"),
}
OUTPUT_LABELS = ("itki", "dönüş", "ye")
DEFAULT_HIDDEN = (8,)


# ------------------------------------------------------------------ girdi
def encode_inputs(per: Perception, pop: Population, cfg: SimConfig, encoding: str = "proximity") -> np.ndarray:
    """Algı + iç durum → (N, D) girdi matrisi."""
    if encoding not in ENCODINGS:
        raise ValueError(f"bilinmeyen kodlama: {encoding}")
    half = 0.5 * cfg.vision_fov
    vr = getattr(pop, "vision_range", None)
    R = cfg.vision_range if vr is None else vr  # V0.3: bireysel menzil
    fs, ns = per.food_seen, per.neighbor_seen
    energy = pop.energy / cfg.energy_max
    speed = pop.speed / cfg.max_speed

    if encoding == "degrees":
        fa = np.where(fs, np.degrees(per.food_angle), 0.0)
        na = np.where(ns, np.degrees(per.neighbor_angle), 0.0)
    else:
        fa = np.where(fs, per.food_angle / half, 0.0)
        na = np.where(ns, per.neighbor_angle / half, 0.0)

    if encoding == "distance":
        f1 = np.where(fs, per.food_dist / R, 1.0)
        n1 = np.where(ns, per.neighbor_dist / R, 1.0)
    else:
        f1 = np.where(fs, 1.0 - per.food_dist / R, 0.0)
        n1 = np.where(ns, 1.0 - per.neighbor_dist / R, 0.0)

    cols = [energy, f1, fa, n1, na, speed]
    if encoding == "masked":
        cols += [fs.astype(float), ns.astype(float)]
    return np.column_stack(cols)


# -------------------------------------------------------------------- MLP
def layer_sizes(encoding: str = "proximity", hidden: tuple[int, ...] = DEFAULT_HIDDEN) -> tuple[int, ...]:
    return (len(ENCODINGS[encoding]), *hidden, len(OUTPUT_LABELS))


def param_count(sizes: tuple[int, ...]) -> int:
    return sum((a + 1) * b for a, b in zip(sizes[:-1], sizes[1:]))


def unpack(theta: np.ndarray, sizes: tuple[int, ...]) -> list[tuple[np.ndarray, np.ndarray]]:
    """Düz parametre vektörü θ → [(W₁, b₁), (W₂, b₂), …]. W şekli (çıkış, giriş)."""
    if theta.size != param_count(sizes):
        raise ValueError(f"{theta.size} parametre verildi, {param_count(sizes)} gerekli")
    layers, i = [], 0
    for a, b in zip(sizes[:-1], sizes[1:]):
        W = theta[i : i + a * b].reshape(b, a)
        i += a * b
        layers.append((W, theta[i : i + b]))
        i += b
    return layers


def init_params(sizes: tuple[int, ...], rng: np.random.Generator) -> np.ndarray:
    """LeCun başlatması: W ~ N(0, 1/n_giriş), b = 0.

    tanh nöronunun girdisi z = Σ wᵢxᵢ; xᵢ'ler ~birim varyanslıysa
    Var(z) = n_giriş·Var(w) = 1 olur → nöron doygun bölgeye (|z| ≫ 1) düşmez.
    """
    parts = []
    for a, b in zip(sizes[:-1], sizes[1:]):
        parts += [rng.normal(0.0, 1.0 / np.sqrt(a), size=a * b), np.zeros(b)]
    return np.concatenate(parts)


def forward(x: np.ndarray, layers) -> list[np.ndarray]:
    """Tüm katman aktivasyonlarını döndürür: [x, h₁, …, y]. Gizli katmanlar tanh, çıkış doğrusal."""
    acts = [x]
    for k, (W, b) in enumerate(layers):
        z = acts[-1] @ W.T + b
        acts.append(np.tanh(z) if k < len(layers) - 1 else z)
    return acts


def sigmoid(z: np.ndarray) -> np.ndarray:
    # 1/(1+e^{−z}) = ½(1 + tanh(z/2)) — büyük |z|'de taşma (overflow) olmaz
    return 0.5 * (1.0 + np.tanh(0.5 * z))


# ------------------------------------------------------------------ beyin
class NeuralBrain:
    kind = "neural"
    label = "Neural"

    def __init__(
        self,
        n: int,
        cfg: SimConfig,
        rng: np.random.Generator,
        params: np.ndarray | None = None,
        encoding: str = "proximity",
        hidden: tuple[int, ...] = DEFAULT_HIDDEN,
        meta: dict | None = None,
    ):
        self.cfg = cfg
        self.encoding = encoding
        self.sizes = layer_sizes(encoding, tuple(hidden))
        if params is None:
            params = init_params(self.sizes, rng)
            meta = {"source": "rastgele başlatma (eğitilmemiş)", **(meta or {})}
        self.params = np.array(params, dtype=float)
        self.layers = unpack(self.params, self.sizes)
        self.meta = meta or {}
        # Son ileri yayılımın aktivasyonları — Brain Inspector okur
        self.activations = [np.zeros((n, s)) for s in self.sizes]

    def act(self, perception: Perception, pop: Population) -> Action:
        x = encode_inputs(perception, pop, self.cfg, self.encoding)
        acts = forward(x, self.layers)
        y = acts[-1]
        self.activations = acts
        return Action(
            thrust=self.cfg.max_accel * sigmoid(y[:, 0]),
            turn=self.cfg.max_turn_rate * np.tanh(y[:, 1]),
            eat=y[:, 2] > 0.0,
        )


# ------------------------------------------------------- model dosyaları
def save_model(path: str | Path, params: np.ndarray, encoding: str, hidden: tuple[int, ...], meta: dict) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez(path, params=np.asarray(params, float), encoding=encoding, hidden=np.asarray(hidden), meta=json.dumps(meta))
    return path


def load_model(path: str | Path) -> dict:
    with np.load(path, allow_pickle=False) as z:
        return {
            "params": z["params"].copy(),
            "encoding": str(z["encoding"]),
            "hidden": tuple(int(h) for h in z["hidden"]),
            "meta": json.loads(str(z["meta"])),
        }


def neural_factory(path: str | Path):
    """Kayıtlı modelden World'e verilebilir (pickle edilebilir) fabrika üretir."""
    m = load_model(path)
    return partial(NeuralBrain, params=m["params"], encoding=m["encoding"], hidden=m["hidden"], meta=m["meta"])
