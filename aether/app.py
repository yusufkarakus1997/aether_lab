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
"""

from __future__ import annotations

import json
import os
from dataclasses import asdict, replace
from datetime import datetime
from pathlib import Path

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import pygame  # noqa: E402

from aether.config import SimConfig  # noqa: E402
from aether.sensors import sense  # noqa: E402
from aether.viz.renderer import Renderer, UIState  # noqa: E402
from aether.world import World  # noqa: E402

SPEEDS = (0.25, 0.5, 1.0, 2.0, 4.0, 8.0, 16.0, 32.0, 64.0)
RUNS_DIR = Path(__file__).resolve().parents[1] / "runs"
MESSAGE_FRAMES = 180


class App:
    def __init__(self, cfg: SimConfig, fps: int = 60):
        pygame.display.init()
        pygame.font.init()
        self.screen = pygame.display.set_mode((Renderer.WIN_W, Renderer.WIN_H))
        pygame.display.set_caption("AETHER v0.1 — Origin of Life")
        self.clock = pygame.time.Clock()
        self.fps = fps
        self.base_cfg = cfg
        self.renderer = Renderer(self.screen, cfg)
        self.ui = UIState()
        self.speed_idx = SPEEDS.index(1.0)
        self.message_timer = 0
        self.restart(cfg.seed)

    # ---------------------------------------------------------------- durum
    def restart(self, seed: int) -> None:
        self.world = World(replace(self.base_cfg, seed=seed))
        self.step_acc = 0.0
        self.ui.selected = None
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

    def save(self) -> Path:
        """İstatistik CSV'si + ekran görüntüsü + parametreler (tekrar üretilebilirlik)."""
        w = self.world
        out = RUNS_DIR / f"{datetime.now():%Y%m%d-%H%M%S}_seed{w.cfg.seed}_t{w.time:.0f}s"
        out.mkdir(parents=True, exist_ok=True)
        w.stats.to_csv(out / "stats.csv")
        pygame.image.save(self.screen, str(out / "screenshot.png"))
        (out / "config.json").write_text(json.dumps(asdict(w.cfg), indent=2))
        return out

    # ---------------------------------------------------------------- girdi
    def handle_event(self, ev: pygame.event.Event) -> bool:
        """False dönerse uygulama kapanır."""
        if ev.type == pygame.QUIT:
            return False
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            self.select_at(*ev.pos)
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
        elif k == pygame.K_v:
            self.ui.show_vision = not self.ui.show_vision
        elif k == pygame.K_h:
            self.ui.show_help = not self.ui.show_help
        elif k == pygame.K_s:
            out = self.save()
            self.notify(f"Kaydedildi: runs/{out.name}")
        return True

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

    # ------------------------------------------------------------- döngü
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
            w = self.world
            perception = sense(w.population, w.food.pos, w.cfg)
            self.renderer.draw(w, self.ui, perception)
            pygame.display.flip()
            self.clock.tick(self.fps)
            frames += 1
            if max_frames is not None and frames >= max_frames:
                break
        pygame.quit()


def run_app(cfg: SimConfig) -> None:
    App(cfg).run()
