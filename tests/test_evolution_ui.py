"""Evolution Inspector: salt-okur gözlem, müdahale günlüğü, kalıcı seçim, tıklama."""

import os
import pickle

import numpy as np
import pytest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
pygame = pytest.importorskip("pygame")

from aether import app as app_mod  # noqa: E402
from aether.config import SimConfig  # noqa: E402
from aether.ecosystem import load_checkpoint  # noqa: E402
from aether.experiments.evo_batch import conditions  # noqa: E402


def _key(k):
    return pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode="", scancode=0)


@pytest.fixture
def evo_app(tmp_path, monkeypatch):
    monkeypatch.setattr(app_mod, "RUNS_DIR", tmp_path)
    a = app_mod.App(SimConfig(), evo=conditions()["B"])
    a.restart(31_020)
    a.world.run(1500)
    yield a
    pygame.quit()


def test_rendering_never_mutates_ecosystem(evo_app):
    a = evo_app
    reg = a.world.registry
    a.select_id(reg.alive_ids()[-1])
    a.ui.show_heat = True
    a.ui.mouse = a.renderer.INSPECTOR.center
    before = pickle.dumps(a.world)
    for mode in ("brain", "evo", "brain"):
        a.ui.inspector_mode = mode
        a.ui.lineage_colors = not a.ui.lineage_colors
        a.render()
    assert pickle.dumps(a.world) == before


def test_intervention_keys_are_logged_and_validated(evo_app):
    a = evo_app
    w = a.world
    p0, lam0 = w.eco.mutation_prob, w.cfg.food_spawn_rate
    a.handle_event(_key(pygame.K_2))
    a.handle_event(_key(pygame.K_6))
    assert w.eco.mutation_prob == pytest.approx(p0 + 0.02)
    assert w.cfg.food_spawn_rate == pytest.approx(lam0 * 1.25) and w.food.cfg.food_spawn_rate == w.cfg.food_spawn_rate
    ev = w.events.of_type("intervention")
    assert [e["param"] for e in ev] == ["mutation_prob", "food_spawn_rate"] and all(e["source"] == "ui" for e in ev)
    for _ in range(12):  # üreme eşiği 90 → çok düşürülünce doğrulama reddetmeli
        a.handle_event(_key(pygame.K_7))
    assert w.eco.repro_energy > w.eco.offspring_energy + w.eco.repro_cost
    assert a.ui.message.startswith("Reddedildi")


def test_toggles(evo_app):
    a = evo_app
    a.handle_event(_key(pygame.K_g))
    assert a.ui.inspector_mode == "evo"
    a.handle_event(_key(pygame.K_l))
    a.handle_event(_key(pygame.K_f))
    assert a.ui.lineage_colors is False and a.ui.show_heat is True
    a.render()


def test_selection_follows_identity_not_slot(evo_app):
    a = evo_app
    w = a.world
    ident = w.registry.alive_ids()[0]
    a.select_id(ident)
    slot = a.ui.selected
    assert w.slot_id[slot] == ident
    w.population.energy[slot] = 1e-9  # bu canlı bir sonraki adımda ölür
    a.ui.paused = False
    w.step()
    a._sync_selection()
    assert a.ui.selected is None and a.ui.selected_id == ident  # kayıt duruyor, slot yok
    a.ui.inspector_mode = "evo"
    a.render()  # ölü birey incelenebilir


def test_inspector_hitboxes_select_individuals(evo_app):
    a = evo_app
    a.select_id(a.world.registry.alive_ids()[-1])
    a.ui.inspector_mode = "evo"
    a.render()
    boxes = a.renderer.evo_inspector.hitboxes
    assert boxes
    rect, ident = boxes[0]
    pos = (round(rect.centerx * a.view_scale), round(rect.centery * a.view_scale))  # tuval → pencere
    a.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos))
    assert a.ui.selected_id == ident


def test_save_in_ecosystem_mode_writes_checkpoint_and_events(evo_app):
    a = evo_app
    a.world.intervene(source="ui", mutation_prob=0.2)
    a.render()
    out = a.save()
    names = {p.name for p in out.iterdir()}
    assert {"stats.csv", "screenshot.png", "config.json", "checkpoint.pkl", "events.jsonl"} <= names
    w2 = load_checkpoint(out / "checkpoint.pkl")
    assert w2.step_count == a.world.step_count and np.array_equal(w2.genomes, a.world.genomes)


def test_brain_inspector_shows_identity_and_lifetime_stats_not_slot_totals(evo_app, monkeypatch):
    """Slotlar yeniden kullanılır: Brain Inspector slot numarası ve slotun birikimli defteri yerine
    kalıcı kimliği ve bireyin YALNIZCA kendi ömrü boyunca olanları göstermeli."""
    a = evo_app
    w = a.world
    a.world.run(3000)
    newborn = [i for i in w.registry.alive_ids() if w.registry.parent[i] >= 0]
    assert newborn, "bu seed'de 4500 adımda doğum olmalı"
    ident = newborn[-1]
    slot = w.registry.slot[ident]
    a.select_id(ident)
    a.ui.inspector_mode = "brain"
    texts = []

    class _Spy:
        def __init__(self, font):
            self._f = font

        def render(self, text, *args, **kw):
            texts.append(text)
            return self._f.render(text, *args, **kw)

        def __getattr__(self, name):
            return getattr(self._f, name)

    ins = a.renderer.inspector
    for name in ("font", "font_bold", "font_small"):
        monkeypatch.setattr(ins, name, _Spy(getattr(ins, name)))
    a.render()
    joined = "\n".join(texts)
    assert f"Birey #{ident}" in joined
    life = w._life_stats(slot)
    assert life["eaten"] < w.ledger.eaten[slot]  # slot daha önce başka bireylerce kullanıldı
    assert f"#{ident}: yedi {life['eaten']:.0f} " in joined
