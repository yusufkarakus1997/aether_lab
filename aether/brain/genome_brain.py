"""GenomeBrain — her slotun kendi genomuyla davrandığı karma beyin (V0.3).

V0.2'de NeuralBrain tüm popülasyon için TEK ağırlık vektörü kullanıyordu
(klonlar). Burada her slotun kendi:

    tür   kind[i] ∈ {instinct, logic, neural}
    eşik  θ[i]      (logic)
    ağ    W[l][i], b[l][i]  (neural; genomdan açılır)

Toplu ileri yayılım (her canlı kendi ağıyla):

    z[i] = W₁[i] · x[i] + b₁[i]    →  np.einsum("nij,nj->ni", W₁, x)

Kural tabanlı kısım (instinct + logic) TEK bir OU durumu paylaşır ve her adım
kapasite kadar normal sayı çeker. Rastgele akış tüketimi popülasyonun türsel
bileşiminden bağımsızdır. Tüm slotlar instinct iken davranış V0.2
InstinctBrain ile bit düzeyinde aynıdır (tests/test_ecosystem.py).
"""

from __future__ import annotations

from dataclasses import replace

import numpy as np

from aether.brain.base import Action
from aether.brain.instinct import InstinctBrain
from aether.brain.neural import encode_inputs, sigmoid, unpack
from aether.config import SimConfig
from aether.creatures import Population
from aether.genome import KIND_INSTINCT, KIND_LOGIC, KIND_NAMES, KIND_NEURAL, Genome, GenomeLayout
from aether.sensors import Perception


def forward_batched(x: np.ndarray, W: list[np.ndarray], b: list[np.ndarray]) -> list[np.ndarray]:
    """Her satır kendi ağırlıklarıyla: acts = [x, h₁, …, y]."""
    acts = [x]
    for k, (Wk, bk) in enumerate(zip(W, b)):
        z = np.einsum("nij,nj->ni", Wk, acts[-1]) + bk
        acts.append(np.tanh(z) if k < len(W) - 1 else z)
    return acts


class GenomeBrain:
    kind = "genome"
    label = "Genome"

    def __init__(self, capacity: int, cfg: SimConfig, rng: np.random.Generator, layout: GenomeLayout):
        self.cfg = cfg
        self.layout = layout
        self.sizes = layout.brain_sizes
        self.rule = InstinctBrain(capacity, cfg, rng)
        self.kinds = np.full(capacity, -1, dtype=np.int64)  # −1: boş slot
        self.theta = np.zeros(capacity)
        self.W = [np.zeros((capacity, b, a)) for a, b in zip(self.sizes[:-1], self.sizes[1:])]
        self.b = [np.zeros((capacity, b)) for b in self.sizes[1:]]
        self.activations = [np.zeros((capacity, s)) for s in self.sizes]
        self.last_hungry = np.zeros(capacity, dtype=bool)

    # ---------------------------------------------------------- slotlar
    def set_slot(self, i: int, genome: Genome) -> None:
        """Genomu slota yükler (genotip → fenotip). Değerler KOPYALANIR."""
        lay = self.layout
        self.kinds[i] = genome.kind
        self.theta[i] = genome.values[lay.theta_index]
        for l, (Wl, bl) in enumerate(unpack(genome.values[: lay.n_brain].copy(), self.sizes)):
            self.W[l][i] = Wl
            self.b[l][i] = bl
        self.rule.wander[i] = 0.0
        for a in self.activations:
            a[i] = 0.0

    def clear_slot(self, i: int) -> None:
        self.kinds[i] = -1

    # ------------------------------------------------------------ karar
    def act(self, perception: Perception, pop: Population) -> Action:
        cfg = self.cfg
        is_logic = self.kinds == KIND_LOGIC
        is_neural = self.kinds == KIND_NEURAL
        hungry = np.where(is_logic, pop.energy < self.theta * cfg.energy_max, True)
        masked = replace(perception, food_seen=perception.food_seen & hungry)
        thrust, turn = self.rule.decide(masked, pop)
        self.rule._remember(masked)
        self.last_hungry = hungry
        eat = hungry.copy()
        if is_neural.any():
            x = encode_inputs(perception, pop, cfg, self.layout.encoding)
            acts = forward_batched(x, self.W, self.b)
            y = acts[-1]
            self.activations = acts
            thrust = np.where(is_neural, cfg.max_accel * sigmoid(y[:, 0]), thrust)
            turn = np.where(is_neural, cfg.max_turn_rate * np.tanh(y[:, 1]), turn)
            eat = np.where(is_neural, y[:, 2] > 0.0, eat)
        return Action(thrust, turn, eat)

    # ------------------------------------------------- Inspector görünümü
    def slot_view(self, i: int):
        """Brain Inspector'ın tek bir canlıyı V0.2 beyni gibi çizebilmesi için hafif görünüm."""
        k = int(self.kinds[i])
        if k == KIND_NEURAL:
            return _NeuralView(self, i)
        if k in (KIND_INSTINCT, KIND_LOGIC):
            return _RuleView(self, i, k)
        return None


class _NeuralView:
    kind = "neural"
    label = "Neural (genom)"

    def __init__(self, gb: GenomeBrain, i: int):
        self.sizes = gb.sizes
        self.encoding = gb.layout.encoding
        self.layers = [(W[i], b[i]) for W, b in zip(gb.W, gb.b)]
        self.params = np.concatenate([np.concatenate([W.ravel(), b]) for W, b in self.layers])
        self.activations = gb.activations  # Inspector global slot indeksiyle okur
        self.meta = {"source": "bireysel genom (V0.3)"}


class _RuleView:
    def __init__(self, gb: GenomeBrain, i: int, k: int):
        self.kind = KIND_NAMES[k]
        self.label = self.kind.capitalize() + " (genom)"
        self.threshold = float(gb.theta[i]) if k == KIND_LOGIC else 2.0
        self.last_avoid = gb.rule.last_avoid
        self.last_seek = gb.rule.last_seek
