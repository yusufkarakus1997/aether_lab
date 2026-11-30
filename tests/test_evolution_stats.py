"""Popülasyon genetiği ölçümleri: RI, çeşitlilik, entropi, Gini, Wilson, Price, Spearman."""

import math

import numpy as np
import pytest

from aether.brain.neural import load_model
from aether.config import SimConfig
from aether.evolution_stats import (
    eat_restraint,
    effective_number,
    gini,
    price_selection_differential,
    restraint_index,
    rms_pairwise_distance,
    shannon_entropy,
    spearman,
    wilson_interval,
)
from aether.genome import GenomeLayout

LAY = GenomeLayout()


def test_restraint_index_matches_preregistered_values():
    """V0.3_TEKNIK_KARAR §4: s2 0.495 · s1 0.238 · s0 0.197 (yoklama, seed yok)."""
    brains = np.stack([load_model(f"models/neural_v02_{n}.npz")["params"] for n in ("s2", "s1", "s0")])
    np.testing.assert_allclose(restraint_index(brains, LAY, SimConfig()), [0.495, 0.238, 0.197], atol=5e-4)
    er = eat_restraint(brains, LAY, SimConfig())
    np.testing.assert_allclose(er, [-0.098, 0.226, 0.538], atol=5e-4)


def test_rms_pairwise_distance_identity_vs_brute_force():
    G = np.random.default_rng(0).normal(size=(25, 7))
    brute = math.sqrt(np.mean([np.sum((a - b) ** 2) for a in G for b in G]))
    assert rms_pairwise_distance(G) == pytest.approx(brute)
    assert rms_pairwise_distance(np.ones((5, 3)) * 0.1234567) == 0.0
    assert rms_pairwise_distance(G[:1]) == 0.0


def test_shannon_and_effective_number():
    assert shannon_entropy([5, 5, 5, 5]) == pytest.approx(math.log(4))
    assert effective_number([5, 5, 5, 5]) == pytest.approx(4.0)
    assert shannon_entropy([10, 0, 0]) == 0.0 and effective_number([10]) == pytest.approx(1.0)
    assert shannon_entropy([]) == 0.0


def test_gini():
    assert gini([3, 3, 3]) == 0.0
    assert gini([0, 0, 0, 10]) == pytest.approx(0.75)
    assert gini([]) == 0.0


def test_wilson_interval():
    p, lo, hi = wilson_interval(0, 30)
    assert p == 0 and lo == 0 and 0.10 < hi < 0.12  # 0/30 için üst sınır ≈ %11.4
    p, lo, hi = wilson_interval(15, 30)
    assert lo < 0.5 < hi and hi - lo == pytest.approx(2 * (hi - 0.5))


def test_price_and_spearman():
    z = np.array([0.0, 1.0, 2.0, 3.0])
    w = np.array([1.0, 1.0, 2.0, 4.0])
    assert price_selection_differential(w, z) == pytest.approx(np.cov(w, z, bias=True)[0, 1] / w.mean())
    assert price_selection_differential(np.ones(4), z) == 0.0
    assert spearman([1, 2, 3, 4], [10, 20, 30, 40]) == pytest.approx(1.0)
    assert spearman([1, 2, 3, 4], [4, 3, 2, 1]) == pytest.approx(-1.0)
    assert np.isnan(spearman([1, 1, 1], [1, 2, 3]))
