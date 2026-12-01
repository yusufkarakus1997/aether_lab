"""Görev M2 testleri:  ./test.sh exercises/v04/test_m2_mutual_info.py -v"""

import numpy as np
import pytest

import m2_mutual_info as m


def test_entropy():
    assert m.entropy_bits([1, 1]) == pytest.approx(1.0)
    assert m.entropy_bits([5, 0, 5, 0]) == pytest.approx(1.0)
    assert m.entropy_bits([3]) == pytest.approx(0.0)
    assert m.entropy_bits([1, 1, 1, 1]) == pytest.approx(2.0)


def test_joint_counts():
    J = m.joint_counts(np.array([0, 0, 1, 2]), np.array([1, 1, 0, 1]))
    np.testing.assert_array_equal(J, [[0, 2], [1, 0], [0, 1]])


def test_known_mutual_information():
    assert m.mutual_information(np.outer([1, 1], [1, 3]) * 100) == pytest.approx(0.0, abs=1e-12)
    assert m.mutual_information(np.diag([10, 10, 10, 10])) == pytest.approx(2.0)
    # X = Y'nin ilk biti: I = 1 bit
    J = np.array([[10, 10, 0, 0], [0, 0, 10, 10]])
    assert m.mutual_information(J) == pytest.approx(1.0)


def test_symmetry_and_relabeling_invariance():
    rng = np.random.default_rng(41_904)
    J = rng.integers(0, 20, (4, 3))
    assert m.mutual_information(J) == pytest.approx(m.mutual_information(J.T))
    assert m.mutual_information(J[rng.permutation(4)][:, rng.permutation(3)]) == pytest.approx(m.mutual_information(J))


def test_identity_I_equals_H_minus_conditional_and_matches_aether():
    from aether.social_graph import mutual_information as ref

    rng = np.random.default_rng(41_905)
    x = rng.integers(0, 4, 3000)
    y = (x + rng.integers(0, 2, 3000)) % 4
    J = m.joint_counts(x, y)
    I = m.mutual_information(J)
    Hx = m.entropy_bits(J.sum(axis=1))
    Hxy = m.entropy_bits(J.ravel())
    Hy = m.entropy_bits(J.sum(axis=0))
    assert I == pytest.approx(Hx + Hy - Hxy)
    assert I == pytest.approx(ref(J, correction=False)["mi_bits"], abs=1e-12)
    assert m.mutual_information_mm(J) == pytest.approx(ref(J)["mi_bits"], abs=1e-12)


def test_bias_of_plugin_estimator_and_correction():
    """Bağımsız değişkenlerde gerçek I = 0; plug-in tahmini pozitif yanlı, düzeltme yanlılığı azaltır."""
    rng = np.random.default_rng(41_906)
    plug, mm = [], []
    for _ in range(200):
        J = m.joint_counts(rng.integers(0, 4, 100), rng.integers(0, 4, 100))
        plug.append(m.mutual_information(J))
        mm.append(m.mutual_information_mm(J))
    assert np.mean(plug) > 0.03
    assert np.mean(mm) < np.mean(plug) / 2
