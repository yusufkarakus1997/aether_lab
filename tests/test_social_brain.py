"""Sosyal beyinler: parametre sayısı, s2 gömmesi, hafıza izolasyonu, yeni doğanın hafızası, kararlılık."""

import numpy as np
import pytest

from aether.brain import BrainSpec
from aether.brain.social import (
    SocialGenomeBrain,
    SocialLayout,
    layout_from_dict,
    pack_social,
    social_founder_genomes,
    unpack_social,
)
from aether.config import SimConfig
from aether.creatures import Population
from aether.experiments.evo_batch import S2
from aether.genome import KIND_CHEATER, KIND_NEURAL, FounderSpec, Genome
from aether.sensors import sense

CFG = SimConfig(seed=41_906)


def test_parameter_counts():
    assert SocialLayout(arch="ff").n_brain == 134
    assert SocialLayout(arch="rnn").n_brain == 198
    assert SocialLayout(hidden=(12,), arch="ff").n_brain == 198  # parametre eşleştirilmiş kontrol
    for lay in (SocialLayout(arch="rnn"), SocialLayout(hidden=(12,))):
        assert layout_from_dict(lay.to_dict()) == lay


def test_pack_unpack_roundtrip_returns_copies():
    lay = SocialLayout(arch="rnn")
    v = np.random.default_rng(0).normal(size=lay.size)
    W1, b1, W2, b2, Wh = unpack_social(v, lay)
    W1[0, 0] = 99.0
    assert v[0] != 99.0  # kopya, görünüm değil
    W1[0, 0] = v[0]
    np.testing.assert_array_equal(pack_social(W1, b1, W2, b2, Wh, lay), v[: lay.n_brain])


def _pop(n, rng):
    return Population(pos=rng.uniform(0, 300, (n, 2)), heading=rng.uniform(-3, 3, n), speed=rng.uniform(0, 40, n),
                      energy=rng.uniform(10, 100, n), alive=np.ones(n, bool), birth_time=np.zeros(n),
                      death_time=np.full(n, np.nan), radius=7.0)


@pytest.mark.parametrize("arch,H", [("ff", 8), ("rnn", 8), ("ff", 12)])
def test_s2_embedding_reproduces_v02_actions_when_social_inputs_silent(arch, H):
    lay = SocialLayout(hidden=(H,), arch=arch)
    rng = np.random.default_rng(1)
    gs = social_founder_genomes((FounderSpec("neural", 20, S2),), lay, rng)
    # sosyal bağlantıları sıfırla: kurucu tam olarak s2 olmalı (sinyal girdisi 0 iken zaten eşdeğer)
    b = SocialGenomeBrain(20, CFG, np.random.default_rng(2), lay)
    for i, g in enumerate(gs):
        W1, b1, W2, b2, Wh = unpack_social(g.values, lay)
        if Wh is not None:
            Wh[:] = 0.0
        b.set_slot(i, Genome(KIND_NEURAL, np.concatenate([pack_social(W1, b1, W2, b2, Wh, lay), g.values[lay.n_brain:]])))
    pop = _pop(20, rng)
    per = sense(pop, rng.uniform(0, 300, (30, 2)), CFG)
    v02 = BrainSpec("neural", weights=S2).factory()(20, CFG, np.random.default_rng(3)).act(per, pop)
    for _ in range(3):  # rnn'de birkaç adım: W_h = 0 olduğu için geçmiş etkisiz
        a = b.act_social(per, pop, np.zeros((20, 2)), np.zeros(20), np.zeros(20, bool))
    np.testing.assert_allclose(a.thrust, v02.thrust, rtol=1e-12, atol=1e-12)
    np.testing.assert_allclose(a.turn, v02.turn, rtol=1e-12, atol=1e-12)
    np.testing.assert_array_equal(a.eat, v02.eat)


