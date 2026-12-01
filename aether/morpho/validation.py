"""Fizik doğrulaması: MuJoCo ölçümleri ↔ bağımsız analitik çözümler.

Protokol ve toleranslar ölçümden önce yazıldı: docs/V0.5_FIZIK_DOGRULAMA.md, Bölüm A.
Her kontrol {"measured", "analytic", "tolerance", "pass", ...} döndürür.
"""

from __future__ import annotations

import math
import re
from dataclasses import replace

import mujoco
import numpy as np
from scipy.optimize import fsolve

from aether.morpho import catalog as C
from aether.morpho.body import WHEELS, Robot, build_robot
from aether.morpho.genome import REFERENCES
from aether.morpho.mjcf import PHYS_DT, compile_scene, scene_xml
from aether.morpho.motor import Drive, EnergyLedger
from aether.morpho.worlds import Course

# ------------------------------------------------------------ doğrulama gövdeleri
_BASE = dict(REFERENCES["conventional"])
BODIES = {
    "V-ref": dict(_BASE),
    "V-farm": dict(REFERENCES["farmerbot_like"]),
    "V-small": {**_BASE, "chassis_length": 0.40, "chassis_width": 0.30, "wheelbase": 0.25, "track": 0.38,
                "wheel_diameter": 0.12, "wheel_width": 0.03, "motor": 0, "gear_ratio": 20.0, "battery_wh": 60.0,
                "sensor_height": 0.05, "sensor_range": 2.0, "sensor_fov": 90.0},
    "V-tall": {**_BASE, "chassis_length": 0.50, "chassis_width": 0.30, "wheelbase": 0.45, "track": 0.36,
               "wheel_diameter": 0.44, "wheel_width": 0.03, "motor": 1, "gear_ratio": 6.5, "battery_wh": 200.0,
               "sensor_height": 0.40},
    "V-pitch": {**_BASE, "chassis_length": 0.50, "chassis_width": 0.40, "wheelbase": 0.40, "track": 0.52,
                "wheel_diameter": 0.36, "wheel_width": 0.05, "motor": 1, "gear_ratio": 10.0, "battery_wh": 100.0,
                "battery_x": 1.0, "sensor_height": 0.40},
    "V-short": {**_BASE, "chassis_length": 0.30, "chassis_width": 0.40, "wheelbase": 0.13, "track": 0.50,
                "wheel_diameter": 0.12, "wheel_width": 0.05, "motor": 1, "gear_ratio": 10.0, "battery_wh": 100.0,
                "battery_x": 1.0, "electronics_x": 0.0, "sensor_height": 0.40},
}


def body(name: str) -> Robot:
    r = build_robot(BODIES[name])
    if not r.feasible:
        raise ValueError(f"{name} uygulanabilir değil: {[k for k, v in r.violations.items() if v > 0]}")
    return r


# ----------------------------------------------------------------- yardımcılar
def flat(mu: float = 0.8, yaw: float = 0.0) -> Course:
    return Course("flat", 0, friction=mu, sensor_noise=0.0, start_yaw=yaw, goal=(1e3, 0.0), t_max=1e9)


def slope(theta: float, mu: float = 0.8, yaw: float = 0.0) -> Course:
    return Course("slope", 0, friction=mu, sensor_noise=0.0, start_yaw=yaw, goal=(1e3, 0.0), slope_deg=theta, t_max=1e9)


class Rig:
    """Doğrulama düzeneği: model + veri + sabit görev oranları; enerji defteri isteğe bağlı."""

    def __init__(self, robot: Robot, course: Course, dt: float = PHYS_DT, lock_wheels: bool = False):
        self.robot, self.course, self.dt = robot, course, dt
        self.locked = lock_wheels
        if lock_wheels:  # tekerlekler RİJİT (eklem ve aktüatör yok): eklem sürtünmesiyle kilit yumuşak kısıttır, sızar
            x = scene_xml(robot, course, dt=dt)
            x = re.sub(r'<joint name="j_\w+"[^>]*/>', "", x)
            x = re.sub(r"<actuator>.*</actuator>", "<actuator/>", x)
            self.m = mujoco.MjModel.from_xml_string(x)
        else:
            self.m = compile_scene(robot, course, dt=dt)
        self.d = mujoco.MjData(self.m)
        mujoco.mj_forward(self.m, self.d)
        self.ch = self.m.body("chassis").id
        self.w0 = self.m.joint("j_fl").dofadr[0] if not lock_wheels else 0
        self.drive = Drive.from_robot(robot)
        self.ledger = EnergyLedger(self.drive, robot.power_static)

    def run(self, u, seconds: float, record_every: int = 0):
        u = np.asarray(u, float)
        if not self.locked:
            self.d.ctrl[:4] = (u[0], u[1], u[0], u[1]) if u.size == 2 else u
        n = round(seconds / self.dt)
        rec = []
        om = np.empty((1, 4))
        tau = np.empty((1, 4))
        for k in range(n):
            if not self.locked:
                om[0] = self.d.qvel[self.w0:self.w0 + 4]
            mujoco.mj_step(self.m, self.d)
            if not self.locked:
                tau[0] = self.d.actuator_force[:4]
                self.ledger.add(om, tau, self.dt)
            if record_every and k % record_every == 0:
                rec.append((self.d.time, self.speed(), self.d.xpos[self.ch].copy(), self.yaw_rate(), self.tilt()))
        return rec

    def speed(self) -> float:
        R = self.d.xmat[self.ch].reshape(3, 3)
        return float((R.T @ self.d.qvel[0:3])[0])

    def yaw_rate(self) -> float:
        return float(self.d.qvel[5])

    def tilt(self) -> float:
        R = self.d.xmat[self.ch].reshape(3, 3)
        n = self.course.normal()
        return math.degrees(math.acos(max(-1.0, min(1.0, float(R[:, 2] @ n)))))


