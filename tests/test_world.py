from dataclasses import replace

import numpy as np
import pytest

from aether.config import SimConfig
from aether.world import World


def _assert_same(a: dict, b: dict):
    assert a.keys() == b.keys()
    for k in a:
        np.testing.assert_array_equal(a[k], b[k], err_msg=k)  # NaN'lar eşit sayılır


# ----------------------------------------------------------- determinizm
def test_same_seed_is_bitwise_identical():
    a, b = World(SimConfig(seed=7)), World(SimConfig(seed=7))
    a.run(600)
    b.run(600)
    _assert_same(a.snapshot(), b.snapshot())


def test_different_seeds_differ():
    a, b = World(SimConfig(seed=7)), World(SimConfig(seed=8))
    a.run(10)
    b.run(10)
    assert not np.array_equal(a.population.pos, b.population.pos)


def test_speed_independence_chunked_runs():
    """GUI hızı kare başına adım sayısını değiştirir; geçmiş aynı kalmalı."""
    cfg = SimConfig(seed=3)
    a = World(cfg)
    a.run(600)
    b = World(cfg)
    chunks = [1, 7, 32, 64, 0, 3, 128, 365]  # toplam 600
    for c in chunks:
        b.run(c)
    assert b.step_count == 600
    _assert_same(a.snapshot(), b.snapshot())


def test_brain_params_do_not_change_initial_environment():
    """SeedSequence alt akışları: beyni değiştirmek başlangıç dünyasını değiştirmez."""
    a = World(SimConfig(seed=11))
    b = World(replace(SimConfig(seed=11), wander_sigma=0.1, seek_gain=1.0))
    np.testing.assert_array_equal(a.population.pos, b.population.pos)
    np.testing.assert_array_equal(a.food.pos, b.food.pos)


# ----------------------------------------------------------- değişmezler
def test_invariants_over_long_run():
    cfg = SimConfig(seed=5)
    w = World(cfg)
    prev_alive = w.population.n_alive
    r = cfg.creature_radius
    for _ in range(80):
        w.run(50)
        p = w.population
        a = p.alive
        assert p.n_alive <= prev_alive  # V0.1'de üreme yok
        prev_alive = p.n_alive
        assert (p.energy >= 0).all() and (p.energy <= cfg.energy_max).all()
        assert (p.pos[a, 0] >= r - 1e-9).all() and (p.pos[a, 0] <= cfg.world_width - r + 1e-9).all()
        assert (p.pos[a, 1] >= r - 1e-9).all() and (p.pos[a, 1] <= cfg.world_height - r + 1e-9).all()
        assert np.isnan(p.death_time[a]).all() and not np.isnan(p.death_time[~a]).any()
        assert w.food.count <= cfg.food_max
        assert np.isfinite(p.pos).all()


def test_starvation_matches_analytic_bounds():
    """Besin yokken her canlının ölüm anı T için:
    E₀/(c₀ + c₁v²_max) ≤ T ≤ E₀/c₀   (harcama hızı bu iki değer arasında)."""
    cfg = SimConfig(seed=2, food_init=0, food_spawn_rate=0.0)
    w = World(cfg)
    e0 = w.population.energy.copy()
    w.run(10_000)
    assert w.extinct
    T = w.population.death_time
    lo = e0 / (cfg.basal_cost + cfg.move_cost * cfg.max_speed**2)
    hi = e0 / cfg.basal_cost
    assert (T >= lo - cfg.dt).all() and (T <= hi + cfg.dt).all()


def test_time_and_stats_interval():
    cfg = SimConfig(seed=1, stats_interval=5)
    w = World(cfg)
    w.run(50)
    assert w.time == pytest.approx(50 * cfg.dt)
    assert len(w.stats) == 1 + 50 // 5
    assert w.stats.time[-1] == pytest.approx(w.time)


def test_food_is_consumed_and_energy_flows():
    w = World(SimConfig(seed=4))
    w.run(900)
    assert w.food_eaten > 0
