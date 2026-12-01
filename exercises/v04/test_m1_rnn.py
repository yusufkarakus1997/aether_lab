"""Görev M1 testleri:  ./test.sh exercises/v04/test_m1_rnn.py -v"""

import numpy as np

import m1_rnn as m

RNG = np.random.default_rng(41_900)
D, H, O = 9, 8, 6


def _params(rng=RNG, scale=0.5):
    return (rng.normal(0, scale, (H, D)), rng.normal(0, scale, (H, H)), rng.normal(0, scale, H),
            rng.normal(0, scale, (O, H)), rng.normal(0, scale, O))


def test_single_step_known_values():
    W_x, W_h, b, W_o, b_o = np.eye(2), 0.5 * np.eye(2), np.zeros(2), np.array([[1.0, -1.0]]), np.array([0.25])
    h, y = m.elman_step(np.array([1.0, 0.0]), np.array([0.0, 2.0]), W_x, W_h, b, W_o, b_o)
    np.testing.assert_allclose(h, np.tanh([1.0, 1.0]))
    np.testing.assert_allclose(y, [0.25])


def test_does_not_modify_previous_state_and_is_bounded():
    p = _params(scale=5.0)
    h0 = RNG.uniform(-1, 1, H)
    before = h0.copy()
    h, y = m.elman_step(RNG.normal(size=D), h0, *p)
    np.testing.assert_array_equal(h0, before)
    assert h.shape == (H,) and y.shape == (O,)
    assert np.all(np.abs(h) <= 1.0)  # float64'te tanh büyük girdide tam 1,0'a doyar


def test_zero_recurrent_weights_equal_feedforward_net():
    W_x, W_h, b, W_o, b_o = _params()
    W_h = np.zeros((H, H))
    x = RNG.normal(size=D)
    h, y = m.elman_step(x, RNG.uniform(-1, 1, H), W_x, W_h, b, W_o, b_o)
    np.testing.assert_allclose(y, W_o @ np.tanh(W_x @ x + b) + b_o)


def test_sequence_matches_repeated_steps_and_memory_matters():
    p = _params()
    xs = RNG.normal(size=(20, D))
    hs, ys = m.run_sequence(xs, np.zeros(H), *p)
    h = np.zeros(H)
    for t in range(20):
        h, y = m.elman_step(xs[t], h, *p)
        np.testing.assert_allclose(hs[t], h)
        np.testing.assert_allclose(ys[t], y)
    # aynı son girdi, farklı geçmiş → farklı çıkış (hafıza)
    xs2 = xs.copy()
    xs2[:10] = 0.0
    _, ys2 = m.run_sequence(xs2, np.zeros(H), *p)
    assert not np.allclose(ys[-1], ys2[-1], atol=1e-12)


def test_batch_matches_aether_social_brain():
    """Kendi toplu ileri geçişin, AETHER'in RecurrentSocialBrain'iyle aynı sonucu vermeli."""
    from aether.brain.social import SocialGenomeBrain, SocialLayout, social_founder_genomes
    from aether.config import SimConfig
    from aether.genome import FounderSpec

    lay = SocialLayout(arch="rnn")
    n = 5
    gs = social_founder_genomes((FounderSpec("neural", n, "random"),), lay, np.random.default_rng(41_901))
    brain = SocialGenomeBrain(n, SimConfig(), np.random.default_rng(0), lay)
    for i, g in enumerate(gs):
        brain.set_slot(i, g)
    brain.h = np.random.default_rng(41_902).uniform(-1, 1, (n, 8))
    X = np.random.default_rng(41_903).normal(size=(n, 9))
    h_ref, y_ref = brain.forward(X)
    Hn, Y = m.elman_step_batch(X, brain.h, brain.W1, brain.Wh, brain.b1, brain.W2, brain.b2)
    np.testing.assert_allclose(Hn, h_ref, rtol=1e-12, atol=1e-12)
    np.testing.assert_allclose(Y, y_ref, rtol=1e-12, atol=1e-12)


def test_long_sequence_stays_finite():
    p = _params(scale=3.0)
    hs, ys = m.run_sequence(RNG.normal(0, 3, (5000, D)), np.zeros(H), *p)
    assert np.all(np.isfinite(hs)) and np.all(np.abs(hs) <= 1.0) and np.all(np.isfinite(ys))
