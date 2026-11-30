"""Kural tabanlı beyin: Algı → (itki a, dönüş ω).

Bu V0.1'in "beyni"; öğrenme yok, elle yazılmış üç davranış üst üste biniyor:

1. Gezinme (wander) — Ornstein–Uhlenbeck (OU) süreci
       dω = −(ω/τ) dt + σ dW
   Euler–Maruyama ayrıklaştırması:
       ω_{n+1} = ω_n − (ω_n/τ)Δt + σ√Δt · ξ,   ξ ~ N(0, 1)
   Beyaz gürültüden farkı: ardışık dönüşler ilintili (≈τ saniye), bu yüzden
   titrek değil yumuşak, kıvrımlı yollar çıkar. Durağan varyans ≈ σ²τ/2.

2. Besin arama — orantısal (P) kontrol
       ω = K_p · α          (α: besine işaretli açı)
       a = a_max · max(0, cos α)
   cos α terimi bir "varış" davranışı: besin yandaysa yavaşla. Tek tekerlek
   modelinin minimum dönüş yarıçapı r_min = v/ω_max'tır; yakındaki bir besin
   bu dairenin içinde kalırsa sabit hızla etrafında sonsuza dek döner.
   Yavaşlamak r_min'i küçültür ve bu yörünge tuzağını önler.

3. Komşudan kaçınma
       ω −= K_avoid · sign(α_n) · (1 − d_n / d_avoid)
   Komşu soldaysa sağa, sağdaysa sola dön; yakınlaştıkça daha sert.

Matematiksel ayrıntı: docs/MATEMATIK.md §5.

Arayüz sözleşmesi (V0.2'de NeuralBrain aynısını uygulayacak):
    decide(perception, population) -> (thrust (N,), turn (N,))
"""

from __future__ import annotations

import numpy as np

from aether.config import SimConfig
from aether.creatures import Population
from aether.sensors import Perception


class RuleBrain:
    def __init__(self, n: int, cfg: SimConfig, rng: np.random.Generator):
        self.cfg = cfg
        self.rng = rng
        self.wander = np.zeros(n)  # OU durumu: her canlının gezinme dönüş hızı

    def decide(self, perception: Perception, pop: Population) -> tuple[np.ndarray, np.ndarray]:
        cfg = self.cfg
        dt = cfg.dt

        # 1) OU gezinme. Gürültü yaşayan/ölü ayırt etmeden her adım N sayı
        #    çeker: böylece rastgele akışın tüketimi popülasyondan bağımsız.
        xi = self.rng.standard_normal(self.wander.shape)
        self.wander += -(self.wander / cfg.wander_tau) * dt + cfg.wander_sigma * np.sqrt(dt) * xi

        turn = self.wander.copy()
        thrust = np.full(pop.n, cfg.cruise_accel)

        # 2) Besin görüldüyse gezinmeyi bırak, P-kontrol ile yönel.
        s = perception.food_seen
        alpha = perception.food_angle[s]
        turn[s] = cfg.seek_gain * alpha
        thrust[s] = cfg.max_accel * np.maximum(np.cos(alpha), 0.0)

        # 3) Çok yakındaki komşudan kaçın (diğer terimlerin üstüne eklenir).
        near = perception.neighbor_seen & (perception.neighbor_dist < cfg.avoid_distance)
        side = np.where(perception.neighbor_angle[near] >= 0.0, 1.0, -1.0)
        strength = 1.0 - perception.neighbor_dist[near] / cfg.avoid_distance
        turn[near] -= cfg.avoid_gain * side * strength

        return thrust, turn
