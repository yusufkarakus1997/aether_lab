"""Yaşlanma: yaşa bağlı ölüm riski (V0.4).

V0.3'te ölüm yalnızca açlıktandı. Besin bolken kapasite dolunca kimse ölmüyor,
slot boşalmıyor, kimse üreyemiyordu: evrim duruyordu (V0.3_RAPOR §3.8).

Gompertz tehlike (hazard) fonksiyonu:

    h(a) = α · e^{β·a}                       anlık ölüm hızı (1/s)
    H(a) = ∫₀ᵃ h = (α/β)·(e^{βa} − 1)        birikimli tehlike
    S(a) = e^{−H(a)}                         yaşa kadar hayatta kalma

Bir adımda [a, a + Δt) aralığında ölme olasılığı KESİN olarak

    q(a) = 1 − e^{−(H(a+Δt) − H(a))}

Adımlar boyunca çarpım teleskoplanır: Π e^{−ΔH} = e^{−H(a)}. Yani ayrık
simülasyon S(a)'yı adım sınırlarında yaklaşıklık hatası OLMADAN üretir
(tests/test_aging.py, analitik doğrulama).

Kapalıyken hiçbir rastgele sayı çekilmez: eski davranış bit düzeyinde aynı.
Açıkken her adımda kapasite kadar uniform çekilir (yaşayan sayısından bağımsız
akış tüketimi).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class AgingConfig:
    enabled: bool = False
    alpha: float = 1e-4  # h(0), 1/s
    beta: float = 1.0 / 200.0  # 1/s — risk her 200·ln2 ≈ 139 s'de ikiye katlanır

    def __post_init__(self):
        if self.alpha < 0 or self.beta <= 0:
            raise ValueError("alpha ≥ 0, beta > 0 olmalı")


def hazard(age, cfg: AgingConfig):
    return cfg.alpha * np.exp(cfg.beta * np.asarray(age, dtype=float))


def cumulative_hazard(age, cfg: AgingConfig):
    return (cfg.alpha / cfg.beta) * np.expm1(cfg.beta * np.asarray(age, dtype=float))


def survival(age, cfg: AgingConfig):
    return np.exp(-cumulative_hazard(age, cfg))


def median_lifespan(cfg: AgingConfig) -> float:
    """S(a) = 1/2  ⇔  a = ln(1 + β·ln2/α)/β."""
    return float(np.log1p(cfg.beta * np.log(2.0) / cfg.alpha) / cfg.beta)


def mean_lifespan(cfg: AgingConfig, a_max: float = 20_000.0, n: int = 200_001) -> float:
    """E[ömür] = ∫₀^∞ S(a) da (sayısal, yamuk kuralı)."""
    a = np.linspace(0.0, a_max, n)
    return float(np.trapz(survival(a, cfg), a))


def step_death_prob(age: np.ndarray, dt: float, cfg: AgingConfig) -> np.ndarray:
    return -np.expm1(-(cumulative_hazard(age + dt, cfg) - cumulative_hazard(age, cfg)))


def aging_deaths(ages: np.ndarray, alive: np.ndarray, dt: float, cfg: AgingConfig, rng: np.random.Generator) -> np.ndarray:
    """Bu adımda yaşlılıktan ölenlerin maskesi. Kapasite boyu uniform çeker (sabit akış tüketimi)."""
    u = rng.random(len(ages))
    return alive & (u < step_death_prob(np.maximum(ages, 0.0), dt, cfg))
