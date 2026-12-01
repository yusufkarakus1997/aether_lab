"""İletişim kanalı: menzil, gecikme, paket kaybı, gürültü, maliyet, karıştırma, kendinden alım yok."""

import numpy as np
import pytest

from aether.comm import CommChannel, CommConfig


def _chan(**kw):
    cfg = CommConfig(**{"mode": "on", "noise": 0.0, **kw})
    return CommChannel(4, cfg, np.random.default_rng(41_904))


POS = np.array([[0.0, 0.0], [100.0, 0.0], [149.0, 0.0], [151.0, 0.0]])
ALIVE = np.ones(4, bool)
IDS = np.arange(4)
HEAD = np.zeros(4)


def _sig(i, v=1.0):
    s = np.zeros((4, 2))
    s[i, 0] = v
    return s


def test_range_limit_and_linear_falloff():
    ch = _chan(range=150.0)
    ch.emit(POS, _sig(0), ALIVE, IDS)
    r = ch.receive(POS, HEAD, ALIVE, IDS)
    assert r.received[0, 0] == 0.0  # kendinden alım yok
    assert r.received[1, 0] == pytest.approx(np.tanh(1 - 100 / 150))
    assert r.received[2, 0] == pytest.approx(np.tanh(1 - 149 / 150))
    assert r.received[3, 0] == 0.0 and not r.heard[3]  # menzil dışı
    assert abs(r.direction[1]) == pytest.approx(1.0)  # ses tam arkadan: ±π → ±1
    pos2 = POS.copy()
    pos2[1] = (0.0, 100.0)  # gönderici (0,0) alıcının tam "altında"; alıcı +x'e bakıyor → ses sağdan: −π/2 → −0.5
    ch2 = _chan(range=150.0)
    ch2.emit(pos2, _sig(0), ALIVE, IDS)
    assert ch2.receive(pos2, HEAD, ALIVE, IDS).direction[1] == pytest.approx(-0.5)


@pytest.mark.parametrize("method", ["brute", "kdtree"])
def test_methods_identical(method):
    rng = np.random.default_rng(1)
    pos = rng.uniform(0, 400, (40, 2))
    sig = rng.uniform(0, 1, (40, 2))
    alive = rng.random(40) < 0.8
    out = []
    for m in ("brute", method):
        ch = CommChannel(40, CommConfig(mode="on", noise=0.1, loss=0.3), np.random.default_rng(7))
        ch.emit(pos, sig, alive, np.arange(40))
        r = ch.receive(pos + 3.0, rng.uniform(-3, 3, 40) * 0, alive, np.arange(40), m)
        out.append(r)
    np.testing.assert_array_equal(out[0].received, out[1].received)
    np.testing.assert_array_equal(out[0].direction, out[1].direction)


def test_delay():
    ch = _chan(delay=2)
    seen = []
    for t in range(5):
        r = ch.receive(POS, HEAD, ALIVE, IDS)
        seen.append(r.received[1, 0])
        ch.emit(POS, _sig(0) if t == 0 else np.zeros((4, 2)), ALIVE, IDS)
    # t=0'da yayılan sinyal t = 0 + 1 + 2 = 3'te alınır, başka zaman değil
    assert [v > 0 for v in seen] == [False, False, False, True, False]


def test_packet_loss_rate():
    n = 200
    pos = np.zeros((n, 2))
    pos[:, 0] = np.linspace(0, 50, n)
    ch = CommChannel(n, CommConfig(mode="on", noise=0.0, loss=0.3), np.random.default_rng(3))
    sig = np.zeros((n, 2))
    sig[0, 0] = 1.0
    heard = 0
    for _ in range(50):
        ch.emit(pos, sig, np.ones(n, bool), np.arange(n))
        heard += ch.receive(pos, np.zeros(n), np.ones(n, bool), np.arange(n)).heard[1:].sum()
    rate = 1 - heard / (50 * (n - 1))
    assert rate == pytest.approx(0.3, abs=0.02)


def test_noise_statistics_and_dead_receive_nothing():
    n = 5000
    ch = CommChannel(n, CommConfig(mode="on", noise=0.2), np.random.default_rng(4))
    alive = np.ones(n, bool)
    alive[:10] = False
    pos = np.column_stack([np.arange(n) * 1000.0, np.zeros(n)])  # kimse kimseyi duymuyor
    ch.emit(pos, np.zeros((n, 2)), alive, np.arange(n))
    r = ch.receive(pos, np.zeros(n), alive, np.arange(n))
    assert np.std(r.received[10:]) == pytest.approx(0.2, rel=0.05)
    assert np.all(r.received[:10] == 0)


def test_cost_and_off_mode():
    on = CommChannel(4, CommConfig(mode="on", cost=0.3), np.random.default_rng(0))
    sig = np.array([[1.0, 0.5], [0.0, 0.0], [0.2, 0.2], [1.0, 1.0]])
    alive = np.array([True, True, True, False])
    np.testing.assert_allclose(on.cost_rate(sig, alive), [0.45, 0.0, 0.12, 0.0])
    off = CommChannel(4, CommConfig(mode="off"), np.random.default_rng(0))
    st = off.rng.bit_generator.state
    off.emit(POS, sig, ALIVE, IDS)
    r = off.receive(POS, HEAD, ALIVE, IDS)
    assert np.all(r.received == 0) and np.all(off.cost_rate(sig, ALIVE) == 0)
    assert off.rng.bit_generator.state == st  # kapalı kanal rastgele sayı tüketmez


def test_scrambled_preserves_distribution_but_breaks_identity():
    n = 30
    pos = np.column_stack([np.arange(n) * 60.0, np.zeros(n)])  # her alıcı ~4 göndericiyi duyar, doyum yok
    sig = np.zeros((n, 2))
    sig[:, 0] = np.linspace(0, 0.5, n)
    on = CommChannel(n, CommConfig(mode="on", noise=0.0), np.random.default_rng(6))
    sc = CommChannel(n, CommConfig(mode="scrambled", noise=0.0), np.random.default_rng(6))
    for ch in (on, sc):
        ch.emit(pos, sig, np.ones(n, bool), np.arange(n))
    a = on.receive(pos, np.zeros(n), np.ones(n, bool), np.arange(n))
    b = sc.receive(pos, np.zeros(n), np.ones(n, bool), np.arange(n))
    assert not np.allclose(a.received, b.received)
    # karıştırma alımda bir kopya üzerinde yapılır: yayılan sinyaller (ve maliyetleri) değişmez
    np.testing.assert_array_equal(sc.buffer[0][1], sig)


def test_receive_is_independent_of_slot_order():
    """Aynı adımda bütün alımlar tek bir anlık görüntüden: slotları yeniden sıralamak sonucu yalnızca yeniden sıralar."""
    rng = np.random.default_rng(8)
    n = 25
    pos = rng.uniform(0, 200, (n, 2))
    sig = rng.uniform(0, 1, (n, 2))
    perm = rng.permutation(n)
    res = []
    for P in (np.arange(n), perm):
        ch = CommChannel(n, CommConfig(mode="on", noise=0.0), np.random.default_rng(0))
        ch.emit(pos[P], sig[P], np.ones(n, bool), np.arange(n)[P])
        res.append(ch.receive(pos[P], np.zeros(n), np.ones(n, bool), np.arange(n)[P]).received)
    np.testing.assert_allclose(res[1], res[0][perm], rtol=1e-12, atol=1e-14)
