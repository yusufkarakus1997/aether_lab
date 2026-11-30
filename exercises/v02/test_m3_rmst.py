"""Görev M3 testleri. Çalıştır:  ./test.sh exercises/v02/test_m3_rmst.py -v"""

import numpy as np
import pytest

import m3_rmst as m
from aether import stats as ref
from aether.brain import BrainSpec
from aether.config import SimConfig
from aether.learning.fitness import survival_fitness
from aether.world import World

TEXTBOOK = (np.array([1, 2, 2, 3, 4.0]), np.array([True, True, False, True, False]))


def _ref_area(d, o, tau):
    t, s = ref.kaplan_meier(d, o)
    edges = np.append(np.minimum(t, tau), tau)
    return float(np.sum(s * np.diff(edges)))


def test_km_textbook():
    t, s = m.kaplan_meier(*TEXTBOOK)
    np.testing.assert_allclose(t, [0, 1, 2, 3])
    np.testing.assert_allclose(s, [1.0, 0.8, 0.6, 0.3])


def test_km_all_censored():
    t, s = m.kaplan_meier(np.array([5.0, 6.0]), np.array([False, False]))
    np.testing.assert_array_equal(t, [0.0])
    np.testing.assert_array_equal(s, [1.0])


def test_km_matches_reference_with_ties_and_censoring():
    rng = np.random.default_rng(0)
    d = np.round(rng.exponential(10, 300))  # yuvarlama → eşit süreler (bağlar)
    o = rng.random(300) < 0.7
    t, s = m.kaplan_meier(d, o)
    rt, rs = ref.kaplan_meier(d, o)
    np.testing.assert_allclose(t, rt)
    np.testing.assert_allclose(s, rs)


@pytest.mark.parametrize("tau, expected", [(4.0, 2.7), (2.5, 2.1), (0.5, 0.5), (10.0, 2.7 + 6 * 0.3)])
def test_rmst_textbook(tau, expected):
    # S: [0,1) 1 · [1,2) .8 · [2,3) .6 · [3,∞) .3
    assert m.rmst(*TEXTBOOK, tau) == pytest.approx(expected)


def test_rmst_without_censoring_is_mean_of_truncated_lifetimes():
    d = np.random.default_rng(1).exponential(50, 200)
    assert m.rmst(d, np.ones(200, bool), 60.0) == pytest.approx(np.mean(np.minimum(d, 60.0)))


def test_rmst_with_censoring_matches_area():
    rng = np.random.default_rng(2)
    d, o = rng.exponential(30, 150), rng.random(150) < 0.6
    for tau in (5.0, 25.0, 80.0):
        assert m.rmst(d, o, tau) == pytest.approx(_ref_area(d, o, tau))


def test_rmst_equals_v02_fitness():
    """V0.2'nin fitness'ı: F·T = RMST (herkes t=0'da doğar, sansür yalnızca sonda)."""
    w = World(SimConfig(seed=1_000_123), brain=BrainSpec("instinct").factory())
    w.run(3000)
    ages, dead = w.population.ages(w.time), ~w.population.alive
    assert m.rmst(ages, dead, 100.0) == pytest.approx(100.0 * survival_fitness(w, 100.0))
