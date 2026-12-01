"""Fiziksel robottan (ve parkurdan) MuJoCo MJCF modeli.

Kütle ve atalet, her bileşenin kendi geometrisi ve kütlesiyle verilir; MuJoCo cismin
bileşik ataletini bunlardan hesaplar. body.py'deki bağımsız Python hesabı ile MuJoCo'nun
derlenmiş değerleri testte karşılaştırılır (iki bağımsız yol).

Geometri grupları (ışın taramasında yalnız grup 0 görülür):
    0  çevre (zemin, engel, duvar)
    1  robotun çarpışan geometrileri (dış kabuk, tekerlek, yük, sensör)
    2  hedef işareti, görsel yardımcılar (çarpışmasız)
    3  iç bileşenler (çarpışmasız, kütle taşır)
"""

from __future__ import annotations

import math

import numpy as np

from aether.morpho import catalog as C
from aether.morpho.body import WHEELS, Robot
from aether.morpho.motor import Drive
from aether.morpho.worlds import Course, Perturb, hfield_data

PHYS_DT = 0.002  # s — zaman adımı doğrulamasıyla seçildi (V0.5_FIZIK_DOGRULAMA §9)
HF_CENTER, HF_HALF, HF_RES = (5.0, 0.0), (6.5, 6.0), 0.1

COLORS = {"structure": "0.55 0.58 0.62 1", "payload": "0.85 0.62 0.25 1", "drive": "0.30 0.35 0.75 1",
          "power": "0.25 0.65 0.45 1", "sensor": "0.85 0.30 0.30 1", "wheel": "0.12 0.12 0.12 1"}


def _f(v) -> str:
    return " ".join(f"{float(x):.9g}" for x in np.ravel(v))


def _quat_axis(axis: str) -> str:
    """Silindir yerel z eksenini istenen eksene çeviren dördey (w x y z)."""
    if axis == "y":
        return "0.7071067811865476 0.7071067811865476 0 0"  # x etrafında +90°: z → −y (simetrik)
    if axis == "x":
        return "0.7071067811865476 0 0.7071067811865476 0"
    return "1 0 0 0"


def _geom(p, mass_scale: float, collide_override: bool | None = None) -> str:
    collide = p.collide if collide_override is None else collide_override
    if p.shape == "box":
        tp, size = "box", _f(np.array(p.size) / 2)
    else:
        tp, size = "cylinder", _f([p.size[0], p.size[1] / 2])
    grp = 1 if collide else 3
    con = 'contype="1" conaffinity="1"' if collide else 'contype="0" conaffinity="0"'
    return (f'<geom name="{p.name}" type="{tp}" size="{size}" pos="{_f(p.pos)}" quat="{_quat_axis(p.axis)}" '
            f'mass="{p.mass * mass_scale:.12g}" group="{grp}" {con} rgba="{COLORS.get(p.group, "0.6 0.6 0.6 1")}"/>')


