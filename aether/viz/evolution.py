"""Evolution Inspector ve ekosistem paneli (V0.3). Dünya durumunu yalnızca OKUR.

Orta sütun (EvolutionPanel):
    sayılar · popülasyon (olay işaretli) · genetik çeşitlilik · soy payları +
    nesil derinliği dağılımı · son olaylar
Sağ sütun (EvolutionInspector, `G` ile Brain Inspector'la değişir):
    seçili bireyin genomu ve ebeveyniyle karşılaştırma (mutasyona uğrayan genler
    çerçeveli) · tıklanabilir ata zinciri ve yavrular · tıklanabilir soy ağacı
    (filogeni) · enerji bütçesi ve üreme geçmişi · parametre kontrolleri

Tıklanabilir öğeler `hitboxes` listesine (dikdörtgen, birey id) yazılır;
App tıklamayı buna göre çevirir. Çizim hiçbir zaman dünyayı değiştirmez
(tests/test_evolution_ui.py: pickle baytları).
"""

from __future__ import annotations

import colorsys
import math

import numpy as np
import pygame

from aether.genome import KIND_LOGIC, KIND_NAMES
from aether.viz import theme
from aether.viz.charts import LineChart
from aether.viz.inspector import card

EVENT_LABELS = {
    "extinction": "YOK OLUŞ",
    "boom": "patlama",
    "crash": "çöküş",
    "lineage_extinct": "soy söndü",
    "capacity_reached": "kapasite doldu",
    "intervention": "müdahale",
}


def lineage_color(root: int) -> tuple[int, int, int]:
    """Kurucu soy kimliğinden kararlı renk: altın oran adımlı ton (komşu soylar ayrışır)."""
    h = (root * 0.6180339887) % 1.0
    r, g, b = colorsys.hsv_to_rgb(h, 0.62, 0.96)
    return (round(r * 255), round(g * 255), round(b * 255))


def heat_overlay(size: tuple[int, int], density: np.ndarray) -> pygame.Surface:
    """Beklenen besin doğum yoğunluğu → yarı saydam ısı katmanı (y ekseni ekrana göre çevrilir)."""
    ny, nx = density.shape
    d = density / density.max() if density.max() > 0 else density
    surf = pygame.Surface((nx, ny), pygame.SRCALPHA)
    for j in range(ny):
        for i in range(nx):
            v = float(d[ny - 1 - j, i])  # dünya y yukarı → ekran y aşağı
            surf.set_at((i, j), (int(60 + 195 * v), int(120 + 100 * v), 40, int(110 * v)))
    return pygame.transform.smoothscale(surf, size)


def _diverging_gene(v: float, scale: float = 1.5) -> tuple[int, int, int]:
    return theme.diverging(max(-1.0, min(1.0, v / scale)))


