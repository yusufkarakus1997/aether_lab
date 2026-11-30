"""İstatistik kaydı ve hayatta kalma analizi.

Kaplan–Meier tahmincisi
-----------------------
S(t) = P(T > t): bir canlının t anından daha uzun yaşama olasılığı.
Ölüm zamanları t₁ < t₂ < … için:

    S(t) = ∏_{t_i ≤ t} (1 − d_i / n_i)

d_i: t_i anında ölen sayısı, n_i: t_i anında hâlâ "risk altında" olan
(yaşı ≥ t_i) sayısı. Hâlâ yaşayan canlılar "sağdan sansürlü"dür: ne zaman
öleceklerini bilmiyoruz, sadece en az şimdiki yaşları kadar yaşadıklarını
biliyoruz. KM bu bilgiyi atmadan kullanır.

V0.1'de herkes t = 0'da doğduğu için S(t) = yaşayan(t)/N₀'a indirgenir;
üreme eklendiğinde (doğum zamanları farklılaştığında) KM gerçekten gerekli
olacak. Bkz. docs/MATEMATIK.md §9.
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import TYPE_CHECKING

import numpy as np

if TYPE_CHECKING:
    from aether.world import World


class StatsRecorder:
    """Zaman serileri: canlı sayısı, ortalama enerji, besin sayısı."""

    def __init__(self) -> None:
        self.time: list[float] = []
        self.alive: list[int] = []
        self.mean_energy: list[float] = []
        self.food: list[int] = []

    def __len__(self) -> int:
        return len(self.time)

    def record(self, world: "World") -> None:
        pop = world.population
        a = pop.alive
        self.time.append(world.time)
        self.alive.append(int(a.sum()))
        self.mean_energy.append(float(pop.energy[a].mean()) if a.any() else 0.0)
        self.food.append(world.food.count)

    def to_csv(self, path: str | Path) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["time", "alive", "mean_energy", "food"])
            w.writerows(zip(self.time, self.alive, self.mean_energy, self.food))


def kaplan_meier(durations, observed) -> tuple[np.ndarray, np.ndarray]:
    """Kaplan–Meier hayatta kalma eğrisi.

    durations: her birey için süre (ölüm anındaki yaş veya şimdiki yaş)
    observed : True = ölüm gözlendi, False = sansürlü (hâlâ yaşıyor)
    Dönüş: (t, S) basamak fonksiyonunun köşe noktaları, t[0] = 0, S[0] = 1.
    """
    durations = np.asarray(durations, dtype=float)
    observed = np.asarray(observed, dtype=bool)
    ts, ss = [0.0], [1.0]
    s = 1.0
    for t in np.unique(durations[observed]):
        n_at_risk = np.count_nonzero(durations >= t)
        d = np.count_nonzero((durations == t) & observed)
        s *= 1.0 - d / n_at_risk
        ts.append(float(t))
        ss.append(s)
    return np.array(ts), np.array(ss)


def median_survival(t: np.ndarray, s: np.ndarray) -> float:
    """S(t) ≤ 0.5 olan ilk t; henüz yarısı ölmediyse NaN."""
    below = np.flatnonzero(s <= 0.5)
    return float(t[below[0]]) if below.size else float("nan")


def summarize(world: "World") -> dict:
    pop = world.population
    now = world.time
    ages = pop.ages(now)
    dead = ~pop.alive
    t, s = kaplan_meier(ages, dead)
    return {
        "time": now,
        "steps": world.step_count,
        "alive": pop.n_alive,
        "dead": int(dead.sum()),
        "mean_energy": float(pop.energy[pop.alive].mean()) if pop.alive.any() else 0.0,
        "food": world.food.count,
        "food_eaten": world.food_eaten,
        "mean_lifespan_dead": float(ages[dead].mean()) if dead.any() else float("nan"),
        "median_survival": median_survival(t, s),
    }
