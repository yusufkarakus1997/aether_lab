"""Görev M2 testleri:  ./test.sh exercises/v03/test_m2_diversity.py -v"""

import math

import numpy as np
import pytest

import m2_diversity as m


def test_bruteforce_known_value():
    G = np.array([[0.0, 0.0], [3.0, 4.0]])  # tek çift, uzaklık 5; (0 + 25 + 25 + 0)/4 = 12.5
    assert m.rms_pairwise_distance_bruteforce(G) == pytest.approx(math.sqrt(12.5))


def test_fast_equals_bruteforce():
    G = np.random.default_rng(0).normal(size=(40, 9))
    assert m.rms_pairwise_distance(G) == pytest.approx(m.rms_pairwise_distance_bruteforce(G))


def test_identical_and_single_genomes_give_exact_zero():
    assert m.rms_pairwise_distance(np.full((7, 5), 0.1234567)) == 0.0
    assert m.rms_pairwise_distance(np.ones((1, 4))) == 0.0


def test_shannon_and_effective_number():
    assert m.shannon_entropy([1, 1, 1, 1]) == pytest.approx(math.log(4))
    assert m.shannon_entropy([7, 0, 0]) == 0.0
    assert m.shannon_entropy([3, 1]) == pytest.approx(-(0.75 * math.log(0.75) + 0.25 * math.log(0.25)))
    assert m.effective_number([5] * 30) == pytest.approx(30.0)


def test_matches_ecosystem_recorder():
    """Senin ölçümün, EvoWorld'ün kaydettiği çeşitlilik ve soy entropisiyle aynı olmalı."""
    from collections import Counter

    from aether.config import SimConfig
    from aether.ecosystem import EvoWorld
    from aether.genome import FounderSpec

    w = EvoWorld(SimConfig(seed=40_900), founders=(FounderSpec("neural", 30, "models/neural_v02_s2.npz"),))
    w.run(4500)
    live = w.living()
    G = w.genomes[live, : w.layout.n_brain]
    s = w.evo.series
    if w.step_count % w._sample_steps == 0:
        assert m.rms_pairwise_distance(G) == pytest.approx(s["diversity"][-1], abs=1e-12)
    roots = Counter(np.asarray(w.registry.root)[w.slot_id[live]].tolist())
    assert m.shannon_entropy(list(roots.values())) == pytest.approx(s["lineage_entropy"][-1], abs=1e-12)
