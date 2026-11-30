"""LogicBrain — açlık eşiğine sahip kural tabanlı beyin.

    aç  ⇔  E < θ · E_max

    aç değilse : besini algılasa bile yok sayar (gezinir) ve temas etse de YEMEZ
    açsa       : Instinct gibi davranır (besine yönelir, temas edince yer)

İsrafsız eşik
-------------
Bir besin e enerji verir. Yemeden önce E < θ·E_max ise yedikten sonra
E + e < θ·E_max + e olur. Tavan aşılmasın (E + e ≤ E_max) diye:

    θ·E_max + e ≤ E_max   ⇒   θ ≤ θ* = 1 − e/E_max = 1 − 25/100 = 0.75

θ ≤ 0.75 iken tek bir besinden israf matematiksel olarak İMKÂNSIZDIR (aynı
adımda iki besin yeme gibi ender durumlar hariç). θ küçüldükçe israf yine
sıfırdır ama canlı daha düşük enerjide yaşar → açlıktan ölme riski artar.
θ = 0.75, israfı sıfırlayan en "güvenli" eşiktir. Bkz. docs/MATEMATIK_V02.md §2.

Bu beyin, NeuralBrain'in öğrenmesi beklenen davranışın elle yazılmış
"üst sınır" referansıdır.
"""

from __future__ import annotations

from dataclasses import replace

import numpy as np

from aether.brain.base import Action
from aether.brain.instinct import InstinctBrain
from aether.config import SimConfig
from aether.creatures import Population
from aether.sensors import Perception


class LogicBrain(InstinctBrain):
    kind = "logic"
    label = "Logic"

    def __init__(
        self, n: int, cfg: SimConfig, rng: np.random.Generator, hunger_threshold: float | None = None,
        speed_scale: float = 1.0,
    ):
        super().__init__(n, cfg, rng, speed_scale)
        self.threshold = cfg.hunger_threshold if hunger_threshold is None else float(hunger_threshold)
        self.last_hungry = np.zeros(n, dtype=bool)

    def act(self, perception: Perception, pop: Population) -> Action:
        hungry = pop.energy < self.threshold * self.cfg.energy_max
        # Tok canlı için besin "görünmez": algıdan maskelenir → OU gezinme.
        masked = replace(perception, food_seen=perception.food_seen & hungry)
        thrust, turn = self.decide(masked, pop)
        self._remember(masked)
        self.last_hungry = hungry
        if self.speed_scale != 1.0:
            thrust = thrust * self.speed_scale
        return Action(thrust, turn, hungry.copy())
