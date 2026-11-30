"""Beyinler: Algı → Eylem.

    InstinctBrain : V0.1 davranışı (her zaman yer)
    LogicBrain    : ayarlanabilir açlık eşiği (elle yazılmış kural)
    NeuralBrain   : 6-8-3 MLP (davranış ağırlıklardan gelir)
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import partial
from pathlib import Path

from aether.brain.base import Action, Brain, BrainFactory
from aether.brain.instinct import InstinctBrain, RuleBrain
from aether.brain.logic import LogicBrain
from aether.brain.neural import NeuralBrain, neural_factory

KINDS = ("instinct", "logic", "neural")
DEFAULT_MODEL = Path(__file__).resolve().parents[2] / "models" / "neural_v02.npz"


@dataclass(frozen=True)
class BrainSpec:
    """Bir beynin pickle edilebilir tarifi (paralel deneylerde süreçlere gönderilir)."""

    kind: str = "instinct"
    hunger_threshold: float | None = None  # logic
    weights: str | None = None  # neural: .npz yolu (None → varsayılan model ya da rastgele)
    name: str | None = None
    speed_scale: float = 1.0  # V0.3 Deney E: kural beyinlerinde itki çarpanı

    @property
    def label(self) -> str:
        if self.name:
            return self.name
        k = "" if self.speed_scale == 1.0 else f",k={self.speed_scale:.3g}"
        if self.kind == "logic" and self.hunger_threshold is not None:
            return f"logic(θ={self.hunger_threshold:g}{k})"
        return f"{self.kind}({k[1:]})" if k else self.kind

    def factory(self) -> BrainFactory:
        if self.kind == "instinct":
            return InstinctBrain if self.speed_scale == 1.0 else partial(InstinctBrain, speed_scale=self.speed_scale)
        if self.kind == "logic":
            return partial(LogicBrain, hunger_threshold=self.hunger_threshold, speed_scale=self.speed_scale)
        if self.kind == "neural":
            path = self.weights or (DEFAULT_MODEL if DEFAULT_MODEL.exists() else None)
            return neural_factory(path) if path else NeuralBrain
        raise ValueError(f"bilinmeyen beyin türü: {self.kind}")


__all__ = [
    "Action",
    "Brain",
    "BrainFactory",
    "BrainSpec",
    "InstinctBrain",
    "LogicBrain",
    "NeuralBrain",
    "RuleBrain",
    "KINDS",
    "DEFAULT_MODEL",
]
