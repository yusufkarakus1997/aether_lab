"""V0.5 fizik motoru değerlendirmesi: MuJoCo, PyBullet, Gazebo (gz-sim 8 / DART).

Aynı temsilî robot üç motorda kurulur:
  şasi kutusu 0,6 × 0,4 × 0,12 m, 8 kg
  dört silindir tekerlek, r = 0,1 m, genişlik 0,05 m, 0,8 kg
  dingil mesafesi 0,45 m, iz genişliği 0,52 m, sürtünme μ = 0,8
  DC motor (tekerlekte): τ = 8·u − 2·ω  [N·m], |τ| ≤ 6 N·m
Analitik düz-yol kararlı hızı (kayma ve direnç yok): ω* = 4 rad/s → v* = 0,4 m/s.

Ölçülenler:
  model kurma süresi, adım süresi (µs), determinizm (iki koşu bit düzeyinde aynı mı),
  kararlı hız hatası, dönüş (u = [1, 0,6]) sonunda yön açısı.

Çalıştırma:
    .venv/bin/python scripts/v05_engine_eval.py            # MuJoCo + PyBullet
    .venv/bin/python scripts/v05_engine_eval.py --gazebo   # + Gazebo (sistem python3 + ROS 2 Jazzy ile alt süreç)
Çıktı: results/v0.5/engine_eval.json
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

DT, T_END = 0.002, 10.0
R, WW, L, W, H, WB, TR = 0.1, 0.05, 0.6, 0.4, 0.12, 0.45, 0.52
M_CH, M_W, MU = 8.0, 0.8, 0.8
GAIN, BIAS, TMAX = 8.0, -2.0, 6.0
WHEELS = (("fl", 1, 1), ("fr", 1, -1), ("rl", -1, 1), ("rr", -1, -1))
V_STAR = R * GAIN / -BIAS  # 0,4 m/s


def wheel_inertia():
    i_ax = 0.5 * M_W * R**2
    i_tr = M_W * (3 * R**2 + WW**2) / 12
    return i_ax, i_tr


# ------------------------------------------------------------------ MuJoCo
def mujoco_xml() -> str:
    wb = ""
    acts = ""
    for nm, sx, sy in WHEELS:
        wb += (f'<body name="w_{nm}" pos="{sx * WB / 2} {sy * TR / 2} 0">'
               f'<joint name="j_{nm}" type="hinge" axis="0 1 0"/>'
               f'<geom type="cylinder" size="{R} {WW / 2}" euler="90 0 0" mass="{M_W}"/></body>')
        acts += (f'<general joint="j_{nm}" gainprm="{GAIN}" biastype="affine" biasprm="0 0 {BIAS}" ctrlrange="-1 1" '
                 f'forcerange="{-TMAX} {TMAX}" ctrllimited="true" forcelimited="true"/>')
    return (f'<mujoco><option timestep="{DT}" cone="elliptic" impratio="10" integrator="implicitfast"/>'
            f'<default><geom friction="{MU} 0.005 0.0001" condim="3"/></default>'
            f'<worldbody><geom type="plane" size="100 100 .1"/>'
            f'<body name="ch" pos="0 0 {R + 0.001}"><freejoint/><geom type="box" size="{L / 2} {W / 2} {H / 2}" mass="{M_CH}"/>'
            f'{wb}</body></worldbody><actuator>{acts}</actuator></mujoco>')


def run_mujoco(u):
    import mujoco
    t0 = time.perf_counter()
    m = mujoco.MjModel.from_xml_string(mujoco_xml())
    d = mujoco.MjData(m)
    build = time.perf_counter() - t0
    d.ctrl[:] = [u[0], u[1], u[0], u[1]]
    n = round(T_END / DT)
    t0 = time.perf_counter()
    for _ in range(n):
        mujoco.mj_step(m, d)
    step = (time.perf_counter() - t0) / n
    q = d.qpos.copy()
    yaw = 2 * np.arctan2(q[6], q[3])
    return {"build_s": build, "step_us": step * 1e6, "x": float(q[0]), "y": float(q[1]), "yaw": float(yaw),
            "vx": float(np.hypot(*d.qvel[:2])), "state": q.tobytes().hex()}


# ---------------------------------------------------------------- PyBullet
def urdf() -> str:
    i_ax, i_tr = wheel_inertia()
    ich = [M_CH * (W**2 + H**2) / 12, M_CH * (L**2 + H**2) / 12, M_CH * (L**2 + W**2) / 12]
    links = ""
    for nm, sx, sy in WHEELS:
        links += f"""
  <link name="w_{nm}"><inertial><mass value="{M_W}"/><inertia ixx="{i_tr}" iyy="{i_tr}" izz="{i_ax}" ixy="0" ixz="0" iyz="0"/></inertial>
    <collision><geometry><cylinder radius="{R}" length="{WW}"/></geometry></collision></link>
  <joint name="j_{nm}" type="continuous"><parent link="ch"/><child link="w_{nm}"/>
    <origin xyz="{sx * WB / 2} {sy * TR / 2} 0" rpy="-1.5707963267948966 0 0"/><axis xyz="0 0 1"/></joint>"""
    return f"""<?xml version="1.0"?><robot name="r">
  <link name="ch"><inertial><mass value="{M_CH}"/><inertia ixx="{ich[0]}" iyy="{ich[1]}" izz="{ich[2]}" ixy="0" ixz="0" iyz="0"/></inertial>
    <collision><geometry><box size="{L} {W} {H}"/></geometry></collision></link>{links}