def _res(name, measured, analytic, tol, ok, **kw):
    return {"check": name, "measured": measured, "analytic": analytic, "tolerance": tol, "pass": bool(ok), **kw}


# ------------------------------------------------------------- 1: en büyük hız
def analytic_top_speed(robot: Robot, u: float = 1.0) -> float:
    dr = Drive.from_robot(robot)
    f = robot.friction_torque * robot.gear_eff
    load = C.ROLLING_RESISTANCE_LEN * robot.mass * C.G / 4 + f
    w = (dr.gain * u - load) / (C.BEARING_DAMPING - dr.bias)
    return w * robot.r


def check_top_speed(name: str) -> dict:
    rb = body(name)
    rig = Rig(rb, flat())
    rig.run((1, 1), 8.0)
    v = np.mean([x[1] for x in rig.run((1, 1), 1.0, record_every=10)])
    va = analytic_top_speed(rb)
    err = abs(v - va) / va
    return _res(f"1 en büyük hız ({name})", v, va, 0.02, err <= 0.02, rel_err=err)


# ------------------------------------------------------------- 2: ivmelenme
def longitudinal_ode(robot: Robot, u: float, mu: float, theta: float = 0.0, t_end: float = 2.0, h: float = 1e-3,
                     tau_const: float | None = None):
    """Düz çizgide boyuna dinamik (yokuş yukarı x), duruştan: 4 tekerlek hızı + gövde hızı.

        J·ωᵢ' = τᵢ − r·Fᵢ − b·ωᵢ − fᵢ·sgn ωᵢ
        m·v'  = Σ Fᵢ − m·g·sin θ
        Fᵢ    = μ·Nᵢ·tanh((ωᵢ r − v)/v_ε)                    (düzenlenmiş Coulomb, v_ε = 1 mm/s)
        N_ön  = [m g cos θ (L/2 + c_x) − h·ΣF] / L,  N_arka = m g cos θ − N_ön   (yük aktarımı)
    τᵢ = motor torku (akım sınırlı) ya da tau_const. fᵢ = iç sürtünme + μ_r·N_statik·cos θ (MJCF ile aynı).
    Sert olduğu için Radau ile çözülür."""
    from scipy.integrate import solve_ivp
    dr = Drive.from_robot(robot)
    m, c, _ = robot.mass_props()
    r, wb = robot.r, robot.wheelbase
    th = math.radians(theta)
    W = m * C.G * math.cos(th)
    hc = r + c[2]
    A = W * (wb / 2 + c[0]) / wb
    k = hc / wb
    J = 0.5 * robot.wheel_mass * r * r + robot.armature
    f = robot.friction_torque * robot.gear_eff + C.ROLLING_RESISTANCE_LEN * robot.wheel_static_loads() * math.cos(th)
    ve, we = 1e-3, 1e-3

    def rhs(_, z):
        w, v = z[:4], z[4]
        t = mu * np.tanh((w * r - v) / ve)
        Tf, Tr = (t[0] + t[1]) / 2, (t[2] + t[3]) / 2
        Nf = min(max((A - k * Tr * W) / (1 + k * (Tf - Tr)), 0.0), W)
        N = np.array([Nf, Nf, W - Nf, W - Nf]) / 2
        F = t * N
        tau = np.full(4, tau_const) if tau_const is not None else np.clip(dr.gain * u + dr.bias * w, -dr.tau_max, dr.tau_max)
        dw = (tau - r * F - C.BEARING_DAMPING * w - f * np.tanh(w / we)) / J
        return np.r_[dw, (F.sum() - m * C.G * math.sin(th)) / m]

    ts = np.arange(0.0, t_end + h / 2, h)
    sol = solve_ivp(rhs, (0.0, t_end), np.zeros(5), method="Radau", t_eval=ts, rtol=1e-8, atol=1e-10)
    return sol.t, sol.y[4]


