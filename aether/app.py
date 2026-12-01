"""Etkileşimli Pygame uygulaması: olay döngüsü ve kontroller.

Sabit zaman adımı ve hız kontrolü
---------------------------------
Ekran saniyede FPS kare çizer; simülasyon ise her adımda sabit Δt ilerler.
"Hız ×k" demek, gerçek zamanın her saniyesinde k simülasyon saniyesi
geçmesi demektir:

    kare başına adım = k / (FPS · Δt)       (ör. 1× → 60 FPS'de 0.5 adım)

Kesirli kısım bir biriktiricide (accumulator) tutulur. Hız değişince Δt
DEĞİŞMEZ; yalnızca adım sayısı değişir. Bu yüzden 1× ile 64× aynı seed'de
birebir aynı geçmişi üretir — determinizm hızdan bağımsızdır.

Tuval ve pencere
----------------
Her şey sabit boyutlu bir tuvale (1744×792) çizilir. Masaüstü daha küçükse
pencere orantılı küçültülür ve tuval her karede ölçeklenerek kopyalanır;
fare koordinatları aynı oranla tuvale geri çevrilir.
"""

from __future__ import annotations

import json
import os
from dataclasses import asdict, replace
from datetime import datetime
from pathlib import Path

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import pygame  # noqa: E402

from aether.brain import DEFAULT_MODEL, BrainSpec  # noqa: E402
from aether.config import SimConfig  # noqa: E402
from aether.ecosystem import EvoWorld, save_checkpoint  # noqa: E402
from aether.sensors import sense  # noqa: E402
from aether.viz.renderer import Renderer, UIState  # noqa: E402
from aether.world import World  # noqa: E402

SPEEDS = (0.25, 0.5, 1.0, 2.0, 4.0, 8.0, 16.0, 32.0, 64.0)
INTERVENTION_KEYS = (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5, pygame.K_6, pygame.K_7, pygame.K_8)
CIV_KEYS = (pygame.K_c, pygame.K_k, pygame.K_x, pygame.K_i, pygame.K_9, pygame.K_0, pygame.K_m, pygame.K_LEFTBRACKET,
            pygame.K_RIGHTBRACKET, pygame.K_y)
RUNS_DIR = Path(__file__).resolve().parents[1] / "runs"
MESSAGE_FRAMES = 180


def _window_scale(w: int, h: int) -> float:
    try:
        dw, dh = pygame.display.get_desktop_sizes()[0]
    except (pygame.error, IndexError):
        return 1.0
    if dw <= 0 or dh <= 0:
        return 1.0
    return min(1.0, (dw - 40) / w, (dh - 90) / h)


