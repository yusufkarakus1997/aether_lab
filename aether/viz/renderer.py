"""Dünyayı ve yan paneli çizer. Simülasyon durumunu yalnızca OKUR.

Koordinat dönüşümü
------------------
Simülasyon standart matematik eksenlerini kullanır (y yukarı, açılar saat
yönü tersine). Ekranda ise y aşağı doğru artar. Dönüşüm:

    sx = ox + s·x
    sy = oy + s·(H − y)        (y eksenini ters çevir)

Bu sayede fizik ve geometri kodu ekran ayrıntısından bağımsız kalır.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pygame

from aether import __version__
from aether.config import SimConfig
from aether.energy import metabolic_rate
from aether.sensors import Perception
from aether.stats import kaplan_meier, median_survival
from aether.viz import theme
from aether.viz.charts import LineChart, step_points
from aether.world import World

CORPSE_SECONDS = 4.0
HELP_LINES = (
    "KONTROLLER",
    "",
    "SPACE        duraklat / devam",
    "↑ / ↓        simülasyon hızı (0.25× … 64×)",
    "→            tek adım (duraklatılmışken)",
    "R            aynı seed ile yeniden başlat",
    "N            yeni seed (seed + 1)",
    "V            tüm görüş konilerini göster",
    "Sol tık      canlı seç / bırak",
    "S            istatistik + ekran görüntüsü kaydet",
    "H            bu yardımı aç / kapat",
    "Q / ESC      çıkış",
    "",
    "RENKLER",
    "",
    "Canlı rengi  enerji: kırmızı (az) → sarı → turkuaz (dolu)",
    "Yeşil nokta  besin",
    "Gri halka    yakın zamanda ölen canlı",
)


@dataclass
class UIState:
    paused: bool = False
    speed: float = 1.0
    show_vision: bool = False
    show_help: bool = False
    selected: int | None = None
    message: str = ""


class Renderer:
    WIN_W, WIN_H = 1420, 792
    VIEW = pygame.Rect(12, 42, 1000, 700)
    PANEL = pygame.Rect(1024, 42, 384, 700)

    def __init__(self, screen: pygame.Surface, cfg: SimConfig):
        self.screen = screen
        self.font = theme.load_font(13)
        self.font_bold = theme.load_font(13, bold=True)
        self.font_title = theme.load_font(16, bold=True)
        self.overlay = pygame.Surface(self.VIEW.size, pygame.SRCALPHA)
        self.set_world(cfg)

        x, w = self.PANEL.x, self.PANEL.w
        self.chart_pop = LineChart(pygame.Rect(x, 158, w, 150), "Canlı sayısı")
        self.chart_energy = LineChart(pygame.Rect(x, 314, w, 150), "Ortalama enerji")
        self.chart_surv = LineChart(pygame.Rect(x, 470, w, 150), "Hayatta kalma S(t) · Kaplan–Meier")

    # ------------------------------------------------------------ dönüşümler
    def set_world(self, cfg: SimConfig) -> None:
        self.cfg = cfg
        self.scale = min(self.VIEW.w / cfg.world_width, self.VIEW.h / cfg.world_height)
        w, h = cfg.world_width * self.scale, cfg.world_height * self.scale
        self.world_rect = pygame.Rect(0, 0, round(w), round(h))
        self.world_rect.center = self.VIEW.center

    def to_screen(self, x: float, y: float) -> tuple[float, float]:
        return (
            self.world_rect.x + x * self.scale,
            self.world_rect.y + (self.cfg.world_height - y) * self.scale,
        )

    def to_world(self, sx: float, sy: float) -> tuple[float, float]:
        return (
            (sx - self.world_rect.x) / self.scale,
            self.cfg.world_height - (sy - self.world_rect.y) / self.scale,
        )

    # ------------------------------------------------------------------ çizim
    def draw(self, world: World, ui: UIState, perception: Perception) -> None:
        self.screen.fill(theme.BG)
        self._draw_world(world, ui, perception)
        self._draw_top_bar(world, ui)
        self._draw_panel(world, ui, perception)
        self._draw_bottom_bar()
        if world.extinct:
            self._draw_center_box(
                ["TÜM CANLILAR ÖLDÜ", "", f"t = {world.time:.1f} s", "R: yeniden başlat · N: yeni seed"]
            )
        elif ui.show_help:
            self._draw_center_box(HELP_LINES, align_left=True)

    def _draw_world(self, world: World, ui: UIState, per: Perception) -> None:
        cfg, pop, scr = world.cfg, world.population, self.screen
        pygame.draw.rect(scr, theme.WORLD_BG, self.world_rect)
        pygame.draw.rect(scr, theme.WORLD_BORDER, self.world_rect, 1)
        s = self.scale

        # Görüş konileri (yarı saydam katman)
        cone_ids = np.flatnonzero(pop.alive) if ui.show_vision else []
        if ui.selected is not None and pop.alive[ui.selected] and not ui.show_vision:
            cone_ids = [ui.selected]
        if len(cone_ids):
            self.overlay.fill((0, 0, 0, 0))
            off = self.VIEW.topleft
            for i in cone_ids:
                pts = self._cone_points(pop.pos[i], pop.heading[i], cfg)
                local = [(x - off[0], y - off[1]) for x, y in pts]
                pygame.draw.polygon(self.overlay, theme.VISION_FILL, local)
                pygame.draw.polygon(self.overlay, theme.VISION_EDGE, local, 1)
            scr.blit(self.overlay, off)

            for i in cone_ids:  # algılanan besine çizgi
                j = per.food_index[i]
                if j >= 0:
                    pygame.draw.line(
                        scr, theme.SENSE_LINE, self.to_screen(*pop.pos[i]), self.to_screen(*world.food.pos[j]), 1
                    )

        fr = max(2, round(cfg.food_radius * s))
        for x, y in world.food.pos:
            pygame.draw.circle(scr, theme.FOOD, self.to_screen(x, y), fr)

        r = max(3, round(pop.radius * s))
        now = world.time
        for i in range(pop.n):
            c = self.to_screen(*pop.pos[i])
            if not pop.alive[i]:
                if now - pop.death_time[i] < CORPSE_SECONDS:
                    pygame.draw.circle(scr, theme.TEXT_DIM, c, r, 1)
                continue
            col = theme.energy_color(pop.energy[i] / cfg.energy_max)
            pygame.draw.circle(scr, col, c, r)
            h = pop.heading[i]
            tip = self.to_screen(pop.pos[i, 0] + 1.7 * pop.radius * math.cos(h), pop.pos[i, 1] + 1.7 * pop.radius * math.sin(h))
            pygame.draw.line(scr, theme.HEADING, c, tip, 2)
            if i == ui.selected:
                pygame.draw.circle(scr, theme.SELECT, c, r + 4, 1)

    def _cone_points(self, p: np.ndarray, heading: float, cfg: SimConfig, segments: int = 18):
        R, half = cfg.vision_range, 0.5 * cfg.vision_fov
        pts = [self.to_screen(*p)]
        for a in np.linspace(heading - half, heading + half, segments):
            pts.append(self.to_screen(p[0] + R * math.cos(a), p[1] + R * math.sin(a)))
        return pts

    def _draw_top_bar(self, world: World, ui: UIState) -> None:
        scr = self.screen
        scr.blit(self.font_title.render(f"AETHER v{__version__} · Origin of Life", True, theme.TEXT), (12, 11))
        state, col = ("DURAKLATILDI", theme.WARN) if ui.paused else ("ÇALIŞIYOR", theme.ACCENT)
        text = f"seed {world.cfg.seed}   t = {world.time:.1f} s   adım {world.step_count}   hız {ui.speed:g}×"
        img = self.font.render(text, True, theme.TEXT_DIM)
        scr.blit(img, (self.VIEW.right - img.get_width() - 140, 14))
        st = self.font_bold.render(state, True, col)
        scr.blit(st, (self.VIEW.right - st.get_width(), 14))
        if ui.message:
            m = self.font.render(ui.message, True, theme.ACCENT)
            scr.blit(m, (self.PANEL.x, 14))

    def _draw_bottom_bar(self) -> None:
        text = "SPACE duraklat   ↑↓ hız   → tek adım   R yeniden   N yeni seed   V görüş   S kaydet   H yardım   Q çıkış"
        self.screen.blit(self.font.render(text, True, theme.TEXT_DIM), (12, self.VIEW.bottom + 14))

    def _draw_panel(self, world: World, ui: UIState, per: Perception) -> None:
        scr, pop, cfg, st = self.screen, world.population, world.cfg, world.stats
        x, y = self.PANEL.x, self.PANEL.y

        ages = pop.ages(world.time)
        dead = ~pop.alive
        km_t, km_s = kaplan_meier(ages, dead)
        med = median_survival(km_t, km_s)
        mean_e = float(pop.energy[pop.alive].mean()) if pop.alive.any() else 0.0

        box = pygame.Rect(x, y, self.PANEL.w, 108)
        pygame.draw.rect(scr, theme.PANEL_BG, box, border_radius=6)
        rows = (
            ("Canlı", f"{pop.n_alive} / {pop.n}"),
            ("Ort. enerji", f"{mean_e:.1f} / {cfg.energy_max:g}"),
            ("Besin (dünyada)", f"{world.food.count}"),
            ("Yenen besin", f"{world.food_eaten}"),
            ("Medyan hayatta kalma", "—" if math.isnan(med) else f"{med:.1f} s"),
        )
        for k, (label, value) in enumerate(rows):
            yy = y + 8 + k * 19
            scr.blit(self.font.render(label, True, theme.TEXT_DIM), (x + 10, yy))
            v = self.font_bold.render(value, True, theme.TEXT)
            scr.blit(v, (box.right - v.get_width() - 10, yy))

        t_max = max(world.time, 10.0)
        self.chart_pop.draw(
            scr, self.font, [(st.time, st.alive, theme.SERIES_ALIVE, "")], x_max=t_max, y_max=max(pop.n, 1)
        )
        self.chart_energy.draw(
            scr, self.font, [(st.time, st.mean_energy, theme.SERIES_ENERGY, "")], x_max=t_max, y_max=cfg.energy_max
        )
        sx, sy = step_points(km_t, km_s, world.time)
        self.chart_surv.draw(
            scr,
            self.font,
            [(sx, sy, theme.SERIES_SURVIVAL, "")],
            x_max=t_max,
            y_max=1.0,
            y_fmt="{:.1f}",
        )
        self._draw_selected(world, ui, per, pygame.Rect(x, 626, self.PANEL.w, 116))

    def _draw_selected(self, world: World, ui: UIState, per: Perception, box: pygame.Rect) -> None:
        scr, pop, cfg = self.screen, world.population, world.cfg
        pygame.draw.rect(scr, theme.PANEL_BG, box, border_radius=6)
        i = ui.selected
        if i is None:
            scr.blit(self.font.render("Ayrıntı için bir canlıya tıkla.", True, theme.TEXT_DIM), (box.x + 10, box.y + 10))
            return
        status = "yaşıyor" if pop.alive[i] else "ÖLÜ"
        lines = [
            (f"Canlı #{i}  ({status})", theme.TEXT),
            (f"enerji {pop.energy[i]:6.1f}   hız {pop.speed[i]:5.1f}   yön {math.degrees(pop.heading[i]):5.0f}°", theme.TEXT_DIM),
            (f"yaş {pop.ages(world.time)[i]:7.1f} s   harcama {metabolic_rate(pop.speed[i], cfg):.2f} enerji/s", theme.TEXT_DIM),
        ]
        if per.food_seen[i]:
            lines.append((f"besin: {per.food_dist[i]:5.1f} birim, α = {math.degrees(per.food_angle[i]):+.0f}°", theme.SERIES_FOOD))
        else:
            lines.append(("besin: görüş alanında yok → gezinme (OU)", theme.TEXT_DIM))
        if per.neighbor_seen[i]:
            lines.append((f"komşu #{per.neighbor_index[i]}: {per.neighbor_dist[i]:5.1f} birim, α = {math.degrees(per.neighbor_angle[i]):+.0f}°", theme.TEXT_DIM))
        for k, (text, col) in enumerate(lines):
            scr.blit((self.font_bold if k == 0 else self.font).render(text, True, col), (box.x + 10, box.y + 8 + k * 20))

    def _draw_center_box(self, lines, align_left: bool = False) -> None:
        imgs = [self.font_bold.render(l, True, theme.TEXT) if l.isupper() else self.font.render(l, True, theme.TEXT) for l in lines]
        w = max(i.get_width() for i in imgs) + 48
        h = sum(max(i.get_height(), 8) + 4 for i in imgs) + 40
        rect = pygame.Rect(0, 0, w, h)
        rect.center = self.VIEW.center
        panel = pygame.Surface(rect.size, pygame.SRCALPHA)
        panel.fill((12, 15, 20, 230))
        self.screen.blit(panel, rect)
        pygame.draw.rect(self.screen, theme.WORLD_BORDER, rect, 1, border_radius=6)
        yy = rect.y + 20
        for img in imgs:
            xx = rect.x + 24 if align_left else rect.centerx - img.get_width() // 2
            self.screen.blit(img, (xx, yy))
            yy += max(img.get_height(), 8) + 4