def analytic_accel_curve(robot: Robot, t_end: float = 2.0, u: float = 1.0, mu: float = 0.8, h: float = 1e-3):
    return longitudinal_ode(robot, u, mu, 0.0, t_end, h)


def check_acceleration(name: str, mu: float = 0.8) -> dict:
    rb = body(name)
    rig = Rig(rb, flat(mu))
    rig.run((0, 0), 0.5)  # yere otur (başlangıç 2 mm yukarıdan; protokol değişikliği, Bölüm C)
    t0 = rig.d.time
    # batarya akım sınırlayıcı doğrulamada devre dışı (ayrı birim testi var): sabit u
    rec = rig.run((1, 1), 2.0, record_every=5)
    ts = np.array([x[0] for x in rec]) - t0
    vs = np.array([x[1] for x in rec])
    ta, va = analytic_accel_curve(rb, mu=mu)
    vi = np.interp(ts, ta, va)
    vstar = analytic_top_speed(rb)
    err = float(np.max(np.abs(vs - vi)) / vstar)
    return _res(f"2 ivmelenme ({name}, μ={mu})", float(vs[-1]), float(va[-1]), 0.03, err <= 0.03, max_err_frac=err,
                t90_measured=float(ts[np.argmax(vs >= 0.9 * vs[-1])]), t90_analytic=float(ta[np.argmax(va >= 0.9 * va[-1])]))


# -------------------------------------------------- 3: kızaklı dönüş (yarı-statik)
def skid_steady_state(robot: Robot, uL: float, uR: float, mu: float) -> dict:
    """Yarı-statik Coulomb modeli: 7 bilinmeyen (v_x, v_y, ω_z, ω_fl, ω_fr, ω_rl, ω_rr); tekerlek başına iki temas."""
    dr = Drive.from_robot(robot)
    m, c, _ = robot.mass_props()
    r = robot.r
    g = C.G
    wb, tr = robot.wheelbase, robot.track
    hw = robot.wheel_width / 2
    # her tekerlekte iki temas (silindir kenarları, y ± w/2), yük yarı yarıya — MuJoCo'nun silindir–düzlem teması gibi
    xs = np.repeat([sx * wb / 2 for _, sx, _ in WHEELS], 2)
    ys = np.array([sy * tr / 2 + e for _, _, sy in WHEELS for e in (-hw, hw)])
    N4 = robot.wheel_static_loads()
    N = np.repeat(N4, 2) / 2
    u = np.array([uL, uR, uL, uR])
    f = robot.friction_torque * robot.gear_eff + C.ROLLING_RESISTANCE_LEN * N4
    eps = 1e-6

    def F(z):
        vx, vy, wz = z[:3]
        w = z[3:]
        wc = np.repeat(w, 2)
        sx = vx - wz * ys - wc * r
        sy = vy + wz * xs
        ns = np.sqrt(sx * sx + sy * sy) + eps
        Fx = -mu * N * sx / ns
        Fy = -mu * N * sy / ns
        tau = np.clip(dr.gain * u + dr.bias * w, -dr.tau_max, dr.tau_max)
        sgn = np.tanh(w / 1e-3)
        wheel = tau - r * Fx.reshape(4, 2).sum(1) - C.BEARING_DAMPING * w - f * sgn
        e1 = Fx.sum() + m * wz * (vy + wz * c[0])
        e2 = Fy.sum() - m * wz * (vx - wz * c[1])
        e3 = np.sum((xs - c[0]) * Fy - (ys - c[1]) * Fx)
        return np.r_[e1, e2, e3, wheel]

    w0 = dr.gain / (C.BEARING_DAMPING - dr.bias)
    wl, wr = uL * w0, uR * w0
    z0 = np.r_[r * (wl + wr) / 2, 0.0, 0.5 * r * (wr - wl) / tr, wl, wr, wl, wr]
    z, info, ier, msg = fsolve(F, z0, full_output=True, xtol=1e-12)
    resid = float(np.max(np.abs(F(z))))
    vx, vy, wz = z[:3]
    return {"vx": vx, "vy": vy, "wz": wz, "omega": z[3:].tolist(), "radius": math.hypot(vx, vy) / abs(wz) if abs(wz) > 1e-9 else math.inf,
            "converged": ier == 1 and resid < 1e-6, "residual": resid}


