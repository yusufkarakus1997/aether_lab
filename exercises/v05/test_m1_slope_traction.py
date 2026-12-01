"""M1 testleri: elle değerler + AETHER modeliyle eşitlik (aether/morpho/body.py, validation.py)."""

import math

import numpy as np
import pytest

from exercises.v05.m1_slope_traction import (climbing_speed, max_climb_angle, required_wheel_torque, torque_limit_angle,
                                             traction_limit_angle, wheel_torque_limit)


def test_required_torque_hand_values():
    assert required_wheel_torque(10.0, 0.0, 0.1) == pytest.approx(0.0)
    assert required_wheel_torque(10.0, 30.0, 0.1) == pytest.approx(10 * 9.81 * 0.5 * 0.1 / 4)
    assert required_wheel_torque(10.0, 0.0, 0.1, c_rr=0.02) == pytest.approx(10 * 9.81 * 0.02 * 0.1 / 4)


def test_torque_limit_matches_aether():
    from aether.morpho.body import build_robot
    from aether.morpho.genome import REFERENCES, encode
    for ref in REFERENCES.values():
        rb = build_robot(encode(ref))
        m = rb.motor
        assert wheel_torque_limit(m.k, 24.0, m.R, rb.gear_ratio, rb.gear_eff, m.I_peak) == pytest.approx(rb.wheel_torque_max)


def test_traction_angle():
    assert traction_limit_angle(1.0) == pytest.approx(45.0)
    assert traction_limit_angle(0.6) == pytest.approx(math.degrees(math.atan(0.6)))


def test_torque_angle_and_limiter():
    assert torque_limit_angle(10.0, 0.1, 1000.0) == 90.0
    th = torque_limit_angle(10.0, 0.1, 0.5)
    assert required_wheel_torque(10.0, th, 0.1) == pytest.approx(0.5)
    a, lim = max_climb_angle(10.0, 0.1, 0.6, 1000.0)
    assert lim == "çekiş" and a == pytest.approx(traction_limit_angle(0.6))
    a, lim = max_climb_angle(10.0, 0.1, 1.5, 0.3)
    assert lim == "tork" and a == pytest.approx(torque_limit_angle(10.0, 0.1, 0.3))


def test_climbing_speed_matches_aether_steady_state():
    """AETHER'in kararlı eğim analitiği (yuvarlanma ve iç sürtünme hariç tutulmuş haliyle) ile aynı."""
    from aether.morpho.body import build_robot
    from aether.morpho.genome import REFERENCES, encode
    rb = build_robot(encode(REFERENCES["conventional"]))
    m = rb.motor
    for th in (0.0, 10.0, 20.0):
        v = climbing_speed(th, rb.mass, rb.r, m.k, 24.0, m.R, rb.gear_ratio, rb.gear_eff, u=0.8)
        a = rb.gear_eff * rb.gear_ratio * m.k * 24.0 * 0.8 / m.R
        b = rb.gear_eff * rb.gear_ratio**2 * m.k**2 / m.R
        tau = rb.mass * 9.81 * rb.r * math.sin(math.radians(th)) / 4
        assert v == pytest.approx((a - tau) / b * rb.r, rel=1e-9)
    assert climbing_speed(89.0, rb.mass, rb.r, m.k, 24.0, m.R, 1.0, 0.9, u=0.1) == 0.0