class App:
    def __init__(self, cfg: SimConfig, spec: BrainSpec | None = None, fps: int = 60, evo=None):
        pygame.display.init()
        pygame.font.init()
        W, H = Renderer.WIN_W, Renderer.WIN_H
        self.view_scale = _window_scale(W, H)
        self.window = pygame.display.set_mode((round(W * self.view_scale), round(H * self.view_scale)))
        self.screen = pygame.Surface((W, H)) if self.view_scale < 1.0 else self.window  # çizim tuvali
        self.evo_condition = evo  # V0.3: EvoCondition verilirse ekosistem modu
        pygame.display.set_caption("AETHER v0.4 — Civilization" if hasattr(evo, "civ") else
                                   ("AETHER v0.3 — Genesis" if evo else "AETHER v0.2 — The First Brain"))
        self.clock = pygame.time.Clock()
        self.fps = fps
        self.base_cfg = cfg
        spec = spec or BrainSpec()
        self.specs = [
            spec if spec.kind == "instinct" else BrainSpec("instinct"),
            spec if spec.kind == "logic" else BrainSpec("logic", hunger_threshold=cfg.hunger_threshold),
            spec if spec.kind == "neural" else BrainSpec("neural", weights=str(DEFAULT_MODEL) if DEFAULT_MODEL.exists() else None),
        ]
        self.spec_idx = [s.kind for s in self.specs].index(spec.kind)
        self.renderer = Renderer(self.screen, cfg)
        self.ui = UIState()
        self.speed_idx = SPEEDS.index(1.0)
        self.message_timer = 0
        self.restart(cfg.seed)

    # ---------------------------------------------------------------- durum
    @property
    def spec(self) -> BrainSpec:
        return self.specs[self.spec_idx]

    @property
    def evo(self) -> bool:
        return self.evo_condition is not None

    @property
    def civ(self) -> bool:
        return hasattr(self.evo_condition, "civ")

    def restart(self, seed: int) -> None:
        if self.civ:  # V0.4: arayüz koşuları HER ZAMAN sandbox (kontrollü bilimsel koşulardan ayrı)
            from aether.civilization import CivWorld

            c = self.evo_condition
            self.world = CivWorld(c.sim_config(seed), c.eco, c.founders, c.layout, replace(c.civ, mode="sandbox"))
            self.world.condition_name = c.name
            from aether.viz.civilization import CivState

            self.renderer.civ_state = CivState()
        elif self.evo:
            c = self.evo_condition
            self.world = EvoWorld(c.sim_config(seed), c.eco, c.founders)
            self.world.condition_name = c.name
        else:
            self.world = World(replace(self.base_cfg, seed=seed), brain=self.spec.factory())
        self.step_acc = 0.0
        self.ui.selected = None
        self.ui.selected_id = None
        self.ui.paused = False

    @property
    def steps_per_frame(self) -> float:
        return SPEEDS[self.speed_idx] / (self.fps * self.world.cfg.dt)

    def notify(self, text: str) -> None:
        self.ui.message = text
        self.message_timer = MESSAGE_FRAMES

    def update(self) -> None:
        if self.ui.paused or self.world.extinct:
            return
        self.step_acc += self.steps_per_frame
        n = int(self.step_acc)
        self.step_acc -= n
        for _ in range(n):
            self.world.step()
            if self.world.extinct:
                break
        self._sync_selection()

    def _sync_selection(self) -> None:
        """Ekosistemde slotlar yeniden kullanılır: seçimi kalıcı birey kimliğinden yeniden bul."""
        if self.evo and self.ui.selected_id is not None:
            slot = self.world.registry.slot[self.ui.selected_id]
            self.ui.selected = slot if slot >= 0 else None

    def select_id(self, ident: int) -> None:
        self.ui.selected_id = int(ident)
        self._sync_selection()

    def save(self) -> Path:
        """İstatistik CSV'si + ekran görüntüsü + parametreler (tekrar üretilebilirlik)."""
        w = self.world
        base = RUNS_DIR / "sandbox" if self.civ else RUNS_DIR  # sandbox kayıtları bilimsel koşulardan ayrı
        out = base / f"{datetime.now():%Y%m%d-%H%M%S}_seed{w.cfg.seed}_t{w.time:.0f}s"
        out.mkdir(parents=True, exist_ok=True)
        w.stats.to_csv(out / "stats.csv", full=True)
        pygame.image.save(self.screen, str(out / "screenshot.png"))
        info = {**asdict(w.cfg), "brain": asdict(self.spec), "ledger": w.ledger.totals()}
        if self.evo:
            info["ecosystem"] = w.describe()
            if self.civ:
                info["mode"] = "sandbox"
                info["condition"] = self.evo_condition.name
            save_checkpoint(w, out / "checkpoint.pkl")
            with (out / "events.jsonl").open("w") as f:
                for e in w.events.events:
                    f.write(json.dumps(e, ensure_ascii=False, default=float) + "\n")
        (out / "config.json").write_text(json.dumps(info, indent=2, ensure_ascii=False, default=float))
        return out

    # ---------------------------------------------------------------- girdi
    def handle_event(self, ev: pygame.event.Event) -> bool:
        """False dönerse uygulama kapanır."""
        if ev.type == pygame.QUIT:
            return False
        if ev.type == pygame.MOUSEMOTION:
            self.ui.mouse = self._to_canvas(ev.pos)
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            pos = self._to_canvas(ev.pos)
            ident = None
            if self.evo and self.ui.inspector_mode == "evo":
                ident = self.renderer.evo_inspector.hit(pos)
            elif self.civ and self.ui.inspector_mode == "civ":
                ident = self.renderer.civ_inspector.hit(pos)
            if ident is not None:
                self.select_id(ident)
            else:
                self.select_at(*pos)
        if ev.type != pygame.KEYDOWN:
            return True

        k = ev.key
        if k in (pygame.K_q,) or (k == pygame.K_ESCAPE and not self.ui.show_help):
            return False
        if k == pygame.K_ESCAPE:
            self.ui.show_help = False
        elif k == pygame.K_SPACE:
            self.ui.paused = not self.ui.paused
        elif k in (pygame.K_UP, pygame.K_PLUS, pygame.K_EQUALS, pygame.K_KP_PLUS):
            self.speed_idx = min(self.speed_idx + 1, len(SPEEDS) - 1)
        elif k in (pygame.K_DOWN, pygame.K_MINUS, pygame.K_KP_MINUS):
            self.speed_idx = max(self.speed_idx - 1, 0)
        elif k in (pygame.K_RIGHT, pygame.K_PERIOD):
            if self.ui.paused and not self.world.extinct:
                self.world.step()
        elif k == pygame.K_r:
            self.restart(self.world.cfg.seed)
            self.notify(f"Yeniden başlatıldı (seed {self.world.cfg.seed})")
        elif k == pygame.K_n:
            self.restart(self.world.cfg.seed + 1)
            self.notify(f"Yeni deney: seed {self.world.cfg.seed}")
        elif self.evo and k in INTERVENTION_KEYS:
            self._intervene_key(k)
        elif k == pygame.K_g and self.evo:
            modes = ("brain", "evo", "civ") if self.civ else ("brain", "evo")
            self.ui.inspector_mode = modes[(modes.index(self.ui.inspector_mode) + 1) % len(modes)]
        elif self.civ and k in CIV_KEYS:
            self._civ_key(k)
        elif k == pygame.K_l and self.evo:
            self.ui.lineage_colors = not self.ui.lineage_colors
        elif k == pygame.K_f:
            self.ui.show_heat = not self.ui.show_heat
        elif k == pygame.K_b and self.evo:
            self.notify("Ekosistem modunda her canlının beyni kendi genomundan gelir")
        elif k == pygame.K_b:
            self.spec_idx = (self.spec_idx + 1) % len(self.specs)
            self.restart(self.world.cfg.seed)
            self.notify(f"Beyin: {self.world.brain.label} (seed {self.world.cfg.seed})")
        elif k == pygame.K_TAB:
            self.select_next()
        elif k == pygame.K_v:
            self.ui.show_vision = not self.ui.show_vision
        elif k == pygame.K_h:
            self.ui.show_help = not self.ui.show_help
        elif k == pygame.K_s:
            out = self.save()
            self.notify(f"Kaydedildi: runs/{out.name}")
        return True

    def _to_canvas(self, pos) -> tuple[int, int]:
        return (round(pos[0] / self.view_scale), round(pos[1] / self.view_scale))

    def select_at(self, sx: int, sy: int) -> None:
        if not self.renderer.world_rect.collidepoint(sx, sy):
            return
        x, y = self.renderer.to_world(sx, sy)
        pop = self.world.population
        d2 = (pop.pos[:, 0] - x) ** 2 + (pop.pos[:, 1] - y) ** 2
        d2[~pop.alive] = float("inf")
        i = int(d2.argmin()) if pop.n else -1
        hit = i >= 0 and d2[i] <= (3 * pop.radius) ** 2
        self.ui.selected = i if hit else None
        if self.evo:
            self.ui.selected_id = int(self.world.slot_id[i]) if hit else None

    def select_next(self) -> None:
        alive = [int(i) for i in self.world.population.alive.nonzero()[0]]
        if not alive:
            self.ui.selected = None
            return
        cur = self.ui.selected if self.ui.selected is not None else -1
        later = [i for i in alive if i > cur]
        self.ui.selected = later[0] if later else alive[0]
        if self.evo:
            self.ui.selected_id = int(self.world.slot_id[self.ui.selected])

    def _civ_key(self, k) -> None:
        """V0.4 canlı kontroller. Görünüm tuşları (C/K/X) dünyayı değiştirmez; diğerleri müdahaledir ve günlüğe yazılır."""
        w, ui = self.world, self.ui
        if k == pygame.K_c:
            ui.show_comm = not ui.show_comm
            return
        if k == pygame.K_k:
            order = ("lineage", "community", "energy")
            ui.color_mode = order[(order.index(ui.color_mode) + 1) % 3]
            self.notify(f"Renk: {ui.color_mode}")
            return
        if k == pygame.K_x:
            ui.group_filter = not ui.group_filter
            return
        civ = w.civ
        change = {
            pygame.K_i: ("comm_mode", {"on": "off", "off": "scrambled", "scrambled": "on"}[civ.comm.mode]),
            pygame.K_9: ("comm_noise", max(0.0, round(civ.comm.noise - 0.05, 3))),
            pygame.K_0: ("comm_noise", round(civ.comm.noise + 0.05, 3)),
            pygame.K_m: ("memory_reset", True),
            pygame.K_LEFTBRACKET: ("share_efficiency", max(0.0, round(civ.share.efficiency - 0.1, 2))),
            pygame.K_RIGHTBRACKET: ("share_efficiency", min(1.0, round(civ.share.efficiency + 0.1, 2))),
            pygame.K_y: ("cycles", w._cycle_start is None),
        }[k]
        try:
            w.intervene(source="ui", **{change[0]: change[1]})
            self.notify(f"Müdahale: {change[0]} = {change[1]} (olay günlüğüne yazıldı)")
        except (ValueError, RuntimeError) as e:
            self.notify(f"Reddedildi: {e}")

    def _intervene_key(self, k) -> None:
        """1–8: parametre müdahalesi. Her değişiklik olay günlüğüne zaman damgasıyla yazılır."""
        w = self.world
        eco, cfg = w.eco, w.cfg
        param, value = {
            pygame.K_1: ("mutation_prob", max(0.0, round(eco.mutation_prob - 0.02, 4))),
            pygame.K_2: ("mutation_prob", min(1.0, round(eco.mutation_prob + 0.02, 4))),
            pygame.K_3: ("mutation_sigma", max(0.0, round(eco.mutation_sigma - 0.01, 4))),
            pygame.K_4: ("mutation_sigma", round(eco.mutation_sigma + 0.01, 4)),
            pygame.K_5: ("food_spawn_rate", round(cfg.food_spawn_rate / 1.25, 4)),
            pygame.K_6: ("food_spawn_rate", round(cfg.food_spawn_rate * 1.25, 4)),
            pygame.K_7: ("repro_energy", eco.repro_energy - 5.0),
            pygame.K_8: ("repro_energy", min(cfg.energy_max, eco.repro_energy + 5.0)),
        }[k]
        try:
            w.intervene(source="ui", **{param: value})
            self.notify(f"Müdahale: {param} = {value:g} (olay günlüğüne yazıldı)")
        except ValueError as e:
            self.notify(f"Reddedildi: {e}")

    # ------------------------------------------------------------- döngü
    def render(self) -> None:
        w = self.world
        perception = sense(w.population, w.food.pos, w.cfg)
        self.renderer.draw(w, self.ui, perception)
        if self.screen is not self.window:
            pygame.transform.smoothscale(self.screen, self.window.get_size(), self.window)

    def run(self, max_frames: int | None = None) -> None:
        frames = 0
        running = True
        while running:
            for ev in pygame.event.get():
                running = self.handle_event(ev) and running
            self.update()
            self.ui.speed = SPEEDS[self.speed_idx]
            if self.message_timer > 0:
                self.message_timer -= 1
                if self.message_timer == 0:
                    self.ui.message = ""
            self.render()
            pygame.display.flip()
            self.clock.tick(self.fps)
            frames += 1
            if max_frames is not None and frames >= max_frames:
                break
        pygame.quit()


def run_app(cfg: SimConfig, spec: BrainSpec | None = None, evo=None) -> None:
    App(cfg, spec, evo=evo).run()
