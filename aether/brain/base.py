"""Ortak beyin arayüzü.

Her beyin aynı sözleşmeyi uygular:

    act(perception, population) -> Action(thrust, turn, eat)

    thrust (N,) : ileri itki komutu (birim/s²); fizik ±a_max'a kırpar
    turn   (N,) : açısal hız komutu (rad/s);   fizik ±ω_max'a kırpar
    eat    (N,) : bool, "temas varsa ye" kararı

`eat` yalnızca bir NİYETTİR: yeme ancak fiziksel temas varken gerçekleşir
(energy.consume_food). Böylece hiçbir beyin uzaktaki besini yiyemez; beyin
yalnızca temas anında yiyip yememeyi seçebilir.

Kurucu imzası da ortaktır:  Brain(n, cfg, rng, **seçenekler)
World bu imzayla bir "fabrika" (callable) çağırır; böylece World hangi beyni
kullandığını bilmek zorunda kalmaz.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Protocol

import numpy as np

from aether.config import SimConfig
from aether.creatures import Population
from aether.sensors import Perception


@dataclass
class Action:
    thrust: np.ndarray
    turn: np.ndarray
    eat: np.ndarray


class Brain(Protocol):
    kind: str

    def act(self, perception: Perception, pop: Population) -> Action: ...


BrainFactory = Callable[[int, SimConfig, np.random.Generator], Brain]
