"""Brain Inspector: seçili canlının beynini gerçek zamanlı gösterir.

Sinir ağı için:
  • topoloji (girdi → gizli → çıkış),
  • kenarlar: renk = ağırlığın işareti (camgöbeği +, turuncu −),
    kalınlık = |w|, parlaklık = o anki sinyal akışı |w·a| (bilgi nereden akıyor?),
  • düğümler: renk = aktivasyon (turuncu −1 … gri 0 … camgöbeği +1),
  • fare düğümün üstüne gelince değer ve gelen en güçlü ağırlıklar.
Kural tabanlı beyinler için karar akışı ve o an etkin olan dal.

Bu modül simülasyon durumunu yalnızca OKUR (tests/test_inspector.py, dünyanın
pickle baytlarını çizimden önce ve sonra karşılaştırarak doğrular).
"""

from __future__ import annotations

import math

import numpy as np
import pygame

from aether.brain.neural import ENCODINGS, OUTPUT_LABELS, sigmoid
from aether.sensors import Perception
from aether.viz import theme

WASTE_FREE = 0.75  # θ* = 1 − e_besin/E_max (varsayılan parametrelerle)


class _WorldView:
    """Dünyayı değiştirmeden `brain` alanını seçili canlının beyin görünümüyle değiştiren salt-okur vekil."""

    def __init__(self, world, brain):
        self._world = world
        self.brain = brain

    def __getattr__(self, name):
        return getattr(self._world, name)


def card(surf, rect: pygame.Rect, title: str, font) -> None:
    pygame.draw.rect(surf, theme.CARD, rect, border_radius=6)
    pygame.draw.rect(surf, theme.CARD_EDGE, rect, 1, border_radius=6)
    surf.blit(font.render(title, True, theme.TEXT_DIM), (rect.x + 10, rect.y + 6))


def dashed_hline(surf, color, x0, x1, y, dash=5, gap=4):
    x = x0
    while x < x1:
        pygame.draw.line(surf, color, (x, y), (min(x + dash, x1), y), 1)
        x += dash + gap


