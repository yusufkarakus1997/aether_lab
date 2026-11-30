"""Dünya: tüm alt sistemleri sabit bir sırayla çalıştıran orkestra şefi.

Bir simülasyon adımı (Δt):

    1. algıla      sense()            durum → algı
    2. karar ver   brain.decide()     algı → (itki, dönüş)
    3. hareket     integrate_motion() yarı-örtük Euler
    4. çarpışma    canlı–canlı, ardından duvarlar
    5. beslen      consume_food()
    6. metabolizma apply_metabolism()
    7. zaman       step_count += 1
    8. ölüm        apply_deaths()
    9. besin doğar food.spawn()
   10. kayıt       stats.record()  (her stats_interval adımda bir)

Determinizm
-----------
Aynı seed + aynı parametreler ⇒ bit düzeyinde aynı sonuç. Bunun için:
  • Tüm rastgelelik NumPy Generator'larından gelir (global `random` yok).
  • Δt sabittir; simülasyon hızı yalnızca kare başına adım SAYISINI değiştirir.
  • Kök seed, SeedSequence.spawn ile bağımsız alt akışlara bölünür:
    başlangıç / besin / beyin. Böylece örneğin beynin rastgele sayı tüketimini
    değiştirmek, besinlerin nereye düşeceğini DEĞİŞTİRMEZ. İki davranışı aynı
    çevre koşullarında karşılaştırabilirsin ("ortak rastgele sayılar").
"""

from __future__ import annotations

import numpy as np

from aether.brain import RuleBrain
from aether.config import SimConfig
from aether.creatures import Population
from aether.energy import apply_deaths, apply_metabolism, consume_food
from aether.food import FoodField
from aether.physics import integrate_motion, resolve_creature_collisions, resolve_walls
from aether.sensors import sense
from aether.stats import StatsRecorder


class World:
    def __init__(self, cfg: SimConfig):
        self.cfg = cfg
        init_seq, food_seq, brain_seq = np.random.SeedSequence(cfg.seed).spawn(3)
        self.population = Population.spawn(cfg, np.random.default_rng(init_seq))
        self.food = FoodField(cfg, np.random.default_rng(food_seq))
        self.brain = RuleBrain(cfg.n_creatures, cfg, np.random.default_rng(brain_seq))
        self.step_count = 0
        self.food_eaten = 0
        self.stats = StatsRecorder()
        self.stats.record(self)

    @property
    def time(self) -> float:
        # t = n·Δt. Her adımda t += Δt yapmak kayan nokta hatası biriktirir
        # (0.1 + 0.1 + 0.1 ≠ 0.3); çarpma bu hatayı adım sayısından bağımsız tutar.
        return self.step_count * self.cfg.dt

    @property
    def extinct(self) -> bool:
        return not self.population.alive.any()

    def step(self) -> None:
        cfg, pop = self.cfg, self.population

        perception = sense(pop, self.food.pos, cfg)
        thrust, turn = self.brain.decide(perception, pop)
        integrate_motion(pop, thrust, turn, cfg)
        resolve_creature_collisions(pop, cfg.collision_iterations)
        resolve_walls(pop, cfg)
        self.food_eaten += consume_food(pop, self.food, cfg)
        apply_metabolism(pop, cfg)

        self.step_count += 1
        apply_deaths(pop, self.time)
        self.food.spawn(cfg.dt)

        if self.step_count % cfg.stats_interval == 0:
            self.stats.record(self)

    def run(self, n_steps: int, stop_on_extinction: bool = True) -> int:
        """n_steps adım çalıştırır; atılan adım sayısını döndürür."""
        for i in range(n_steps):
            if stop_on_extinction and self.extinct:
                return i
            self.step()
        return n_steps

    def snapshot(self) -> dict[str, np.ndarray]:
        """Tüm durumun kopyası (determinizm testleri için)."""
        p = self.population
        return {
            "pos": p.pos.copy(),
            "heading": p.heading.copy(),
            "speed": p.speed.copy(),
            "energy": p.energy.copy(),
            "alive": p.alive.copy(),
            "death_time": p.death_time.copy(),
            "food": self.food.pos.copy(),
            "wander": self.brain.wander.copy(),
        }
