"""Görev M1 testleri. Çalıştır:  ./test.sh exercises/v02/test_m1_es_gradient.py -v"""

import numpy as np

import m1_es_gradient as m
from aether.learning import es as ref


def test_ranks_example():
    np.testing.assert_allclose(m.centered_ranks(np.array([3.0, -1.0, 10.0, 0.5])), [1 / 6, -0.5, 0.5, -1 / 6])


def test_ranks_properties():
    x = np.random.default_rng(0).normal(size=17)
    u = m.centered_ranks(x)
    assert u.shape == x.shape
    assert abs(u.sum()) < 1e-12, "sıralar sıfır ortalamalı olmalı"
    assert u.min() == -0.5 and u.max() == 0.5
    np.testing.assert_array_equal(np.argsort(u), np.argsort(x))  # sıra korunur
    np.testing.assert_allclose(m.centered_ranks(np.exp(x)), u)  # monoton dönüşüme değişmez


def test_ranks_match_reference():
    x = np.random.default_rng(1).normal(size=32)
    np.testing.assert_allclose(m.centered_ranks(x), ref.centered_ranks(x))


def test_gradient_matches_definition():
    rng = np.random.default_rng(2)
    eps_half = rng.normal(size=(5, 4))
    f = rng.normal(size=10)
    sigma = 0.1
    expected = ref.centered_ranks(f) @ np.vstack((eps_half, -eps_half)) / (10 * sigma)
    np.testing.assert_allclose(m.es_gradient(f, eps_half, sigma), expected)


def test_gradient_points_uphill_for_linear_objective():
    rng = np.random.default_rng(3)
    c = rng.normal(size=30)
    eps_half = rng.normal(size=(200, 30))
    sigma = 0.1
    cands = np.vstack((sigma * eps_half, -sigma * eps_half))  # θ = 0
    g = m.es_gradient(cands @ c, eps_half, sigma)
    cos = g @ c / (np.linalg.norm(g) * np.linalg.norm(c))
    assert cos > 0.7, f"gradyan yokuş yukarıyı göstermeli (kosinüs = {cos:.2f})"


def test_gradient_optimizes_sphere_with_adam():
    """Senin gradyanınla gerçek bir optimizasyon: F(θ) = −|θ − θ*|²."""
    rng = np.random.default_rng(4)
    target = np.linspace(-1, 1, 10)
    theta = np.zeros(10)
    adam = ref.Adam(10, lr=0.05)
    sigma = 0.1
    d0 = np.linalg.norm(theta - target)
    for _ in range(300):
        eps_half = rng.normal(size=(20, 10))
        cands = np.vstack((theta + sigma * eps_half, theta - sigma * eps_half))
        f = -np.sum((cands - target) ** 2, axis=1)
        theta = theta + adam.step(m.es_gradient(f, eps_half, sigma))
    assert np.linalg.norm(theta - target) < 0.1 * d0
