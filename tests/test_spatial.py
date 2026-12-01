"""KD-ağacı komşuluk araması = tüm çiftler (bit düzeyinde): algı, çarpışma, besin, uzun koşular."""

from dataclasses import replace

import numpy as np
import pytest

from aether.brain import BrainSpec
from aether.config import SimConfig
from aether.creatures import Population
from aether.ecosystem import EvoWorld
from aether.experiments.evo_batch import S2, conditions
from aether.physics import resolve_creature_collisions
from aether.sensors import nearest_visible
from aether.spatial import collisions_sparse, food_eaters_sparse, nearest_visible_sparse
from aether.world import World


def _same(a, b):
    for x, y in zip(a, b):
        np.testing.assert_array_equal(x, y)


@pytest.mark.parametrize("trial", range(20))
def test_nearest_visible_identical(trial):
    rng = np.random.default_rng(trial)
    n, m = int(rng.integers(1, 120)), int(rng.integers(0, 150))
    o = rng.uniform(0, 400, (n, 2))
    if trial % 4 == 0:  # eşit mesafeler ve üst üste binmeler (eşitlik kuralı)
        o[: n // 2] = np.round(o[: n // 2] / 20) * 20
    t = np.vstack([rng.uniform(0, 400, (m, 2)), o[: min(5, n)] + 10.0])
    h = rng.uniform(-np.pi, np.pi, n)
    R = 130.0 if trial % 2 else rng.uniform(50, 200, (n, 1))
    _same(nearest_visible(o, h, t, R, 2.0), nearest_visible_sparse(o, h, t, R, 2.0))
    _same(nearest_visible(o, h, o, R, 2.0, exclude_self=True), nearest_visible_sparse(o, h, o, R, 2.0, exclude_self=True))


@pytest.mark.parametrize("trial", range(20))
def test_collisions_identical(trial):
    rng = np.random.default_rng(100 + trial)
    m = int(rng.integers(2, 250))
    p = rng.uniform(0, 80 if trial % 2 else 300, (m, 2))
    pop = Population(pos=p.copy(), heading=np.zeros(m), speed=np.zeros(m), energy=np.ones(m), alive=np.ones(m, bool),
                     birth_time=np.zeros(m), death_time=np.full(m, np.nan), radius=7.0)
    resolve_creature_collisions(pop, 3, "brute")
    np.testing.assert_array_equal(pop.pos, collisions_sparse(p, 14.0, 3, 1e-9))


def test_food_eaters_identical_including_ties():
    rng = np.random.default_rng(5)
    agents = np.round(rng.uniform(0, 100, (80, 2)))
    food = np.round(rng.uniform(0, 100, (60, 2)))
    d = food[None] - agents[:, None]
    dist = np.hypot(d[..., 0], d[..., 1])
    masked = np.where(dist < 10.0, dist, np.inf)
    local = np.argmin(masked, axis=0)
    eaten = np.isfinite(masked[local, np.arange(len(food))])
    e2, l2 = food_eaters_sparse(agents, food, 10.0)
    np.testing.assert_array_equal(eaten, e2)
    np.testing.assert_array_equal(local[eaten], l2)


@pytest.mark.parametrize("make", [
    lambda m: World(SimConfig(seed=7, neighbor_search=m)),
    lambda m: World(SimConfig(seed=3, neighbor_search=m), brain=BrainSpec("neural", weights=S2).factory()),
    lambda m: EvoWorld(replace(conditions()["B"].sim_config(31000), neighbor_search=m), conditions()["B"].eco,
                       conditions()["B"].founders),
])
def test_long_runs_identical(make):
    a, b = make("brute"), make("kdtree")
    a.run(3000, stop_on_extinction=False)
    b.run(3000, stop_on_extinction=False)
    sa, sb = a.snapshot(), b.snapshot()
    for k in sa:
        np.testing.assert_array_equal(sa[k], sb[k], err_msg=k)


def test_config_validation():
    with pytest.raises(ValueError):
        SimConfig(neighbor_search="grid?")
