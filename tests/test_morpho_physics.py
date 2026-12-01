"""V0.5: motor ve enerji muhasebesi, fizik determinizmi, zaman adımı, devrilme tespiti, doğrulamanın hızlı alt kümesi.

Tam doğrulama: scripts/v05_physics_validation.py (docs/V0.5_FIZIK_DOGRULAMA.md)."""

import math

import numpy as np
import pytest

from aether.morpho import catalog as C
from aether.morpho.body import build_robot
from aether.morpho.control import ClassicController, NeuralController
from aether.morpho.genome import REFERENCES, encode
from aether.morpho.motor import Drive, EnergyLedger
from aether.morpho.sim import Episode, SimSettings, run_episode
from aether.morpho.validation import (body, check_energy_closure, check_slip, check_static_contact, check_top_speed, flat,
                                      slope)
from aether.morpho.worlds import ENVIRONMENTS, Course, Perturb, make_course

REF = build_robot(encode(REFERENCES["conventional"]))


def test_energy_ledger_identity_random():
    rng = np.random.default_rng(0)
    dr = Drive.from_robot(REF)
    led = EnergyLedger(dr, REF.power_static)
    om = rng.normal(0, 30, (5000, 4))
    tau = np.clip(rng.normal(0, 3, (5000, 4)), -dr.tau_max, dr.tau_max)
    led.add(om, tau, 0.002, period=10)
    E = led.E
    assert abs(led.closure_error) <= 1e-9 * E["batt_motor"]
    assert E["batt_motor"] >= 0 and E["dump"] >= 0 and E["copper"] >= 0 and E["driver"] >= 0
    # vektörel tek çağrı = adım adım çağrılar
    led2 = EnergyLedger(dr, REF.power_static)
    for k in range(0, 5000, 10):
        led2.add(om[k:k + 10], tau[k:k + 10], 0.002, period=10)
    for k in E:
        assert led2.E[k] == pytest.approx(E[k], rel=1e-10, abs=1e-9)
    assert led2.theta_max == pytest.approx(led.theta_max, rel=1e-9)


def test_battery_never_gains_energy_when_generating():
    dr = Drive.from_robot(REF)
    w = np.full((100, 4), 50.0)  # yokuş aşağı hızlı dönüş, u = 0 → kısa devre freni
    tau = dr.wheel_torque(0.0, w)
    p = dr.power_terms(w, tau)
    assert np.all(tau < 0) and np.all(p["p_batt"] == 0.0) and np.all(p["p_dump"] >= 0)


def test_battery_limiter_respects_limit():
    dr = Drive.from_robot(REF)
    lim = REF.battery_max_current
    u = np.ones(4)
    assert dr.battery_current(u, np.zeros(4), REF.power_static) > lim  # sınırlayıcı gerekli
    v, s = dr.limit_duty(u, np.zeros(4), REF.power_static, lim)
    assert 0 < s < 1 and dr.battery_current(v, np.zeros(4), REF.power_static) <= lim + 1e-9


def test_thermal_first_order_step_response():
    dr = Drive.from_robot(REF)
    led = EnergyLedger(dr, 0.0)
    i = 2 * dr.i_cont  # (i/I_s)² = 4
    tau = np.full((60_000, 4), i * dr.torque_per_amp)
    led.add(np.zeros((60_000, 4)), tau, 0.002, period=10)  # 120 s
    assert led.theta_max == pytest.approx(4 * (1 - math.exp(-120 / C.MOTOR_THERMAL_TAU)), rel=1e-6)


def test_episode_is_bitwise_deterministic():
    c = make_course("rough", 11)
    ctl = NeuralController(NeuralController.init_params(np.random.default_rng(5)))
    a = run_episode(REF, ctl, c, settings=SimSettings(record=True))
    b = run_episode(REF, ctl, c, settings=SimSettings(record=True))
    assert np.array_equal(a["trace"]["qpos"], b["trace"]["qpos"])
    assert a["energy_J"] == b["energy_J"] and a["time"] == b["time"]


def test_timestep_energy_convergence():
    """Seçilen Δt = 2 ms ile 1 ms arasında 20° yokuşta batarya enerjisi %1 içinde (protokol #9)."""
    from aether.morpho.validation import PLAN_SLOPE, maneuver
    p2, e2 = maneuver(REF, slope(20.0, mu=1.0), 0.002, PLAN_SLOPE)
    p1, e1 = maneuver(REF, slope(20.0, mu=1.0), 0.001, PLAN_SLOPE)
    assert abs(e2 - e1) / e1 < 0.01 and np.linalg.norm(p2 - p1) < 0.02


def test_tip_detection_on_steep_slope():
    tall = body("V-tall")
    an = tall.static_tip_angles()["left"]  # ≈ 40°
    hold = lambda th: Episode(tall, lambda o: np.zeros(2), Course("slope", 0, friction=1.5, sensor_noise=0.0,  # noqa: E731
                                                                     start_yaw=-math.pi / 2, goal=(100.0, 0.0), slope_deg=th, t_max=3.0),
                              settings=SimSettings(stuck_stop=False)).run()
    assert hold(an + 5)["tipped"] is True
    assert hold(an - 5)["tipped"] is False


