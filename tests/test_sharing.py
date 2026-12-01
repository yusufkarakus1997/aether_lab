"""Enerji paylaşımı: muhasebe, kayıp, kapasite sınırı, kendine aktarım yok, enerji yaratılmaz."""

import numpy as np
import pytest

from aether.ledger import EnergyLedger
from aether.sharing import ShareConfig, nearest_partner, transfer

CFG = ShareConfig(True, rate_max=30.0, efficiency=0.8, range=21.0)
DT = 1.0


def _setup(E, pos):
    E = np.array(E, float)
    return E, np.ones(len(E), bool), np.array(pos, float), EnergyLedger(E)


def test_accounting_and_loss():
    E, alive, pos, led = _setup([50.0, 20.0], [[0, 0], [14, 0]])
    ev = transfer(E, alive, pos, np.array([0.5, 0.0]), np.ones(2, bool), CFG, 100.0, DT, led)
    assert ev == [(0, 1, 15.0, 12.0)]
    assert E.tolist() == [35.0, 32.0]
    assert led.share_out[0] == 15 and led.share_in[1] == 12 and led.share_loss[0] == pytest.approx(3.0)
    assert led.closure_error(E) == pytest.approx(0.0)


def test_recipient_capacity_limits_what_is_sent():
    E, alive, pos, led = _setup([80.0, 96.0], [[0, 0], [14, 0]])
    transfer(E, alive, pos, np.array([0.9, 0.0]), np.ones(2, bool), CFG, 100.0, DT, led)
    assert E[1] == pytest.approx(100.0)  # alıcı doldu
    assert led.share_out[0] == pytest.approx(4.0 / 0.8)  # yalnızca ulaşabilecek kadar gönderildi
    assert led.closure_error(E) == pytest.approx(0.0, abs=1e-12)


def test_donor_cannot_give_more_than_it_has():
    E, alive, pos, led = _setup([5.0, 10.0], [[0, 0], [14, 0]])
    transfer(E, alive, pos, np.array([0.9, 0.0]), np.ones(2, bool), CFG, 100.0, DT, led)
    assert E[0] == 0.0 and E[1] == pytest.approx(14.0)


def test_no_self_transfer_and_range():
    E, alive, pos, led = _setup([50.0], [[0, 0]])
    assert transfer(E, alive, pos, np.array([0.9]), np.ones(1, bool), CFG, 100.0, DT, led) == []
    E, alive, pos, led = _setup([50.0, 20.0], [[0, 0], [30, 0]])  # menzil dışı
    assert transfer(E, alive, pos, np.array([0.9, 0.9]), np.ones(2, bool), CFG, 100.0, DT, led) == []
    assert E.tolist() == [50.0, 20.0]


def test_dead_and_non_sharers_excluded():
    E, alive, pos, led = _setup([50.0, 20.0, 30.0], [[0, 0], [14, 0], [7, 10]])
    alive[1] = False
    can = np.array([False, True, True])
    ev = transfer(E, alive, pos, np.array([0.9, 0.9, 0.0]), can, CFG, 100.0, DT, led)
    assert ev == []  # 0 paylaşamaz (hile türü), 1 ölü, 2 istemiyor


def test_partner_is_nearest_with_index_tiebreak_and_methods_agree():
    pos = np.array([[0.0, 0.0], [10.0, 0.0], [-10.0, 0.0], [100.0, 0.0]])
    alive = np.ones(4, bool)
    p = nearest_partner(pos, alive, 21.0)
    assert p.tolist() == [1, 0, 0, -1]
    np.testing.assert_array_equal(p, nearest_partner(pos, alive, 21.0, "kdtree"))


def test_sequential_order_is_deterministic_and_energy_never_created():
    rng = np.random.default_rng(41_905)
    n = 60
    E = rng.uniform(1, 100, n)
    pos = rng.uniform(0, 60, (n, 2))
    led = EnergyLedger(E)
    total0 = E.sum()
    for _ in range(50):
        transfer(E, np.ones(n, bool), pos, rng.uniform(0, 1, n), np.ones(n, bool), CFG, 100.0, 0.1, led)
        assert E.sum() <= total0 + 1e-9
        assert E.min() >= 0 and E.max() <= 100.0 + 1e-12
    assert led.closure_error(E) == pytest.approx(0.0, abs=1e-9)
    assert E.sum() == pytest.approx(total0 - led.share_loss.sum())


def test_efficiency_above_one_is_rejected():
    with pytest.raises(ValueError):
        ShareConfig(True, efficiency=1.1)
