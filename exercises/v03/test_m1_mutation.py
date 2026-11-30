"""Görev M1 testleri:  ./test.sh exercises/v03/test_m1_mutation.py -v"""

import numpy as np
import pytest

import m1_mutation as m


def test_parent_is_never_modified_and_memory_not_shared():
    rng = np.random.default_rng(0)
    parent = rng.normal(size=100)
    before = parent.copy()
    child, mask = m.mutate(parent, 0.5, 0.1, rng)
    np.testing.assert_array_equal(parent, before)
    assert not np.shares_memory(child, parent)
    assert mask.dtype == bool and mask.shape == parent.shape


def test_p_zero_gives_identical_child_and_p_one_changes_all():
    rng = np.random.default_rng(1)
    parent = rng.normal(size=50)
    c0, k0 = m.mutate(parent, 0.0, 0.3, rng)
    np.testing.assert_array_equal(c0, parent)
    assert not k0.any()
    c1, k1 = m.mutate(parent, 1.0, 0.3, rng)
    assert k1.all() and np.all(c1 != parent)


def test_mask_is_bernoulli_and_noise_is_gaussian():
    rng = np.random.default_rng(2)
    G, p, sigma = 200_000, 0.1, 0.05
    child, mask = m.mutate(np.zeros(G), p, sigma, rng)
    assert abs(mask.sum() - p * G) < 4 * np.sqrt(G * p * (1 - p))
    d = child[mask]
    assert abs(d.mean()) < 4 * sigma / np.sqrt(mask.sum())
    assert d.std() == pytest.approx(sigma, rel=0.02)
    np.testing.assert_array_equal(child[~mask], 0.0)


def test_per_gene_sigma_vector():
    rng = np.random.default_rng(3)
    sigma = np.array([0.0, 1.0] * 50_000)
    child, mask = m.mutate(np.zeros(100_000), 1.0, sigma, rng)
    np.testing.assert_array_equal(child[0::2], 0.0)
    assert child[1::2].std() == pytest.approx(1.0, rel=0.02)


def test_expected_displacement_formula_matches_simulation():
    rng = np.random.default_rng(4)
    G, p, sigma = 84, 0.1, 0.05
    sq = [np.sum((m.mutate(np.zeros(G), p, sigma, rng)[0]) ** 2) for _ in range(20_000)]
    assert np.mean(sq) == pytest.approx(m.expected_sq_displacement(G, p, sigma), rel=0.03)
    assert m.expected_sq_displacement(84, 0.1, 0.05) == pytest.approx(0.021)


def test_deterministic_given_rng_state():
    a = m.mutate(np.ones(30), 0.4, 0.2, np.random.default_rng(9))
    b = m.mutate(np.ones(30), 0.4, 0.2, np.random.default_rng(9))
    np.testing.assert_array_equal(a[0], b[0])
