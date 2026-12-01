"""M2 testleri: elle örnekler + rastgele robotlarda AETHER ile eşitlik (aether/morpho/body.py)."""

import numpy as np
import pytest

from exercises.v05.m2_com_tipping import (box_inertia, center_of_mass, composite_inertia, cylinder_inertia, robot_tip_angles,
                                          tip_angle)


def test_hand_values():
    np.testing.assert_allclose(center_of_mass([1, 3], [[0, 0, 0], [4, 0, 0]]), [3, 0, 0])
    np.testing.assert_allclose(box_inertia(12.0, 1, 2, 3), np.diag([13.0, 10.0, 5.0]))
    np.testing.assert_allclose(cylinder_inertia(2.0, 1.0, 0.0, "z"), np.diag([0.5, 0.5, 1.0]))
    assert tip_angle(1.0, 1.0) == pytest.approx(45.0)
    # iki nokta kütle x = ±1: Iyy = Izz = 2
    I = composite_inertia([1, 1], [[1, 0, 0], [-1, 0, 0]], [np.zeros((3, 3))] * 2)
    np.testing.assert_allclose(I, np.diag([0.0, 2.0, 2.0]), atol=1e-12)


@pytest.mark.parametrize("seed", [71_900, 71_901, 71_902])
def test_matches_aether_on_random_robots(seed):
    from aether.morpho.body import build_robot
    from aether.morpho.genome import N_GENES
    rng = np.random.default_rng(seed)
    rb = build_robot(rng.random(N_GENES))
    ms = [p.mass for p in rb.parts]
    ps = [p.pos for p in rb.parts]
    Is = [p.inertia() for p in rb.parts]
    m, c, I = rb.mass_props()
    np.testing.assert_allclose(center_of_mass(ms, ps), c, atol=1e-12)
    np.testing.assert_allclose(composite_inertia(ms, ps, Is), I, atol=1e-12)
    for p in rb.parts:
        mine = box_inertia(p.mass, *p.size) if p.shape == "box" else cylinder_inertia(p.mass, p.size[0], p.size[1], p.axis)
        np.testing.assert_allclose(mine, p.inertia(), atol=1e-15)
    t = robot_tip_angles(c, rb.r, rb.wheelbase, rb.track, rb.wheel_width)
    ref = rb.static_tip_angles()
    for k in ("forward", "backward", "left", "right"):
        assert t[k] == pytest.approx(ref[k], abs=1e-9)
