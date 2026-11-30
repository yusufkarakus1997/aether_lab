"""Enerji bütçesi: metabolizma, beslenme, ölüm.

Her canlının enerjisi şu denkleme uyar:

    dE/dt = −(c₀ + c₁·v²) + (yenen besin enerjisi)

c₀: bazal metabolizma (hayatta kalmanın sabit bedeli)
c₁·v²: hareket bedeli. Neden v²? Doğrusal sürtünme kuvveti F = k·m·v'yi
sabit hızda yenmek için gereken güç P = F·v = k·m·v² dir. Hızlı gitmek
karesel olarak pahalıdır → canlılar için "hız mı enerji mi" ödünleşimi.

E ≤ 0 olan canlı ölür.
"""

from __future__ import annotations

import numpy as np

from aether.config import SimConfig
from aether.creatures import Population
from aether.food import FoodField


def metabolic_rate(speed: np.ndarray, cfg: SimConfig) -> np.ndarray:
    """Anlık enerji harcama hızı (enerji/s)."""
    return cfg.basal_cost + cfg.move_cost * np.square(speed)


def apply_metabolism(pop: Population, cfg: SimConfig) -> None:
    a = pop.alive
    pop.energy[a] -= metabolic_rate(pop.speed[a], cfg) * cfg.dt


def consume_food(pop: Population, food: FoodField, cfg: SimConfig) -> int:
    """Temas eden besinleri yer. Dönüş: yenen besin sayısı.

    Temas: |p_i − q_j| < r_canlı + r_besin.
    Bir besine birden çok canlı değiyorsa en yakın olan yer (argmin; eşitlikte
    küçük indeks) — sonuç işlem sırasından bağımsız ve deterministik.

    np.add.at neden? `energy[idx] += e` ifadesinde idx tekrar eden indeks
    içerirse NumPy her indekse yalnızca BİR kez ekler (tamponlu atama).
    Bir canlı aynı adımda iki besin yerse ikisini de alması gerekir;
    np.add.at tamponsuz çalışır ve tekrarları doğru toplar.
    """
    m = food.count
    alive_idx = np.flatnonzero(pop.alive)
    if m == 0 or alive_idx.size == 0:
        return 0

    d = food.pos[None, :, :] - pop.pos[alive_idx][:, None, :]  # (A, M, 2)
    dist = np.hypot(d[..., 0], d[..., 1])
    reach = dist < pop.radius + cfg.food_radius
    masked = np.where(reach, dist, np.inf)
    eater_local = np.argmin(masked, axis=0)  # her besin için en yakın canlı
    eaten = np.isfinite(masked[eater_local, np.arange(m)])
    if not eaten.any():
        return 0

    eaters = alive_idx[eater_local[eaten]]
    np.add.at(pop.energy, eaters, cfg.food_energy)
    np.minimum(pop.energy, cfg.energy_max, out=pop.energy)
    food.remove(eaten)
    return int(eaten.sum())


def apply_deaths(pop: Population, now: float) -> np.ndarray:
    """E ≤ 0 olanları öldürür. Dönüş: bu adımda ölenlerin indeksleri."""
    dying = pop.alive & (pop.energy <= 0.0)
    pop.alive[dying] = False
    pop.energy[dying] = 0.0
    pop.speed[dying] = 0.0
    pop.death_time[dying] = now
    return np.flatnonzero(dying)