class BrainInspector:
    def __init__(self, rect: pygame.Rect, font, font_bold, font_small):
        self.rect = pygame.Rect(rect)
        self.font, self.font_bold, self.font_small = font, font_bold, font_small
        x, y, w = self.rect.x, self.rect.y, self.rect.w
        self.r_header = pygame.Rect(x, y, w, 50)
        self.r_brain = pygame.Rect(x, y + 56, w, 270)
        self.r_decision = pygame.Rect(x, y + 332, w, 92)
        self.r_energy = pygame.Rect(x, y + 430, w, 126)
        self.r_score = pygame.Rect(x, y + 562, w, self.rect.bottom - (y + 562))
        self.edge_layer = pygame.Surface(self.r_brain.size, pygame.SRCALPHA)
        self._tooltip: list[str] | None = None

    # ---------------------------------------------------------------- ana
    def draw(self, surf, world, ui, per: Perception) -> None:
        self._tooltip = None
        i = ui.selected if ui.selected is not None and ui.selected < world.population.n else None
        if world.brain.kind in ("genome", "social"):  # V0.3/V0.4: her canlının kendi genomu → kendi beyni
            view = world.brain.slot_view(i) if i is not None else None
            if view is None:
                card(surf, self.r_header, "BEYİN İNCELEYİCİ", self.font_small)
                msg = "bireysel genomlar · bir canlıya tıkla ya da TAB"
                surf.blit(self.font_bold.render(msg, True, theme.TEXT_DIM), (self.r_header.x + 10, self.r_header.y + 26))
                return
            world = _WorldView(world, view)
        self._draw_header(surf, world, i)
        if world.brain.kind == "neural":
            self._draw_network(surf, world, i, ui.mouse)
        else:
            self._draw_rules(surf, world, i, per)
        self._draw_decision(surf, world, i)
        self._draw_energy(surf, world, i)
        self._draw_score(surf, world, i)
        if self._tooltip and ui.mouse:
            self._draw_tooltip(surf, ui.mouse, self._tooltip)

    # -------------------------------------------------------------- başlık
    def _draw_header(self, surf, world, i):
        r = self.r_header
        card(surf, r, "BEYİN İNCELEYİCİ", self.font_small)
        b = world.brain
        arch = "-".join(map(str, b.sizes)) if b.kind == "neural" else "kural tabanlı"
        if i is None:
            text, col = f"{b.label} ({arch}) · bir canlıya tıkla ya da TAB", theme.TEXT_DIM
        else:
            pop = world.population
            state = "yaşıyor" if pop.alive[i] else "ÖLÜ"
            # V0.3 ekosistem: slot yeniden kullanılır → kalıcı birey kimliği gösterilir
            who = f"Birey #{int(world.slot_id[i])}" if hasattr(world, "slot_id") and world.slot_id[i] >= 0 else f"Canlı #{i}"
            text, col = f"{who} · {b.label} ({arch}) · {state}", theme.TEXT if pop.alive[i] else theme.BAD
        font = self.font_bold if self.font_bold.size(text)[0] <= r.w - 20 else self.font_small  # sığmazsa küçült
        surf.blit(font.render(text, True, col), (r.x + 10, r.y + 26))

    # ------------------------------------------------------------ sinir ağı
    def _layout(self, sizes):
        r = self.r_brain
        top, bottom = r.y + 34, r.bottom - 14
        xs = np.linspace(r.x + 96, r.right - 118, len(sizes))
        pos = []
        for x, n in zip(xs, sizes):
            span = min(bottom - top, (n - 1) * 30)
            y0 = (top + bottom) / 2 - span / 2
            ys = [y0 + span * k / max(n - 1, 1) for k in range(n)] if n > 1 else [(top + bottom) / 2]
            pos.append([(float(x), float(y)) for y in ys])
        return pos

    def _draw_network(self, surf, world, i, mouse):
        b, cfg, r = world.brain, world.cfg, self.r_brain
        sizes = b.sizes
        card(surf, r, f"SİNİR AĞI {'-'.join(map(str, sizes))} · {b.params.size} param · {b.encoding}", self.font_small)
        pos = self._layout(sizes)
        acts = [a[i] for a in b.activations] if i is not None else None

        self.edge_layer.fill((0, 0, 0, 0))
        wmax = max(float(np.abs(W).max()) for W, _ in b.layers) or 1.0
        ox, oy = r.topleft
        for l, (W, _) in enumerate(b.layers):
            flow = np.abs(W * acts[l][None, :]) if acts else None
            fmax = float(flow.max()) if flow is not None and flow.max() > 0 else 1.0
            for k in range(W.shape[0]):
                for j in range(W.shape[1]):
                    w = W[k, j]
                    mag = abs(w) / wmax
                    alpha = 18 + 237 * (flow[k, j] / fmax) if flow is not None else 25 + 150 * mag
                    color = theme.POS if w > 0 else theme.NEG
                    width = 1 + int(mag > 0.45) + int(mag > 0.8)
                    (x0, y0), (x1, y1) = pos[l][j], pos[l + 1][k]
                    pygame.draw.line(self.edge_layer, (*color, int(alpha)), (x0 - ox, y0 - oy), (x1 - ox, y1 - oy), width)
        surf.blit(self.edge_layer, r.topleft)

        in_labels = getattr(b, "input_labels", None) or ENCODINGS[b.encoding]
        out_labels = getattr(b, "output_labels", OUTPUT_LABELS)
        out_vals = None
        if acts:
            y = acts[-1]
            out_vals = [
                (2 * sigmoid(y[0]) - 1, f"{100 * sigmoid(y[0]):.0f}%"),
                (math.tanh(y[1]), f"{cfg.max_turn_rate * math.tanh(y[1]):+.1f} r/s"),
                (math.tanh(y[2]), "EVET" if y[2] > 0 else "hayır"),
            ]
            for n in range(3, len(y)):  # V0.4 sosyal çıkışlar: max(0, tanh(y)) ∈ [0, 1)
                v = max(0.0, math.tanh(y[n]))
                out_vals.append((2 * v - 1, f"{v:.2f}"))
        for l, layer in enumerate(pos):
            for n, (x, y) in enumerate(layer):
                if acts is None:
                    v = 0.0
                elif l == len(pos) - 1:
                    v = out_vals[n][0]
                else:
                    v = float(acts[l][n])
                pygame.draw.circle(surf, theme.diverging(v), (x, y), 9)
                ring = theme.GOOD if (l == len(pos) - 1 and n == 2 and acts and acts[-1][2] > 0) else theme.CARD_EDGE
                pygame.draw.circle(surf, ring, (x, y), 9, 2 if ring == theme.GOOD else 1)
                if l == 0:
                    txt = f"{in_labels[n]} {acts[0][n]:+.2f}" if acts else in_labels[n]
                    img = self.font_small.render(txt, True, theme.TEXT)
                    surf.blit(img, (x - 14 - img.get_width(), y - img.get_height() // 2))
                elif l == len(pos) - 1:
                    txt = f"{out_labels[n]} {out_vals[n][1]}" if acts else out_labels[n]
                    img = self.font_small.render(txt, True, theme.TEXT)
                    surf.blit(img, (x + 14, y - img.get_height() // 2))
                if mouse and (mouse[0] - x) ** 2 + (mouse[1] - y) ** 2 <= 11**2:
                    self._tooltip = self._node_tooltip(b, l, n, acts, in_labels)
        if acts is None:
            hint = self.font_small.render("aktivasyonları görmek için canlı seç", True, theme.TEXT_DIM)
            surf.blit(hint, (r.centerx - hint.get_width() // 2, r.bottom - 18))

    def _node_tooltip(self, b, l, n, acts, in_labels):
        names = [in_labels] + [[f"h{k + 1}" for k in range(s)] for s in b.sizes[1:-1]] + [getattr(b, "output_labels", OUTPUT_LABELS)]
        lines = [f"{names[l][n]}  (katman {l})"]
        if acts:
            lines.append(f"aktivasyon = {acts[l][n]:+.3f}" if l < len(b.sizes) - 1 else f"y (ham çıkış) = {acts[l][n]:+.3f}")
        if l > 0:
            W, bias = b.layers[l - 1]
            lines.append(f"bias = {bias[n]:+.3f}")
            order = np.argsort(-np.abs(W[n]))[:3]
            for j in order:
                contrib = f"  → katkı {W[n, j] * acts[l - 1][j]:+.2f}" if acts else ""
                lines.append(f"w[{names[l - 1][j]}] = {W[n, j]:+.2f}{contrib}")
        return lines

    def _draw_tooltip(self, surf, mouse, lines):
        imgs = [self.font_small.render(t, True, theme.TEXT) for t in lines]
        w = max(i.get_width() for i in imgs) + 16
        h = sum(i.get_height() + 2 for i in imgs) + 12
        rect = pygame.Rect(mouse[0] + 14, mouse[1] + 10, w, h)
        rect.right = min(rect.right, surf.get_width() - 4)
        rect.bottom = min(rect.bottom, surf.get_height() - 4)
        pygame.draw.rect(surf, (10, 13, 18), rect, border_radius=4)
        pygame.draw.rect(surf, theme.ACCENT, rect, 1, border_radius=4)
        y = rect.y + 6
        for img in imgs:
            surf.blit(img, (rect.x + 8, y))
            y += img.get_height() + 2

    # -------------------------------------------------------- kural akışı
    def _draw_rules(self, surf, world, i, per):
        b, cfg, r = world.brain, world.cfg, self.r_brain
        card(surf, r, f"KARAR AKIŞI · {b.label}", self.font_small)
        rows: list[tuple[str, str, bool | None]] = []
        if i is None:
            if b.kind == "logic":
                rows.append(("1. Aç mı?  E < θ·E_max", f"θ = {b.threshold:g} → eşik {b.threshold * cfg.energy_max:.0f}", None))
            rows += [
                ("Besin görüldü mü?", f"evet → P-kontrol ω = {cfg.seek_gain:g}·α ; hayır → OU gezinme", None),
                ("Komşu < " + f"{cfg.avoid_distance:g} birim?", "evet → kaçınma dönüşü eklenir", None),
                ("Ye kararı", "her zaman (temas varsa)" if b.kind == "instinct" else "yalnızca açken", None),
            ]
        else:
            pop = world.population
            E = pop.energy[i]
            seen = bool(per.food_seen[i])
            near = bool(per.neighbor_seen[i] and per.neighbor_dist[i] < cfg.avoid_distance)
            alpha = math.degrees(per.food_angle[i])
            seek_txt = (f"EVET ({per.food_dist[i]:.0f} birim, α={alpha:+.0f}°) → ω = {cfg.seek_gain:g}·α = "
                        f"{cfg.seek_gain * per.food_angle[i]:+.2f} r/s") if seen else "HAYIR → OU gezinme"
            if b.kind == "logic":
                thr = b.threshold * cfg.energy_max
                hungry = E < thr
                rows.append(("1. Aç mı?  E < θ·E_max", f"E = {E:.1f} {'<' if hungry else '≥'} {thr:.0f} → {'AÇ' if hungry else 'TOK'}", True))
                rows.append(("2. Besin görüldü mü?", seek_txt if hungry else "TOK → besin yok sayılır, gezinme", hungry))
                rows.append(("3. Komşu yakın mı?", "EVET → kaçınma" if near else "hayır", near))
                rows.append(("4. Ye kararı = aç", "EVET (temas olursa yer)" if hungry else "HAYIR (temas olsa da yemez)", hungry))
            else:
                rows.append(("1. Besin görüldü mü?", seek_txt, seen))
                rows.append(("2. Komşu yakın mı?", "EVET → kaçınma" if near else "hayır", near))
                rows.append(("3. Ye kararı", f"HER ZAMAN (E = {E:.1f}; tok olsa da yer)", True))
        y = r.y + 30
        h = (r.bottom - 10 - y) // max(len(rows), 1) - 6
        for title, detail, active in rows:
            box = pygame.Rect(r.x + 10, y, r.w - 20, h)
            edge = theme.ACCENT if active else (theme.CARD_EDGE if active is None else (60, 66, 80))
            pygame.draw.rect(surf, (22, 27, 36), box, border_radius=5)
            pygame.draw.rect(surf, edge, box, 1, border_radius=5)
            pygame.draw.rect(surf, edge, pygame.Rect(box.x, box.y, 4, box.h), border_radius=2)
            col_t = theme.TEXT if active is not False else theme.TEXT_DIM
            surf.blit(self.font_bold.render(title, True, col_t), (box.x + 12, box.y + 6))
            surf.blit(self.font_small.render(detail, True, theme.TEXT_DIM if not active else theme.TEXT), (box.x + 12, box.y + 26))
            y += h + 6

    # --------------------------------------------------------------- karar
    def _draw_decision(self, surf, world, i):
        r, cfg = self.r_decision, world.cfg
        card(surf, r, "KARAR (son adım) · fizik sınırlarına kırpılmış", self.font_small)
        if i is None or not world.population.alive[i]:
            surf.blit(self.font_small.render("—", True, theme.TEXT_DIM), (r.x + 10, r.y + 30))
            return
        a = world.last_action
        thrust = float(np.clip(a.thrust[i], 0, cfg.max_accel)) / cfg.max_accel
        turn = float(np.clip(a.turn[i], -cfg.max_turn_rate, cfg.max_turn_rate)) / cfg.max_turn_rate
        bx, bw = r.x + 70, 150
        # itki
        y = r.y + 28
        surf.blit(self.font_small.render("itki", True, theme.TEXT_DIM), (r.x + 10, y))
        pygame.draw.rect(surf, theme.NODE_ZERO, (bx, y + 3, bw, 10), border_radius=3)
        pygame.draw.rect(surf, theme.POS, (bx, y + 3, max(2, int(bw * thrust)), 10), border_radius=3)
        surf.blit(self.font_small.render(f"{thrust * cfg.max_accel:5.1f} b/s²", True, theme.TEXT), (bx + bw + 8, y))
        # dönüş
        y += 22
        surf.blit(self.font_small.render("dönüş", True, theme.TEXT_DIM), (r.x + 10, y))
        pygame.draw.rect(surf, theme.NODE_ZERO, (bx, y + 3, bw, 10), border_radius=3)
        mid = bx + bw // 2
        w = int(bw / 2 * abs(turn))
        pygame.draw.rect(surf, theme.POS if turn >= 0 else theme.NEG, (mid if turn >= 0 else mid - w, y + 3, max(w, 2), 10), border_radius=3)
        pygame.draw.line(surf, theme.TEXT_DIM, (mid, y), (mid, y + 16), 1)
        side = "sola" if turn > 0.02 else ("sağa" if turn < -0.02 else "düz")
        surf.blit(self.font_small.render(f"{turn * cfg.max_turn_rate:+.2f} r/s {side}", True, theme.TEXT), (bx + bw + 8, y))
        # ye
        y += 22
        eat, contact = bool(a.eat[i]), bool(world.last_contact[i])
        pill = pygame.Rect(r.x + 10, y, 64, 18)
        pygame.draw.rect(surf, theme.GOOD if eat else theme.NODE_ZERO, pill, border_radius=9)
        lbl = self.font_small.render("YE" if eat else "YEME", True, (10, 14, 20) if eat else theme.TEXT_DIM)
        surf.blit(lbl, (pill.centerx - lbl.get_width() // 2, pill.y + 1))
        if contact and eat:
            out, col = "temas var → yedi", theme.GOOD
        elif contact:
            out, col = "temas var → REDDETTİ (besini bıraktı)", theme.ACCENT
        else:
            out, col = "temas yok (niyet etkisiz)", theme.TEXT_DIM
        surf.blit(self.font_small.render(out, True, col), (pill.right + 10, y + 1))

    # --------------------------------------------------------------- enerji
    def _draw_energy(self, surf, world, i):
        r, cfg = self.r_energy, world.cfg
        card(surf, r, "ENERJİ GEÇMİŞİ (son 120 s)", self.font_small)
        area = pygame.Rect(r.x + 36, r.y + 26, r.w - 50, r.h - 40)
        pygame.draw.rect(surf, (20, 25, 33), area)
        for frac in (0.0, 0.5, 1.0):
            yy = area.bottom - frac * area.h
            img = self.font_small.render(f"{frac * cfg.energy_max:.0f}", True, theme.TEXT_DIM)
            surf.blit(img, (area.x - img.get_width() - 4, yy - img.get_height() // 2))
        y75 = area.bottom - WASTE_FREE * area.h
        dashed_hline(surf, theme.GOOD, area.x, area.right, y75)
        surf.blit(self.font_small.render("israfsız eşik 75", True, theme.GOOD), (area.x + 4, y75 - 15))
        b = world.brain
        if b.kind == "logic" and abs(b.threshold - WASTE_FREE) > 1e-9 and b.threshold <= 1:
            yt = area.bottom - b.threshold * area.h
            dashed_hline(surf, theme.ACCENT, area.x, area.right, yt)
            surf.blit(self.font_small.render(f"θ = {b.threshold:g}", True, theme.ACCENT), (area.x + 150, yt - 15))
        trace = world.stats.energy_trace
        if i is None or not trace:
            return
        t_end = trace[-1][0]
        # ekosistemde slotun önceki sahiplerinin enerjisi çizilmez: yalnızca bu bireyin doğumundan beri
        t_from = max(t_end - 120.0, float(world.population.birth_time[i])) if hasattr(world, "registry") else t_end - 120.0
        pts = [(t, e[i]) for t, e in trace if t >= t_from]
        if len(pts) < 2:
            return
        t0 = t_end - 120.0
        xy = [(area.x + area.w * (t - t0) / 120.0, area.bottom - area.h * min(e / cfg.energy_max, 1.0)) for t, e in pts]
        pygame.draw.lines(surf, theme.energy_color(pts[-1][1] / cfg.energy_max), False, xy, 2)

    # ----------------------------------------------------------------- skor
    def _draw_score(self, surf, world, i):
        r = self.r_score
        card(surf, r, "ÖĞRENME SKORU", self.font_small)
        b, led, pop = world.brain, world.ledger, world.population
        lines: list[tuple[str, tuple]] = []
        if b.kind == "neural":
            m = b.meta
            lines.append((f"model: {m.get('source', '?')}", theme.TEXT))
            if "val_fitness" in m:
                lines.append((f"nesil {m.get('generation')} · doğrulama F = {m['val_fitness']:.3f} · israf {m.get('val_waste_pct', float('nan')):.1f}%", theme.TEXT))
        else:
            extra = f" (θ = {b.threshold:g})" if b.kind == "logic" else ""
            lines.append((f"öğrenme yok — elle yazılmış kural{extra}", theme.TEXT_DIM))
        t = world.time
        wf = led.waste_fraction()
        wtxt = '—' if math.isnan(wf) else f'{100 * wf:.1f}%'
        if hasattr(world, "registry"):  # V0.3 ekosistem: slotlar yeniden kullanılır → kayıt defterinden
            reg = world.registry
            lines.append((f"ekosistem {len(reg)} birey · yavru ort. {np.mean(reg.n_offspring):.2f} · israf {wtxt}", theme.ACCENT))
        else:
            F = float(np.minimum(pop.ages(t), t).mean() / t) if t > 0 else 1.0
            lines.append((f"bu koşu: F(t) = RMST/t = {F:.3f} · israf {wtxt}", theme.ACCENT))
        if i is not None and hasattr(world, "registry") and world.slot_id[i] >= 0:
            # slot birikimli defter değerleri önceki sahipleri içerir → bu bireyin ömrü boyunca olanlar
            ls, ident = world._life_stats(i), int(world.slot_id[i])
            lines.append((f"#{ident}: yedi {ls['eaten']:.0f} · faydalı +{ls['gross'] - ls['waste']:.0f} · israf {ls['waste']:.0f} E", theme.TEXT))
            lines.append((f"#{ident}: hareket {ls['movement']:.0f} E · yaş {world.time - world.population.birth_time[i]:.0f} s", theme.TEXT_DIM))
        elif i is not None:
            lines.append((f"#{i}: yedi {led.eaten[i]} · faydalı +{led.useful[i]:.0f} · israf {led.waste[i]:.0f} E", theme.TEXT))
            lines.append((f"#{i}: temas edip reddetti {led.declined[i]} adım · hareket {led.movement[i]:.0f} E", theme.TEXT_DIM))
        y = r.y + 26
        for text, col in lines:
            surf.blit(self.font_small.render(text, True, col), (r.x + 10, y))
            y += 19
