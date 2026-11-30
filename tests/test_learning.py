"""Öğrenme katmanı: ES matematiği, seed ayrımı, fitness tuzakları, eğitim determinizmi."""

import numpy as np
import pytest

from aether.brain import InstinctBrain
from aether.config import SimConfig
from aether.learning.es import Adam, OpenAIES, centered_ranks
from aether.learning.fitness import run_episode, survival_fitness
from aether.learning.seeds import TEST_SEEDS, TRAIN_RANGE, VALIDATION_SEEDS, assert_disjoint, draw_train_seeds
from aether.learning.train import TrainConfig, train
from aether.stats import kaplan_meier


# ---------------------------------------------------------------- ES
def test_centered_ranks_properties():
    x = np.array([3.0, -1.0, 10.0, 0.5])
    u = centered_ranks(x)
    np.testing.assert_allclose(u, [1 / 6, -0.5, 0.5, -1 / 6])
    assert u.sum() == pytest.approx(0)
    np.testing.assert_array_equal(centered_ranks(np.exp(x)), u)  # monoton dönüşüme değişmez


def test_adam_first_step_is_lr_sized():
    adam = Adam(3, lr=0.05)
    step = adam.step(np.array([1e-4, -5.0, 300.0]))
    np.testing.assert_allclose(np.abs(step), 0.05, rtol=1e-3)  # ölçekten bağımsız


def test_antithetic_pairs():
    es = OpenAIES(np.ones(5), sigma=0.2, population=6, seed=0)
    c = es.ask()
    np.testing.assert_allclose((c[:3] + c[3:]) / 2, np.ones((3, 5)))


def test_es_optimizes_sphere_without_simulation():
    """Optimizer simülasyondan bağımsız: basit bir test fonksiyonunu maksimize eder."""
    target = np.linspace(-1, 1, 20)
    es = OpenAIES(np.zeros(20), sigma=0.1, lr=0.05, population=40, weight_decay=0.0, seed=1)
    d0 = np.linalg.norm(es.theta - target)
    for _ in range(300):
        cands = es.ask()
        es.tell(-np.sum((cands - target) ** 2, axis=1))
    assert np.linalg.norm(es.theta - target) < 0.1 * d0


def test_es_gradient_points_uphill_for_linear_objective():
    c = np.random.default_rng(0).normal(size=30)
    es = OpenAIES(np.zeros(30), sigma=0.1, population=400, weight_decay=0.0, seed=2)
    cands = es.ask()
    g = es.tell(cands @ c)
    cos = g @ c / (np.linalg.norm(g) * np.linalg.norm(c))
    assert cos > 0.7


def test_odd_population_rejected():
    with pytest.raises(ValueError):
        OpenAIES(np.zeros(3), population=5)


# ------------------------------------------------------------- seeds
def test_seed_splits_disjoint():
    assert_disjoint()
    s = draw_train_seeds(np.random.default_rng(0), 100)
    assert all(x in TRAIN_RANGE for x in s)
    assert not set(s) & (set(TEST_SEEDS) | set(VALIDATION_SEEDS))
    assert len(TEST_SEEDS) >= 20


# ----------------------------------------------------------- fitness
def test_fitness_equals_area_under_kaplan_meier():
    """RMST = ∫₀ᵀ S(t) dt — Kaplan–Meier basamak fonksiyonunun alanı."""
    w = run_episode(InstinctBrain, SimConfig(), seed=1_000_123, steps=3000)
    T = 100.0
    ages = w.population.ages(w.time)
    t, s = kaplan_meier(ages, ~w.population.alive)
    edges = np.append(np.minimum(t, T), T)
    area = np.sum(s * np.diff(edges))
    assert survival_fitness(w, T) == pytest.approx(area / T)


class StillBrain(InstinctBrain):
    def act(self, per, pop):
        a = super().act(per, pop)
        a.thrust[:] = 0.0
        a.turn[:] = 0.0
        return a


class NeverEatBrain(InstinctBrain):
    def act(self, per, pop):
        a = super().act(per, pop)
        a.eat[:] = False
        return a


def test_fitness_does_not_reward_standing_still_or_starving():
    """Ödül hackleme kontrolü: hareketsizlik ve hiç yememek düşük skor almalı."""
    cfg, seed, steps, T = SimConfig(), 1_000_321, 9000, 300.0
    f_inst = survival_fitness(run_episode(InstinctBrain, cfg, seed, steps), T)
    f_still = survival_fitness(run_episode(StillBrain, cfg, seed, steps), T)
    f_never = survival_fitness(run_episode(NeverEatBrain, cfg, seed, steps), T)
    bound = cfg.energy_init_max / cfg.basal_cost / T  # hareketsiz üst sınır: E₀/c₀
    assert f_still <= bound + 0.01
    assert f_never < f_still < 0.3
    assert f_inst > 0.75


# ----------------------------------------------------------- eğitim
def _tiny(workers):
    tc = TrainConfig(run_seed=7, generations=2, population=4, horizon_s=8.0, val_every=1, workers=workers,
                     validation_seeds=VALIDATION_SEEDS[:2])
    return train(tc, log=lambda *_: None)


def test_training_is_deterministic_and_parallel_safe():
    a, b = _tiny(1), _tiny(2)
    np.testing.assert_array_equal(a["final_params"], b["final_params"])
    for ra, rb in zip(a["history"], b["history"]):
        for k in ("fit_mean", "val_fitness"):
            assert ra.get(k) == rb.get(k)


def test_training_never_touches_test_seeds():
    r = _tiny(1)
    assert len(r["train_seeds"]) == 2
    assert not set(r["train_seeds"]) & set(TEST_SEEDS)
    assert not set(r["train_seeds"]) & set(VALIDATION_SEEDS)


def test_init_model_is_used_and_validated(tmp_path):
    from aether.brain.neural import init_params, save_model

    theta = init_params((6, 8, 3), np.random.default_rng(42))
    path = save_model(tmp_path / "m.npz", theta, "proximity", (8,), {})
    tc = TrainConfig(generations=0, horizon_s=4.0, workers=1, validation_seeds=VALIDATION_SEEDS[:1], init_model=str(path))
    r = train(tc, log=lambda *_: None)
    np.testing.assert_array_equal(r["best"]["params"], theta)
    with pytest.raises(ValueError):
        train(TrainConfig(generations=0, encoding="masked", workers=1, init_model=str(path)), log=lambda *_: None)
