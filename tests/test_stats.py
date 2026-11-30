import csv

import numpy as np
import pytest

from aether.config import SimConfig
from aether.stats import kaplan_meier, median_survival
from aether.viz.charts import step_points
from aether.world import World


def test_kaplan_meier_textbook_example():
    # süreler 1, 2, 2+, 3, 4+   (+ = sansürlü)
    t, s = kaplan_meier([1, 2, 2, 3, 4], [True, True, False, True, False])
    np.testing.assert_allclose(t, [0, 1, 2, 3])
    # 1: 1−1/5 = .8 ; 2: .8·(1−1/4) = .6 ; 3: .6·(1−1/2) = .3
    np.testing.assert_allclose(s, [1.0, 0.8, 0.6, 0.3])


def test_kaplan_meier_without_censoring_is_empirical_survival():
    d = np.random.default_rng(0).exponential(10, size=200)
    t, s = kaplan_meier(d, np.ones_like(d, bool))
    for ti, si in zip(t[1:], s[1:]):
        assert si == pytest.approx(np.mean(d > ti))


def test_kaplan_meier_all_censored():
    t, s = kaplan_meier([5.0, 6.0], [False, False])
    np.testing.assert_array_equal(t, [0.0])
    np.testing.assert_array_equal(s, [1.0])


def test_median_survival():
    assert median_survival(np.array([0, 1, 2, 3]), np.array([1, 0.8, 0.5, 0.2])) == 2
    assert np.isnan(median_survival(np.array([0, 1]), np.array([1, 0.9])))


def test_step_points():
    xs, ys = step_points([0, 1, 3], [1.0, 0.5, 0.25], x_end=5)
    assert xs == [0, 1, 1, 3, 3, 5]
    assert ys == [1.0, 1.0, 0.5, 0.5, 0.25, 0.25]


def test_recorder_csv(tmp_path):
    w = World(SimConfig(seed=0))
    w.run(20)
    path = tmp_path / "s.csv"
    w.stats.to_csv(path)
    rows = list(csv.reader(path.open()))
    assert rows[0] == ["time", "alive", "mean_energy", "food"]
    assert len(rows) == 1 + len(w.stats)