def test_memory_isolation_newborn_reset_and_ablation():
    lay = SocialLayout(arch="rnn")
    rng = np.random.default_rng(4)
    gs = social_founder_genomes((FounderSpec("neural", 6, "random"),), lay, rng)
    b = SocialGenomeBrain(6, CFG, np.random.default_rng(5), lay)
    for i, g in enumerate(gs):
        b.set_slot(i, g)
    pop = _pop(6, rng)
    per = sense(pop, rng.uniform(0, 300, (10, 2)), CFG)
    rec = rng.uniform(0, 1, (6, 2))
    for _ in range(10):
        b.act_social(per, pop, rec, np.zeros(6), np.ones(6, bool))
    h_before = b.h.copy()
    assert np.abs(h_before).sum() > 0
    # 1) izolasyon: yalnızca 0'ın girdisini değiştir → diğerlerinin h'si aynı
    b2 = SocialGenomeBrain(6, CFG, np.random.default_rng(5), lay)
    for i, g in enumerate(gs):
        b2.set_slot(i, g)
    rec2 = rec.copy()
    rec2[0] = 0.0
    for _ in range(10):
        b2.act_social(per, pop, rec2, np.zeros(6), np.ones(6, bool))
    np.testing.assert_array_equal(b2.h[1:], h_before[1:])
    assert not np.array_equal(b2.h[0], h_before[0])
    # 2) yeni doğan: slot yeniden doldurulunca hafıza sıfır (öğrenilmiş durum kalıtılmaz)
    b.set_slot(2, gs[2].copy())
    assert np.all(b.h[2] == 0)
    # 3) ablasyon: her adımdan önce h = 0 → W_h etkisiz
    b.memory_ablation = True
    b.act_social(per, pop, rec, np.zeros(6), np.ones(6, bool))
    W1, b1 = b.W1, b.b1
    x = b.activations[0]
    np.testing.assert_allclose(b.h, np.tanh(np.einsum("nij,nj->ni", W1, x) + b1), rtol=1e-12)


def test_recurrent_state_is_numerically_bounded():
    lay = SocialLayout(arch="rnn")
    b = SocialGenomeBrain(4, CFG, np.random.default_rng(6), lay)
    rng = np.random.default_rng(7)
    for i in range(4):
        v = rng.normal(0, 5.0, lay.size)  # çok büyük ağırlıklar
        b.set_slot(i, Genome(KIND_NEURAL, v))
    pop = _pop(4, rng)
    per = sense(pop, rng.uniform(0, 300, (10, 2)), CFG)
    for _ in range(100_000 // 50):
        for _ in range(50):
            b.act_social(per, pop, rng.uniform(-1, 1, (4, 2)), rng.uniform(-1, 1, 4), np.ones(4, bool))
        assert np.all(np.isfinite(b.h)) and np.all(np.abs(b.h) <= 1.0)


def test_cheater_never_shares_and_signals_bounded():
    lay = SocialLayout()
    gs = social_founder_genomes((FounderSpec("neural", 3, S2), FounderSpec("cheater", 3, S2)), lay, np.random.default_rng(8))
    assert [g.kind for g in gs] == [KIND_NEURAL] * 3 + [KIND_CHEATER] * 3
    b = SocialGenomeBrain(6, CFG, np.random.default_rng(9), lay)
    for i, g in enumerate(gs):
        v = g.values.copy()
        W1, b1, W2, b2, Wh = unpack_social(v, lay)
        b2[5] = 5.0  # güçlü paylaşma eğilimi
        v[: lay.n_brain] = pack_social(W1, b1, W2, b2, Wh, lay)
        b.set_slot(i, Genome(g.kind, v))
    rng = np.random.default_rng(10)
    pop = _pop(6, rng)
    a = b.act_social(sense(pop, rng.uniform(0, 300, (5, 2)), CFG), pop, np.zeros((6, 2)), np.zeros(6), np.zeros(6, bool))
    assert np.all(a.share[:3] > 0.9) and np.all(a.share[3:] == 0)
    assert np.all((a.signals >= 0) & (a.signals < 1))


def test_signaler_control_has_fixed_meaning():
    lay = SocialLayout()
    gs = social_founder_genomes((FounderSpec("signaler", 2, theta=0.75),), lay, np.random.default_rng(11))
    b = SocialGenomeBrain(2, CFG, np.random.default_rng(12), lay)
    for i, g in enumerate(gs):
        b.set_slot(i, g)
    pop = _pop(2, np.random.default_rng(13))
    pop.pos[:] = [[100, 100], [600, 600]]
    pop.heading[:] = 0.0
    food = np.array([[150.0, 100.0]])  # yalnızca 0 görüyor
    a = b.act_social(sense(pop, food, CFG), pop, np.zeros((2, 2)), np.zeros(2), np.zeros(2, bool))
    assert a.signals[:, 0].tolist() == [1.0, 0.0] and np.all(a.signals[:, 1] == 0)
