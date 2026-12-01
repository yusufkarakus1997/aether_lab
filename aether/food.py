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
    rate_scale: float = 1.0  # V0.4 bolluk/kıtlık döngüsü çarpanı (1.0 ⇒ V0.1 değeri bit düzeyinde aynı)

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
        return self.cfg.food_spawn_rate * self.rate_scale * max(0.0, 1.0 - self.count / K)

    def spawn(self, dt: float) -> int:
        k = int(self.rng.poisson(self.spawn_rate() * dt))
        k = min(k, self.cfg.food_max - self.count)
        if k > 0:
            self.pos = np.vstack((self.pos, self._random_positions(k)))
        return k

    def remove(self, mask: np.ndarray) -> None:
        self.pos = self.pos[~mask]

    def density_grid(self, nx: int, ny: int) -> np.ndarray:
        """Beklenen doğum yoğunluğu (ny, nx), toplamı 1. Uniform: sabit. (Isı haritası için.)"""
        return np.full((ny, nx), 1.0 / (nx * ny))


class PatchFoodField(FoodField):
    """Bölgesel besin yoğunluğu (V0.3): Gauss yamaları + düzgün arka plan.

    Doğum konumu karışım dağılımından çekilir:
        olasılık b ile  : düzgün (tüm dünya)
        olasılık 1 − b  : rastgele bir yamanın merkezi + N(0, σ²I)
    Yama merkezleri koşu başında besin (çevre) akışından çekilir ve sabittir.
    Doğum SAYISI süreci (doyumlu Poisson) değişmez; yalnızca KONUM dağılımı değişir.
    """

    def __init__(self, cfg: SimConfig, rng: np.random.Generator, n_patches: int = 4, sigma: float = 80.0,
                 background: float = 0.2):
        self.rng = rng
        self.n_patches, self.sigma, self.background = n_patches, sigma, background
        m = 2 * sigma
        self.centers = np.column_stack(
            (rng.uniform(m, cfg.world_width - m, n_patches), rng.uniform(m, cfg.world_height - m, n_patches))
        )
        super().__init__(cfg, rng)

    def _random_positions(self, k: int) -> np.ndarray:
        m, W, H = self.cfg.food_radius, self.cfg.world_width, self.cfg.world_height
        u = self.rng.random(k)
        which = self.rng.integers(0, self.n_patches, k)
        offs = self.rng.normal(0.0, self.sigma, (k, 2))
        unif = np.column_stack((self.rng.uniform(m, W - m, k), self.rng.uniform(m, H - m, k)))
        pos = np.where((u < self.background)[:, None], unif, self.centers[which] + offs)
        pos[:, 0] = np.clip(pos[:, 0], m, W - m)
        pos[:, 1] = np.clip(pos[:, 1], m, H - m)
        return pos.reshape(k, 2)

    def density_grid(self, nx: int, ny: int) -> np.ndarray:
        W, H = self.cfg.world_width, self.cfg.world_height
        xs = (np.arange(nx) + 0.5) * W / nx
        ys = (np.arange(ny) + 0.5) * H / ny
        X, Y = np.meshgrid(xs, ys)
        d = np.full_like(X, self.background / (W * H))
        for cx, cy in self.centers:
            d += (1 - self.background) / self.n_patches * np.exp(
                -((X - cx) ** 2 + (Y - cy) ** 2) / (2 * self.sigma**2)
            ) / (2 * np.pi * self.sigma**2)
        return d / d.sum()
