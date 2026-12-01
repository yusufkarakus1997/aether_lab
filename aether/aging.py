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

Model sürümleri (``AgingConfig.model``), V0.5'te eklendi:

    "v0.4"  (varsayılan, V0.4 deneyleri bununla koştu; DEĞİŞTİRİLMEZ)
            yaş adım SONUNDAKİ zamandan ölçülür: a = t_k − t_doğum.
            Adım boyunca birey aslında [a − Δt, a) yaş aralığını yaşar; uygulanan
            olasılık ise [a, a + Δt) aralığınınki. Her aralık bir adım kayar,
            yeni doğanın ilk adımı [0, Δt) hiç uygulanmaz:
            S_v0.4(a) = exp(−(H(a + Δt) − H(Δt))).
    "v0.5"  düzeltilmiş: yaş adım BAŞINDAKİ zamandan ölçülür,
            a = t_{k−1} − t_doğum = (k − 1)·Δt − t_doğum; ayrık süreç S(a)'yı
            adım sınırlarında tam üretir (tests/test_aging_v05.py).
Rastgele sayı tüketimi iki sürümde aynıdır; yalnızca risk aralığı farklıdır.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


AGING_MODELS = ("v0.4", "v0.5")


@dataclass(frozen=True)
class AgingConfig:
    enabled: bool = False
    alpha: float = 1e-4  # h(0), 1/s
    beta: float = 1.0 / 200.0  # 1/s — risk her 200·ln2 ≈ 139 s'de ikiye katlanır
    model: str = "v0.4"  # "v0.4": eski (bir adım kayık, korunur) | "v0.5": düzeltilmiş

    def __post_init__(self):
        if self.alpha < 0 or self.beta <= 0:
            raise ValueError("alpha ≥ 0, beta > 0 olmalı")
        if self.model not in AGING_MODELS:
            raise ValueError(f"model: {AGING_MODELS}")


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


def step_ages(step_count: int, dt: float, birth_time: np.ndarray, cfg: AgingConfig) -> np.ndarray:
    """``step_count``'uncu adımın (artırıldıktan sonra) risk aralığının başlangıç yaşı.

    v0.4: t_k − doğum (eski, kayık). v0.5: t_{k−1} − doğum (doğru). Zaman, dünyadaki
    gibi ``adım · Δt`` çarpımıyla hesaplanır; bir önceki adımda doğanın yaşı tam 0 olur."""
    k = step_count if cfg.model == "v0.4" else step_count - 1
    return k * dt - birth_time


def aging_deaths(ages: np.ndarray, alive: np.ndarray, dt: float, cfg: AgingConfig, rng: np.random.Generator) -> np.ndarray:
    """Bu adımda yaşlılıktan ölenlerin maskesi. Kapasite boyu uniform çeker (sabit akış tüketimi)."""
    u = rng.random(len(ages))
    return alive & (u < step_death_prob(np.maximum(ages, 0.0), dt, cfg))
