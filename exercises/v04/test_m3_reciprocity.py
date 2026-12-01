"""Görev M3 testleri:  ./test.sh exercises/v04/test_m3_reciprocity.py -v"""

import math

import numpy as np
import pytest

import m3_reciprocity as m


def test_hand_cases():
    assert m.reciprocity_weighted({(1, 2): 5.0, (2, 1): 5.0}) == pytest.approx(1.0)
    assert m.reciprocity_weighted({(1, 2): 5.0}) == pytest.approx(0.0)
    assert m.reciprocity_weighted({(1, 2): 6.0, (2, 1): 2.0}) == pytest.approx(0.5)
    assert m.reciprocity_binary({(1, 2): 1.0, (2, 1): 1.0, (1, 3): 1.0}) == pytest.approx(2 / 3)
    assert math.isnan(m.reciprocity_weighted({}))
    assert m.flow_decomposition({(1, 2): 6.0, (2, 1): 2.0, (3, 4): 1.0}) == {"total": 9.0, "reciprocated": 4.0,
                                                                         "unreciprocated": 5.0}


def test_self_loops_ignored_and_scale_invariant():
    e = {(1, 2): 3.0, (2, 1): 1.0, (5, 5): 100.0}
    assert m.reciprocity_weighted(e) == pytest.approx(0.5)
    assert m.reciprocity_weighted({k: 7 * v for k, v in e.items()}) == pytest.approx(m.reciprocity_weighted(e))


def test_proximity_null():
    assert m.proximity_null({(1, 2): 10.0}, {(1, 2): 3.0, (1, 3): 1.0}) == {(1, 2): 7.5, (1, 3): 2.5}
    assert m.proximity_null({(9, 2): 10.0}, {(1, 2): 3.0}) == {}


def test_matches_aether_on_random_graphs():
    from aether import social_graph as ref

    rng = np.random.default_rng(41_907)
    for _ in range(20):
        e = {(int(a), int(b)): float(rng.exponential()) for a, b in rng.integers(0, 12, (40, 2)) if a != b}
        c = {(min(a, b), max(a, b)): float(rng.exponential()) for a, b in rng.integers(0, 12, (30, 2)) if a != b}
        assert m.reciprocity_weighted(e) == pytest.approx(ref.reciprocity_weighted(e))
        assert m.reciprocity_binary(e) == pytest.approx(ref.reciprocity_binary(e))
        null, rnull = m.proximity_null(e, c), ref.proximity_null(e, c)
        assert set(null) == set(rnull)
        for k in null:
            assert null[k] == pytest.approx(rnull[k])
