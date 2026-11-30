"""Besin kaynakları: doyumlu Poisson doğum süreci.

Besin, dünyanın rastgele noktalarında kendiliğinden belirir. Birim zamanda
beklenen doğum sayısı mevcut besin miktarı F'ye bağlıdır:

    λ_eff(F) = λ · (1 − F/K)          K: taşıma kapasitesi (food_max)

Bir Δt aralığındaki doğum sayısı Poisson dağılımlıdır:

    k ~ Poisson(λ_eff · Δt),    P(k) = (λ_eff Δt)^k · e^{−λ_eff Δt} / k!

Tüketim yokken ortalama davranış  dF/dt = λ(1 − F/K)  diferansiyel denklemidir;
çözümü  F(t) = K − (K − F₀)·e^{−λt/K},  yani besin K'ya üstel olarak yaklaşır.

Neden lojistik büyüme (dF/dt = rF(1 − F/K)) değil? Lojistik modelde büyüme
F ile orantılıdır: besin sıfıra inerse bir daha asla çıkmaz (F = 0 yutucu
durum). Bitkiler topraktan "kendiliğinden" çıktığı için burada sabit kaynaklı
(monomoleküler) model daha gerçekçi. Bkz. docs/MATEMATIK.md §7.
"""

from __future__ import annotations

import numpy as np

from aether.config import SimConfig


class FoodField:
    def __init__(self, cfg: SimConfig, rng: np.random.Generator):
        self.cfg = cfg
        self.rng = rng
        self.pos = self._random_positions(cfg.food_init)

    def _random_positions(self, k: int) -> np.ndarray:
        m = self.cfg.food_radius
        x = self.rng.uniform(m, self.cfg.world_width - m, k)
        y = self.rng.uniform(m, self.cfg.world_height - m, k)
        return np.column_stack((x, y)).reshape(k, 2)

    @property
    def count(self) -> int:
        return len(self.pos)

    def spawn_rate(self) -> float:
        """λ_eff = λ·(1 − F/K), saniye başına beklenen yeni besin sayısı."""
        K = self.cfg.food_max
        if K <= 0:
            return 0.0
        return self.cfg.food_spawn_rate * max(0.0, 1.0 - self.count / K)

    def spawn(self, dt: float) -> int:
        k = int(self.rng.poisson(self.spawn_rate() * dt))
        k = min(k, self.cfg.food_max - self.count)
        if k > 0:
            self.pos = np.vstack((self.pos, self._random_positions(k)))
        return k

    def remove(self, mask: np.ndarray) -> None:
        self.pos = self.pos[~mask]
