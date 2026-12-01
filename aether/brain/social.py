"""Sosyal beyinler (V0.4): FeedforwardSocialBrain ve RecurrentSocialBrain (Elman).

Her canlı kendi genomundan açılan KENDİ ağını taşır (V0.3 GenomeBrain gibi).
V0.2 NeuralBrain ve V0.3 GenomeBrain değişmeden korunur.

Girdi (9)                                   Çıkış (6)
---------                                   ---------
x₀–x₅  V0.2 "proximity" girdileri           y₀ itki   = a_max · σ(y₀)
x₆, x₇ alınan sinyal yoğunlukları r₁, r₂     y₁ dönüş  = ω_max · tanh(y₁)
x₈     sesin yönü (açı/π, duyulmadıysa 0)    y₂ ye     = [y₂ > 0]
                                            y₃ sinyal₁ = max(0, tanh(y₃)) ∈ [0, 1)
                                            y₄ sinyal₂ = max(0, tanh(y₄))
                                            y₅ paylaş  = max(0, tanh(y₅))

İleri beslemeli (ff):   h = tanh(W₁x + b₁)                 y = W₂h + b₂
Tekrarlayan (rnn):      h_t = tanh(W₁x_t + W_h h_{t−1} + b₁)   y_t = W₂h_t + b₂

Parametre sayıları (H = 8): ff (9+1)·8 + (8+1)·6 = 134, rnn 134 + 64 = 198.
Parametre eşleştirilmiş ff (H = 12): (9+1)·12 + (12+1)·6 = 198.

Hafıza ≠ kalıtım: h (gizli durum) bireyin YAŞAM İÇİNDE biriktirdiği bilgidir.
Yavruya AKTARILMAZ: yeni doğanın h'si sıfırdır. Yavruya geçen yalnızca genomdur
(ağırlıklar, W_h dahil). Yani yaşam içi "öğrenme" (h dinamiği) ile genetik
evrim (ağırlıkların değişimi) ayrıdır; ağırlıklar yaşam boyunca DEĞİŞMEZ.

Sayısal kararlılık: tanh, h'yi (−1, 1)ⁿ içinde tutar; sonsuza kaçış (patlama)
imkânsızdır. ‖W_h‖ büyükse h kaotik ya da doygun olabilir ama sınırlı kalır
(tests/test_social_brain.py, 10⁵ adım).

Kural tabanlı türler aynı slot dizilerinde çalışır (V0.3 GenomeBrain gibi):
instinct, logic ve "signaler". Signaler, sabit anlamlı sinyal veren KONTROL
modelidir: besin görürse sinyal₁ = 1, görmezse 0. Aç olup besin görmüyorsa ve
bir sinyal duyuyorsa sesin yönüne döner. Sinyalin anlamı burada elle
kodlanmıştır; sinir ağlı türlerde kodlanmamıştır.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace

import numpy as np

from aether.brain.base import Action
from aether.brain.instinct import InstinctBrain
from aether.brain.neural import load_model, param_count, sigmoid, unpack
from aether.config import SimConfig
from aether.creatures import Population
from aether.genome import (
    KIND_CHEATER,
    KIND_LOGIC,
    KIND_NAMES,
    KIND_NEURAL,
    KIND_SIGNALER,
    Genome,
    GenomeLayout,
    clip_genes,
    kind_code,
)
from aether.sensors import Perception

SOCIAL_INPUTS = ("E", "B·yak", "B·α", "K·yak", "K·α", "v", "S₁", "S₂", "S·yön")
SOCIAL_OUTPUTS = ("itki", "dönüş", "ye", "sinyal₁", "sinyal₂", "paylaş")
NET_KINDS = (KIND_NEURAL, KIND_CHEATER)


@dataclass(frozen=True)
class SocialLayout(GenomeLayout):
    """[ ağ genleri | (rnn: W_h) | θ | fiziksel genler ]"""

    encoding: str = "social"
    hidden: tuple[int, ...] = (8,)
    traits: tuple[str, ...] = ()
    arch: str = "ff"  # "ff" | "rnn"

    def __post_init__(self):
        super().__post_init__()
        if self.arch not in ("ff", "rnn"):
            raise ValueError("arch: ff | rnn")
        if len(self.hidden) != 1:
            raise ValueError("sosyal ağ tek gizli katmanlı")

    @property
    def brain_sizes(self) -> tuple[int, ...]:
        return (len(SOCIAL_INPUTS), self.hidden[0], len(SOCIAL_OUTPUTS))

    @property
    def n_mlp(self) -> int:
        return param_count(self.brain_sizes)

    @property
    def n_brain(self) -> int:
        H = self.hidden[0]
        return self.n_mlp + (H * H if self.arch == "rnn" else 0)

    def to_dict(self) -> dict:
        return {**super().to_dict(), "arch": self.arch}

    @staticmethod
    def from_dict(d: dict) -> "SocialLayout":
        return SocialLayout("social", tuple(d["hidden"]), tuple(d["traits"]), d["arch"])


def layout_from_dict(d: dict) -> GenomeLayout:
    return SocialLayout.from_dict(d) if d.get("encoding") == "social" else GenomeLayout.from_dict(d)


def unpack_social(values: np.ndarray, layout: SocialLayout):
    """Genom → (W₁, b₁, W₂, b₂, W_h|None). Görünüm değil KOPYA döner."""
    v = np.array(values[: layout.n_brain], dtype=float, copy=True)
    (W1, b1), (W2, b2) = unpack(v[: layout.n_mlp], layout.brain_sizes)
    H = layout.hidden[0]
    Wh = v[layout.n_mlp:].reshape(H, H) if layout.arch == "rnn" else None
    return W1, b1, W2, b2, Wh


def pack_social(W1, b1, W2, b2, Wh, layout: SocialLayout) -> np.ndarray:
    parts = [W1.ravel(), b1, W2.ravel(), b2]
    if layout.arch == "rnn":
        parts.append(Wh.ravel())
    return np.concatenate(parts)


# ------------------------------------------------------------- kurucular
@dataclass(frozen=True)
class SocialInit:
    """Yeni (sosyal) bağlantıların başlangıç dağılımları. V0.2 çekirdeği s2'den gelir."""

    sigma_in: float = 0.3  # sinyal girdisi → gizli
    sigma_out: float = 0.3  # gizli → sinyal/paylaş çıkışları
    sigma_rec: float = 0.05  # W_h
    sigma_extra: float = field(default=1.0 / 3.0)  # H > 8 ise ek gizli birimlerin girdi ağırlıkları (LeCun 1/√9)


