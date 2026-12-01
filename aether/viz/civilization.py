"""Civilization Inspector (V0.4). Dünya durumunu yalnızca OKUR.

Dünya katmanı (draw_civ_overlay):
    iletişim bağlantıları (gönderici → alıcı, ağırlığa göre saydamlık), sinyal
    yoğunluğu halkaları, enerji paylaşım olayları (yeşil oklar, birkaç kare kalır)

Orta sütun (CivPanel, G ile "medeniyet" görünümünde):
    sayılar (iletişim modu, gürültü, η, besin λ, döngü, ölüm nedenleri) ·
    popülasyon ve iş birliği geçmişi · sinyal yoğunluğu ve bilgi içeriği
    I(sinyal; besin) · karşılıklılık · kaynak kıtlığı zaman çizelgesi

Sağ sütun (CivInspector):
    seçili bireyin sinyalleri (yayılan/alınan, sesin yönü), paylaşım çıkışı,
    ömür boyu verdiği/aldığı enerji, hafıza aktivasyonları (gizli durum h),
    en yakın sosyal ortakları (temas süresi, verilen/alınan), sosyal ağ
    grafiği (düğümler dünya konumunda; topluluk renkleri), canlı kontroller

Topluluklar gözlem amaçlıdır: son 600 s'deki temas grafiğinde Louvain
(10 sim-saniyede bir). Yakın bulunmak "topluluk" demek değildir; bilimsel
karşılaştırma rastgele ağırlık boş modeliyle civ_batch'te yapılır.
"""

from __future__ import annotations

import math
from collections import deque

import numpy as np
import pygame

from aether.brain.social import NET_KINDS
from aether.genome import KIND_NAMES
from aether.social_graph import communities, reciprocity_weighted, signal_information, undirected
from aether.viz import theme
from aether.viz.charts import LineChart
from aether.viz.evolution import lineage_color
from aether.viz.inspector import card

CIV_KEYS_HELP = (
    ("I", "iletişim: açık → kapalı → karışık"),
    ("9 / 0", "alıcı gürültüsü σ −/+"),
    ("M", "hafızayı sıfırla (tüm canlılar)"),
    ("5 / 6", "besin λ −/+"),
    ("[ / ]", "paylaşım verimi η −/+"),
    ("Y", "bolluk–kıtlık döngüsü başlat/durdur"),
    ("C/K/X", "bağlantılar · renk · grup filtresi"),
)


def community_color(k: int) -> tuple[int, int, int]:
    return lineage_color(1000 + 7 * k)


class CivState:
    """Arayüz için periyodik hesaplanan (pahalı) gözlemler. Dünyayı değiştirmez."""

    def __init__(self):
        self.t_last = -1e9
        self.community_of: dict[int, int] = {}
        self.Q = float("nan")
        self.recip = float("nan")
        self.info = float("nan")
        self.info_p = float("nan")
        self.recent_shares: deque = deque(maxlen=12)  # son karelerin paylaşım olayları (slot çiftleri)
        self.hist_t: list[float] = []
        self.hist_info: list[float] = []
        self.hist_recip: list[float] = []

    def update(self, w, every_s: float = 10.0) -> None:
        if w.last_share_events:
            self.recent_shares.append([(d, r, s) for d, r, s, _ in w.last_share_events])
        else:
            self.recent_shares.append([])
        t = w.time
        if t - self.t_last < every_s:
            return
        self.t_last = t
        R = w.social_rec
        ct = undirected(R.window("contact", t - 600.0, t + 1.0))
        comms, self.Q = communities(ct, seed=0) if ct else ([], float("nan"))
        self.community_of = {i: k for k, c in enumerate(sorted(comms, key=len, reverse=True)) for i in c}
        self.recip = reciprocity_weighted(R.window("share", t - 600.0, t + 1.0))
        inf = signal_information(R.signal_hist(t - 600.0, t + 1.0))
        self.info, self.info_p = inf["I_food"]["mi_bits"], inf["I_food"]["p_value"]
        self.hist_t.append(t)
        self.hist_info.append(self.info if np.isfinite(self.info) else 0.0)
        self.hist_recip.append(self.recip if np.isfinite(self.recip) else 0.0)