def test_static_infeasible_not_simulated_and_failure_separate():
    from aether.morpho.optim import evaluate
    bad = encode({**REFERENCES["conventional"], "track": REFERENCES["conventional"]["chassis_width"]})
    r = evaluate("body", bad, None, ENVIRONMENTS["A"].train(1, 2))
    assert r["cost"] == 0 and r["cv"] > 0 and not r["feasible_static"]
    ok = evaluate("body", encode(REFERENCES["conventional"]), None, ENVIRONMENTS["A"].train(1, 2))
    assert ok["cost"] == 2 and ok["cv"] == 0


def test_failed_episode_energy_extrapolated():
    c = make_course("flat", 3)
    r = run_episode(REF, lambda o: np.array([0.3, -0.3]), c)  # yerinde dönen robot: takılır
    assert not r["success"] and r["stuck"]
    assert r["energy_J_tmax"] > r["energy_J"]  # erken bitiş enerji avantajı vermez
    assert r["J_per_m"] == pytest.approx(r["energy_J_tmax"] / max(r["progress"], 0.05))


def test_perturbations_change_model():
    c = make_course("flat", 4)
    ctl = ClassicController(REF.genes["sensor_fov"])
    base = run_episode(REF, ctl, c)
    heavy = run_episode(REF, ctl, c, Perturb(mass_scale=1.2))
    assert heavy["energy_J"] != base["energy_J"]


@pytest.mark.parametrize("check,args", [(check_top_speed, ("V-ref",)), (check_energy_closure, ("V-ref",)),
                                        (check_static_contact, ("V-ref",)), (check_slip, ("V-ref", 0.6))])
def test_validation_subset(check, args):
    r = check(*args)
    assert r["pass"], r


def test_flat_course_helpers():
    assert flat().kind == "flat" and slope(10).slope_deg == 10


# ------------------------------------------------- pilottan sonra eklenenler (V0.5_TEKNIK_KARAR Ek A)
def test_corridor_progress_along_route_and_blocked_body():
    from aether.morpho.genome import REFERENCES
    c = ENVIRONMENTS["D"].evaluation(20)[0]
    r = run_episode(REF, ClassicController(REF.genes["sensor_fov"]), c)
    assert r["route_len"] is not None and r["route_len"] > r["d0"]  # kırık yol, kuş uçuşundan uzun
    if r["success"]:
        assert r["progress"] == pytest.approx(r["route_len"]) and r["shortfall"] == 0.0
    wide = build_robot(encode({**REFERENCES["farmerbot_like"], "track": 1.10, "wheel_width": 0.15}))
    assert wide.outer_width > c.corridor_width
    e = Episode(wide, ClassicController(120), c)
    assert e.blocked and e.done and e.k == 0  # fizik hiç koşmadı
    rb = e.result()
    assert rb["blocked"] and not rb["success"] and rb["shortfall"] == 1.0 and rb["anomaly"] == ""
    assert rb["violation"] == 0.0  # sığmamak kısıt ihlali değil, görev başarısızlığı
    assert rb["energy_J_tmax"] == pytest.approx(wide.power_static * c.t_max)


def test_battery_current_criterion_continuous_and_pulse():
    dr = Drive.from_robot(REF)
    lim = REF.battery_max_current
    # 1 s boyunca sürekli sınırın 1,3 katı → ihlal; 20 ms'lik 1,8 katlık tepe tek başına → ihlal değil
    def ledger_with(profile):
        led = EnergyLedger(dr, 0.0)
        for amps, n_periods in profile:
            # tek tekerlekte motor: P_bat = V·I_b ⇒ τ ve ω'yu bu gücü verecek şekilde seç (ω = 0: P = i²R/η_s)
            i = math.sqrt(amps * dr.V * dr.eta_driver / dr.R)
            tau = np.zeros((10 * n_periods, 4))
            tau[:, 0] = i * dr.torque_per_amp
            led.add(np.zeros_like(tau), tau, 0.002, period=10)
        return led
    led = ledger_with([(1.3 * lim, 60)])
    assert led.batt_current_max_1s() == pytest.approx(1.3 * lim, rel=1e-9)
    led2 = ledger_with([(0.5 * lim, 40), (1.8 * lim, 1), (0.5 * lim, 40)])
    assert led2.batt_current_max_avg == pytest.approx(1.8 * lim, rel=1e-9)
    assert led2.batt_current_max_1s() < 1.1 * lim and led2.batt_current_max_avg < 2.0 * lim


def test_speed_limit_violation_recorded():
    from aether.morpho.genome import REFERENCES
    fast = build_robot(encode({**REFERENCES["conventional"], "gear_ratio": 8.0}))
    r = run_episode(fast, lambda o: np.array([1.0, 1.0]), make_course("flat", 2))
    assert r["v_max"] > 2.5 and r["violations"]["hız sınırı"] > 0 and r["violation"] > 0


def test_selection_key_prefers_closest_when_no_success():
    from aether.morpho.optim import Cand, select_best
    a = Cand(0, np.zeros(15), None, F=np.array([0.9, 1.0, 1.0]), cv=0.0, cost=3, m={"n_success": 0})
    b = Cand(1, np.zeros(15), None, F=np.array([0.5, 1.0, 2.0]), cv=0.0, cost=3, m={"n_success": 0})
    c = Cand(2, np.zeros(15), None, F=np.array([0.0, 0.3, 3.0]), cv=0.5, cost=3, m={"n_success": 3})  # ihlalli: seçilmez
    assert select_best([a, b, c]).id == 1
