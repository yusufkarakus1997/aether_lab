"""Enerji bütçesi: metabolizma, beslenme, ölüm.

Her canlının enerjisi şu denkleme uyar:

    dE/dt = −(c₀ + c₁·v²) + (yenen besin enerjisi)

c₀: bazal metabolizma (hayatta kalmanın sabit bedeli)
c₁·v²: hareket bedeli. Neden v²? Doğrusal sürtünme kuvveti F = k·m·v'yi
sabit hızda yenmek için gereken güç P = F·v = k·m·v² dir. Hızlı gitmek
karesel olarak pahalıdır → canlılar için "hız mı enerji mi" ödünleşimi.

E ≤ 0 olan canlı ölür.

V0.2: `eat_mask` (beynin "ye" kararı) ve `ledger` (muhasebe) isteğe bağlı
parametreler olarak eklendi. İkisi de verilmezse davranış V0.1 ile aynıdır.
"""

from __future__ import annotations

import numpy as np

from aether.config import SimConfig
from aether.creatures import Population
from aether.food import FoodField
from aether.ledger import EnergyLedger


def metabolic_rate(speed: np.ndarray, cfg: SimConfig, basal=None) -> np.ndarray:
    """Anlık enerji harcama hızı (enerji/s). basal: bireysel bazal maliyet (V0.3), yoksa cfg."""
    c0 = cfg.basal_cost if basal is None else basal
    return c0 + cfg.move_cost * np.square(speed)


def apply_metabolism(pop: Population, cfg: SimConfig, ledger: EnergyLedger | None = None) -> None:
    a = pop.alive
    basal = None if pop.basal_rate is None else pop.basal_rate[a]
    if ledger is not None:
        ledger.record_metabolism(a, pop.speed[a], cfg.basal_cost if basal is None else basal, cfg.move_cost, cfg.dt)
    pop.energy[a] -= metabolic_rate(pop.speed[a], cfg, basal) * cfg.dt


def food_contact(pop: Population, food: FoodField, cfg: SimConfig) -> np.ndarray:
    """(N,) bool: yaşayan ve en az bir besine temas eden canlılar."""
    contact = np.zeros(pop.n, dtype=bool)
    if food.count == 0:
        return contact
    if cfg.neighbor_search == "kdtree":
        from aether.spatial import food_contact_sparse

        return food_contact_sparse(pop.pos, pop.alive, food.pos, pop.radius + cfg.food_radius)
    d = food.pos[None, :, :] - pop.pos[:, None, :]
    dist = np.hypot(d[..., 0], d[..., 1])
    contact = (dist < pop.radius + cfg.food_radius).any(axis=1)
    return contact & pop.alive


def consume_food(
    pop: Population,
    food: FoodField,
    cfg: SimConfig,
    eat_mask: np.ndarray | None = None,
    ledger: EnergyLedger | None = None,
) -> int:
    """Temas eden besinleri yer. Dönüş: yenen besin sayısı.

    Temas: |p_i − q_j| < r_canlı + r_besin.
    Yeme yalnızca FİZİKSEL TEMAS varsa mümkündür; `eat_mask` (beynin kararı)
    bunu daraltabilir ama genişletemez: uzaktaki besin "istenerek" yenemez.
    Bir besine birden çok (yemek isteyen) canlı değiyorsa en yakın olan yer
    (argmin; eşitlikte küçük indeks) — sonuç işlem sırasından bağımsız ve
    deterministik.

    np.add.at neden? `energy[idx] += e` ifadesinde idx tekrar eden indeks
    içerirse NumPy her indekse yalnızca BİR kez ekler (tamponlu atama).
    Bir canlı aynı adımda iki besin yerse ikisini de alması gerekir;
    np.add.at tamponsuz çalışır ve tekrarları doğru toplar.
    """
    m = food.count
    can_eat = pop.alive if eat_mask is None else (pop.alive & eat_mask)
    alive_idx = np.flatnonzero(can_eat)
    if m == 0 or alive_idx.size == 0:
        return 0

    if cfg.neighbor_search == "kdtree":  # V0.4: aynı seçim kuralı, seyrek çiftlerle
        from aether.spatial import food_eaters_sparse

        eaten, local = food_eaters_sparse(pop.pos[alive_idx], food.pos, pop.radius + cfg.food_radius)
        if not eaten.any():
            return 0
        eaters = alive_idx[local]
    else:
        d = food.pos[None, :, :] - pop.pos[alive_idx][:, None, :]  # (A, M, 2)
        dist = np.hypot(d[..., 0], d[..., 1])
        reach = dist < pop.radius + cfg.food_radius
        masked = np.where(reach, dist, np.inf)
        eater_local = np.argmin(masked, axis=0)  # her besin için en yakın canlı
        eaten = np.isfinite(masked[eater_local, np.arange(m)])
        if not eaten.any():
            return 0
        eaters = alive_idx[eater_local[eaten]]
    before = pop.energy.copy() if ledger is not None else None
    np.add.at(pop.energy, eaters, cfg.food_energy)
    uncapped = pop.energy.copy() if ledger is not None else None
    np.minimum(pop.energy, cfg.energy_max, out=pop.energy)
    if ledger is not None:
        ledger.record_eating(eaters, before, uncapped, pop.energy, cfg.food_energy)
    food.remove(eaten)
    return int(eaten.sum())


def apply_deaths(pop: Population, now: float, ledger: EnergyLedger | None = None) -> np.ndarray:
    """E ≤ 0 olanları öldürür. Dönüş: bu adımda ölenlerin indeksleri."""
    dying = pop.alive & (pop.energy <= 0.0)
    if ledger is not None:
        ledger.record_deaths(dying, pop.energy)
    pop.alive[dying] = False
    pop.energy[dying] = 0.0
    pop.speed[dying] = 0.0
    pop.death_time[dying] = now
    return np.flatnonzero(dying)
