"""Görev M3 testleri:  ./test.sh exercises/v03/test_m3_lineage.py -v"""

import numpy as np
import pytest

import m3_lineage as m

#        0       3
#       / \      |
#      1   2     4
#      |
#      5
PARENT = np.array([-1, 0, 0, -1, 3, 1])


def test_hand_tree():
    np.testing.assert_array_equal(m.generation_depths(PARENT), [0, 1, 1, 0, 1, 2])
    np.testing.assert_array_equal(m.roots(PARENT), [0, 0, 0, 3, 3, 0])
    assert m.ancestry(PARENT, 5) == [0, 1, 5] and m.ancestry(PARENT, 3) == [3]
    alive = np.array([False, True, False, True, True, True])
    assert m.lineage_shares(PARENT, alive) == {0: 2, 3: 2}


def test_unordered_ids():
    """Kimlikleri karıştır: ebeveyn kimliği yavrudan büyük olabilir."""
    rng = np.random.default_rng(0)
    perm = rng.permutation(len(PARENT))  # yeni_kimlik = perm[eski]
    inv = np.argsort(perm)
    p2 = np.array([perm[PARENT[inv[j]]] if PARENT[inv[j]] >= 0 else -1 for j in range(len(PARENT))])
    np.testing.assert_array_equal(m.generation_depths(p2), m.generation_depths(PARENT)[inv])


def test_invalid_trees_raise():
    with pytest.raises(ValueError):
        m.generation_depths(np.array([1, 0]))  # döngü
    with pytest.raises(ValueError):
        m.generation_depths(np.array([-1, 7]))  # olmayan ebeveyn


def test_deep_chain_is_fast():
    n = 50_000
    parent = np.arange(-1, n - 1)  # 0 ← 1 ← 2 …  (özyineleme sınırına takılmamalı)
    d = m.generation_depths(parent)
    assert d[-1] == n - 1


def test_matches_ecosystem_registry():
    from aether.config import SimConfig
    from aether.ecosystem import EvoWorld
    from aether.genome import FounderSpec

    w = EvoWorld(SimConfig(seed=40_901), founders=(FounderSpec("neural", 30, "models/neural_v02_s2.npz"),))
    w.run(6000)
    parent = np.asarray(w.registry.parent)
    np.testing.assert_array_equal(m.generation_depths(parent), w.registry.generation)
    np.testing.assert_array_equal(m.roots(parent), w.registry.root)