def draw_civ_overlay(scr, renderer, w, ui, state: CivState) -> None:
    pop = w.population
    if ui.show_comm and w.comm.last.recv.size:
        r = w.comm.last
        order = np.argsort(-r.weight)[:400]
        wmax = float(r.weight.max()) or 1.0
        layer = renderer.overlay
        layer.fill((0, 0, 0, 0))
        off = renderer.VIEW.topleft
        for k in order:
            i, j = int(r.recv[k]), int(r.send[k])
            if not pop.alive[i]:
                continue
            a = int(30 + 160 * r.weight[k] / wmax)
            p0 = renderer.to_screen(*pop.pos[j])
            p1 = renderer.to_screen(*pop.pos[i])
            pygame.draw.line(layer, (120, 170, 255, a), (p0[0] - off[0], p0[1] - off[1]), (p1[0] - off[0], p1[1] - off[1]), 1)
        scr.blit(layer, off)
    # sinyal halkaları
    sig = w.last_signals
    s = renderer.scale
    rad = max(3, round(pop.radius * s))
    for i in np.flatnonzero(pop.alive & (sig.max(axis=1) > 0.05)):
        c = renderer.to_screen(*pop.pos[i])
        amp = float(sig[i].max())
        col = (90, 160, 255) if sig[i, 0] >= sig[i, 1] else (255, 170, 90)
        pygame.draw.circle(scr, col, c, rad + 3 + int(6 * amp), 1)
    # paylaşım olayları (son birkaç kare)
    for age, evs in enumerate(reversed(state.recent_shares)):
        for d, rcv, sent in evs:
            if d < pop.n and rcv < pop.n:
                p0, p1 = renderer.to_screen(*pop.pos[d]), renderer.to_screen(*pop.pos[rcv])
                width = 1 + int(min(3, sent))
                pygame.draw.line(scr, theme.GOOD, p0, p1, max(1, width - age // 4))


def creature_color(w, i: int, ui, state: CivState):
    ident = int(w.slot_id[i])
    if ui.color_mode == "community" and ident in state.community_of:
        return community_color(state.community_of[ident])
    if ui.color_mode in ("lineage", "community"):
        return lineage_color(w.registry.root[ident]) if ui.color_mode == "lineage" else theme.TEXT_DIM
    return theme.energy_color(w.population.energy[i] / w.cfg.energy_max)


def in_filter(w, i: int, ui, state: CivState) -> bool:
    """Grup filtresi: seçili bireyin soyundan (soy modu) ya da topluluğundan (topluluk modu) olmayanlar sönük."""
    if not ui.group_filter or ui.selected_id is None:
        return True
    ident, sel = int(w.slot_id[i]), ui.selected_id
    if ui.color_mode == "community":
        return state.community_of.get(ident, -1) == state.community_of.get(sel, -2)
    return w.registry.root[ident] == w.registry.root[sel]


class CivPanel:
    def __init__(self, rect: pygame.Rect, font, font_bold, font_small):
        self.rect, self.font, self.font_bold, self.font_small = rect, font, font_bold, font_small
        x, w = rect.x, rect.w
        self.r_stats = pygame.Rect(x, rect.y, w, 172)
        self.c_pop = LineChart(pygame.Rect(x, rect.y + 178, w, 124), "Popülasyon · paylaşım (E/s)")
        self.c_sig = LineChart(pygame.Rect(x, rect.y + 308, w, 124), "Sinyal ve bilgi")
        self.c_rec = LineChart(pygame.Rect(x, rect.y + 438, w, 124), "Karşılıklılık ρ (son 600 s)")
        self.c_food = LineChart(pygame.Rect(x, rect.y + 568, w, 132), "Kaynak: λ(t) ve dünyadaki besin")

    def draw(self, surf, w, state: CivState) -> None:
        card(surf, self.r_stats, "MEDENİYET (sandbox · müdahaleler kayıtlı)", self.font_small)
        civ, pop = w.civ, w.population
        net = pop.alive & np.isin(w.brain.kinds, NET_KINDS) if hasattr(w.brain, "kinds") else pop.alive
        rows = (
            ("İletişim", f"{civ.comm.mode} · σ {civ.comm.noise:.2f} · menzil {civ.comm.range:.0f}"),
            ("Paylaşım", f"{'açık' if civ.share.enabled else 'kapalı'} · η {civ.share.efficiency:.2f} · r {civ.share.rate_max:g}/s"),
            ("Besin", f"λ {w.cfg.food_spawn_rate:.2f} × {w.food.rate_scale:.2f} · {civ.scenario.food}"),
            ("Ölüm: açlık / yaşlılık", f"{w.n_starvation_deaths} / {w.n_aging_deaths}"),
            ("Sinyal veren / ağlı", f"{int((w.last_signals[net].max(axis=1) > 0.05).sum()) if net.any() else 0} / {int(net.sum())}"),
            ("Topluluk Q (temas)", "—" if not np.isfinite(state.Q) else f"{state.Q:.2f}  ({len(set(state.community_of.values()))} grup)"),
            ("Bilgi I(sinyal; besin)", "—" if not np.isfinite(state.info) else f"{state.info:.3f} bit  (p {state.info_p:.2g})"),
        )
        for k, (label, value) in enumerate(rows):
            yy = self.r_stats.y + 24 + k * 20
            surf.blit(self.font_small.render(label, True, theme.TEXT_DIM), (self.r_stats.x + 10, yy))
            v = self.font_small.render(value, True, theme.TEXT)
            surf.blit(v, (self.r_stats.right - v.get_width() - 10, yy))
        s = w.evo.series
        t = np.asarray(s["time"], float)
        if t.size < 2:
            return
        tmax = max(float(t[-1]), 10.0)
        share = np.asarray(s["share_sent"], float)
        rate = np.concatenate([[0.0], np.diff(share) / np.maximum(np.diff(t), 1e-9)])
        pop_s = np.asarray(s["pop"], float)
        ymax = max(float(pop_s.max()), float(rate.max()), 1.0)
        self.c_pop.draw(surf, self.font_small, [(t, pop_s, theme.SERIES_ALIVE, "pop"), (t, rate, theme.GOOD, "paylaşım")],
                        x_max=tmax, y_max=ymax)
        sig = np.nan_to_num(np.asarray(s["signal_mean"], float))
        ht = np.asarray(state.hist_t, float)
        self.c_sig.draw(surf, self.font_small, [(t, sig, theme.ACCENT, "genlik"),
                                                (ht, np.asarray(state.hist_info, float), theme.WARN, "I bit")],
                        x_max=tmax, y_max=1.0, y_fmt="{:.1f}")
        self.c_rec.draw(surf, self.font_small, [(ht, np.asarray(state.hist_recip, float), theme.GOOD, "")], x_max=tmax,
                        y_max=1.0, y_fmt="{:.1f}")
        lam = w.cfg.food_spawn_rate * np.asarray(s["food_scale"], float)
        food = np.asarray(s["food"], float)
        self.c_food.draw(surf, self.font_small, [(t, food, theme.FOOD, "besin"), (t, lam * 10, theme.WARN, "λ×10")],
                         x_max=tmax, y_max=max(float(food.max()), float((lam * 10).max()), 1.0))


class CivInspector:
    def __init__(self, rect: pygame.Rect, font, font_bold, font_small):
        self.rect, self.font, self.font_bold, self.font_small = rect, font, font_bold, font_small
        x, w = rect.x, rect.w
        self.r_head = pygame.Rect(x, rect.y, w, 50)
        self.r_sig = pygame.Rect(x, rect.y + 56, w, 128)
        self.r_mem = pygame.Rect(x, rect.y + 190, w, 70)
        self.r_part = pygame.Rect(x, rect.y + 266, w, 108)
        self.r_graph = pygame.Rect(x, rect.y + 380, w, 182)
        self.r_ctrl = pygame.Rect(x, rect.y + 568, w, 132)
        self.hitboxes: list[tuple[pygame.Rect, int]] = []

    def hit(self, pos) -> int | None:
        for r, ident in reversed(self.hitboxes):  # üst üste binenlerde en son (en üstte) çizilen
            if r.collidepoint(pos):
                return ident
        return None

    def _bar(self, surf, x, y, w, v, col, label, txt):
        surf.blit(self.font_small.render(label, True, theme.TEXT_DIM), (x, y))
        bx = x + 74
        pygame.draw.rect(surf, theme.NODE_ZERO, (bx, y + 3, w, 9), border_radius=3)
        pygame.draw.rect(surf, col, (bx, y + 3, max(2, int(w * max(0.0, min(1.0, v)))), 9), border_radius=3)
        surf.blit(self.font_small.render(txt, True, theme.TEXT), (bx + w + 6, y))

    def draw(self, surf, w, ui, state: CivState) -> None:
        self.hitboxes = []
        i = ui.selected if ui.selected is not None and ui.selected < w.population.n else None
        ident = ui.selected_id
        card(surf, self.r_head, "MEDENİYET İNCELEYİCİ  (G: görünüm değiştir)", self.font_small)
        if ident is None or i is None:
            surf.blit(self.font_bold.render("bir canlıya tıkla ya da TAB", True, theme.TEXT_DIM), (self.r_head.x + 10, self.r_head.y + 26))
        else:
            kind = KIND_NAMES[w.registry.kind[ident]]
            com = state.community_of.get(ident)
            txt = f"#{ident} {kind} · soy #{w.registry.root[ident]} · topluluk {'—' if com is None else com}"
            surf.blit(self.font_bold.render(txt, True, theme.TEXT), (self.r_head.x + 10, self.r_head.y + 26))
        self._signals(surf, w, i)
        self._memory(surf, w, i)
        self._partners(surf, w, ident)
        self._graph(surf, w, ident, state)
        self._controls(surf, w)

    def _signals(self, surf, w, i):
        r = self.r_sig
        card(surf, r, "SİNYAL VE PAYLAŞIM (son adım) · ömür boyu", self.font_small)
        if i is None or not w.population.alive[i]:
            return
        x, y, bw = r.x + 10, r.y + 24, 130
        s, rec = w.last_signals[i], w.comm.last
        self._bar(surf, x, y, bw, s[0], (90, 160, 255), "yayılan 1", f"{s[0]:.2f}")
        self._bar(surf, x, y + 16, bw, s[1], (255, 170, 90), "yayılan 2", f"{s[1]:.2f}")
        self._bar(surf, x, y + 32, bw, rec.received[i, 0], (90, 160, 255), "alınan 1", f"{rec.received[i, 0]:+.2f}")
        self._bar(surf, x, y + 48, bw, rec.received[i, 1], (255, 170, 90), "alınan 2", f"{rec.received[i, 1]:+.2f}")
        self._bar(surf, x, y + 64, bw, float(w.last_share[i]), theme.GOOD, "paylaş", f"{w.last_share[i]:.2f}")
        # sesin yönü (canlının bakış yönüne göre)
        cx, cy = r.right - 34, r.y + 58
        pygame.draw.circle(surf, theme.CARD_EDGE, (cx, cy), 20, 1)
        pygame.draw.line(surf, theme.TEXT_DIM, (cx, cy), (cx, cy - 20), 1)
        if rec.heard[i]:
            a = rec.direction[i] * math.pi
            pygame.draw.line(surf, theme.ACCENT, (cx, cy), (cx - 20 * math.sin(a), cy - 20 * math.cos(a)), 2)
        surf.blit(self.font_small.render("ses yönü", True, theme.TEXT_DIM), (cx - 24, cy + 24))
        ls = w._life_stats(i)
        surf.blit(self.font_small.render(f"ömür: verdi {ls['share_out']:.0f} · aldı {ls['share_in']:.0f} · sinyal {ls['signal']:.0f} E",
                                         True, theme.TEXT), (x, r.bottom - 18))

    def _memory(self, surf, w, i):
        r = self.r_mem
        b = w.brain
        rec = getattr(b, "recurrent", False)
        card(surf, r, "HAFIZA: gizli durum h (rnn, adımlar arası)" if rec else "GİZLİ KATMAN (ff: hafıza yok)", self.font_small)
        if i is None or not hasattr(b, "h"):
            return
        h = b.h[i] if rec else b.activations[1][i]
        n = len(h)
        bw = (r.w - 20) / n
        base = r.y + 46
        for k, v in enumerate(h):
            hgt = int(20 * abs(v))
            col = theme.diverging(float(v))
            x0 = r.x + 10 + k * bw
            pygame.draw.rect(surf, col, (x0 + 1, base - hgt if v >= 0 else base, bw - 2, max(1, hgt)))
        pygame.draw.line(surf, theme.CARD_EDGE, (r.x + 10, base), (r.right - 10, base), 1)
        surf.blit(self.font_small.render(f"|h| = {np.linalg.norm(h):.2f}", True, theme.TEXT_DIM), (r.x + 10, r.bottom - 16))

    def _partners(self, surf, w, ident):
        r = self.r_part
        card(surf, r, "SOSYAL ORTAKLAR (son 600 s · tıkla)", self.font_small)
        if ident is None:
            return
        t = w.time
        R = w.social_rec
        ct = R.window("contact", t - 600.0, t + 1.0)
        sh = R.window("share", t - 600.0, t + 1.0)
        partners = sorted(((v, b if a == ident else a) for (a, b), v in ct.items() if ident in (a, b)), reverse=True)[:5]
        hdr = self.font_small.render("kimlik   temas s   verdi →   ← aldı   akraba", True, theme.TEXT_DIM)
        surf.blit(hdr, (r.x + 10, r.y + 22))
        for k, (sec, p) in enumerate(partners):
            y = r.y + 38 + k * 14
            kin = "evet" if w.registry.root[p] == w.registry.root[ident] else "—"
            txt = f"#{p:<6d} {sec:7.0f}   {sh.get((ident, p), 0.0):7.1f}   {sh.get((p, ident), 0.0):7.1f}   {kin}"
            img = self.font_small.render(txt, True, theme.TEXT)
            surf.blit(img, (r.x + 10, y))
            self.hitboxes.append((pygame.Rect(r.x + 10, y, img.get_width(), 14), p))

    def _graph(self, surf, w, ident, state):
        r = self.r_graph
        card(surf, r, f"SOSYAL AĞ · yeşil paylaşım · gri temas · ρ {state.recip:.2f}" if np.isfinite(state.recip)
             else "SOSYAL AĞ · yeşil paylaşım · gri temas", self.font_small)
        area = pygame.Rect(r.x + 8, r.y + 22, r.w - 16, r.h - 28)
        pygame.draw.rect(surf, (20, 25, 33), area)
        pop, cfg = w.population, w.cfg
        live = np.flatnonzero(pop.alive)
        pos_of = {}
        for s_ in live:
            x = area.x + area.w * pop.pos[s_, 0] / cfg.world_width
            y = area.bottom - area.h * pop.pos[s_, 1] / cfg.world_height
            pos_of[int(w.slot_id[s_])] = (x, y)
        t = w.time
        R = w.social_rec
        ct = sorted(R.window("contact", t - 300.0, t + 1.0).items(), key=lambda kv: -kv[1])[:300]
        for (a, b), v in ct:
            if a in pos_of and b in pos_of:
                pygame.draw.line(surf, (70, 78, 92), pos_of[a], pos_of[b], 1)
        sh = sorted(R.window("share", t - 300.0, t + 1.0).items(), key=lambda kv: -kv[1])[:200]
        smax = sh[0][1] if sh else 1.0
        for (a, b), v in sh:
            if a in pos_of and b in pos_of:
                pygame.draw.line(surf, theme.GOOD, pos_of[a], pos_of[b], 1 + int(2 * v / smax))
        for idn, p in pos_of.items():
            com = state.community_of.get(idn)
            col = community_color(com) if com is not None else theme.TEXT_DIM
            pygame.draw.circle(surf, col, (int(p[0]), int(p[1])), 3)
            if idn == ident:
                pygame.draw.circle(surf, theme.SELECT, (int(p[0]), int(p[1])), 6, 1)
            self.hitboxes.append((pygame.Rect(int(p[0]) - 4, int(p[1]) - 4, 8, 8), idn))

    def _controls(self, surf, w):
        r = self.r_ctrl
        card(surf, r, "CANLI KONTROLLER (müdahale → olay günlüğü)", self.font_small)
        for k, (key, desc) in enumerate(CIV_KEYS_HELP):
            y = r.y + 22 + k * 15
            surf.blit(self.font_small.render(f"[{key}]", True, theme.ACCENT), (r.x + 10, y))
            surf.blit(self.font_small.render(desc, True, theme.TEXT_DIM), (r.x + 96, y))
