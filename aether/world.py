"""Dünya: tüm alt sistemleri sabit bir sırayla çalıştıran orkestra şefi.

Bir simülasyon adımı (Δt):

    1. algıla      sense()            durum → algı
    2. karar ver   brain.act()        algı → Action(itki, dönüş, ye)
    3. hareket     integrate_motion() yarı-örtük Euler
    4. çarpışma    canlı–canlı, ardından duvarlar
    5. beslen      consume_food()     yalnızca temas + "ye" kararı
    6. metabolizma apply_metabolism()
    7. zaman       step_count += 1
    8. ölüm        apply_deaths()
    9. besin doğar food.spawn()
   10. kayıt       stats.record()  (her stats_interval adımda bir)

Determinizm
-----------
Aynı seed + aynı parametreler + aynı beyin ⇒ bit düzeyinde aynı sonuç:
  • Tüm rastgelelik NumPy Generator'larından gelir (global `random` yok).
  • Δt sabittir; simülasyon hızı yalnızca kare başına adım SAYISINI değiştirir.
  • Kök seed, SeedSequence.spawn ile bağımsız alt akışlara bölünür:
    başlangıç / besin / beyin. Beyni değiştirmek başlangıç dünyasını
    (canlı ve besin konumlarını) DEĞİŞTİRMEZ → beyinler eşdeğer başlangıç
    koşullarında karşılaştırılabilir ("ortak rastgele sayılar").

V0.2: `brain` parametresi bir fabrikadır: brain(n, cfg, rng) → Brain.
Verilmezse InstinctBrain (V0.1 davranışı) kullanılır.
"""

from __future__ import annotations

import numpy as np

from aether.brain import Action, BrainFactory, InstinctBrain
from aether.config import SimConfig
from aether.creatures import Population
from aether.energy import apply_deaths, apply_metabolism, consume_food, food_contact
from aether.food import FoodField
from aether.ledger import EnergyLedger
from aether.physics import integrate_motion, resolve_creature_collisions, resolve_walls
from aether.sensors import sense
from aether.stats import StatsRecorder


class World:
    def __init__(self, cfg: SimConfig, brain: BrainFactory | None = None):
        self.cfg = cfg
        init_seq, food_seq, brain_seq = np.random.SeedSequence(cfg.seed).spawn(3)
        self.population = Population.spawn(cfg, np.random.default_rng(init_seq))
        self.food = FoodField(cfg, np.random.default_rng(food_seq))
        factory = brain if brain is not None else InstinctBrain
        self.brain = factory(cfg.n_creatures, cfg, np.random.default_rng(brain_seq))
        self.step_count = 0
        self.food_eaten = 0
        self.food_spawned = 0
        self.food_initial = self.food.count
        self.ledger = EnergyLedger(self.population.energy)
        n = cfg.n_creatures
        self.last_action = Action(np.zeros(n), np.zeros(n), np.zeros(n, dtype=bool))
        self.last_contact = np.zeros(n, dtype=bool)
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
        cfg, pop, led = self.cfg, self.population, self.ledger

        perception = sense(pop, self.food.pos, cfg)
        action = self.brain.act(perception, pop)
        integrate_motion(pop, action.thrust, action.turn, cfg)
        resolve_creature_collisions(pop, cfg.collision_iterations, cfg.neighbor_search)
        resolve_walls(pop, cfg)

        contact = food_contact(pop, self.food, cfg)
        led.declined += contact & ~action.eat
        self.food_eaten += consume_food(pop, self.food, cfg, eat_mask=action.eat, ledger=led)
        apply_metabolism(pop, cfg, ledger=led)

        self.step_count += 1
        died = apply_deaths(pop, self.time, ledger=led)
        self.food_spawned += self.food.spawn(cfg.dt)
        self._post_step(died)

        self.last_action = action
        self.last_contact = contact
        if self.step_count % cfg.stats_interval == 0:
            self.stats.record(self)

    def _post_step(self, died: np.ndarray) -> None:
        """V0.3 kancası: ekosistem (doğum, soy kaydı) burada çalışır. World'de boş."""

    def run(self, n_steps: int, stop_on_extinction: bool = True) -> int:
        """n_steps adım çalıştırır; atılan adım sayısını döndürür."""
        for i in range(n_steps):
            if stop_on_extinction and self.extinct:
                return i
            self.step()
        return n_steps

    def food_balance_error(self) -> int:
        """Besin muhasebesi: başlangıç + doğan − yenen − mevcut (0 olmalı)."""
        return self.food_initial + self.food_spawned - self.food_eaten - self.food.count

    def snapshot(self) -> dict[str, np.ndarray]:
        """Tüm durumun kopyası (determinizm testleri için)."""
        p = self.population
        snap = {
            "pos": p.pos.copy(),
            "heading": p.heading.copy(),
            "speed": p.speed.copy(),
            "energy": p.energy.copy(),
            "alive": p.alive.copy(),
            "death_time": p.death_time.copy(),
            "food": self.food.pos.copy(),
            "ledger_gross": self.ledger.gross.copy(),
            "ledger_waste": self.ledger.waste.copy(),
        }
        if hasattr(self.brain, "wander"):
            snap["wander"] = self.brain.wander.copy()
        return snap
