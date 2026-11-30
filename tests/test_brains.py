"""Üç beyin: ortak arayüz, LogicBrain kuralları, NeuralBrain girdi/çıktı."""

import math
import pickle
from dataclasses import replace

import numpy as np
import pytest

from aether.brain import Action, BrainSpec, InstinctBrain, LogicBrain, NeuralBrain
from aether.brain.neural import (
    ENCODINGS,
    encode_inputs,
    forward,
    init_params,
    layer_sizes,
    neural_factory,
    param_count,
    save_model,
    unpack,
)
from aether.config import SimConfig
from aether.sensors import Perception, sense
from aether.world import World


def _perception(n, **kw) -> Perception:
    base = dict(
        food_seen=np.zeros(n, bool),
        food_dist=np.full(n, np.inf),
        food_angle=np.zeros(n),
        food_index=np.full(n, -1),
        neighbor_seen=np.zeros(n, bool),
        neighbor_dist=np.full(n, np.inf),
        neighbor_angle=np.zeros(n),
        neighbor_index=np.full(n, -1),
    )
    base.update({k: np.asarray(v) for k, v in kw.items()})
    return Perception(**base)


FACTORIES = {
    "instinct": InstinctBrain,
    "logic": LogicBrain,
    "neural": NeuralBrain,
}


# --------------------------------------------------------- ortak arayüz
@pytest.mark.parametrize("kind", FACTORIES)
def test_common_interface(kind, cfg):
    w = World(replace(cfg, seed=1), brain=FACTORIES[kind])
    per = sense(w.population, w.food.pos, cfg)
    a = w.brain.act(per, w.population)
    assert isinstance(a, Action) and w.brain.kind == kind
    assert a.thrust.shape == a.turn.shape == a.eat.shape == (cfg.n_creatures,)
    assert a.eat.dtype == bool
    assert np.isfinite(a.thrust).all() and np.isfinite(a.turn).all()


def test_brainspec_is_picklable_and_builds_factories(tmp_path):
    spec = BrainSpec("logic", hunger_threshold=0.6)
    spec2 = pickle.loads(pickle.dumps(spec))
    b = spec2.factory()(3, SimConfig(), np.random.default_rng(0))
    assert isinstance(b, LogicBrain) and b.threshold == 0.6
    with pytest.raises(ValueError):
        BrainSpec("yok").factory()


# ------------------------------------------------------------- Logic
def test_logic_full_creature_ignores_food_and_does_not_eat(cfg, make_pop):
    pop = make_pop([[0, 0], [0, 0]], energy=[90.0, 30.0])  # tok, aç
    per = _perception(2, food_seen=[True, True], food_dist=[40, 40], food_angle=[0.4, 0.4])
    logic = LogicBrain(2, cfg, np.random.default_rng(1), hunger_threshold=0.75)
    ref = InstinctBrain(2, cfg, np.random.default_rng(1))
    a = logic.act(per, pop)
    wander_only = ref.decide(_perception(2), pop)  # aynı RNG ⇒ aynı OU adımı
    assert a.turn[0] == pytest.approx(wander_only[1][0])  # tok: yalnız gezinme
    assert a.thrust[0] == pytest.approx(cfg.cruise_accel)
    assert a.turn[1] == pytest.approx(cfg.seek_gain * 0.4)  # aç: P-kontrol
    np.testing.assert_array_equal(a.eat, [False, True])


def test_logic_threshold_from_config(cfg):
    b = LogicBrain(1, replace(cfg, hunger_threshold=0.4), np.random.default_rng(0))
    assert b.threshold == 0.4


# --------------------------------------------------------- Neural: girdi
def test_unseen_representation_proximity(cfg, make_pop):
    pop = make_pop([[0, 0]], energy=[50.0], speed=[40.0])
    x = encode_inputs(_perception(1), pop, cfg, "proximity")
    np.testing.assert_allclose(x[0], [0.5, 0.0, 0.0, 0.0, 0.0, 40.0 / cfg.max_speed])