def social_founder_genomes(specs, layout: SocialLayout, rng: np.random.Generator, init: SocialInit = SocialInit()) -> list[Genome]:
    """Kurucular. Kaynak bir V0.2 modeli (6-8-3) ise ağ çekirdeğe GÖMÜLÜR:

        W₁[:8, :6] = s2·W₁   b₁[:8] = s2·b₁   W₂[:3, :8] = s2·W₂   b₂[:3] = s2·b₂
        W₂[:3, 8:] = 0      (ek gizli birimler eski çıkışları etkilemez)
        sinyal girdileri, sosyal çıkışlar, W_h: küçük rastgele (her kurucu ayrı çekiliş)

    Böylece sinyaller yokken ve W_h = 0 iken kurucu V0.2 s2 gibi davranır;
    sosyal bağlantılar ise başlangıçta anlamsız, rastgele küçük değerlerdir.
    """
    H = layout.hidden[0]
    nin, nout = len(SOCIAL_INPUTS), len(SOCIAL_OUTPUTS)
    out: list[Genome] = []
    for spec in specs:
        code = kind_code(spec.kind)
        base = np.zeros(layout.size)
        base[layout.theta_index] = spec.theta
        core = None
        if code in NET_KINDS and spec.source != "random":
            m = load_model(spec.source)
            if (m["encoding"], tuple(m["hidden"])) != ("proximity", (8,)):
                raise ValueError("gömme için V0.2 6-8-3 proximity modeli gerekli")
            core = unpack(np.asarray(m["params"], float), (6, 8, 3))
            if H < 8:
                raise ValueError("gömme için H ≥ 8 gerekli")
        for _ in range(spec.count):
            v = base.copy()
            if code in NET_KINDS:
                W1 = np.zeros((H, nin))
                b1 = np.zeros(H)
                W2 = np.zeros((nout, H))
                b2 = np.zeros(nout)
                if core is not None:
                    (cW1, cb1), (cW2, cb2) = core
                    W1[:8, :6], b1[:8] = cW1, cb1
                    W2[:3, :8], b2[:3] = cW2, cb2
                    if H > 8:
                        W1[8:, :6] = rng.normal(0.0, init.sigma_extra, (H - 8, 6))
                else:
                    W1[:, :6] = rng.normal(0.0, 1.0 / np.sqrt(nin), (H, 6))
                    W2[:3, :] = rng.normal(0.0, 1.0 / np.sqrt(H), (3, H))
                W1[:, 6:] = rng.normal(0.0, init.sigma_in, (H, nin - 6))
                W2[3:, :] = rng.normal(0.0, init.sigma_out, (nout - 3, H))
                Wh = rng.normal(0.0, init.sigma_rec, (H, H)) if layout.arch == "rnn" else None
                v[: layout.n_brain] = pack_social(W1, b1, W2, b2, Wh, layout)
            out.append(Genome(code, clip_genes(v, layout)))
    return out