def skid_dynamic(robot: Robot, uL: float, uR: float, mu: float, t_end: float = 6.0, avg: float = 2.0) -> dict:
    """MuJoCo'dan BAĞIMSIZ zaman alanı modeli: düzlemsel rijit gövde (v_x, v_y, ω_z) + 4 tekerlek hızı,
    tekerlek başına iki temas (y ± w/2), statik yükler, düzenlenmiş Coulomb (v_ε = 1 mm/s), DC motor.

        m(v̇_x − ω_z v_y) = ΣF_x,   m(v̇_y + ω_z v_x) = ΣF_y,   I_z ω̇_z = Σ (x F_y − y F_x)
        J ω̇ᵢ = τᵢ(ωᵢ) − r·F_x,i − b·ωᵢ − fᵢ·sgn ωᵢ
    Kütle merkezi orijinde varsayılır (doğrulama gövdelerinde |c_x|, |c_y| < 1 cm). Radau, son `avg` s ortalaması."""
    from scipy.integrate import solve_ivp
    dr = Drive.from_robot(robot)
    m, c, I = robot.mass_props()
    Iz = I[2, 2] + 4 * robot.wheel_mass * 0.0  # tekerlek kütleleri bileşik ataletin içinde
    r = robot.r
    wb, tr, hw = robot.wheelbase, robot.track, robot.wheel_width / 2
    xs = np.repeat([sx * wb / 2 for _, sx, _ in WHEELS], 2) - c[0]
    ys = np.array([sy * tr / 2 + e for _, _, sy in WHEELS for e in (-hw, hw)]) - c[1]
    N4 = robot.wheel_static_loads()
    N = np.repeat(N4, 2) / 2
    J = 0.5 * robot.wheel_mass * r * r + robot.armature
    f = robot.friction_torque * robot.gear_eff + C.ROLLING_RESISTANCE_LEN * N4
    u = np.array([uL, uR, uL, uR])
    ve = 1e-3

    def rhs(_, z):
        vx, vy, wz = z[:3]
        w = z[3:]
        wc = np.repeat(w, 2)
        sx = vx - wz * ys - wc * r
        sy = vy + wz * xs
        ns = np.sqrt(sx * sx + sy * sy)
        g = mu * N * np.tanh(ns / ve) / np.maximum(ns, 1e-12)
        Fx, Fy = -g * sx, -g * sy
        tau = np.clip(dr.gain * u + dr.bias * w, -dr.tau_max, dr.tau_max)
        dw = (tau - r * Fx.reshape(4, 2).sum(1) - C.BEARING_DAMPING * w - f * np.tanh(w / 1e-3)) / J
        return np.r_[Fx.sum() / m + wz * vy, Fy.sum() / m - wz * vx, np.sum(xs * Fy - ys * Fx) / Iz, dw]

    ts = np.linspace(t_end - avg, t_end, 201)
    sol = solve_ivp(rhs, (0.0, t_end), np.zeros(7), method="Radau", t_eval=ts, rtol=1e-7, atol=1e-9)
    vx, vy, wz = sol.y[0].mean(), sol.y[1].mean(), sol.y[2].mean()
    return {"vx": float(vx), "vy": float(vy), "wz": float(wz), "omega": sol.y[3:].mean(1).tolist(),
            "radius": math.hypot(vx, vy) / abs(wz) if abs(wz) > 1e-9 else math.inf, "ok": bool(sol.success)}


def check_turn_dynamic(name: str, uL: float, uR: float, mu: float = 0.8) -> dict:
    """3e (sonradan eklenen): MuJoCo ↔ bağımsız zaman alanı Coulomb modeli (skid_dynamic). Tolerans 3a/3b ile aynı (%10)."""
    rb = body(name)
    rig = Rig(rb, flat(mu))
    rig.run((uL, uR), 6.0)
    rec = rig.run((uL, uR), 2.0, record_every=10)
    wz = float(np.mean([x[3] for x in rec]))
    dy = skid_dynamic(rb, uL, uR, mu)
    qs = skid_steady_state(rb, uL, uR, mu)
    err = abs(wz - dy["wz"]) / abs(dy["wz"])
    return _res(f"3e dönüş: zaman alanı Coulomb modeli ({name}, u={uL}/{uR}, μ={mu})", wz, dy["wz"], 0.10, err <= 0.10 and dy["ok"],
                rel_err=err, quasi_static_wz=qs["wz"], dynamic_wheels=dy["omega"], post_hoc=True)


def kinematic_radius(robot: Robot, uL: float, uR: float) -> float:
    if abs(uR - uL) < 1e-12:
        return math.inf
    return abs(robot.track / 2 * (uR + uL) / (uR - uL))


def check_turn(name: str, uL: float, uR: float, mu: float = 0.8) -> dict:
    rb = body(name)
    rig = Rig(rb, flat(mu))
    rig.run((uL, uR), 6.0)
    rec = rig.run((uL, uR), 2.0, record_every=10)
    wz = float(np.mean([x[3] for x in rec]))
    v = rig.d.qvel[0:3]
    sp = float(np.mean([np.linalg.norm(np.diff([x[2] for x in rec], axis=0), axis=1).sum() / 2.0]))
    an = skid_steady_state(rb, uL, uR, mu)
    if abs(uL + uR) < 1e-12:  # yerinde dönüş: sapma hızı karşılaştırılır
        err = abs(wz - an["wz"]) / abs(an["wz"])
        return _res(f"3a yerinde dönüş ({name}, μ={mu})", wz, an["wz"], 0.10, err <= 0.10 and an["converged"], rel_err=err,
                    model_converged=an["converged"])
    R = sp / abs(wz) if abs(wz) > 1e-9 else math.inf
    err = abs(R - an["radius"]) / an["radius"]
    return _res(f"3b dönüş yarıçapı ({name}, u={uL}/{uR}, μ={mu})", R, an["radius"], 0.10, err <= 0.10 and an["converged"],
                rel_err=err, yaw_rate=wz, yaw_rate_model=an["wz"], kinematic_radius=kinematic_radius(rb, uL, uR),
                icr_expansion=R / kinematic_radius(rb, uL, uR) if uR != uL else None, model_converged=an["converged"],
                speed=float(np.linalg.norm(v[:2])))


