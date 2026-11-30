"""Pygame arayüzü için duman testi (ekransız: SDL_VIDEODRIVER=dummy)."""

import os

import pytest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
pygame = pytest.importorskip("pygame")

from aether import app as app_mod  # noqa: E402
from aether.config import SimConfig  # noqa: E402
from aether.sensors import sense  # noqa: E402


def _key(k):
    return pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode="", scancode=0)


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setattr(app_mod, "RUNS_DIR", tmp_path)
    a = app_mod.App(SimConfig(seed=1))
    yield a
    pygame.quit()


def test_controls(app):
    assert app.handle_event(_key(pygame.K_UP))
    assert app_mod.SPEEDS[app.speed_idx] == 2.0
    app.handle_event(_key(pygame.K_SPACE))
    assert app.ui.paused
    app.handle_event(_key(pygame.K_RIGHT))  # tek adım
    assert app.world.step_count == 1
    app.handle_event(_key(pygame.K_n))
    assert app.world.cfg.seed == 2 and app.world.step_count == 0 and not app.ui.paused
    app.handle_event(_key(pygame.K_r))
    assert app.world.cfg.seed == 2
    assert not app.handle_event(_key(pygame.K_q))


def test_frames_render_and_advance(app):
    app.speed_idx = app_mod.SPEEDS.index(8.0)
    app.ui.show_vision = True
    app.ui.selected = 0
    app.run(max_frames=20)  # 8× → 20 karede 80 adım
    assert app.world.step_count == 80


def test_save(app):
    w = app.world
    w.run(30)
    app.renderer.draw(w, app.ui, sense(w.population, w.food.pos, w.cfg))
    out = app.save()
    assert {p.name for p in out.iterdir()} == {"stats.csv", "screenshot.png", "config.json"}
