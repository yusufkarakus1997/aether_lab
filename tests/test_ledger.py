"""Enerji korunumu ve besin muhasebesi."""

from dataclasses import replace

import numpy as np
import pytest

from aether.brain import BrainSpec
from aether.config import SimConfig
from aether.energy import apply_deaths, apply_metabolism, consume_food
from aether.food import FoodField
from aether.ledger import EnergyLedger
from aether.world import World


def _food(cfg, *pts):
    f = FoodField(replace(cfg, food_init=0), np.random.default_rng(0))
    f.pos = np.asarray(pts, dtype=float).reshape(-1, 2)
    return f


# ------------------------------------------------------------ el hesabı
def test_waste_when_eating_near_cap(cfg, make_pop):
    pop = make_pop([[100, 100]], energy=[90.0])
    led = EnergyLedger(pop.energy)
    consume_food(pop, _food(cfg, [100, 100]), cfg, ledger=led)
    assert led.gross[0] == 25 and led.waste[0] == pytest.approx(15) and led.useful[0] == pytest.approx(10)
    np.testing.assert_allclose(led.eat_energy, [90.0])


def test_two_foods_same_step_waste(cfg, make_pop):
    pop = make_pop([[101, 100]], energy=[60.0])
    led = EnergyLedger(pop.energy)
    consume_food(pop, _food(cfg, [100, 100], [103, 100]), cfg, ledger=led)
    assert led.eaten[0] == 2 and led.gross[0] == 50 and led.waste[0] == pytest.approx(10)
    np.testing.assert_allclose(led.eat_energy, [60.0, 60.0])


def test_no_waste_below_cap(cfg, make_pop):
    pop = make_pop([[100, 100]], energy=[40.0])
    led = EnergyLedger(pop.energy)
    consume_food(pop, _food(cfg, [100, 100]), cfg, ledger=led)
    assert led.waste[0] == 0 and pop.energy[0] == 65


def test_eat_mask_blocks_eating_and_passes_food_to_next(cfg, make_pop):
    pop = make_pop([[96, 100], [107, 100]], energy=[50.0, 50.0])  # 0 daha yakın
    food = _food(cfg, [100, 100])
    n = consume_food(pop, food, cfg, eat_mask=np.array([False, True]))
    assert n == 1 and pop.energy[0] == 50 and pop.energy[1] == 75


def test_eat_intent_without_contact_does_nothing(cfg, make_pop):
    pop = make_pop([[100, 100]], energy=[50.0])
    food = _food(cfg, [140, 100])
    assert consume_food(pop, food, cfg, eat_mask=np.array([True])) == 0
    assert food.count == 1 and pop.energy[0] == 50


def test_metabolism_split_and_overdraft(cfg, make_pop):
    pop = make_pop([[0, 0], [50, 50]], speed=[0.0, 50.0], energy=[50.0, 0.001])
    led = EnergyLedger(pop.energy)
    apply_metabolism(pop, cfg, ledger=led)
    np.testing.assert_allclose(led.basal, cfg.basal_cost * cfg.dt)
    np.testing.assert_allclose(led.movement, [0.0, cfg.move_cost * 2500 * cfg.dt])
    apply_deaths(pop, 1.0, ledger=led)
    assert not pop.alive[1]
    assert led.overdraft[1] == pytest.approx(cfg.basal_cost * cfg.dt + cfg.move_cost * 2500 * cfg.dt - 0.001)
    assert abs(led.closure_error(pop.energy)) < 1e-12


# ------------------------------------------------------- bütünleşik
@pytest.mark.parametrize(
    "spec",
    [BrainSpec("instinct"), BrainSpec("logic", hunger_threshold=0.75), BrainSpec("neural", weights=None, name="rnd")],
    ids=["instinct", "logic", "neural"],
)
def test_conservation_and_food_accounting(spec, monkeypatch):
    import aether.brain as B

    monkeypatch.setattr(B, "DEFAULT_MODEL", B.DEFAULT_MODEL.with_name("__yok__.npz"))  # rastgele ağ
    w = World(SimConfig(seed=13), brain=spec.factory())
    w.run(3000)
    led = w.ledger
    assert abs(led.closure_error(w.population.energy)) < 1e-6
    assert w.food_balance_error() == 0
    assert led.eaten.sum() == w.food_eaten
    np.testing.assert_allclose(led.gross, led.eaten * w.cfg.food_energy)
    assert (led.waste >= 0).all() and (led.useful <= led.gross + 1e-12).all()
    assert (led.overdraft >= 0).all()


def test_logic_at_waste_free_threshold_wastes_almost_nothing():
    """θ* = 0.75 ⇒ tek besinden israf imkânsız; yalnız aynı adımda çift besin israf edebilir."""
    w = World(SimConfig(seed=21), brain=BrainSpec("logic", hunger_threshold=0.75).factory())
    w.run(9000)
    assert w.ledger.gross.sum() > 0
    assert w.ledger.waste_fraction() < 0.01
    assert (w.ledger.eat_energy < 75.0).all()


def test_instinct_declines_nothing_logic_declines_when_full():
    i = World(SimConfig(seed=3))
    i.run(3000)
    assert i.ledger.declined.sum() == 0
    lg = World(SimConfig(seed=3), brain=BrainSpec("logic", hunger_threshold=0.5).factory())
    lg.run(3000)
    assert lg.ledger.declined.sum() > 0