def check_friction_law(name: str, mu: float = 0.8, v0: float = 2.0, angle_deg: float = 30.0) -> dict:
    """3c (sonradan eklenen tanı): rijit tekerlekli gövde, gövde eksenine 30° açıyla v0 hızla kayar.
    Coulomb: durma mesafesi v0²/(2μg), hız yönü sabit. Kısa pencereli ivme, dikey mikro-zıplama yüzünden
    gürültülü olduğu için bütün kayma boyunca ölçülür."""
    rb = body(name)
    rig = Rig(rb, flat(mu), lock_wheels=True)
    rig.run((0, 0), 0.5)
    a = math.radians(angle_deg)
    p0 = rig.d.xpos[rig.ch].copy()
    rig.d.qvel[0:2] = (v0 * math.cos(a), v0 * math.sin(a))
    rig.d.qvel[2:6] = 0.0
    t0 = rig.d.time
    while np.linalg.norm(rig.d.qvel[0:2]) > 1e-3 and rig.d.time - t0 < 3.0:
        mujoco.mj_step(rig.m, rig.d)
    dp = rig.d.xpos[rig.ch] - p0
    s_meas = float(np.linalg.norm(dp[:2]))
    s_an = v0 * v0 / (2 * mu * C.G)
    dturn = math.degrees(abs(math.atan2(dp[1], dp[0]) - a))
    err = abs(s_meas - s_an) / s_an
    return _res(f"3c Coulomb sürtünme yasası (kayan gövde, {name}, μ={mu})", {"stop_dist": s_meas, "dir_change_deg": dturn},
                {"stop_dist": s_an, "dir_change_deg": 0.0}, {"dist_rel": 0.02, "dir_deg": 1.0}, err <= 0.02 and dturn <= 1.0,
                rel_err=err, post_hoc=True)


def check_turn_design_spread(n: int = 16, seed: int = 7) -> dict:
    """3d (sonradan eklenen tanı): yerinde dönüş sapma hızı oranı sim/model rastgele uygulanabilir gövdelerde.
    Oran gövdeden bağımsıza yakınsa sınırlama tasarım sıralamasını az bozar."""
    from aether.morpho.genome import random_genes
    rng = np.random.default_rng(seed)
    ratios = []
    while len(ratios) < n:
        rb = build_robot(random_genes(rng))
        if not rb.feasible:
            continue
        an = skid_steady_state(rb, 1.0, -1.0, 0.8)
        if not an["converged"] or abs(an["wz"]) < 1e-3:
            continue
        rig = Rig(rb, flat(0.8))
        rig.run((1, -1), 4.0)
        rec = rig.run((1, -1), 1.0, record_every=10)
        wz = float(np.mean([x[3] for x in rec]))
        ratios.append(wz / an["wz"])
    ratios = np.array(ratios)
    return _res("3d dönüş farkının tasarıma bağımlılığı (sim/model, yerinde dönüş)",
                {"mean": float(ratios.mean()), "sd": float(ratios.std(ddof=1)), "min": float(ratios.min()),
                 "max": float(ratios.max())}, 1.0, "tanı", True, ratios=ratios.tolist(), post_hoc=True, diagnostic=True)