</robot>"""


def run_pybullet(u):
    import pybullet as p
    cid = p.connect(p.DIRECT)
    try:
        with tempfile.NamedTemporaryFile("w", suffix=".urdf", delete=False) as f:
            f.write(urdf())
            path = f.name
        t0 = time.perf_counter()
        p.setGravity(0, 0, -9.81, physicsClientId=cid)
        p.setTimeStep(DT, physicsClientId=cid)
        plane = p.createCollisionShape(p.GEOM_PLANE, physicsClientId=cid)
        ground = p.createMultiBody(0, plane, physicsClientId=cid)
        rob = p.loadURDF(path, [0, 0, R + 0.001], physicsClientId=cid)
        build = time.perf_counter() - t0
        os.unlink(path)
        for b, link in ((ground, -1), *((rob, j) for j in range(4))):
            p.changeDynamics(b, link, lateralFriction=MU, physicsClientId=cid)
        js = list(range(4))
        p.setJointMotorControlArray(rob, js, p.VELOCITY_CONTROL, forces=[0] * 4, physicsClientId=cid)
        uu = np.array([u[0], u[1], u[0], u[1]])
        n = round(T_END / DT)
        t0 = time.perf_counter()
        for _ in range(n):
            om = np.array([s[1] for s in p.getJointStates(rob, js, physicsClientId=cid)])
            # URDF ekseni yerel +z, rpy = (−π/2, 0, 0) ile dünya +y'ye döner: MuJoCo'daki gibi pozitif = ileri
            tau = np.clip(GAIN * uu + BIAS * om, -TMAX, TMAX)
            p.setJointMotorControlArray(rob, js, p.TORQUE_CONTROL, forces=list(tau), physicsClientId=cid)
            p.stepSimulation(physicsClientId=cid)
        step = (time.perf_counter() - t0) / n
        pos, orn = p.getBasePositionAndOrientation(rob, physicsClientId=cid)
        lin, _ = p.getBaseVelocity(rob, physicsClientId=cid)
        yaw = p.getEulerFromQuaternion(orn)[2]
        st = np.array([*pos, *orn], dtype=float)
        return {"build_s": build, "step_us": step * 1e6, "x": pos[0], "y": pos[1], "yaw": yaw,
                "vx": float(np.hypot(lin[0], lin[1])), "state": st.tobytes().hex()}
    finally:
        p.disconnect(cid)


# ------------------------------------------------------------------ Gazebo
SDF = """<?xml version="1.0"?><sdf version="1.9"><world name="w">
<physics name="p" type="dart"><max_step_size>{dt}</max_step_size><real_time_factor>0</real_time_factor></physics>
<gravity>0 0 -9.81</gravity>
<plugin filename="gz-sim-physics-system" name="gz::sim::systems::Physics"/>
<model name="ground"><static>true</static><link name="l"><collision name="c"><geometry><plane><normal>0 0 1</normal><size>200 200</size></plane></geometry>
<surface><friction><ode><mu>{mu}</mu><mu2>{mu}</mu2></ode></friction></surface></collision></link></model>
<model name="r"><pose>0 0 {z} 0 0 0</pose>
<link name="ch"><inertial><mass>{mch}</mass><inertia><ixx>{ix}</ixx><iyy>{iy}</iyy><izz>{iz}</izz><ixy>0</ixy><ixz>0</ixz><iyz>0</iyz></inertia></inertial>
<collision name="c"><geometry><box><size>{L} {W} {H}</size></box></geometry></collision></link>
{wheels}</model></world></sdf>"""
SDF_WHEEL = """<link name="w_{nm}"><pose>{x} {y} 0 -1.5707963267948966 0 0</pose>
<inertial><mass>{m}</mass><inertia><ixx>{itr}</ixx><iyy>{itr}</iyy><izz>{iax}</izz><ixy>0</ixy><ixz>0</ixz><iyz>0</iyz></inertia></inertial>
<collision name="c"><geometry><cylinder><radius>{r}</radius><length>{w}</length></cylinder></geometry>
<surface><friction><ode><mu>{mu}</mu><mu2>{mu}</mu2></ode></friction></surface></collision></link>
<joint name="j_{nm}" type="revolute"><parent>ch</parent><child>w_{nm}</child><axis><xyz>0 0 1</xyz>
<limit><lower>-1e16</lower><upper>1e16</upper></limit></axis></joint>"""

GZ_CHILD = r'''
import sys, time, json, math
import numpy as np
from gz.sim8 import TestFixture, World, world_entity, Model, Joint, Link
from gz.common5 import set_verbosity
import gz.math7  # Pose3d/Vector3d dönüşümleri için
set_verbosity(1)
path, u0, u1, n = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4])
GAIN, BIAS, TMAX = {gain}, {bias}, {tmax}
fx = TestFixture(path)
st = {{"joints": None, "link": None, "k": 0}}
u = {{"fl": u0, "rl": u0, "fr": u1, "rr": u1}}
def pre(info, ecm):
    if st["joints"] is None:
        w = World(world_entity(ecm)); m = Model(w.model_by_name(ecm, "r"))
        st["joints"] = {{nm: Joint(m.joint_by_name(ecm, "j_" + nm)) for nm in u}}
        st["link"] = Link(m.link_by_name(ecm, "ch")); st["link"].enable_velocity_checks(ecm, True)
        for j in st["joints"].values(): j.enable_velocity_check(ecm, True)
    for nm, j in st["joints"].items():
        v = j.velocity(ecm); om = v[0] if v else 0.0
        tau = max(-TMAX, min(TMAX, GAIN * u[nm] + BIAS * om))
        j.set_force(ecm, [tau])
def post(info, ecm):
    st["k"] += 1
    if st["k"] == n:
        p = st["link"].world_pose(ecm); v = st["link"].world_linear_velocity(ecm)
        st["out"] = [p.pos().x(), p.pos().y(), p.rot().yaw(), math.hypot(v.x(), v.y()) if v else float("nan"),
                     p.pos().z(), p.rot().w(), p.rot().x(), p.rot().y(), p.rot().z()]
fx.on_pre_update(pre); fx.on_post_update(post); fx.finalize()
t0 = time.perf_counter(); fx.server().run(True, n, False); el = time.perf_counter() - t0
o = st["out"]
print(json.dumps({{"step_us": el / n * 1e6, "x": o[0], "y": o[1], "yaw": o[2], "vx": o[3],
                  "state": np.array([o[0], o[1], o[4], o[5], o[6], o[7], o[8]]).tobytes().hex()}}))
'''


def run_gazebo(u):
    opt = Path("/opt/ros/jazzy/opt")
    env = dict(os.environ)
    env["LD_LIBRARY_PATH"] = ":".join(str(p) for p in sorted(opt.glob("*/lib"))) + ":/opt/ros/jazzy/lib"
    env["PYTHONPATH"] = ":".join(str(p) for p in sorted(opt.glob("*/lib/python")))
    i_ax, i_tr = wheel_inertia()
    wheels = "".join(SDF_WHEEL.format(nm=nm, x=sx * WB / 2, y=sy * TR / 2, m=M_W, itr=i_tr, iax=i_ax, r=R, w=WW, mu=MU)
                     for nm, sx, sy in WHEELS)
    sdf = SDF.format(dt=DT, mu=MU, z=R + 0.001, mch=M_CH, ix=M_CH * (W**2 + H**2) / 12, iy=M_CH * (L**2 + H**2) / 12,
                     iz=M_CH * (L**2 + W**2) / 12, L=L, W=W, H=H, wheels=wheels)
    with tempfile.TemporaryDirectory() as td:
        (Path(td) / "w.sdf").write_text(sdf)
        (Path(td) / "child.py").write_text(GZ_CHILD.format(gain=GAIN, bias=BIAS, tmax=TMAX))
        t0 = time.perf_counter()
        r = subprocess.run(["/usr/bin/python3", str(Path(td) / "child.py"), str(Path(td) / "w.sdf"), str(u[0]), str(u[1]),
                            str(round(T_END / DT))], env=env, capture_output=True, text=True, timeout=900)
        total = time.perf_counter() - t0
    line = [x for x in r.stdout.splitlines() if x.startswith("{")]
    if not line:
        return {"error": (r.stderr or r.stdout)[-800:]}
    out = json.loads(line[-1])
    out["build_s"] = total - out["step_us"] * 1e-6 * round(T_END / DT)  # süreç + yükleme (yaklaşık)
    return out


def evaluate(name, fn):
    res = {}
    straight = [fn((1.0, 1.0)) for _ in range(2)]
    turn = [fn((1.0, 0.6)) for _ in range(2)]
    if "error" in straight[0]:
        return {"error": straight[0]["error"]}
    s, t = straight[0], turn[0]
    res["build_s"] = s["build_s"]
    res["step_us"] = float(np.mean([x["step_us"] for x in straight + turn]))
    res["deterministic"] = straight[0]["state"] == straight[1]["state"] and turn[0]["state"] == turn[1]["state"]
    res["v_straight"] = s["vx"]
    res["v_rel_err"] = abs(s["vx"] - V_STAR) / V_STAR
    res["x_straight"] = s["x"]
    res["turn_yaw_rad"] = t["yaw"]
    res["turn_pos"] = [t["x"], t["y"]]
    print(f"{name:9s} kurma {res['build_s'] * 1e3:7.1f} ms | adım {res['step_us']:7.1f} µs | deterministik {res['deterministic']} | "
          f"v = {s['vx']:.4f} (hedef {V_STAR}, hata %{100 * res['v_rel_err']:.2f}) | dönüş yön açısı {t['yaw']:+.3f}")
    return res


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--gazebo", action="store_true")
    ap.add_argument("--out", default="results/v0.5/engine_eval.json")
    a = ap.parse_args(argv)
    import mujoco
    import pybullet
    out = {"robot": {"L": L, "W": W, "H": H, "r": R, "w": WW, "wheelbase": WB, "track": TR, "m_chassis": M_CH,
                     "m_wheel": M_W, "mu": MU, "motor": [GAIN, BIAS, TMAX], "dt": DT, "t_end": T_END, "v_star": V_STAR},
           "versions": {"mujoco": mujoco.__version__, "pybullet_api": pybullet.getAPIVersion(), "python": sys.version.split()[0]},
           "engines": {}}
    out["engines"]["mujoco"] = evaluate("MuJoCo", run_mujoco)
    out["engines"]["pybullet"] = evaluate("PyBullet", run_pybullet)
    if a.gazebo:
        out["engines"]["gazebo"] = evaluate("Gazebo", run_gazebo)
    p = Path(a.out)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(out, indent=1))
    print("→", p)


if __name__ == "__main__":
    main()
