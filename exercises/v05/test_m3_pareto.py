"""M3 testleri: elle örnekler + rastgele kümelerde AETHER ile eşitlik (aether/morpho/pareto.py)."""

import numpy as np
import pytest

from exercises.v05.m3_pareto import constrained_dominates, crowding_distance, dominates, nondominated_sort, pareto_front


def test_dominance():
    assert dominates([1, 2], [2, 2]) and not dominates([2, 2], [1, 2])
    assert not dominates([1, 2], [1, 2])
    assert not dominates([1, 3], [2, 2])
    assert constrained_dominates([5, 5], [0, 0], 0.0, 1.0)
    assert constrained_dominates([5, 5], [0, 0], 0.5, 1.0)
    assert not constrained_dominates([0, 0], [5, 5], 0.5, 0.0)


def test_hand_fronts():
    F = np.array([[1, 4], [2, 2], [4, 1], [3, 3], [5, 5], [2, 2]])
    assert pareto_front(F) == [0, 1, 2, 5]
    assert nondominated_sort(F) == [[0, 1, 2, 5], [3], [4]]


@pytest.mark.parametrize("seed", [71_903, 71_904, 71_905])
def test_matches_aether(seed):
    from aether.morpho import pareto as P
    rng = np.random.default_rng(seed)
    F = rng.integers(0, 7, (50, 3)).astype(float)
    cv = np.where(rng.random(50) < 0.2, rng.random(50), 0.0)
    assert nondominated_sort(F) == [sorted(f) for f in P.nondominated_sort(F)]
    assert nondominated_sort(F, cv) == [sorted(f) for f in P.nondominated_sort(F, cv)]
    assert pareto_front(F) == sorted(P.pareto_indices(F).tolist())
    G = rng.random((12, 3))
    np.testing.assert_allclose(crowding_distance(G), P.crowding_distance(G))