# ---------------------------------------------------------------- 4: eğim torku
def check_slope_torque(name: str, theta: float) -> dict:
    rb = body(name)
    dr = Drive.from_robot(rb)
    m = rb.mass
    th = math.radians(theta)
    tau_req = m * C.G * rb.r * math.sin(th) / 4
    N = rb.wheel_static_loads() * math.cos(th)
    f_w = rb.friction_torque * rb.gear_eff + C.ROLLING_RESISTANCE_LEN * N  # tekerlek başına statik direnç
    tau_test = tau_req + 0.2 * tau_req + 2 * float(f_w.mean())  # protokol değişikliği (Bölüm C): payı dirençlerin üstünde
    if tau_test > dr.tau_max:
        return _res(f"4 eğim torku ({name}, {theta:g}°)", None, tau_req, None, False, note="τ_test > τ_max")
    u_hold = tau_req / dr.gain
    rig = Rig(rb, slope(theta, mu=1.2))
    rig.run((0, 0), 0.0)
    rig.d.ctrl[:4] = u_hold
    rig.run(np.full(4, u_hold), 0.3)  # temas otursun
    p0 = rig.d.xpos[rig.ch].copy()
    rig.run(np.full(4, u_hold), 2.0)
    drift = float(np.linalg.norm(rig.d.xpos[rig.ch] - p0)) / 2.0
    hold_ok = drift <= 0.02
    # (b) 1,2·τ_gerekli: ilk 50 ms ortalama ivme (yokuş yukarı)
    rig2 = Rig(rb, slope(theta, mu=1.2))
    rig2.run(np.full(4, u_hold), 0.3)
    v0 = rig2.speed()
    T = 0.5
    rig2.run(np.full(4, tau_test / dr.gain), T)
    a_meas = (rig2.speed() - v0) / T
    # analitik: boyuna ODE (motor torku u = τ_test/gain ile, zıt EMK ve yük aktarımı dahil), 0,5 s ortalama ivme
    ta, va = longitudinal_ode(rb, tau_test / dr.gain, 1.2, theta, T)
    a_an = float(va[-1]) / T
    err = abs(a_meas - a_an) / abs(a_an)
    return _res(f"4 eğim torku ({name}, {theta:g}°)", {"drift_m_s": drift, "accel": a_meas}, {"tau_req": tau_req, "accel": a_an},
                {"drift": 0.02, "accel_rel": 0.10}, hold_ok and err <= 0.10, accel_rel_err=err, u_hold=u_hold, tau_test=tau_test,
                window_s=T)


# -------------------------------------------------------------- 5: devrilme
def tips(robot: Robot, theta: float, yaw: float, seconds: float = 3.0, mu: float = 1.5) -> bool:
    rig = Rig(robot, slope(theta, mu=mu, yaw=yaw), lock_wheels=True)
    for _ in range(int(seconds / 0.1)):
        rig.run((0, 0), 0.1)
        if rig.tilt() > 30.0:
            return True
    return False


def bisect_angle(pred, lo: float, hi: float, tol: float = 0.25) -> float:
    """pred(lo) yanlış, pred(hi) doğru varsayımıyla en küçük doğru açı."""
    if pred(lo) or not pred(hi):
        return math.nan
    while hi - lo > tol:
        mid = 0.5 * (lo + hi)
        if pred(mid):
            hi = mid
        else:
            lo = mid
    return 0.5 * (lo + hi)


def check_tipping(name: str, direction: str, mu: float = 1.5, lower_bound_only: bool = False) -> dict:
    """lower_bound_only: şasi burnu tekerlekten önce zemine değiyorsa formül yalnız ALT SINIRDIR (bilgi amaçlı)."""
    rb = body(name)
    an = rb.static_tip_angles()[direction]
    yaw = {"left": -math.pi / 2, "right": math.pi / 2, "forward": math.pi, "backward": 0.0}[direction]
    lim = math.degrees(math.atan(mu)) - 1.0
    meas = bisect_angle(lambda th: tips(rb, th, yaw, mu=mu), max(1.0, an - 15), min(lim, an + 15))
    if lower_bound_only:
        ok = math.isfinite(meas) and meas >= an - 1.5
        return _res(f"5 statik devrilme ({name}, {direction}; formül alt sınır)", meas, an, "≥ analitik − 1,5°", ok, err_deg=meas - an)
    ok = math.isfinite(meas) and abs(meas - an) <= 1.5
    return _res(f"5 statik devrilme ({name}, {direction})", meas, an, 1.5, ok, err_deg=meas - an)


# ---------------------------------------------------------------- 6: kayma
def slides(robot: Robot, theta: float, mu: float, seconds: float = 2.0) -> bool:
    rig = Rig(robot, slope(theta, mu=mu, yaw=0.0), lock_wheels=True)
    rig.run((0, 0), 0.5)
    p0 = rig.d.xpos[rig.ch].copy()
    rig.run((0, 0), seconds)
    return float(np.linalg.norm(rig.d.xpos[rig.ch] - p0)) / seconds > 0.01


def check_slip(name: str, mu: float) -> dict:
    rb = body(name)
    an = math.degrees(math.atan(mu))
    meas = bisect_angle(lambda th: slides(rb, th, mu), an - 10, an + 10)
    ok = math.isfinite(meas) and abs(meas - an) <= 1.5
    return _res(f"6 kayma başlangıcı ({name}, μ={mu})", meas, an, 1.5, ok, err_deg=meas - an)


# ---------------------------------------------------------------- 7: enerji
def check_energy_closure(name: str) -> dict:
    rb = body(name)
    rig = Rig(rb, flat())
    for u in ((1, 1), (1, -0.5), (-0.8, 0.3), (0, 0), (0.6, 0.6)):
        rig.run(u, 1.0)
    led = rig.ledger
    rel = abs(led.closure_error) / max(led.E["batt_motor"], 1e-12)
    return _res(f"7a enerji defteri kapanışı ({name})", rel, 0.0, 1e-9, rel <= 1e-9, E=dict(led.E))


