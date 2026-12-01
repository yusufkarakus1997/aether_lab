"""Civilization Inspector: salt-okur gözlem, canlı kontrollerin günlüğe yazılması ve yeniden oynatılması,
sandbox kayıtlarının bilimsel koşulardan ayrılması, gerçek zamanlı kare süresi."""

import os
import pickle
import time

import numpy as np
import pytest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
pygame = pytest.importorskip("pygame")

from aether import app as app_mod  # noqa: E402
from aether.civilization import replay_civ  # noqa: E402
from aether.config import SimConfig  # noqa: E402
from aether.experiments.civ_batch import conditions  # noqa: E402


def _key(k):
    return pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode="", scancode=0)


@pytest.fixture
def civ_app(tmp_path, monkeypatch):
    monkeypatch.setattr(app_mod, "RUNS_DIR", tmp_path)
    a = app_mod.App(SimConfig(), evo=conditions()["F-V04"])
    a.restart(41_908)
    a.world.run(1200, stop_on_extinction=False)
    yield a
    pygame.quit()


def test_ui_world_is_sandbox_and_modes_cycle(civ_app):
    a = civ_app
    assert a.world.civ.mode == "sandbox"
    seen = []
    for _ in range(3):
        a.handle_event(_key(pygame.K_g))
        seen.append(a.ui.inspector_mode)
    assert seen == ["evo", "civ", "brain"]


def test_rendering_never_mutates_world(civ_app):
    a = civ_app
    a.select_next()
    for mode in ("civ", "brain", "evo"):
        a.ui.inspector_mode = mode
        for cm in ("lineage", "community", "energy"):
            a.ui.color_mode = cm
            a.ui.group_filter = True
            a.ui.show_heat = True
            before = pickle.dumps(a.world)
            a.render()
            assert pickle.dumps(a.world) == before, (mode, cm)


def test_view_keys_do_not_log_but_controls_do_and_replay(civ_app):
    a = civ_app
    w = a.world
    n0 = len(w.events.of_type("intervention"))
    for k in (pygame.K_c, pygame.K_k, pygame.K_x):
        a.handle_event(_key(k))
    assert len(w.events.of_type("intervention")) == n0
    for k in (pygame.K_i, pygame.K_0, pygame.K_m, pygame.K_LEFTBRACKET, pygame.K_y, pygame.K_6):
        a.handle_event(_key(k))
        w.run(60, stop_on_extinction=False)
    ev = w.events.of_type("intervention")
    assert [e["param"] for e in ev[n0:]] == ["comm_mode", "comm_noise", "memory_reset", "share_efficiency", "cycles",
                                              "food_spawn_rate"]
    assert all(e["source"] == "ui" for e in ev[n0:])
    c = conditions()["F-V04"]
    r = replay_civ(c.sim_config(41_908), c.eco, c.founders, c.layout, w.civ.__class__(**{**w.civ.__dict__,
                   "comm": c.civ.comm, "share": c.civ.share, "mode": "sandbox"}), w.events.events, w.step_count)
    for k, v in w.snapshot().items():
        np.testing.assert_array_equal(v, r.snapshot()[k], err_msg=k)


def test_inspector_hitboxes_select_partners(civ_app):
    a = civ_app
    live = a.world.living()
    a.select_id(int(a.world.slot_id[live[0]]))
    a.ui.inspector_mode = "civ"
    a.render()
    hb = a.renderer.civ_inspector.hitboxes
    assert hb
    r, ident = hb[-1]
    a.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(r.centerx * a.view_scale, r.centery * a.view_scale)))
    assert a.ui.selected_id == ident


def test_sandbox_save_is_separated(civ_app, tmp_path):
    out = civ_app.save()
    assert out.parent == tmp_path / "sandbox"
    assert (out / "checkpoint.pkl").exists() and (out / "events.jsonl").exists()
    assert '"mode": "sandbox"' in (out / "config.json").read_text()


def test_realtime_frame_budget(civ_app):
    a = civ_app
    a.ui.inspector_mode = "civ"
    a.select_next()
    t0 = time.perf_counter()
    for _ in range(20):
        a.world.step()
        a.render()
    per = (time.perf_counter() - t0) / 20
    assert per < 0.1, f"kare başına {1000 * per:.0f} ms (boşta ~8 ms; tam yük altında da 10 kare/s üstü)"