def test_proximity_is_continuous_at_range_edge(cfg, make_pop):
    pop = make_pop([[0, 0]])
    R = cfg.vision_range
    at_edge = encode_inputs(_perception(1, food_seen=[True], food_dist=[R], food_angle=[0.1]), pop, cfg)
    unseen = encode_inputs(_perception(1), pop, cfg)
    assert at_edge[0, 1] == pytest.approx(unseen[0, 1])  # 1 − R/R = 0 = "yok"
    touching = encode_inputs(_perception(1, food_seen=[True], food_dist=[0.0], food_angle=[0.0]), pop, cfg)
    assert touching[0, 1] == 1.0


def test_distance_and_degrees_are_affine_transforms_of_proximity(cfg):
    """x_dist = 1 − x_prox ve x_deg = 60·x_prox_açı ⇒ ilk katman telafi eder, temsil gücü aynı."""
    w = World(replace(cfg, seed=8))
    w.run(200)
    per = sense(w.population, w.food.pos, cfg)
    assert per.food_seen.any() and (~per.food_seen).any()  # iki durum da örneklensin
    xp = encode_inputs(per, w.population, cfg, "proximity")
    xd = encode_inputs(per, w.population, cfg, "distance")
    xg = encode_inputs(per, w.population, cfg, "degrees")
    np.testing.assert_allclose(xd[:, [1, 3]], 1.0 - xp[:, [1, 3]])
    np.testing.assert_allclose(xg[:, [2, 4]], np.degrees(cfg.vision_fov / 2) * xp[:, [2, 4]])
    # Afin dönüşümü ilk katmana gömersek ağ çıktısı BİREBİR aynı olur:
    rng = np.random.default_rng(0)
    W, b = rng.normal(size=(8, 6)), rng.normal(size=8)
    A = np.diag([1, -1, 1, -1, 1, 1.0])
    c = np.array([0, 1, 0, 1, 0, 0.0])  # xd = A·xp + c
    Wd, bd = W @ np.linalg.inv(A), b - W @ np.linalg.inv(A) @ c
    np.testing.assert_allclose(xp @ W.T + b, xd @ Wd.T + bd, atol=1e-12)


def test_edge_aliasing_is_shared_by_proximity_and_distance(cfg, make_pop):
    """'Menzil kenarında tam önde' ile 'yok' her iki kodlamada da aynı girdi."""
    pop = make_pop([[0, 0]])
    R = cfg.vision_range
    edge = _perception(1, food_seen=[True], food_dist=[R], food_angle=[0.0])
    for enc in ("proximity", "distance"):
        np.testing.assert_array_equal(encode_inputs(edge, pop, cfg, enc), encode_inputs(_perception(1), pop, cfg, enc))


def test_angle_normalization_and_variants(cfg, make_pop):
    pop = make_pop([[0, 0]])
    half = cfg.vision_fov / 2
    per = _perception(1, food_seen=[True], food_dist=[10.0], food_angle=[half], neighbor_seen=[True],
                      neighbor_dist=[20.0], neighbor_angle=[-half / 2])
    x = encode_inputs(per, pop, cfg, "proximity")
    assert x[0, 2] == pytest.approx(1.0) and x[0, 4] == pytest.approx(-0.5)
    xd = encode_inputs(per, pop, cfg, "degrees")
    assert xd[0, 2] == pytest.approx(60.0) and xd[0, 4] == pytest.approx(-30.0)
    xm = encode_inputs(per, pop, cfg, "masked")
    assert xm.shape == (1, 8) and list(xm[0, 6:]) == [1.0, 1.0]
    with pytest.raises(ValueError):
        encode_inputs(per, pop, cfg, "yok")


def test_encoded_ranges_in_real_world(cfg):
    w = World(replace(cfg, seed=4))
    w.run(300)
    x = encode_inputs(sense(w.population, w.food.pos, cfg), w.population, cfg, "proximity")
    assert (x[:, [0, 1, 3, 5]] >= 0).all() and (x[:, [0, 1, 3, 5]] <= 1).all()
    assert (np.abs(x[:, [2, 4]]) <= 1 + 1e-12).all()


