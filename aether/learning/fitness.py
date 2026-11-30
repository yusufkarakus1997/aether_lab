"""Fitness: bir beyni simülasyonda değerlendirme.

Fitness = popülasyonun kısıtlı ortalama hayatta kalma süresi (RMST) / T

    F = (1/N) Σᵢ min(Tᵢ, T) / T   =   (1/T) ∫₀ᵀ S(t) dt     ∈ [0, 1]

S(t) Kaplan–Meier hayatta kalma eğrisi; F, bu eğrinin altındaki alanın
T'ye oranıdır ("canlı·saniye" cinsinden toplam yaşam / mümkün olan en çok).

Tasarım kararları (ayrıntı: docs/V0.2_TEKNIK_KARAR.md §4)
  • İsraf fitness'ta YOK. "Az israf et" ödüllendirilseydi araştırma sorusu
    anlamsızlaşırdı (kuralı dolaylı yoldan söylemiş olurduk) ve "hiç yeme"
    sıfır israfla ödüllenirdi.
  • Fitness grup düzeyinde: 30 canlının hepsi AYNI ağırlıkları paylaşır
    (klon popülasyon). Tok bir canlının besini başkasına bırakması ancak
    grubun hayatta kalmasıyla ödüllenebilir; bireysel fitness'ta bu bir
    "ortak mallar ikilemi" olurdu.
  • Hareketsizlik tuzağı: hiç kıpırdamayan canlı en çok E₀/c₀ ≤ 80 s yaşar.
    T = 300 s ile bu strateji F ≤ 80/300 ≈ 0.27'de kalır;
    tests/test_learning.py bunu ölçerek doğrular.
"""

from __future__ import annotations

from dataclasses import replace

import numpy as np

from aether.brain import BrainFactory
from aether.config import SimConfig
from aether.world import World


def survival_fitness(world: World, horizon_s: float) -> float:
    """RMST(T)/T. Erken tükenişte ölenlerin yaşam süreleri zaten bilinir."""
    lifetimes = np.minimum(world.population.ages(world.time), horizon_s)
    return float(lifetimes.mean() / horizon_s)


def run_episode(factory: BrainFactory, cfg: SimConfig, seed: int, steps: int) -> World:
    world = World(replace(cfg, seed=int(seed)), brain=factory)
    world.run(steps, stop_on_extinction=True)
    return world


def episode_summary(world: World, horizon_s: float) -> dict:
    led = world.ledger
    return {
        "fitness": survival_fitness(world, horizon_s),
        "waste_pct": 100.0 * led.waste_fraction() if led.gross.sum() > 0 else float("nan"),
        "eaten": int(led.eaten.sum()),
        "alive": world.population.n_alive,
    }
