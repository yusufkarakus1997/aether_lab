import math

import numpy as np
import pytest

from aether.sensors import sense


def _food(*pts):
    return np.asarray(pts, dtype=float).reshape(-1, 2)


def test_food_straight_ahead(cfg, make_pop):
    per = sense(make_pop([[100, 100]], heading=[0.0]), _food([150, 100]), cfg)
    assert per.food_seen[0]
    assert per.food_dist[0] == pytest.approx(50)
    assert per.food_angle[0] == pytest.approx(0)
    assert per.food_index[0] == 0


def test_food_behind_not_seen(cfg, make_pop):
    per = sense(make_pop([[100, 100]], heading=[0.0]), _food([50, 100]), cfg)
    assert not per.food_seen[0]
    assert per.food_index[0] == -1 and math.isinf(per.food_dist[0])


def test_range_boundary(cfg, make_pop):
    R = cfg.vision_range
    pop = make_pop([[100, 100]])
    assert sense(pop, _food([100 + R, 100]), cfg).food_seen[0]
    assert not sense(pop, _food([100 + R + 0.01, 100]), cfg).food_seen[0]


def test_signed_angle_left_positive_right_negative(cfg, make_pop):
    pop = make_pop([[100, 100]], heading=[0.0])
    c = 50 / math.sqrt(2)
    assert sense(pop, _food([100 + c, 100 + c]), cfg).food_angle[0] == pytest.approx(math.pi / 4)
    assert sense(pop, _food([100 + c, 100 - c]), cfg).food_angle[0] == pytest.approx(-math.pi / 4)


def test_fov_boundary(cfg, make_pop):
    half = cfg.vision_fov / 2
    pop = make_pop([[100, 100]], heading=[0.0])
    for delta, visible in ((-0.01, True), (+0.01, False)):
        a = half + delta
        assert sense(pop, _food([100 + 50 * math.cos(a), 100 + 50 * math.sin(a)]), cfg).food_seen[0] is np.bool_(visible)


@pytest.mark.parametrize("seed", range(5))
def test_rotation_invariance(cfg, make_pop, seed):
    """Sahne döndürülürse göreli açı ve mesafe değişmemeli."""
    rng = np.random.default_rng(seed)
    theta = rng.uniform(-np.pi, np.pi)
    alpha = rng.uniform(-cfg.vision_fov / 2, cfg.vision_fov / 2) * 0.99
    dist = rng.uniform(5, cfg.vision_range)
    p = np.array([500.0, 350.0])
    q = p + dist * np.array([math.cos(theta + alpha), math.sin(theta + alpha)])
    per = sense(make_pop([p], heading=[theta]), _food(q), cfg)
    assert per.food_seen[0]
    assert per.food_dist[0] == pytest.approx(dist)
    assert per.food_angle[0] == pytest.approx(alpha)


def test_nearest_food_selected(cfg, make_pop):
    per = sense(make_pop([[100, 100]]), _food([180, 100], [140, 100], [125, 300]), cfg)
    assert per.food_index[0] == 1


def test_neighbors_exclude_self_and_dead(cfg, make_pop):
    pop = make_pop([[100, 100], [130, 100], [160, 100]])
    pop.alive[1] = False
    per = sense(pop, _food(), cfg)
    assert per.neighbor_seen[0] and per.neighbor_index[0] == 2
    assert per.neighbor_dist[0] == pytest.approx(60)
    assert not per.neighbor_seen[1]  # ölü algılamaz


def test_empty_food_and_dead_perceive_nothing(cfg, make_pop):
    pop = make_pop([[100, 100], [120, 100]])
    per = sense(pop, _food(), cfg)
    assert not per.food_seen.any()
    pop.alive[0] = False
    per = sense(pop, _food([110, 100]), cfg)
    assert not per.food_seen[0]
