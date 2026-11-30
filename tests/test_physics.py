import math
from dataclasses import replace

import numpy as np
import pytest

from aether.physics import integrate_motion, resolve_creature_collisions, resolve_walls, wrap_angle


def _same_direction(a, b):
    return math.isclose(math.cos(a), math.cos(b), abs_tol=1e-9) and math.isclose(
        math.sin(a), math.sin(b), abs_tol=1e-9
    )


# ---------------------------------------------------------------- açılar
def test_wrap_angle_range_and_equivalence():
    a = np.linspace(-20, 20, 1001)
    w = wrap_angle(a)
    assert np.all(w >= -np.pi) and np.all(w < np.pi)
    np.testing.assert_allclose(np.cos(w), np.cos(a), atol=1e-12)
    np.testing.assert_allclose(np.sin(w), np.sin(a), atol=1e-12)


# ---------------------------------------------------------------- hareket
def test_straight_line_motion(cfg, make_pop):
    # a = k·v seçilirse v sabit kalır: v_{n+1} = v + (kv − kv)Δt = v
    pop = make_pop([[100, 100]], heading=[math.pi / 4], speed=[30.0])
    integrate_motion(pop, np.array([cfg.drag * 30.0]), np.zeros(1), cfg)
    step = 30.0 * cfg.dt
    np.testing.assert_allclose(pop.pos[0], [100 + step / math.sqrt(2), 100 + step / math.sqrt(2)])
    assert pop.speed[0] == pytest.approx(30.0)


def test_velocity_matches_discrete_closed_form(cfg, make_pop):
    """v_{n+1} = (1 − kΔt)v_n + aΔt  ⇒  v_n = v*·(1 − (1 − kΔt)^n),  v* = a/k."""
    a, k, dt = 60.0, cfg.drag, cfg.dt
    c = replace(cfg, max_speed=1e9)
    pop = make_pop([[500, 350]])
    for n in range(1, 91):
        integrate_motion(pop, np.array([a]), np.zeros(1), c)
        expected = (a / k) * (1 - (1 - k * dt) ** n)
        assert pop.speed[0] == pytest.approx(expected, rel=1e-12)
    # Sürekli çözüm v(t) = v*(1 − e^{−kt}) ile fark O(Δt) mertebesinde küçük
    t = 90 * dt
    assert pop.speed[0] == pytest.approx((a / k) * (1 - math.exp(-k * t)), rel=0.02)


def test_terminal_velocity(cfg, make_pop):
    c = replace(cfg, max_accel=60.0, max_speed=1e9)
    pop = make_pop([[500, 350]])
    for _ in range(int(15 / cfg.dt)):
        integrate_motion(pop, np.array([60.0]), np.zeros(1), c)
    assert pop.speed[0] == pytest.approx(60.0 / cfg.drag, rel=1e-6)


def test_actuator_saturation(cfg, make_pop):
    pop = make_pop([[500, 350]], heading=[0.0])
    integrate_motion(pop, np.array([1e6]), np.array([1e6]), cfg)
    assert pop.heading[0] == pytest.approx(cfg.max_turn_rate * cfg.dt)
    assert pop.speed[0] == pytest.approx(cfg.max_accel * cfg.dt)


def test_speed_never_negative(cfg, make_pop):
    pop = make_pop([[500, 350]], speed=[1.0])
    integrate_motion(pop, np.array([-1e6]), np.zeros(1), cfg)
    assert pop.speed[0] == 0.0


def test_dead_creatures_do_not_move(cfg, make_pop):
    pop = make_pop([[100, 100], [200, 200]], speed=[30, 30])
    pop.alive[1] = False
    before = pop.pos.copy()
    integrate_motion(pop, np.full(2, 50.0), np.full(2, 1.0), cfg)
    assert not np.array_equal(pop.pos[0], before[0])
    np.testing.assert_array_equal(pop.pos[1], before[1])


# ---------------------------------------------------------------- duvarlar
@pytest.mark.parametrize(
    "pos, heading, expected",
    [
        ([2, 300], math.pi, 0.0),  # sol duvar
        ([998, 300], 0.0, math.pi),  # sağ duvar
        ([500, 2], -math.pi / 2, math.pi / 2),  # alt duvar
        ([500, 698], math.pi / 2, -math.pi / 2),  # üst duvar
        ([2, 300], math.radians(135), math.radians(45)),  # eğik geliş
        ([2, 2], math.radians(-135), math.radians(45)),  # köşe: iki yansıma
    ],
)
def test_wall_reflection(cfg, make_pop, pos, heading, expected):
    pop = make_pop([pos], heading=[heading])
    resolve_walls(pop, cfg)
    assert _same_direction(pop.heading[0], expected)
    r = pop.radius
    assert r <= pop.pos[0, 0] <= cfg.world_width - r
    assert r <= pop.pos[0, 1] <= cfg.world_height - r


def test_wall_not_reflected_when_moving_away(cfg, make_pop):
    pop = make_pop([[2, 300]], heading=[0.3])  # duvardan uzaklaşıyor
    resolve_walls(pop, cfg)
    assert pop.heading[0] == pytest.approx(0.3)
    assert pop.pos[0, 0] == pop.radius


# ---------------------------------------------------------------- çarpışma
def _max_overlap(pop):
    d = np.linalg.norm(pop.pos[:, None] - pop.pos[None], axis=-1)
    np.fill_diagonal(d, np.inf)
    return max(0.0, float((2 * pop.radius - d).max()))


def test_collision_separates_pair_and_preserves_center_of_mass(make_pop):
    pop = make_pop([[100, 100], [105, 100]])  # r = 7, örtüşme = 9
    com = pop.pos.mean(axis=0)
    resolve_creature_collisions(pop, iterations=1)
    assert np.linalg.norm(pop.pos[0] - pop.pos[1]) == pytest.approx(14.0)
    np.testing.assert_allclose(pop.pos.mean(axis=0), com)


def test_collision_coincident_points_no_nan(make_pop):
    pop = make_pop([[100, 100], [100, 100]])
    resolve_creature_collisions(pop, iterations=1)
    assert np.isfinite(pop.pos).all()
    assert np.linalg.norm(pop.pos[0] - pop.pos[1]) == pytest.approx(14.0)


def test_collision_cluster_relaxes(make_pop):
    rng = np.random.default_rng(0)
    pop = make_pop(100 + rng.uniform(0, 25, size=(10, 2)))
    com = pop.pos.mean(axis=0)
    before = _max_overlap(pop)
    resolve_creature_collisions(pop, iterations=100)
    assert _max_overlap(pop) < 0.05 * before
    np.testing.assert_allclose(pop.pos.mean(axis=0), com)


def test_collision_ignores_dead(make_pop):
    pop = make_pop([[100, 100], [105, 100]])
    pop.alive[1] = False
    before = pop.pos.copy()
    resolve_creature_collisions(pop)
    np.testing.assert_array_equal(pop.pos, before)
