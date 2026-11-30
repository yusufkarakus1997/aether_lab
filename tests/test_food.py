import math
from dataclasses import replace

import numpy as np
import pytest

from aether.food import FoodField


def test_initial_food_in_bounds(cfg):
    f = FoodField(cfg, np.random.default_rng(0))
    assert f.count == cfg.food_init
    m = cfg.food_radius
    assert (f.pos[:, 0] >= m).all() and (f.pos[:, 0] <= cfg.world_width - m).all()
    assert (f.pos[:, 1] >= m).all() and (f.pos[:, 1] <= cfg.world_height - m).all()


def test_spawn_rate_formula(cfg):
    f = FoodField(replace(cfg, food_init=60, food_max=120), np.random.default_rng(0))
    assert f.spawn_rate() == pytest.approx(cfg.food_spawn_rate * 0.5)


def test_never_exceeds_capacity(cfg):
    c = replace(cfg, food_init=0, food_max=50, food_spawn_rate=1e5)
    f = FoodField(c, np.random.default_rng(0))
    for _ in range(100):
        f.spawn(c.dt)
        assert f.count <= c.food_max
    assert f.count == c.food_max


def test_no_spawn_at_capacity(cfg):
    c = replace(cfg, food_init=40, food_max=40)
    f = FoodField(c, np.random.default_rng(0))
    assert f.spawn(c.dt) == 0 and f.count == 40


def test_spawn_counts_are_poisson(cfg):
    """Poisson dağılımının imzası: ortalama = varyans = λΔt."""
    c = replace(cfg, food_init=0, food_max=10**9, food_spawn_rate=30.0)
    f = FoodField(c, np.random.default_rng(1))
    counts = []
    for _ in range(20000):
        f.pos = np.empty((0, 2))
        counts.append(f.spawn(c.dt))
    counts = np.array(counts)
    lam = c.food_spawn_rate * c.dt  # = 1.0
    assert counts.mean() == pytest.approx(lam, rel=0.03)
    assert counts.var() == pytest.approx(lam, rel=0.05)


def test_mean_field_ode_solution(cfg):
    """Tüketim yokken E[F(t)] ≈ K − (K − F₀)·e^{−λt/K}."""
    c = replace(cfg, food_init=0, food_max=120, food_spawn_rate=2.5)
    t_end = c.food_max / c.food_spawn_rate  # bir zaman sabiti = 48 s
    steps = round(t_end / c.dt)
    finals = []
    for seed in range(8):
        f = FoodField(c, np.random.default_rng(seed))
        for _ in range(steps):
            f.spawn(c.dt)
        finals.append(f.count)
    expected = c.food_max * (1 - math.exp(-1))  # ≈ 75.9
    assert np.mean(finals) == pytest.approx(expected, abs=6)
