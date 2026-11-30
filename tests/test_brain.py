from dataclasses import replace

import numpy as np
import pytest

from aether.brain import RuleBrain
from aether.sensors import Perception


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


def test_seek_is_proportional_control(cfg, make_pop):
    brain = RuleBrain(2, cfg, np.random.default_rng(0))
    per = _perception(2, food_seen=[True, True], food_dist=[50, 50], food_angle=[0.3, -0.3])
    thrust, turn = brain.decide(per, make_pop([[0, 0], [0, 0]]))
    np.testing.assert_allclose(turn, [cfg.seek_gain * 0.3, -cfg.seek_gain * 0.3])
    np.testing.assert_allclose(thrust, cfg.max_accel * np.cos(0.3))


def test_arrival_no_thrust_when_food_beside(cfg, make_pop):
    brain = RuleBrain(1, cfg, np.random.default_rng(0))
    per = _perception(1, food_seen=[True], food_dist=[20], food_angle=[np.pi / 2])
    thrust, _ = brain.decide(per, make_pop([[0, 0]]))
    assert thrust[0] == pytest.approx(0.0, abs=1e-9)


def test_avoidance_turns_away(cfg, make_pop):
    pop = make_pop([[0, 0]])
    base = RuleBrain(1, cfg, np.random.default_rng(5)).decide(_perception(1), pop)[1][0]
    per = _perception(1, neighbor_seen=[True], neighbor_dist=[10.0], neighbor_angle=[0.2])  # solda
    turn = RuleBrain(1, cfg, np.random.default_rng(5)).decide(per, pop)[1][0]
    expected_shift = -cfg.avoid_gain * (1 - 10.0 / cfg.avoid_distance)  # sağa dön
    assert turn - base == pytest.approx(expected_shift)


def test_wander_ou_statistics(cfg, make_pop):
    """OU sürecinin ayrık (Euler–Maruyama) durağan varyansı ve otokorelasyonu.

    ω_{n+1} = ρ ω_n + σ√Δt ξ,  ρ = 1 − Δt/τ
      Var∞ = σ²Δt / (1 − ρ²) = σ²τ / (2 − Δt/τ)   (≈ σ²τ/2)
      corr(ω_n, ω_{n+m}) = ρ^m                     (≈ e^{−mΔt/τ})
    """
    n = 5000
    c = replace(cfg, wander_sigma=1.5, wander_tau=1.0)
    brain = RuleBrain(n, c, np.random.default_rng(123))
    pop = make_pop(np.zeros((n, 2)))
    per = _perception(n)
    for _ in range(400):  # ≈13τ: durağanlığa ulaş
        brain.decide(per, pop)
    w0 = brain.wander.copy()
    m = 30
    for _ in range(m):
        brain.decide(per, pop)

    dt, tau, sigma = c.dt, c.wander_tau, c.wander_sigma
    rho = 1 - dt / tau
    var_theory = sigma**2 * tau / (2 - dt / tau)
    assert w0.var() == pytest.approx(var_theory, rel=0.08)
    corr = np.corrcoef(w0, brain.wander)[0, 1]
    assert corr == pytest.approx(rho**m, abs=0.04)
