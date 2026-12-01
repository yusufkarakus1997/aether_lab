"""Dünyayı, popülasyon panelini ve Brain Inspector'ı çizer. Durumu yalnızca OKUR.

Yerleşim (mantıksal tuval 1744×792; ekrana sığmazsa app.py ölçekler):

    ┌──────────── dünya 1000×700 ────────────┐┌─ popülasyon ─┐┌─ beyin inceleyici ─┐
    │                                         ││ sayılar      ││ başlık             │
    │                                         ││ canlı sayısı ││ sinir ağı / kurallar│
    │                                         ││ ort. enerji  ││ karar              │
    │                                         ││ Kaplan–Meier ││ enerji geçmişi     │
    │                                         ││ muhasebe     ││ öğrenme skoru      │
    └─────────────────────────────────────────┘└──────────────┘└────────────────────┘

Koordinat dönüşümü
------------------
Simülasyon standart matematik eksenlerini kullanır (y yukarı, açılar saat
yönü tersine). Ekranda ise y aşağı doğru artar. Dönüşüm:

    sx = ox + s·x
    sy = oy + s·(H − y)        (y eksenini ters çevir)
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pygame

from aether import __version__
from aether.config import SimConfig
from aether.sensors import Perception
from aether.stats import kaplan_meier, median_survival
from aether.viz import theme
from aether.viz.charts import LineChart, step_points
from aether.viz.evolution import EvolutionInspector, EvolutionPanel, heat_overlay, lineage_color
from aether.viz.inspector import BrainInspector, card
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
    "B            beyin değiştir: Instinct → Logic → Neural (aynı seed)",
    "Sol tık/TAB  canlı seç / sonraki canlı",
    "V            tüm görüş konilerini göster",
    "S            istatistik + ekran görüntüsü kaydet",
    "H            bu yardımı aç / kapat",
    "Q / ESC      çıkış",
    "",
    "RENKLER",
    "",
    "Canlı rengi  enerji: kırmızı (az) → sarı → turkuaz (dolu)",
    "Yeşil nokta  besin · gri halka: yakın zamanda ölen canlı",
    "Ağ kenarı    camgöbeği = pozitif ağırlık, turuncu = negatif",
    "Ağ düğümü    aktivasyon: turuncu −1 … gri 0 … camgöbeği +1",
)


@dataclass
class UIState:
    paused: bool = False
    speed: float = 1.0
    show_vision: bool = False
    show_help: bool = False
    selected: int | None = None
    message: str = ""
    mouse: tuple[int, int] | None = None  # tuval koordinatında fare (tooltip için)
    # V0.3 ekosistem modu
    inspector_mode: str = "brain"  # "brain" | "evo"  (G tuşu)
    lineage_colors: bool = True  # canlı rengi: soy (L tuşu) ya da enerji
    show_heat: bool = False  # besin yoğunluğu ısı haritası (F tuşu)
    selected_id: int | None = None  # seçili BİREY kimliği (ölse de kayıtta kalır)
    # V0.4 medeniyet modu
    show_comm: bool = True  # iletişim bağlantıları ve paylaşım olayları (C)
    color_mode: str = "lineage"  # "lineage" | "community" | "energy" (K)
    group_filter: bool = False  # seçilinin soyu/topluluğu dışındakileri söndür (X)


class Renderer:
    WIN_W, WIN_H = 1744, 792
    VIEW = pygame.Rect(12, 42, 1000, 700)
    PANEL = pygame.Rect(1024, 42, 340, 700)
    INSPECTOR = pygame.Rect(1376, 42, 356, 700)

    def __init__(self, screen: pygame.Surface, cfg: SimConfig):
        self.screen = screen
        self.font = theme.load_font(13)
        self.font_bold = theme.load_font(13, bold=True)
        self.font_small = theme.load_font(12)
        self.font_title = theme.load_font(16, bold=True)
        self.overlay = pygame.Surface(self.VIEW.size, pygame.SRCALPHA)
        self.set_world(cfg)

        x, w = self.PANEL.x, self.PANEL.w
        self.chart_pop = LineChart(pygame.Rect(x, 196, w, 130), "Canlı sayısı")
        self.chart_energy = LineChart(pygame.Rect(x, 332, w, 130), "Ortalama enerji")
        self.chart_surv = LineChart(pygame.Rect(x, 468, w, 130), "Hayatta kalma S(t) · Kaplan–Meier")
        self.ledger_box = pygame.Rect(x, 604, w, 138)
        self.inspector = BrainInspector(self.INSPECTOR, self.font, self.font_bold, self.font_small)
        self.evo_panel = EvolutionPanel(self.PANEL, self.font, self.font_bold, self.font_small)
        self.evo_inspector = EvolutionInspector(self.INSPECTOR, self.font, self.font_bold, self.font_small)
        self._heat = (None, None)  # (besin alanı kimliği, yüzey)
        from aether.viz.civilization import CivInspector, CivPanel, CivState

        self.civ_panel = CivPanel(self.PANEL, self.font, self.font_bold, self.font_small)
        self.civ_inspector = CivInspector(self.INSPECTOR, self.font, self.font_bold, self.font_small)
        self.civ_state = CivState()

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
        evo = hasattr(world, "registry")
        civ = hasattr(world, "civ")
        if civ:
            self.civ_state.update(world)
        self.screen.fill(theme.BG)
        self._draw_world(world, ui, perception)
        self._draw_top_bar(world, ui)
        if civ and ui.inspector_mode == "civ":
            self.civ_panel.draw(self.screen, world, self.civ_state)
        elif evo:
            self.evo_panel.draw(self.screen, world)
        else:
            self._draw_panel(world)
        if civ and ui.inspector_mode == "civ":
            self.civ_inspector.draw(self.screen, world, ui, self.civ_state)
        elif evo and ui.inspector_mode == "evo":
            self.evo_inspector.draw(self.screen, world, ui)
        else:
            self.inspector.draw(self.screen, world, ui, perception)
        self._draw_bottom_bar(evo, civ)
        if world.extinct:
            lines = ["TÜM CANLILAR ÖLDÜ", "", f"t = {world.time:.1f} s"]
            lines += (["Popülasyon yok oldu: geçerli bir deney sonucu (yeni canlı eklenmez).", "R: yeniden · N: yeni seed"]
                      if evo else ["R: yeniden başlat · N: yeni seed · B: beyin"])
            self._draw_center_box(lines)
        elif ui.show_help:
            self._draw_center_box(HELP_LINES, align_left=True)

    def _draw_world(self, world: World, ui: UIState, per: Perception) -> None:
        cfg, pop, scr = world.cfg, world.population, self.screen
        pygame.draw.rect(scr, theme.WORLD_BG, self.world_rect)
        pygame.draw.rect(scr, theme.WORLD_BORDER, self.world_rect, 1)
        s = self.scale
        sel = ui.selected if ui.selected is not None and ui.selected < pop.n else None

        # Görüş konileri (yarı saydam katman)
        cone_ids = list(np.flatnonzero(pop.alive)) if ui.show_vision else []
        if sel is not None and pop.alive[sel] and sel not in cone_ids:
            cone_ids.append(sel)
        if cone_ids:
            self.overlay.fill((0, 0, 0, 0))
            off = self.VIEW.topleft
            for i in cone_ids:
                pts = self._cone_points(pop.pos[i], pop.heading[i], cfg)
                local = [(x - off[0], y - off[1]) for x, y in pts]
                strong = i == sel
                pygame.draw.polygon(self.overlay, (110, 180, 255, 40 if strong else 22), local)
                pygame.draw.polygon(self.overlay, (110, 180, 255, 140 if strong else 70), local, 1)
            scr.blit(self.overlay, off)

            for i in cone_ids:  # algılanan besin (yeşil) ve komşu (mavi) çizgileri
                j = per.food_index[i]
                if j >= 0:
                    pygame.draw.line(scr, theme.SENSE_LINE, self.to_screen(*pop.pos[i]), self.to_screen(*world.food.pos[j]), 1)
                k = per.neighbor_index[i]
                if i == sel and k >= 0:
                    pygame.draw.line(scr, theme.ACCENT, self.to_screen(*pop.pos[i]), self.to_screen(*pop.pos[k]), 1)
                    pygame.draw.circle(scr, theme.ACCENT, self.to_screen(*pop.pos[k]), max(3, round(pop.radius * s)) + 3, 1)

        if ui.show_heat and hasattr(world.food, "density_grid"):
            key = (id(world.food), round(world.time / 5.0) if hasattr(world.food, "update") else 0)  # hareketli yamalar
            if self._heat[0] != key:
                self._heat = (key, heat_overlay(self.world_rect.size, world.food.density_grid(50, 35)))
            scr.blit(self._heat[1], self.world_rect.topleft)

        if hasattr(world, "civ"):
            from aether.viz.civilization import draw_civ_overlay

            draw_civ_overlay(scr, self, world, ui, self.civ_state)
        fr = max(2, round(cfg.food_radius * s))
        for x, y in world.food.pos:
            pygame.draw.circle(scr, theme.FOOD, self.to_screen(x, y), fr)
        if sel is not None and per.food_index[sel] >= 0:
            pygame.draw.circle(scr, theme.FOOD, self.to_screen(*world.food.pos[per.food_index[sel]]), fr + 4, 1)

        r = max(3, round(pop.radius * s))
        now = world.time
        for i in range(pop.n):
            c = self.to_screen(*pop.pos[i])
            if not pop.alive[i]:
                if now - pop.death_time[i] < CORPSE_SECONDS:
                    pygame.draw.circle(scr, theme.TEXT_DIM, c, r, 1)
                continue
            if hasattr(world, "civ") and world.slot_id[i] >= 0:
                from aether.viz.civilization import creature_color, in_filter

                col = creature_color(world, i, ui, self.civ_state)
                if not in_filter(world, i, ui, self.civ_state):
                    col = tuple(int(0.25 * v) for v in col)
            elif ui.lineage_colors and hasattr(world, "registry") and world.slot_id[i] >= 0:
                col = lineage_color(world.registry.root[world.slot_id[i]])
            else:
                col = theme.energy_color(pop.energy[i] / cfg.energy_max)
            pygame.draw.circle(scr, col, c, r)
            h = pop.heading[i]
            tip = self.to_screen(pop.pos[i, 0] + 1.7 * pop.radius * math.cos(h), pop.pos[i, 1] + 1.7 * pop.radius * math.sin(h))
            pygame.draw.line(scr, theme.HEADING, c, tip, 2)
            if i == sel:
                pygame.draw.circle(scr, theme.SELECT, c, r + 4, 1)

    def _cone_points(self, p: np.ndarray, heading: float, cfg: SimConfig, segments: int = 18):
        R, half = cfg.vision_range, 0.5 * cfg.vision_fov
        pts = [self.to_screen(*p)]
        for a in np.linspace(heading - half, heading + half, segments):
            pts.append(self.to_screen(p[0] + R * math.cos(a), p[1] + R * math.sin(a)))
        return pts

    def _draw_top_bar(self, world: World, ui: UIState) -> None:
        scr = self.screen
        name = "Civilization" if hasattr(world, "civ") else ("Genesis" if hasattr(world, "registry") else "The First Brain")
        scr.blit(self.font_title.render(f"AETHER v{__version__} · {name}", True, theme.TEXT), (12, 11))
        state, col = ("DURAKLATILDI", theme.WARN) if ui.paused else ("ÇALIŞIYOR", theme.ACCENT)
        label = f"ekosistem {getattr(world, 'condition_name', '')}" if hasattr(world, "registry") else f"beyin {world.brain.label}"
        if hasattr(world, "civ"):
            label = f"SANDBOX {getattr(world, 'condition_name', '')}"
        text = f"{label}   seed {world.cfg.seed}   t = {world.time:.1f} s   adım {world.step_count}   hız {ui.speed:g}×"
        img = self.font.render(text, True, theme.TEXT_DIM)
        scr.blit(img, (self.VIEW.right - img.get_width() - 140, 14))
        st = self.font_bold.render(state, True, col)
        scr.blit(st, (self.VIEW.right - st.get_width(), 14))
        if ui.message:
            m = self.font.render(ui.message, True, theme.ACCENT)
            scr.blit(m, (self.PANEL.x, 14))

    def _draw_bottom_bar(self, evo: bool = False, civ: bool = False) -> None:
        if civ:
            text = ("SPACE duraklat  ↑↓ hız  R/N  tık/TAB seç  G beyin/evrim/medeniyet  I iletişim  9/0 gürültü  "
                    "M hafıza sıfırla  5/6 besin  [/] η  Y döngü  C bağlantılar  K renk  X filtre  S kaydet")
        elif evo:
            text = ("SPACE duraklat  ↑↓ hız  R/N yeniden/yeni seed  tık/TAB seç  G inceleyici  L soy rengi  "
                    "F ısı haritası  1-8 parametre  V görüş  S kaydet  Q çıkış")
        else:
            text = ("SPACE duraklat   ↑↓ hız   → tek adım   R yeniden   N yeni seed   B beyin   "
                    "tık/TAB canlı seç   V görüş   S kaydet   H yardım   Q çıkış")
        self.screen.blit(self.font.render(text, True, theme.TEXT_DIM), (12, self.VIEW.bottom + 14))

    def _draw_panel(self, world: World) -> None:
        scr, pop, cfg, st = self.screen, world.population, world.cfg, world.stats
        x, y = self.PANEL.x, self.PANEL.y

        ages = pop.ages(world.time)
        dead = ~pop.alive
        km_t, km_s = kaplan_meier(ages, dead)
        med = median_survival(km_t, km_s)
        mean_e = float(pop.energy[pop.alive].mean()) if pop.alive.any() else 0.0
        wf = world.ledger.waste_fraction()

        box = pygame.Rect(x, y, self.PANEL.w, 148)
        pygame.draw.rect(scr, theme.PANEL_BG, box, border_radius=6)
        rows = (
            ("Beyin", world.brain.label),
            ("Canlı", f"{pop.n_alive} / {pop.n}"),
            ("Ort. enerji", f"{mean_e:.1f} / {cfg.energy_max:g}"),
            ("Besin (dünyada)", f"{world.food.count}"),
            ("Yenen besin", f"{world.food_eaten}"),
            ("Enerji israfı", "—" if math.isnan(wf) else f"{100 * wf:.1f}%"),
            ("Medyan hayatta kalma", "—" if math.isnan(med) else f"{med:.1f} s"),
        )
        for k, (label, value) in enumerate(rows):
            yy = y + 8 + k * 19
            scr.blit(self.font.render(label, True, theme.TEXT_DIM), (x + 10, yy))
            v = self.font_bold.render(value, True, theme.TEXT)
            scr.blit(v, (box.right - v.get_width() - 10, yy))

        t_max = max(world.time, 10.0)
        self.chart_pop.draw(scr, self.font, [(st.time, st.alive, theme.SERIES_ALIVE, "")], x_max=t_max, y_max=max(pop.n, 1))
        self.chart_energy.draw(
            scr, self.font, [(st.time, st.mean_energy, theme.SERIES_ENERGY, "")], x_max=t_max, y_max=cfg.energy_max
        )
        sx, sy = step_points(km_t, km_s, world.time)
        self.chart_surv.draw(scr, self.font, [(sx, sy, theme.SERIES_SURVIVAL, "")], x_max=t_max, y_max=1.0, y_fmt="{:.1f}")
        self._draw_ledger(world)

    def _draw_ledger(self, world: World) -> None:
        """Enerji muhasebesi: brüt = faydalı + israf; giderler = bazal + hareket."""
        scr, r, led = self.screen, self.ledger_box, world.ledger.totals()
        card(scr, r, "ENERJİ MUHASEBESİ (bu koşu)", self.font_small)
        scale = max(led["gross"], led["basal"] + led["movement"], 1.0)
        bx, bw = r.x + 96, r.w - 170
        items = (
            ("brüt", led["gross"], theme.TEXT_DIM),
            ("faydalı", led["useful"], theme.GOOD),
            ("israf", led["waste"], theme.BAD),
            ("bazal", led["basal"], theme.SERIES_ENERGY),
            ("hareket", led["movement"], theme.NEG),
        )
        for k, (name, val, col) in enumerate(items):
            yy = r.y + 26 + k * 21
            scr.blit(self.font_small.render(name, True, theme.TEXT_DIM), (r.x + 10, yy))
            pygame.draw.rect(scr, theme.NODE_ZERO, (bx, yy + 3, bw, 10), border_radius=3)
            pygame.draw.rect(scr, col, (bx, yy + 3, max(2, int(bw * val / scale)), 10), border_radius=3)
            scr.blit(self.font_small.render(f"{val:8.0f}", True, theme.TEXT), (bx + bw + 6, yy))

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