def steady_power_analytic(robot: Robot, u: float, theta: float = 0.0) -> tuple[float, float]:
    """Kararlı düz (ya da eğimli) sürüşte (ω, batarya gücü W)."""
    dr = Drive.from_robot(robot)
    m = robot.mass
    th = math.radians(theta)
    f = robot.friction_torque * robot.gear_eff
    load = (C.ROLLING_RESISTANCE_LEN * m * C.G * math.cos(th) + m * C.G * robot.r * math.sin(th)) / 4 + f
    w = (dr.gain * u - load) / (C.BEARING_DAMPING - dr.bias)
    tau = dr.gain * u + dr.bias * w
    p = dr.power_terms(np.array([w]), np.array([tau]))
    return w, 4 * float(p["p_batt"][0]) + robot.power_static


def check_steady_power(name: str, u: float = 0.7) -> dict:
    rb = body(name)
    rig = Rig(rb, flat())
    rig.run((u, u), 6.0)
    e0, t0 = rig.ledger.battery_J, rig.ledger.t
    rig.run((u, u), 2.0)
    P = (rig.ledger.battery_J - e0) / (rig.ledger.t - t0)
    _, Pa = steady_power_analytic(rb, u)
    err = abs(P - Pa) / Pa
    return _res(f"7b kararlı batarya gücü ({name}, u={u})", P, Pa, 0.03, err <= 0.03, rel_err=err)


def check_climb_energy(name: str, theta: float = 20.0, u: float = 0.8, dist: float = 3.0) -> dict:
    rb = body(name)
    rig = Rig(rb, slope(theta, mu=1.2))
    rig.run((u, u), 3.0)  # kararlı hıza otur
    z0 = rig.d.xpos[rig.ch][2]
    e0, t0 = rig.ledger.battery_J, rig.ledger.t
    p0 = rig.d.xpos[rig.ch].copy()
    while np.linalg.norm(rig.d.xpos[rig.ch] - p0) < dist and rig.ledger.t - t0 < 30:
        rig.run((u, u), 0.1)
    E = rig.ledger.battery_J - e0
    T = rig.ledger.t - t0
    dh = rig.d.xpos[rig.ch][2] - z0
    _, Pa = steady_power_analytic(rb, u, theta)
    err = abs(E - Pa * T) / (Pa * T)
    eff = rb.mass * C.G * dh / E
    return _res(f"7c tırmanma enerjisi ({name}, {theta:g}°)", E, Pa * T, 0.05, err <= 0.05 and E >= rb.mass * C.G * dh,
                rel_err=err, potential_J=rb.mass * C.G * dh, efficiency=eff)


def check_no_free_energy(name: str, theta: float = 20.0) -> dict:
    rb = body(name)
    rig = Rig(rb, slope(theta, mu=1.0, yaw=math.pi))  # yokuş aşağı bakar
    z0 = rig.d.xpos[rig.ch][2]
    rig.run((0, 0), 3.0)
    m = rb.mass
    ke = 0.5 * m * float(np.dot(rig.d.qvel[0:3], rig.d.qvel[0:3]))
    pe = m * C.G * (z0 - rig.d.xpos[rig.ch][2])
    em = rig.ledger.E["batt_motor"]
    ok = em <= 1e-9 and ke <= pe + 1e-9
    return _res(f"7d bedava enerji yok ({name}, u = 0, {theta:g}° iniş)", {"batt_motor_J": em, "KE": ke}, {"PE_lost": pe},
                "kesin", ok)


# ---------------------------------------------------------- 8: düşme ve temas
def check_free_fall(name: str, h: float = 0.5) -> dict:
    rb = body(name)
    rig = Rig(rb, flat())
    rig.d.qpos[2] += h
    rig.d.qvel[:] = 0
    mujoco.mj_forward(rig.m, rig.d)
    gap = h + 0.002  # start_pose 2 mm yukarıdan bırakır
    t = None
    for k in range(int(2.0 / rig.dt)):
        mujoco.mj_step(rig.m, rig.d)
        if rig.d.ncon > 0:
            t = rig.d.time
            break
    ta = math.sqrt(2 * gap / C.G)
    ok = t is not None and abs(t - ta) <= rig.dt + 0.01 * ta
    return _res(f"8a serbest düşme ({name}, {h} m)", t, ta, f"Δt + %1 ({rig.dt + 0.01 * ta:.4f} s)", ok)