def robot_xml(robot: Robot, prefix: str = "", pos=(0, 0, 0), quat=(1, 0, 0, 0), perturb: Perturb | None = None,
              chassis_collision: bool = True, cos_slope: float = 1.0) -> tuple[str, str, str]:
    """(gövde XML, aktüatör XML, sensör sitesi adı). Kütleler perturb.mass_scale ile ölçeklenir.

    Tekerlek eklemi Coulomb sürtünmesi = motor iç sürtünmesi (η·G·k·I0) + yuvarlanma direnci
    (μ_r · statik tekerlek yükü · cos eğim)."""
    pert = perturb or Perturb()
    ms = pert.mass_scale
    g = robot.genes
    L, W, H = g["chassis_length"], g["chassis_width"], C.CHASSIS_HEIGHT
    drive = Drive.from_robot(robot, pert.eta_scale)
    out = [f'<body name="{prefix}chassis" pos="{_f(pos)}" quat="{_f(quat)}"><freejoint name="{prefix}root"/>']
    if chassis_collision:  # dış kabuk: kütlesiz çarpışma kutusu
        out.append(f'<geom name="{prefix}kabuk" type="box" size="{_f([L / 2, W / 2, H / 2])}" density="0" group="1" '
                   f'rgba="0.55 0.58 0.62 0.25" contype="1" conaffinity="1"/>')
    for p in robot.parts:
        if p.body != "chassis":
            continue
        q = p if not prefix else _prefixed(p, prefix)
        out.append(_geom(q, ms, collide_override=(p.collide and p.group != "structure")))
    sensor = next(p for p in robot.parts if p.name == "sensör")
    out.append(f'<site name="{prefix}sensor" pos="{_f(sensor.pos)}" size="0.01" group="2"/>')
    out.append(f'<site name="{prefix}imu" pos="0 0 0" size="0.01" group="2"/>')
    acts = []
    loads = robot.wheel_static_loads() * ms * cos_slope
    for k, (nm, sx, sy) in enumerate(WHEELS):
        w = next(p for p in robot.parts if p.body == f"w_{nm}")
        floss = robot.friction_torque * robot.gear_eff * pert.eta_scale + C.ROLLING_RESISTANCE_LEN * loads[k]
        out.append(f'<body name="{prefix}w_{nm}" pos="{_f(w.pos)}">'
                   f'<joint name="{prefix}j_{nm}" type="hinge" axis="0 1 0" damping="{C.BEARING_DAMPING:.9g}" '
                   f'frictionloss="{floss:.9g}" armature="{robot.armature:.9g}"/>'
                   f'<geom name="{prefix}tekerlek-{nm}" type="cylinder" size="{_f([w.size[0], w.size[1] / 2])}" '
                   f'quat="{_quat_axis("y")}" mass="{w.mass * ms:.12g}" group="1" contype="1" conaffinity="1" condim="3" '
                   f'friction="0 0 0" rgba="{COLORS["wheel"]}"/>'
                   f'<geom type="box" size="{_f([w.size[0] * 0.7, w.size[1] / 2 + 0.001, 0.01])}" density="0" contype="0" '
                   f'conaffinity="0" group="2" rgba="0.9 0.9 0.9 1"/></body>')
        acts.append(f'<general name="{prefix}m_{nm}" joint="{prefix}j_{nm}" gainprm="{drive.gain:.9g}" biastype="affine" '
                    f'biasprm="0 0 {drive.bias:.9g}" ctrlrange="-1 1" ctrllimited="true" '
                    f'forcerange="{-drive.tau_max:.9g} {drive.tau_max:.9g}" forcelimited="true"/>')
    out.append("</body>")
    return "".join(out), "".join(acts), f"{prefix}sensor"


def _prefixed(p, prefix):
    from dataclasses import replace
    return replace(p, name=prefix + p.name)


def start_pose(robot: Robot, course: Course) -> tuple[np.ndarray, np.ndarray]:
    """Başlangıç konumu ve dördeyi: düzlemde (0, 0), yön course.start_yaw, tekerlekler zemine 2 mm yukarıdan."""
    h = robot.r + 0.002
    if course.kind == "rough":
        pos = np.array([0.0, 0.0, h])
        R = _rot_z(course.start_yaw)
    else:
        pos = course.plane_to_world(0.0, 0.0, h)
        R = course.slope_rot() @ _rot_z(course.start_yaw)
    return pos, _mat_to_quat(R)