# ----------------------------------------------------------------- beyin
@dataclass
class SocialAction(Action):
    signals: np.ndarray = None  # (C, 2) ∈ [0, 1)
    share: np.ndarray = None  # (C,) ∈ [0, 1)


def encode_social(per: Perception, pop: Population, cfg: SimConfig, received: np.ndarray, direction: np.ndarray) -> np.ndarray:
    from aether.brain.neural import encode_inputs

    return np.column_stack([encode_inputs(per, pop, cfg, "proximity"), received, direction])


class SocialGenomeBrain:
    kind = "social"
    label = "Social"

    def __init__(self, capacity: int, cfg: SimConfig, rng: np.random.Generator, layout: SocialLayout):
        self.cfg = cfg
        self.layout = layout
        self.sizes = layout.brain_sizes
        H, nin, nout = layout.hidden[0], len(SOCIAL_INPUTS), len(SOCIAL_OUTPUTS)
        self.H = H
        self.rule = InstinctBrain(capacity, cfg, rng)
        self.kinds = np.full(capacity, -1, dtype=np.int64)
        self.theta = np.zeros(capacity)
        self.W1 = np.zeros((capacity, H, nin))
        self.b1 = np.zeros((capacity, H))
        self.W2 = np.zeros((capacity, nout, H))
        self.b2 = np.zeros((capacity, nout))
        self.Wh = np.zeros((capacity, H, H)) if layout.arch == "rnn" else None
        self.h = np.zeros((capacity, H))  # gizli durum (rnn'de hafıza; ff'de yalnızca son aktivasyon)
        self.activations = [np.zeros((capacity, nin)), np.zeros((capacity, H)), np.zeros((capacity, nout))]
        self.last_hungry = np.zeros(capacity, dtype=bool)
        self.memory_ablation = False  # True: her adımdan önce h ← 0 (Deney B müdahalesi)
        # Dağılımı koruyan kontrol: her adım h, ağlı canlılar arasında rastgele karıştırılır. h'nin değer
        # dağılımı aynı kalır, bireyin KENDİ geçmişiyle bağı kopar. Yalnızca fork kollarında kullanılır.
        self.memory_shuffle_rng: np.random.Generator | None = None

    @property
    def recurrent(self) -> bool:
        return self.layout.arch == "rnn"

    # ---------------------------------------------------------- slotlar
    def set_slot(self, i: int, genome: Genome) -> None:
        lay = self.layout
        self.kinds[i] = genome.kind
        self.theta[i] = genome.values[lay.theta_index]
        W1, b1, W2, b2, Wh = unpack_social(genome.values, lay)
        self.W1[i], self.b1[i], self.W2[i], self.b2[i] = W1, b1, W2, b2
        if Wh is not None:
            self.Wh[i] = Wh
        self.h[i] = 0.0  # yeni doğanın hafızası boş: öğrenilmiş durum kalıtılmaz
        self.rule.wander[i] = 0.0
        for a in self.activations:
            a[i] = 0.0

    def clear_slot(self, i: int) -> None:
        self.kinds[i] = -1
        self.h[i] = 0.0

    def reset_memory(self, mask: np.ndarray | None = None) -> None:
        if mask is None:
            self.h[:] = 0.0
        else:
            self.h[mask] = 0.0

    # ------------------------------------------------------------ karar
    def forward(self, x: np.ndarray) -> np.ndarray:
        z = np.einsum("nij,nj->ni", self.W1, x) + self.b1
        if self.recurrent:
            if self.memory_ablation:
                self.h[:] = 0.0
            elif self.memory_shuffle_rng is not None:
                net = np.flatnonzero(np.isin(self.kinds, NET_KINDS))
                if net.size > 1:
                    self.h[net] = self.h[net[self.memory_shuffle_rng.permutation(net.size)]]
            z = z + np.einsum("nij,nj->ni", self.Wh, self.h)
        h = np.tanh(z)
        y = np.einsum("nij,nj->ni", self.W2, h) + self.b2
        return h, y

    def act_social(self, per: Perception, pop: Population, received: np.ndarray, direction: np.ndarray,
                   heard: np.ndarray) -> SocialAction:
        cfg = self.cfg
        C = len(self.kinds)
        k = self.kinds
        is_logic = (k == KIND_LOGIC) | (k == KIND_SIGNALER)
        is_net = np.isin(k, NET_KINDS)
        is_sig = k == KIND_SIGNALER
        hungry = np.where(is_logic, pop.energy < self.theta * cfg.energy_max, True)
        masked = replace(per, food_seen=per.food_seen & hungry)
        # signaler kontrolü: aç, besin görmüyor ama ses duyuyor → sesi besin gibi izle (sabit anlam)
        follow = is_sig & hungry & ~masked.food_seen & heard & (received[:, 0] > 0.1)
        if follow.any():
            masked = replace(masked, food_seen=masked.food_seen | follow,
                             food_angle=np.where(follow, direction * np.pi, masked.food_angle),
                             food_dist=np.where(follow, 0.5 * cfg.vision_range, masked.food_dist))
        thrust, turn = self.rule.decide(masked, pop)
        self.rule._remember(masked)
        self.last_hungry = hungry
        eat = hungry.copy()
        signals = np.zeros((C, 2))
        signals[is_sig, 0] = per.food_seen[is_sig].astype(float)
        share = np.zeros(C)
        x = encode_social(per, pop, cfg, received, direction)
        if is_net.any():
            h, y = self.forward(x)
            self.h = np.where(is_net[:, None], h, 0.0) if self.recurrent else h
            self.activations = [x, h, y]
            thrust = np.where(is_net, cfg.max_accel * sigmoid(y[:, 0]), thrust)
            turn = np.where(is_net, cfg.max_turn_rate * np.tanh(y[:, 1]), turn)
            eat = np.where(is_net, y[:, 2] > 0.0, eat)
            sig = np.maximum(0.0, np.tanh(y[:, 3:5]))
            signals = np.where(is_net[:, None], sig, signals)
            share = np.where(k == KIND_NEURAL, np.maximum(0.0, np.tanh(y[:, 5])), 0.0)  # cheater asla paylaşmaz
        else:
            self.activations[0] = x
        return SocialAction(thrust, turn, eat, signals, share)

    # ------------------------------------------------- Inspector görünümü
    def slot_view(self, i: int):
        k = int(self.kinds[i])
        if k in NET_KINDS:
            return _SocialView(self, i)
        if k >= 0:
            return _RuleView(self, i, k)
        return None


