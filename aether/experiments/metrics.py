"""Bir simülasyon bölümünün ölçümleri.

Tanımlar (docs/MATEMATIK_V02.md §7):

    israf %            = 100 · W / G           (tüm bölüm)
    israf % (denge)    = aynı oran, bölümün son üçte birinde
    RMST               = (1/N) Σ min(Tᵢ, T)    ortalama hayatta kalma süresi (sansürlü)
    faydalı kazanç     = U = G − W
    hareket maliyeti   = M = Σ c₁ v² Δt
    ölüm oranı         = ölen / N₀
"""

from __future__ import annotations

import numpy as np

from aether.world import World

METRICS = {
    # anahtar: (Türkçe ad, birim, "yüksek iyi mi?")
    "waste_pct": ("Enerji israfı", "%", False),
    "waste_pct_eq": ("İsraf (son 1/3)", "%", False),
    "rmst_s": ("Hayatta kalma RMST", "s", True),
    "death_rate": ("Ölüm oranı", "%", False),
    "food_eaten": ("Tüketilen besin", "adet", None),
    "useful": ("Faydalı enerji kazancı", "E", True),
    "movement_cost": ("Hareket maliyeti", "E", None),
    "final_alive": ("Hayatta kalan (son)", "canlı", True),
    "mean_eat_energy": ("Yeme anı ort. enerji", "E", None),
}


def episode_metrics(world: World, horizon_s: float) -> dict:
    pop, led, st = world.population, world.ledger, world.stats
    T = horizon_s
    life = np.minimum(pop.ages(world.time), T)
    dead = ~pop.alive
    G, W = float(led.gross.sum()), float(led.waste.sum())

    t = np.asarray(st.time)
    i0 = int(np.searchsorted(t, 2.0 * T / 3.0))
    if st.gross and i0 < len(st.gross) - 1:
        g_eq = st.gross[-1] - st.gross[i0]
        w_eq = st.waste[-1] - st.waste[i0]
        waste_eq = 100.0 * w_eq / g_eq if g_eq > 0 else float("nan")
    else:
        waste_eq = float("nan")

    eat_e = led.eat_energy
    return {
        "waste_pct": 100.0 * W / G if G > 0 else float("nan"),
        "waste_pct_eq": waste_eq,
        "rmst_s": float(life.mean()),
        "survival_frac": float(life.mean() / T),
        "death_rate": 100.0 * float(dead.mean()),
        "final_alive": int(pop.alive.sum()),
        "mean_lifespan_dead": float(life[dead].mean()) if dead.any() else float("nan"),
        "food_eaten": int(led.eaten.sum()),
        "gross": G,
        "useful": G - W,
        "waste": W,
        "movement_cost": float(led.movement.sum()),
        "basal_cost": float(led.basal.sum()),
        "movement_per_life_s": float(led.movement.sum() / life.sum()) if life.sum() > 0 else float("nan"),
        "mean_eat_energy": float(eat_e.mean()) if eat_e.size else float("nan"),
        "eat_above_75_pct": 100.0 * float((eat_e > 75.0).mean()) if eat_e.size else float("nan"),
        "declined_steps": int(led.declined.sum()),
        "ledger_error": led.closure_error(pop.energy),
        "food_error": world.food_balance_error(),
        "time_s": world.time,
    }