# --------------------------------------------------------- Neural: MLP
def test_param_count_and_unpack():
    sizes = layer_sizes("proximity", (8,))
    assert sizes == (6, 8, 3) and param_count(sizes) == 83
    assert param_count(layer_sizes("masked", (8,))) == 99
    theta = np.arange(83, dtype=float)
    (W1, b1), (W2, b2) = unpack(theta, sizes)
    assert W1.shape == (8, 6) and b1.shape == (8,) and W2.shape == (3, 8) and b2.shape == (3,)
    np.testing.assert_array_equal(np.concatenate([W1.ravel(), b1, W2.ravel(), b2]), theta)
    with pytest.raises(ValueError):
        unpack(np.zeros(10), sizes)


def test_forward_matches_manual():
    rng = np.random.default_rng(0)
    sizes = (6, 8, 3)
    layers = unpack(init_params(sizes, rng) + rng.normal(0, 0.1, 83), sizes)
    x = rng.normal(size=(5, 6))
    (W1, b1), (W2, b2) = layers
    acts = forward(x, layers)
    np.testing.assert_allclose(acts[1], np.tanh(x @ W1.T + b1))
    np.testing.assert_allclose(acts[2], np.tanh(x @ W1.T + b1) @ W2.T + b2)


def test_lecun_init_variance():
    rng = np.random.default_rng(0)
    W = np.concatenate([unpack(init_params((6, 8, 3), rng), (6, 8, 3))[0][0].ravel() for _ in range(2000)])
    assert W.var() == pytest.approx(1 / 6, rel=0.03)


def test_output_mapping(cfg, make_pop):
    sizes = (6, 8, 3)
    for b2, expect in (([0.0, 0.0, 1.0], (0.5, 0.0, True)), ([20.0, -20.0, -1.0], (1.0, -1.0, False))):
        theta = np.zeros(83)
        theta[-3:] = b2
        brain = NeuralBrain(1, cfg, np.random.default_rng(0), params=theta)
        a = brain.act(_perception(1), make_pop([[0, 0]]))
        assert a.thrust[0] == pytest.approx(expect[0] * cfg.max_accel)
        assert a.turn[0] == pytest.approx(expect[1] * cfg.max_turn_rate)
        assert a.eat[0] is np.bool_(expect[2])
        assert [x.shape for x in brain.activations] == [(1, s) for s in sizes]


def test_neural_has_no_hidden_hunger_threshold():
    """hunger_threshold değişince NeuralBrain'in yörüngesi DEĞİŞMEMELİ."""
    theta = init_params((6, 8, 3), np.random.default_rng(3))
    from functools import partial

    f = partial(NeuralBrain, params=theta)
    a = World(SimConfig(seed=2, hunger_threshold=0.75), brain=f)
    b = World(SimConfig(seed=2, hunger_threshold=0.2), brain=f)
    a.run(1000)
    b.run(1000)
    np.testing.assert_array_equal(a.population.pos, b.population.pos)
    np.testing.assert_array_equal(a.population.energy, b.population.energy)


def test_model_save_load_roundtrip(tmp_path):
    theta = init_params((8, 8, 3), np.random.default_rng(5))
    path = save_model(tmp_path / "m.npz", theta, "masked", (8,), {"generation": 7})
    f = neural_factory(path)
    b = f(4, SimConfig(), np.random.default_rng(0))
    np.testing.assert_array_equal(b.params, theta)
    assert b.encoding == "masked" and b.meta["generation"] == 7
    a1 = World(SimConfig(seed=1), brain=f)
    a2 = World(SimConfig(seed=1), brain=neural_factory(path))
    a1.run(400)
    a2.run(400)
    np.testing.assert_array_equal(a1.population.pos, a2.population.pos)


def test_all_encodings_build(cfg):
    for enc, labels in ENCODINGS.items():
        b = NeuralBrain(cfg.n_creatures, cfg, np.random.default_rng(0), encoding=enc)
        assert b.sizes[0] == len(labels)
        w = World(replace(cfg, seed=1), brain=lambda n, c, r, e=enc: NeuralBrain(n, c, r, encoding=e))
        w.run(30)
        assert math.isfinite(w.population.energy.sum())