def _rot_z(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def _mat_to_quat(R) -> np.ndarray:
    import mujoco
    q = np.zeros(4)
    mujoco.mju_mat2Quat(q, np.ascontiguousarray(R).ravel())
    return q


def world_xml(course: Course, perturb: Perturb | None = None) -> tuple[str, str]:
    """(asset XML, worldbody XML) — zemin, engeller, hedef işareti."""
    pert = perturb or Perturb()
    mu = course.friction * pert.friction_scale
    fr = f'friction="{mu:.9g} 0 0"'
    assets, wb = [], []
    assets.append('<texture type="skybox" builtin="gradient" rgb1="0.55 0.68 0.82" rgb2="0.12 0.14 0.18" width="256" height="256"/>')
    assets.append('<texture name="grid" type="2d" builtin="checker" rgb1="0.82 0.84 0.86" rgb2="0.74 0.76 0.78" width="512" height="512"/>'
                  '<material name="grid" texture="grid" texrepeat="1 1" texuniform="true"/>')
    if course.kind == "rough":
        nrow = int(2 * HF_HALF[1] / HF_RES) + 1
        ncol = int(2 * HF_HALF[0] / HF_RES) + 1
        assets.append(f'<hfield name="terrain" nrow="{nrow}" ncol="{ncol}" size="{HF_HALF[0]} {HF_HALF[1]} {max(course.hfield_amp, 1e-4):.9g} 0.1"/>')
        wb.append(f'<geom name="zemin" type="hfield" hfield="terrain" pos="{HF_CENTER[0]} {HF_CENTER[1]} 0" {fr} group="0" '
                  f'rgba="0.62 0.6 0.52 1"/>')
        wb.append(f'<geom name="dış-zemin" type="plane" size="60 60 0.1" pos="0 0 -0.002" {fr} group="0" material="grid"/>')
    else:
        q = _mat_to_quat(course.slope_rot())
        wb.append(f'<geom name="zemin" type="plane" size="40 40 0.1" quat="{_f(q)}" {fr} group="0" material="grid"/>')
    for i, b in enumerate(course.boxes):
        z = b.pos[2]
        if course.kind != "rough":
            p = course.plane_to_world(b.pos[0], b.pos[1], z)
            q = _mat_to_quat(course.slope_rot() @ _rot_z(b.yaw))
        else:
            p, q = np.array(b.pos), _mat_to_quat(_rot_z(b.yaw))
        col = "0.45 0.42 0.40 1" if b.kind == "wall" else "0.70 0.45 0.25 1"
        wb.append(f'<geom name="{b.kind}{i}" type="box" size="{_f(b.size)}" pos="{_f(p)}" quat="{_f(q)}" {fr} group="0" rgba="{col}"/>')
    g = course.goal_world()
    wb.append(f'<geom name="hedef" type="cylinder" size="{course.goal_radius} 0.002" pos="{_f(g)}" '
              f'quat="{_f(_mat_to_quat(course.slope_rot() if course.kind != "rough" else np.eye(3)))}" contype="0" '
              f'conaffinity="0" group="2" rgba="0.2 0.8 0.3 0.35"/>')
    return "".join(assets), "".join(wb)


def scene_xml(robot: Robot, course: Course, perturb: Perturb | None = None, dt: float = PHYS_DT,
              extra_robots: list[tuple[Robot, str, tuple]] | None = None) -> str:
    pos, quat = start_pose(robot, course)
    cs = math.cos(math.radians(course.slope_deg)) if course.kind == "slope" else 1.0
    body, acts, _ = robot_xml(robot, "", pos, quat, perturb, cos_slope=cs)
    assets, world = world_xml(course, perturb)
    for rb, prefix, offset in extra_robots or []:  # stüdyoda yan yana karşılaştırma (ayrı çarpışma grubu değil)
        p2, q2 = start_pose(rb, course)
        b2, a2, _ = robot_xml(rb, prefix, p2 + np.array(offset), q2, perturb, cos_slope=cs)
        body += b2
        acts += a2
    return (f'<mujoco model="aether-morph"><compiler angle="radian" autolimits="true"/>'
            f'<option timestep="{dt:.9g}" integrator="implicitfast" cone="elliptic" impratio="10"/>'
            f'<visual><global offwidth="1280" offheight="960"/><quality shadowsize="2048"/></visual>'
            f'<asset>{assets}</asset><worldbody><light pos="0 0 8" dir="0 0 -1" directional="true"/>{world}{body}</worldbody>'
            f'<actuator>{acts}</actuator></mujoco>')


def compile_scene(robot: Robot, course: Course, perturb: Perturb | None = None, dt: float = PHYS_DT, **kw):
    import mujoco
    m = mujoco.MjModel.from_xml_string(scene_xml(robot, course, perturb, dt, **kw))
    if course.kind == "rough":
        hid = m.hfield("terrain").id
        Z = hfield_data(course, int(m.hfield_nrow[hid]), int(m.hfield_ncol[hid]), HF_HALF, HF_CENTER)
        m.hfield_data[:] = Z.astype(np.float32).ravel()
    return m
