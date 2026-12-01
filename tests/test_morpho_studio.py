"""V0.5 Morphogenesis Studio: görsel mod fiziği değiştirmez (bit düzeyinde), paneller çizilir, kayıt/oynatma."""

import os

import numpy as np
import pytest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("MUJOCO_GL", "glfw")


def _gl_ok() -> bool:
    try:
        import mujoco
        m = mujoco.MjModel.from_xml_string("<mujoco><worldbody><geom type='sphere' size='1'/></worldbody></mujoco>")
        mujoco.Renderer(m, 32, 32).close()
        return True
    except Exception:  # noqa: BLE001 — OpenGL bağlamı yoksa atla
        return False


pytestmark = pytest.mark.skipif(not _gl_ok(), reason="OpenGL bağlamı yok (MuJoCo Renderer)")


def test_rendering_does_not_change_physics(tmp_path, monkeypatch):
    from aether.morpho.body import build_robot
    from aether.morpho.optim import make_controller
    from aether.morpho.sim import Episode, SimSettings
    from aether.morpho.worlds import ENVIRONMENTS
    from aether.viz.studio import Studio, reference_designs

    monkeypatch.chdir(tmp_path)
    ds = reference_designs()
    s = Studio(ds, None, "D", width=900, height=600, offscreen=True)
    for _ in range(40):  # her karede çizim + 2 kontrol periyodu (hız 1, 30 kare/s ≈ 1,7 → 2)
        s.frame(1 / 30)
        for p in (1, 2, 3, 4, 5):
            s.panel = p
            s.draw()
    rb = build_robot(ds[0].body)
    ep = Episode(rb, make_controller("ref", rb, None), ENVIRONMENTS["D"].evaluation(20)[0], settings=SimSettings(record=True, stuck_stop=False))
    for _ in range(len(s.ep.trace["qpos"])):
        ep.step_control()
    assert np.array_equal(np.array(s.ep.trace["qpos"]), np.array(ep.trace["qpos"]))
    assert s.ep.E_batt == ep.E_batt


def test_compare_manual_record_and_replay(tmp_path, monkeypatch):
    from aether.viz.studio import Studio, reference_designs

    monkeypatch.chdir(tmp_path)
    s = Studio(reference_designs(), None, "A", width=900, height=600, offscreen=True)
    s.cmp = 1
    s.reset()
    for _ in range(10):
        s.frame(1 / 30)
    assert s.ep2 is not None and s.ep2.t == s.ep.t
    s.cmp = None
    s.manual = True
    s.manual_u = np.array([0.5, 0.5])
    s.reset()
    for _ in range(15):
        s.step(1)
    assert s.ep.d.qvel[0] != 0
    p = s.save_replay()
    s2 = Studio(reference_designs(), None, "A", width=900, height=600, offscreen=True, replay=str(p))
    assert s2.replay is not None and len(s2.replay["qpos"]) == 15
    s2.paused = False
    for _ in range(5):
        s2.frame(1 / 30)
    assert s2.replay_i > 0 and s2.ep.t == 0.0  # oynatma bölümü ilerletmez
