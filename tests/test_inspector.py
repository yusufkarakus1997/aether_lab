"""Brain Inspector ve arayüzün simülasyon durumunu DEĞİŞTİRMEDİĞİNİN kanıtı."""

import os
import pickle

import numpy as np
import pytest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
pygame = pytest.importorskip("pygame")

from aether import app as app_mod  # noqa: E402
from aether.brain import BrainSpec  # noqa: E402
from aether.config import SimConfig  # noqa: E402
from aether.world import World  # noqa: E402


def _key(k):
    return pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode="", scancode=0)


@pytest.fixture
def make_app():
    apps = []

    def make(kind="instinct", seed=3):
        a = app_mod.App(SimConfig(seed=seed), BrainSpec(kind))
        apps.append(a)
        return a

    yield make
    pygame.quit()


@pytest.mark.parametrize("kind", ["instinct", "logic", "neural"])
def test_rendering_does_not_mutate_world(make_app, kind):
    """Dünyanın tamamı (RNG durumu, defter, istatistik, beyin) çizimden önce ve sonra bayt düzeyinde aynı."""
    a = make_app(kind)
    a.world.run(300)
    a.ui.selected = int(np.flatnonzero(a.world.population.alive)[0])
    a.ui.show_vision = True
    a.ui.mouse = a.renderer.INSPECTOR.center
    before = pickle.dumps(a.world)
    for _ in range(3):
        a.render()
    a.ui.show_help = True
    a.render()
    assert pickle.dumps(a.world) == before


@pytest.mark.parametrize("kind", ["logic", "neural"])
def test_gui_run_equals_headless_run(make_app, kind):
    a = make_app(kind, seed=4)
    a.speed_idx = app_mod.SPEEDS.index(16.0)
    a.ui.show_vision = True
    a.ui.selected = 0
    a.run(max_frames=25)  # 16× → kare başına 8 adım
    assert a.world.step_count == 200
    w = World(SimConfig(seed=4), brain=BrainSpec(kind).factory())
    w.run(200)
    for k, v in w.snapshot().items():
        np.testing.assert_array_equal(a.world.snapshot()[k], v, err_msg=k)


def test_brain_cycle_and_tab_selection(make_app):
    a = make_app("instinct", seed=6)
    kinds = []
    for _ in range(3):
        a.handle_event(_key(pygame.K_b))
        kinds.append(a.world.brain.kind)
        assert a.world.cfg.seed == 6 and a.world.step_count == 0
    assert kinds == ["logic", "neural", "instinct"]
    a.handle_event(_key(pygame.K_TAB))
    first = a.ui.selected
    a.handle_event(_key(pygame.K_TAB))
    assert first is not None and a.ui.selected != first


def test_neural_node_tooltip(make_app):
    a = make_app("neural")
    a.world.run(60)
    a.ui.selected = 0
    insp = a.renderer.inspector
    x, y = insp._layout(a.world.brain.sizes)[1][0]
    a.ui.mouse = (int(x), int(y))
    a.render()
    assert insp._tooltip and any("bias" in t for t in insp._tooltip)


def test_inspector_with_dead_selection_and_extinction(make_app):
    a = make_app("logic")
    a.world.run(30)
    a.ui.selected = 0
    a.world.population.energy[:] = 0.0
    a.world.step()  # herkes ölür
    assert a.world.extinct
    a.render()  # hata vermemeli