def check_static_contact(name: str) -> dict:
    rb = body(name)
    rig = Rig(rb, flat())
    rig.run((0, 0), 2.0)
    m, d = rig.m, rig.d
    f6 = np.zeros(6)
    Nw = {n: 0.0 for n in ("fl", "fr", "rl", "rr")}
    gid = {m.geom(f"tekerlek-{n}").id: n for n in Nw}
    pen = 0.0
    for i in range(d.ncon):
        con = d.contact[i]
        mujoco.mj_contactForce(m, d, i, f6)
        for g in (con.geom1, con.geom2):
            if g in gid:
                Nw[gid[g]] += f6[0]
        pen = max(pen, -con.dist)
    tot = sum(Nw.values())
    mg = rb.mass * C.G
    front_an, rear_an = rb.axle_loads()
    front = Nw["fl"] + Nw["fr"]
    e_tot = abs(tot - mg) / mg
    e_split = abs(front / tot - front_an / mg)
    ok = e_tot <= 0.01 and e_split <= 0.03 and pen <= 0.002
    return _res(f"8b/8c statik temas ({name})", {"sum_N": tot, "front_frac": front / tot, "penetration_m": pen},
                {"mg": mg, "front_frac": front_an / mg}, {"sum": 0.01, "split": 0.03, "pen": 0.002}, ok,
                err_sum=e_tot, err_split=e_split)


# ------------------------------------------------------------- 9: zaman adımı
def maneuver(robot: Robot, course: Course, dt: float, plan) -> tuple[np.ndarray, float]:
    rig = Rig(robot, course, dt=dt)
    for u, sec in plan:
        rig.run(u, sec)
    return rig.d.xpos[rig.ch].copy(), rig.ledger.battery_J


PLAN_FLAT = (((1, 1), 2.0), ((1, 0.3), 2.0))
PLAN_SLOPE = (((0.8, 0.8), 4.0),)


def check_timestep(name: str, chosen: float = PHYS_DT) -> dict:
    rb = body(name)
    out = {}
    for label, course, plan in (("düz+dönüş", flat(), PLAN_FLAT), ("20° yokuş", slope(20.0, mu=1.0), PLAN_SLOPE)):
        p_ref, e_ref = maneuver(rb, course, 0.00025, plan)
        rows = {}
        for dt in (0.0005, 0.001, 0.002, 0.004):
            p, e = maneuver(rb, course, dt, plan)
            rows[dt] = {"pos_err_m": float(np.linalg.norm(p - p_ref)), "energy_rel_err": abs(e - e_ref) / e_ref}
        out[label] = rows
    ch = [out[k][chosen] for k in out]
    ok = all(r["pos_err_m"] <= 0.02 and r["energy_rel_err"] <= 0.01 for r in ch)
    return _res(f"9 zaman adımı ({name}, seçilen Δt = {chosen * 1000:g} ms)", out, "Δt = 0,25 ms", {"pos": 0.02, "energy": 0.01}, ok)


def all_checks() -> list:
    """(çağrılabilir, argümanlar) listesi — betik paralel koşar."""
    jobs = []
    for b in ("V-ref", "V-farm", "V-small"):
        jobs += [(check_top_speed, (b,)), (check_acceleration, (b, 0.8)), (check_acceleration, (b, 2.0))]
    for b in ("V-ref", "V-farm"):
        jobs += [(check_turn, (b, 1.0, -1.0)), (check_turn, (b, 1.0, 0.5)), (check_turn, (b, 1.0, 0.0))]
    jobs += [(check_turn, ("V-ref", 1.0, -1.0, 0.5)), (check_friction_law, ("V-ref", 0.8)), (check_friction_law, ("V-ref", 0.5)),
             (check_turn_design_spread, ())]
    for b in ("V-ref", "V-farm"):
        jobs += [(check_turn_dynamic, (b, 1.0, -1.0)), (check_turn_dynamic, (b, 1.0, 0.5)), (check_turn_dynamic, (b, 1.0, 0.0))]
    for th in (10.0, 20.0, 30.0):
        jobs += [(check_slope_torque, ("V-ref", th))]
    jobs += [(check_tipping, ("V-tall", "left")), (check_tipping, ("V-pitch", "forward")),
             (check_tipping, ("V-ref", "left", 4.0)), (check_tipping, ("V-short", "forward", 1.5, True))]
    for mu in (0.6, 0.8):
        jobs += [(check_slip, ("V-ref", mu))]
    jobs += [(check_energy_closure, ("V-ref",)), (check_steady_power, ("V-ref",)), (check_steady_power, ("V-farm",)),
             (check_climb_energy, ("V-ref",)), (check_no_free_energy, ("V-ref",)), (check_free_fall, ("V-ref",)),
             (check_static_contact, ("V-ref",)), (check_static_contact, ("V-short",)), (check_timestep, ("V-ref",))]
    return jobs


def _run(job):
    f, args = job
    try:
        return f(*args)
    except Exception as e:  # noqa: BLE001 — rapora hata olarak yazılır
        return {"check": f"{f.__name__}{args}", "pass": False, "error": repr(e)}


__all__ = ["BODIES", "body", "all_checks", "skid_steady_state", "analytic_top_speed", "analytic_accel_curve", "replace"]