class _SocialView:
    kind = "neural"

    def __init__(self, gb: SocialGenomeBrain, i: int):
        self.label = ("RNN" if gb.recurrent else "FF") + (" sosyal" if gb.kinds[i] == KIND_NEURAL else " (bedavacı)")
        self.sizes = gb.sizes
        self.encoding = f"sosyal · W_h {gb.H}×{gb.H}" if gb.recurrent else "sosyal"
        self.input_labels = SOCIAL_INPUTS
        self.output_labels = SOCIAL_OUTPUTS
        self.layers = [(gb.W1[i], gb.b1[i]), (gb.W2[i], gb.b2[i])]
        parts = [gb.W1[i].ravel(), gb.b1[i], gb.W2[i].ravel(), gb.b2[i]]
        if gb.recurrent:
            parts.append(gb.Wh[i].ravel())
        self.params = np.concatenate(parts)
        self.activations = gb.activations
        self.meta = {"source": "bireysel genom (V0.4)"}


class _RuleView:
    def __init__(self, gb: SocialGenomeBrain, i: int, k: int):
        self.kind = "logic" if k in (KIND_LOGIC, KIND_SIGNALER) else "instinct"
        self.label = KIND_NAMES[k].capitalize() + " (genom)"
        self.threshold = float(gb.theta[i]) if k in (KIND_LOGIC, KIND_SIGNALER) else 2.0
        self.last_avoid = gb.rule.last_avoid
        self.last_seek = gb.rule.last_seek


