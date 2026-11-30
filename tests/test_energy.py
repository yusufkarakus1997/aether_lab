from dataclasses import replace

import numpy as np
import pytest

from aether.energy import apply_deaths, apply_metabolism, consume_food, metabolic_rate
from aether.food import FoodField


def _food_field(cfg, *pts):
    f = FoodField(replace(cfg, food_init=0), np.random.default_rng(0))
    f.pos = np.asarray(pts, dtype=float).reshape(-1, 2)
    return f


def test_metabolic_rate_formula(cfg):
    v = np.array([0.0, 10.0, 80.0])
    np.testing.assert_allclose(metabolic_rate(v, cfg), cfg.basal_cost + cfg.move_cost * v**2)


def test_metabolism_reduces_energy_only_for_alive(cfg, make_pop):
    pop = make_pop([[0, 0], [50, 50]], speed=[0.0, 0.0], energy=[50.0, 50.0])
    pop.alive[1] = False
    apply_metabolism(pop, cfg)
    assert pop.energy[0] == pytest.approx(50.0 - cfg.basal_cost * cfg.dt)
    assert pop.energy[1] == 50.0


def test_eating_gains_energy_and_removes_food(cfg, make_pop):
    pop = make_pop([[100, 100]], energy=[50.0])
    food = _food_field(cfg, [100, 100], [300, 300])
    assert consume_food(pop, food, cfg) == 1
    assert pop.energy[0] == pytest.approx(50.0 + cfg.food_energy)
    np.testing.assert_array_equal(food.pos, [[300, 300]])


def test_energy_is_capped(cfg, make_pop):
    pop = make_pop([[100, 100]], energy=[90.0])
    consume_food(pop, _food_field(cfg, [100, 100]), cfg)
    assert pop.energy[0] == cfg.energy_max


def test_contested_food_goes_to_nearest(cfg, make_pop):
    pop = make_pop([[96, 100], [107, 100]], energy=[50.0, 50.0])  # mesafeler 4 ve 7
    consume_food(pop, _food_field(cfg, [100, 100]), cfg)
    assert pop.energy[0] == pytest.approx(50.0 + cfg.food_energy)
    assert pop.energy[1] == 50.0


def test_one_creature_eats_two_foods_same_step(cfg, make_pop):
    """np.add.at: tekrar eden indeksler doğru toplanmalı."""
    pop = make_pop([[101, 100]], energy=[20.0])
    food = _food_field(cfg, [100, 100], [103, 100])
    assert consume_food(pop, food, cfg) == 2
    assert pop.energy[0] == pytest.approx(20.0 + 2 * cfg.food_energy)
    assert food.count == 0


def test_dead_do_not_eat(cfg, make_pop):
    pop = make_pop([[100, 100]], energy=[50.0])
    pop.alive[0] = False
    food = _food_field(cfg, [100, 100])
    assert consume_food(pop, food, cfg) == 0
    assert food.count == 1


def test_deaths(make_pop):
    pop = make_pop([[0, 0], [10, 10], [20, 20]], energy=[0.0, -1.0, 5.0], speed=[3, 3, 3])
    died = apply_deaths(pop, now=12.5)
    np.testing.assert_array_equal(died, [0, 1])
    np.testing.assert_array_equal(pop.alive, [False, False, True])
    np.testing.assert_array_equal(pop.death_time[:2], [12.5, 12.5])
    assert np.isnan(pop.death_time[2])
    assert (pop.speed[:2] == 0).all() and (pop.energy[:2] == 0).all()
