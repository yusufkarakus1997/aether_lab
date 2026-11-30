"""Canlı popülasyonu: "Structure of Arrays" (SoA) düzeninde durum.

Neden her canlı için bir nesne (class Creature) değil de diziler?

    pos     : (N, 2)  konum vektörleri  p_i = (x_i, y_i)
    heading : (N,)    yönelim açısı θ_i (rad, x ekseninden saat yönü tersine)
    speed   : (N,)    ileri hız v_i ≥ 0
    energy  : (N,)    iç enerji E_i
    alive   : (N,)    bool maske

1. Matematikle birebir: "tüm canlıların konumu" bir matris P ∈ ℝ^{N×2}.
   Hareket denklemi P ← P + Δt·V tek satır NumPy kodudur.
2. Hız: NumPy işlemleri C'de, döngüsüz (vektörize) çalışır.
3. Gelecek: aynı diziler V0.2+'da doğrudan PyTorch tensörüne dönüşüp
   GPU'da binlerce canlıyı aynı anda işleyebilir.

Ölen canlılar dizilerden silinmez; `alive=False` olur. İndeksler sabit kalır,
bu da istatistik ve determinizm için işleri basitleştirir.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from aether.config import SimConfig


@dataclass
class Population:
    pos: np.ndarray
    heading: np.ndarray
    speed: np.ndarray
    energy: np.ndarray
    alive: np.ndarray
    birth_time: np.ndarray
    death_time: np.ndarray  # yaşayanlar için NaN
    radius: float
    # V0.3 isteğe bağlı bireysel fiziksel özellikler (None → SimConfig'teki ortak değer).
    # Genetik "algılama / motor / metabolizma" genleri açıkken doldurulur.
    vision_range: np.ndarray | None = None
    accel_limit: np.ndarray | None = None
    speed_limit: np.ndarray | None = None
    basal_rate: np.ndarray | None = None

    @classmethod
    def spawn(cls, cfg: SimConfig, rng: np.random.Generator) -> "Population":
        """Canlıları dünyaya düzgün (uniform) dağılımla yerleştirir."""
        n, r = cfg.n_creatures, cfg.creature_radius
        x = rng.uniform(r, cfg.world_width - r, n)
        y = rng.uniform(r, cfg.world_height - r, n)
        return cls(
            pos=np.column_stack((x, y)),
            heading=rng.uniform(-np.pi, np.pi, n),
            speed=np.zeros(n),
            energy=rng.uniform(cfg.energy_init_min, cfg.energy_init_max, n),
            alive=np.ones(n, dtype=bool),
            birth_time=np.zeros(n),
            death_time=np.full(n, np.nan),
            radius=r,
        )

    @property
    def n(self) -> int:
        return len(self.energy)

    @property
    def n_alive(self) -> int:
        return int(self.alive.sum())

    def direction(self) -> np.ndarray:
        """Birim yön vektörleri u_i = (cos θ_i, sin θ_i), şekil (N, 2)."""
        return np.column_stack((np.cos(self.heading), np.sin(self.heading)))

    def ages(self, now: float) -> np.ndarray:
        """Yaşayanlar için şimdiki yaş, ölenler için yaşam süresi."""
        end = np.where(self.alive, now, self.death_time)
        return end - self.birth_time