def share_propensity(values: np.ndarray, layout: SocialLayout, cfg: SimConfig, energies=(0.3, 0.6, 0.9)) -> np.ndarray:
    """Paylaşma eğilimi indeksi SPI(g): yanında bir komşu varken, besin ve sinyal yokken,
    farklı enerjilerde ortalama paylaş çıkışı max(0, tanh(y₅)) ∈ [0, 1). Genotip yoklaması.

    Komşu tam önde, temas mesafesinde (yakınlık 1 − 14/R); hız 0,3·v_max; h = 0.
    """
    V = np.atleast_2d(values)
    E = np.asarray(energies, float)
    n = E.size
    x = np.zeros((n, len(SOCIAL_INPUTS)))
    x[:, 0] = E
    x[:, 3] = 1.0 - 2 * cfg.creature_radius / cfg.vision_range
    x[:, 5] = 0.3
    out = np.empty(len(V))
    for r, g in enumerate(V):
        W1, b1, W2, b2, _ = unpack_social(g, layout)
        y = np.tanh(x @ W1.T + b1) @ W2.T + b2
        out[r] = np.maximum(0.0, np.tanh(y[:, 5])).mean()
    return out


def signal_level(values: np.ndarray, layout: SocialLayout, cfg: SimConfig) -> np.ndarray:
    """Ortalama sinyal genliği yoklaması: 2 kanal × {besin var/yok} × {E 0,3/0,9} ortalaması."""
    V = np.atleast_2d(values)
    x = np.zeros((4, len(SOCIAL_INPUTS)))
    x[:, 0] = (0.3, 0.9, 0.3, 0.9)
    x[:2, 1] = 0.5
    x[:, 5] = 0.3
    out = np.empty(len(V))
    for r, g in enumerate(V):
        W1, b1, W2, b2, _ = unpack_social(g, layout)
        y = np.tanh(x @ W1.T + b1) @ W2.T + b2
        out[r] = np.maximum(0.0, np.tanh(y[:, 3:5])).mean()
    return out