class EvolutionPanel:
    def __init__(self, rect: pygame.Rect, font, font_bold, font_small):
        self.rect = pygame.Rect(rect)
        self.font, self.font_bold, self.font_small = font, font_bold, font_small
        x, w = self.rect.x, self.rect.w
        self.box = pygame.Rect(x, self.rect.y, w, 148)
        self.chart_pop = LineChart(pygame.Rect(x, self.rect.y + 154, w, 118), "Popülasyon (▲ patlama ▼ çöküş)")
        self.chart_div = LineChart(pygame.Rect(x, self.rect.y + 278, w, 118), "Genetik çeşitlilik (RMS genom mesafesi)")
        self.r_lineage = pygame.Rect(x, self.rect.y + 402, w, 150)
        self.r_events = pygame.Rect(x, self.rect.y + 558, w, self.rect.bottom - (self.rect.y + 558))

    def draw(self, surf, world) -> None:
        s = world.evo.series
        pygame.draw.rect(surf, theme.PANEL_BG, self.box, border_radius=6)
        pop = s["pop"][-1]
        wf = world.ledger.waste_fraction()
        rows = (
            ("Popülasyon / kapasite", f"{pop} / {world.eco.capacity}"),
            ("Toplam doğum / ölüm", f"{s['births'][-1]} / {s['deaths'][-1]}"),
            ("Ortalama / en derin nesil", "—" if pop == 0 else f"{s['mean_gen'][-1]:.1f} / {s['max_gen'][-1]:.0f}"),
            ("Genetik çeşitlilik", f"{s['diversity'][-1]:.3f}"),
            ("Yaşayan soy (etkin)", f"{s['n_lineages'][-1]} ({math.exp(s['lineage_entropy'][-1]):.1f})"),
            ("Kısıtlama indeksi RI", "—" if not np.isfinite(s["ri_mean"][-1]) else f"{s['ri_mean'][-1]:+.3f}"),
            ("Enerji israfı", "—" if math.isnan(wf) else f"{100 * wf:.1f}%"),
        )
        for k, (label, value) in enumerate(rows):
            yy = self.box.y + 8 + k * 19
            surf.blit(self.font.render(label, True, theme.TEXT_DIM), (self.box.x + 10, yy))
            v = self.font_bold.render(value, True, theme.TEXT)
            surf.blit(v, (self.box.right - v.get_width() - 10, yy))

        t_max = max(world.time, 10.0)
        self.chart_pop.draw(surf, self.font, [(s["time"], s["pop"], theme.SERIES_ALIVE, "")], x_max=t_max,
                            y_max=max(max(s["pop"]), 1) * 1.1)
        area = self.chart_pop.plot_rect
        ymax = max(max(s["pop"]), 1) * 1.1
        for e in world.events.events:
            if e["type"] in ("boom", "crash", "extinction"):
                xx = area.x + area.w * min(e["time"] / t_max, 1.0)
                col = theme.GOOD if e["type"] == "boom" else theme.BAD
                yy = area.bottom - area.h * min(e.get("pop", 0) / ymax, 1.0)
                pts = [(xx, yy - 6), (xx - 4, yy + 2), (xx + 4, yy + 2)] if e["type"] == "boom" else [(xx, yy + 6), (xx - 4, yy - 2), (xx + 4, yy - 2)]
                pygame.draw.polygon(surf, col, pts)
        self.chart_div.draw(surf, self.font, [(s["time"], s["diversity"], theme.SERIES_SURVIVAL, "")], x_max=t_max,
                            y_max=max(max(s["diversity"]), 0.05) * 1.1, y_fmt="{:.2f}")
        self._draw_lineages(surf, world)
        self._draw_events(surf, world)

    def _draw_lineages(self, surf, world) -> None:
        r = self.r_lineage
        card(surf, r, "SOY PAYLARI · NESİL DERİNLİĞİ (yaşayan)", self.font_small)
        counts = world.evo.lineage_counts[-1] if world.evo.lineage_counts else {}
        total = sum(counts.values())
        bar = pygame.Rect(r.x + 10, r.y + 26, r.w - 20, 16)
        pygame.draw.rect(surf, theme.NODE_ZERO, bar)
        x = bar.x
        for root, c in sorted(counts.items(), key=lambda kv: -kv[1]):
            w = bar.w * c / total if total else 0
            pygame.draw.rect(surf, lineage_color(root), (round(x), bar.y, max(1, math.ceil(w)), bar.h))
            x += w
        top = sorted(counts.items(), key=lambda kv: -kv[1])[:3]
        txt = "  ".join(f"#{root}: {c}" for root, c in top) if top else "popülasyon yok"
        surf.blit(self.font_small.render(txt, True, theme.TEXT_DIM), (bar.x, bar.bottom + 3))
        # nesil derinliği dağılımı (yaşayanlar)
        live = world.living()
        gens = np.asarray(world.registry.generation)[world.slot_id[live]] if live.size else np.zeros(0, int)
        area = pygame.Rect(r.x + 10, r.y + 66, r.w - 20, r.h - 84)
        pygame.draw.rect(surf, (20, 25, 33), area)
        if gens.size:
            g_max = int(gens.max())
            hist = np.bincount(gens, minlength=g_max + 1)
            bw = area.w / max(len(hist), 1)
            for g, c in enumerate(hist):
                h = area.h * c / hist.max()
                pygame.draw.rect(surf, theme.ACCENT, (area.x + g * bw + 1, area.bottom - h, max(1, bw - 2), h))
            surf.blit(self.font_small.render(f"nesil 0 … {g_max}", True, theme.TEXT_DIM), (area.x, area.bottom + 2))

    def _draw_events(self, surf, world) -> None:
        r = self.r_events
        card(surf, r, "SON OLAYLAR (zaman damgalı günlük)", self.font_small)
        ev = [e for e in world.events.events if e["type"] != "lineage_extinct"][-4:]
        n_lin = len(world.events.of_type("lineage_extinct"))
        y = r.y + 24
        for e in reversed(ev):
            if e["type"] == "intervention":
                txt = f"t={e['time']:7.1f}s müdahale: {e['param']} {e['old']:g} → {e['new']:g}"
            else:
                txt = f"t={e['time']:7.1f}s {EVENT_LABELS.get(e['type'], e['type'])}"
            col = theme.BAD if e["type"] in ("extinction", "crash") else (theme.ACCENT if e["type"] == "intervention" else theme.TEXT)
            surf.blit(self.font_small.render(txt, True, col), (r.x + 10, y))
            y += 18
        surf.blit(self.font_small.render(f"sönen kurucu soy: {n_lin}", True, theme.TEXT_DIM), (r.x + 10, r.bottom - 20))


class EvolutionInspector:
    def __init__(self, rect: pygame.Rect, font, font_bold, font_small):
        self.rect = pygame.Rect(rect)
        self.font, self.font_bold, self.font_small = font, font_bold, font_small
        x, y, w = self.rect.x, self.rect.y, self.rect.w
        self.r_header = pygame.Rect(x, y, w, 50)
        self.r_genome = pygame.Rect(x, y + 56, w, 150)
        self.r_tree = pygame.Rect(x, y + 212, w, 114)
        self.r_phylo = pygame.Rect(x, y + 332, w, 142)
        self.r_budget = pygame.Rect(x, y + 480, w, 112)
        self.r_controls = pygame.Rect(x, y + 598, w, self.rect.bottom - (y + 598))
        self.hitboxes: list[tuple[pygame.Rect, int]] = []

    def hit(self, pos) -> int | None:
        for rect, ident in self.hitboxes:
            if rect.collidepoint(pos):
                return ident
        return None

    def draw(self, surf, world, ui) -> None:
        self.hitboxes = []
        reg = world.registry
        i = ui.selected_id if ui.selected_id is not None and 0 <= ui.selected_id < len(reg) else None
        self._header(surf, world, i)
        self._genome(surf, world, i)
        self._tree(surf, world, i)
        self._phylo(surf, world, i)
        self._budget(surf, world, i)
        self._controls(surf, world)

    def _header(self, surf, world, i):
        r = self.r_header
        card(surf, r, "EVRİM İNCELEYİCİ  (G: beyin ↔ evrim)", self.font_small)
        if i is None:
            surf.blit(self.font_bold.render("bir canlıya tıkla ya da TAB", True, theme.TEXT_DIM), (r.x + 10, r.y + 26))
            return
        reg = world.registry
        alive = np.isnan(reg.death[i])
        col = lineage_color(reg.root[i])
        pygame.draw.circle(surf, col, (r.x + 16, r.y + 33), 7)
        txt = f"#{i} {KIND_NAMES[reg.kind[i]]} · nesil {reg.generation[i]} · soy #{reg.root[i]} · {'canlı' if alive else 'ÖLÜ'}"
        font = self.font_bold if self.font_bold.size(txt)[0] <= r.w - 40 else self.font_small  # sığmazsa küçült
        surf.blit(font.render(txt, True, theme.TEXT if alive else theme.BAD), (r.x + 30, r.y + 26))

    def _genome(self, surf, world, i):
        r = self.r_genome
        card(surf, r, "GENOM · üst birey, alt ebeveyn, □ mutasyon", self.font_small)
        if i is None:
            return
        reg, lay = world.registry, world.layout
        g = reg.genome[i]
        p = reg.parent[i]
        pg = reg.genome[p] if p >= 0 else None
        nb = lay.n_brain
        cols = 21
        cw, ch = (r.w - 20) // cols, 9
        for row_idx, (vals, label) in enumerate(((g, "birey"), (pg, "ebeveyn"))):
            y0 = r.y + 24 + row_idx * 58
            if vals is None:
                surf.blit(self.font_small.render("kurucu: ebeveyn yok", True, theme.TEXT_DIM), (r.x + 10, y0 + 18))
                continue
            for k in range(nb):
                cx, cy = r.x + 10 + (k % cols) * cw, y0 + (k // cols) * (ch + 1)
                rect = pygame.Rect(cx, cy, cw - 1, ch)
                pygame.draw.rect(surf, _diverging_gene(vals[k]), rect)
                if pg is not None and row_idx == 0 and vals[k] != pg[k]:
                    pygame.draw.rect(surf, theme.SELECT, rect, 1)
        extra = []
        if reg.kind[i] == KIND_LOGIC:
            extra.append(f"θ = {g[lay.theta_index]:.3f}" + (f" (ebeveyn {pg[lay.theta_index]:.3f})" if pg is not None else ""))
        if pg is not None:
            d = g - pg
            changed = np.flatnonzero(d != 0)
            extra.append(f"mutasyon: {changed.size} gen, |Δ|max = {np.abs(d).max():.3f}")
        if extra:
            surf.blit(self.font_small.render(" · ".join(extra), True, theme.TEXT), (r.x + 10, r.bottom - 18))

    def _tree(self, surf, world, i):
        r = self.r_tree
        card(surf, r, "ATA ZİNCİRİ VE YAVRULAR (tıkla)", self.font_small)
        if i is None:
            return
        reg = world.registry
        chain = reg.ancestry(i)
        shown = chain if len(chain) <= 8 else chain[:3] + [None] + chain[-4:]
        x, y = r.x + 10, r.y + 26
        for anc in shown:
            label = "…" if anc is None else f"#{anc}"
            img = self.font_small.render(label, True, theme.TEXT if anc != i else theme.ACCENT)
            rect = pygame.Rect(x, y, img.get_width() + 8, 18)
            if anc is not None:
                pygame.draw.rect(surf, lineage_color(reg.root[anc]) if anc == chain[0] else theme.NODE_ZERO, rect, 1, border_radius=3)
                self.hitboxes.append((rect, anc))
            surf.blit(img, (x + 4, y + 1))
            x = rect.right + 4
            if x > r.right - 60:
                x, y = r.x + 10, y + 22
        kids = reg.children.get(i, [])
        y = r.y + 72
        surf.blit(self.font_small.render(f"yavrular ({len(kids)}):", True, theme.TEXT_DIM), (r.x + 10, y))
        x = r.x + 100
        for kid in kids[:10]:
            img = self.font_small.render(f"#{kid}", True, theme.TEXT if np.isnan(reg.death[kid]) else theme.TEXT_DIM)
            rect = pygame.Rect(x, y - 1, img.get_width() + 8, 18)
            pygame.draw.rect(surf, theme.NODE_ZERO, rect, 1, border_radius=3)
            surf.blit(img, (x + 4, y))
            self.hitboxes.append((rect, kid))
            x = rect.right + 4
            if x > r.right - 40:
                break

    def _phylo(self, surf, world, i):
        """Soy ağacı: x = doğum zamanı, y = kurucu soyuna göre sıralı; çizgi = ebeveyn → yavru."""
        r = self.r_phylo
        card(surf, r, "SOY AĞACI (son 250 birey · tıkla)", self.font_small)
        reg = world.registry
        n = len(reg)
        ids = list(range(max(0, n - 250), n))
        area = pygame.Rect(r.x + 10, r.y + 24, r.w - 20, r.h - 34)
        pygame.draw.rect(surf, (20, 25, 33), area)
        if not ids:
            return
        roots = np.asarray(reg.root)[ids]
        order = np.lexsort((ids, roots))
        ypos = {ids[k]: area.y + 4 + (area.h - 8) * rank / max(len(ids) - 1, 1) for rank, k in enumerate(order)}
        t_max = max(world.time, 1.0)
        t_min = min(reg.birth[ids[0]], t_max - 1.0)

        def xpos(t):
            return area.x + 4 + (area.w - 8) * (t - t_min) / (t_max - t_min)

        for c in ids:
            p = reg.parent[c]
            if p in ypos:
                pygame.draw.line(surf, theme.CARD_EDGE, (xpos(reg.birth[p]), ypos[p]), (xpos(reg.birth[c]), ypos[c]), 1)
        sel_chain = set(reg.ancestry(i)) if i is not None else set()
        for c in ids:
            pt = (round(xpos(reg.birth[c])), round(ypos[c]))
            alive = np.isnan(reg.death[c])
            col = lineage_color(reg.root[c]) if alive else theme.TEXT_DIM
            rad = 4 if c in sel_chain else 2
            pygame.draw.circle(surf, col, pt, rad)
            if c == i:
                pygame.draw.circle(surf, theme.SELECT, pt, 6, 1)
            self.hitboxes.append((pygame.Rect(pt[0] - 3, pt[1] - 3, 7, 7), c))

    def _budget(self, surf, world, i):
        r = self.r_budget
        card(surf, r, "ENERJİ BÜTÇESİ VE ÜREME GEÇMİŞİ", self.font_small)
        if i is None:
            return
        reg = world.registry
        slot = reg.slot[i]
        if slot >= 0:
            life = world._life_stats(slot)
            age = world.time - reg.birth[i]
        else:
            life = {k: reg.life[k][i] for k in reg.life}
            age = reg.death[i] - reg.birth[i]
        useful = life["gross"] - life["waste"]
        lines = [
            f"yaş {age:6.1f} s · doğum enerjisi {reg.energy_at_birth[i]:.0f} · yavru {reg.n_offspring[i]}",
            f"yenen {life['eaten']:.0f} · faydalı +{useful:.0f} · israf {life['waste']:.0f} · hareket {life['movement']:.0f}",
        ]
        for k, t in enumerate(lines):
            surf.blit(self.font_small.render(t, True, theme.TEXT), (r.x + 10, r.y + 24 + 18 * k))
        # üreme zaman çizelgesi
        area = pygame.Rect(r.x + 10, r.y + 66, r.w - 20, 30)
        pygame.draw.rect(surf, (20, 25, 33), area)
        t0, t1 = reg.birth[i], (world.time if slot >= 0 else reg.death[i])
        span = max(t1 - t0, 1e-6)
        for t in reg.repro_times[i]:
            x = area.x + area.w * (t - t0) / span
            pygame.draw.line(surf, theme.GOOD, (x, area.y + 3), (x, area.bottom - 3), 2)
        surf.blit(self.font_small.render("doğum", True, theme.TEXT_DIM), (area.x + 2, area.bottom + 1))
        end = self.font_small.render("şimdi" if slot >= 0 else "ölüm", True, theme.TEXT_DIM)
        surf.blit(end, (area.right - end.get_width() - 2, area.bottom + 1))

    def _controls(self, surf, world):
        r = self.r_controls
        card(surf, r, "PARAMETRELER (müdahale → olay günlüğü)", self.font_small)
        eco, cfg = world.eco, world.cfg
        rows = (
            ("1/2", "mutasyon olasılığı p", f"{eco.mutation_prob:.3f}"),
            ("3/4", "mutasyon büyüklüğü σ", f"{eco.mutation_sigma:.3f}"),
            ("5/6", "besin yenilenmesi λ", f"{cfg.food_spawn_rate:.2f}/s"),
            ("7/8", "üreme eşiği E", f"{eco.repro_energy:.0f}"),
        )
        for k, (keys, name, val) in enumerate(rows):
            y = r.y + 24 + 19 * k
            surf.blit(self.font_small.render(f"[{keys}] {name}", True, theme.TEXT_DIM), (r.x + 10, y))
            v = self.font_small.render(val, True, theme.TEXT)
            surf.blit(v, (r.right - v.get_width() - 10, y))
