"""Morphogenesis Studio (V0.5): 3B robot tasarım ve deney ekranı. Bilimsel gözlem ve keşif içindir.

Sol: MuJoCo 3B görünüm (ekran dışı çizici → pygame). Kamera robotu izler; fare ile döndür,
tekerlekle yaklaş. Katmanlar: ağırlık merkezi (sarı küre), tekerlek temas noktaları ve
kuvvetleri, sensör ışınları (çarpan ışın kırmızı), hedef ve rota.
Alt şerit: hız, eğim (yunuslama/yatış), batarya enerjisi, dört motor torku (sınıra oranla),
kayma, devrilme ve çarpışma olayları.
Sağ panel (1–5):
    1 Genom        genler, türetilmiş fizik (kütle, KM, atalet, devrilme açıları, hız, maliyet), kısıtlar
    2 Pareto       arşivdeki adaylar (süre ↔ J/m), seçili tasarım, tıklayarak seç
    3 Soy          seçili tasarımın ataları (kuşak kuşak), ebeveyn–yavru gen farkları
    4 Karşılaştır  iki tasarım yan yana (iki bağımsız bölüm, aynı parkur), gen tablosu farkları
    5 Kayıtlar     kayıtlı bölümleri yeniden oynat

Modlar: KONTROLLÜ (genom + parkurdan deterministik bölüm; kaydedilir, yeniden oynatılır) ve
MANUEL (ok tuşlarıyla sürüş; keşif). Çizim fiziği DEĞİŞTİRMEZ: stüdyo, başsız koşuyla aynı
`Episode.step_control`'ü çağırır (tests/test_morpho_studio.py: bit düzeyinde eşitlik).

    ./run.sh studio                                   # referans gövde, A ortamı
    ./run.sh studio --run results/v0.5/main/runs/coevo_A_70000_nsga2_4500.json
    ./run.sh studio --replay runs/studio/replay_….npz
"""

from __future__ import annotations

import argparse
import json
import math
import os
import time
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

KEYS_HELP = (
    ("BOŞLUK", "duraklat / sürdür"), ("R", "bölümü baştan başlat"), ("N / B", "sonraki / önceki parkur"),
    ("E", "ortam: A → B → C10 → C20 → C30 → D"), ("M", "manuel sürüş (oklar) ↔ kontrolcü"),
    ("1–5", "panel: genom · Pareto · soy · karşılaştır · kayıtlar"), ("P", "ebeveyni karşılaştırmaya al"),
    ("S", "bölüm kaydını kaydet"), ("L", "ışınlar · K temaslar · G ağırlık merkezi"), ("+ / −", "simülasyon hızı"),
    ("fare", "sürükle: döndür · tekerlek: yakınlaş · Pareto'da tıkla: seç"), ("ESC", "çıkış"),
)


@dataclass
class Design:
    body: np.ndarray
    brain: np.ndarray | None
    arm: str
    label: str
    meta: dict = field(default_factory=dict)


def load_run(path: str | Path) -> tuple[list[Design], dict]:
    """Koşu sonucu JSON'u → (tasarımlar [en iyi + son popülasyon], arşiv/soy verisi)."""
    r = json.loads(Path(path).read_text())
    arm = r["arm"]
    out = []
    if r.get("best"):
        b = r["best"]
        out.append(Design(np.array(b["body"]), None if b.get("brain") is None else np.array(b["brain"]), arm,
                          f"en iyi #{b['id']}", {k: b.get(k) for k in ("id", "parents", "gen", "op", "F", "n_success")}))
    for c in r.get("final_pop", []):
        out.append(Design(np.array(c["body"]), None if c.get("brain") is None else np.array(c["brain"]), arm, f"#{c['id']}",
                          {k: c.get(k) for k in ("id", "parents", "gen", "op", "F", "n_success")}))
    return out, {"archive": r.get("archive", []), "lineage": r.get("lineage", {}), "env": r.get("env", "A"),
                 "arm": arm, "seed": r.get("seed")}


def reference_designs() -> list[Design]:
    from aether.morpho.genome import REFERENCES, encode
    return [Design(encode(REFERENCES["conventional"]), None, "ref", "referans (geleneksel)"),
            Design(encode(REFERENCES["farmerbot_like"]), None, "ref", "tarım robotu benzeri")]


ENV_CYCLE = ("A", "B", "C10", "C20", "C30", "D")


class Studio:
    def __init__(self, designs: list[Design], data: dict | None = None, env: str = "A", width: int = 1440, height: int = 880,
                 offscreen: bool = False, replay: str | None = None):
        import pygame

        from aether.viz import theme
        self.pg, self.theme = pygame, theme
        pygame.init()
        self.W, self.H = width, height
        self.offscreen = offscreen
        self.screen = pygame.display.set_mode((width, height)) if not offscreen else pygame.Surface((width, height))
        if not offscreen:
            pygame.display.set_caption("AETHER V0.5 — Morphogenesis Studio")
        self.font = theme.load_font(13)
        self.small = theme.load_font(11)
        self.big = theme.load_font(16, bold=True)
        self.designs = designs or reference_designs()
        self.data = data or {"archive": [], "lineage": {}}
        self.sel = 0
        self.cmp: int | None = None
        self.env = env
        self.course_i = 0
        self.panel = 1
        self.paused = False
        self.manual = False
        self.speed = 1.0
        self.show_rays = self.show_contacts = self.show_com = True
        self.view_w = 900 if width >= 1200 else int(width * 0.62)
        self.view_h = height - 170
        self.cam_az, self.cam_el, self.cam_dist = 135.0, -25.0, 3.0
        self.drag = None
        self.events: list[tuple[float, str]] = []
        self.recordings: list[Path] = sorted(Path("runs/studio").glob("replay_*.npz")) if Path("runs/studio").exists() else []
        self.replay = None
        self.replay_i = 0
        self.manual_u = np.zeros(2)
        self.pareto_pts: list[tuple[int, int, int]] = []
        self._renderers = {}
        self.reset()
        if replay:
            self.load_replay(replay)

    # ------------------------------------------------------------ bölüm
    def _episode(self, d: Design):
        from aether.morpho.body import build_robot
        from aether.morpho.optim import make_controller
        from aether.morpho.sim import Episode, SimSettings
        from aether.morpho.worlds import ENVIRONMENTS
        rb = build_robot(d.body)
        course = ENVIRONMENTS[self.env].evaluation(20)[self.course_i % 20]
        ctl = make_controller(d.arm, rb, d.brain)
        return Episode(rb, ctl, course, settings=SimSettings(record=True, stuck_stop=False)), rb

    def reset(self):
        self.ep, self.robot = self._episode(self.designs[self.sel])
        self.ep2 = self.rb2 = None
        if self.cmp is not None and self.cmp < len(self.designs):
            self.ep2, self.rb2 = self._episode(self.designs[self.cmp])
        self.events = []
        self._renderers = {}
        self.replay = None
        self.t_wall = time.perf_counter()

    def step(self, n_ctrl: int = 1):
        """n kontrol periyodu ilerlet (başsız koşuyla aynı yol)."""
        for _ in range(n_ctrl):
            for ep in (self.ep, self.ep2):
                if ep is None or ep.done:
                    continue
                before = (ep.collisions, ep.tipped)
                ep.step_control(self.manual_u if (self.manual and ep is self.ep) else None)
                if ep is self.ep:
                    if ep.collisions > before[0]:
                        self.events.append((ep.t, "çarpışma"))
                    if ep.tipped and not before[1]:
                        self.events.append((ep.t, "DEVRİLME"))
                    if ep._slip_now > 0.5:
                        if not self.events or self.events[-1][1] != "kayma" or ep.t - self.events[-1][0] > 1.0:
                            self.events.append((ep.t, "kayma"))
                    if ep.done and ep.success:
                        self.events.append((ep.t, "HEDEF"))

    # ------------------------------------------------------------ çizim
    def _renderer(self, model, w, h):
        import mujoco
        key = (id(model), w, h)
        if key not in self._renderers:
            self._renderers[key] = mujoco.Renderer(model, h, w)
        return self._renderers[key]

    def render_view(self, ep, rect, label: str, qpos: np.ndarray | None = None):
        import mujoco
        pg = self.pg
        m, d = ep.m, ep.d
        if qpos is not None:  # yeniden oynatma: ayrı veri kopyası, bölüm durumu değişmez
            d = mujoco.MjData(m)
            d.qpos[:] = qpos
            mujoco.mj_forward(m, d)
        r = self._renderer(m, rect.w, rect.h)
        cam = mujoco.MjvCamera()
        cam.lookat[:] = d.xpos[ep.chassis]
        cam.azimuth, cam.elevation, cam.distance = self.cam_az, self.cam_el, self.cam_dist * max(1.0, ep.robot.outer_length / 0.6)
        opt = mujoco.MjvOption()
        opt.flags[mujoco.mjtVisFlag.mjVIS_CONTACTPOINT] = self.show_contacts
        opt.flags[mujoco.mjtVisFlag.mjVIS_CONTACTFORCE] = self.show_contacts
        opt.geomgroup[:] = [1, 1, 1, 1, 0, 0]
        r.update_scene(d, camera=cam, scene_option=opt)
        scn = r.scene
        if self.show_com:
            _, c, _ = ep.robot.mass_props()
            R = d.xmat[ep.chassis].reshape(3, 3)
            _add_sphere(scn, d.xpos[ep.chassis] + R @ c, 0.025, (1.0, 0.85, 0.1, 1.0))
        if self.show_rays:
            R = d.xmat[ep.chassis].reshape(3, 3)
            p0 = d.site_xpos[ep.sensor_site]
            prox = ep.obs[7:]
            for a, pr in zip(ep.angles, prox):
                dist = -2.0 * math.log(pr) if pr > 0 else ep.sensor_range
                v = R @ np.array([math.cos(a), math.sin(a), 0.0])
                col = (1.0, 0.25, 0.2, 0.9) if pr > 0 else (0.3, 0.7, 1.0, 0.35)
                _add_line(scn, p0, p0 + v * dist, col)
        if ep.path_pts is not None:
            for a, b in zip(ep.path_pts[:-1], ep.path_pts[1:]):
                _add_line(scn, a + [0, 0, 0.01], b + [0, 0, 0.01], (0.2, 0.9, 0.4, 0.5))
        img = r.render()
        surf = pg.surfarray.make_surface(np.ascontiguousarray(img.swapaxes(0, 1)))
        self.screen.blit(surf, rect.topleft)
        t = self.theme
        self.screen.blit(self.font.render(label, True, t.TEXT), (rect.x + 8, rect.y + 6))

    def draw(self):
        pg, t = self.pg, self.theme
        self.screen.fill(t.BG)
        view = pg.Rect(0, 0, self.view_w, self.view_h)
        rq = None
        if self.replay is not None:
            rq = self.replay["qpos"][min(self.replay_i, len(self.replay["qpos"]) - 1)]
        if self.ep2 is not None and self.replay is None:
            half = pg.Rect(0, 0, self.view_w // 2 - 2, self.view_h)
            self.render_view(self.ep, half, self.designs[self.sel].label)
            self.render_view(self.ep2, pg.Rect(self.view_w // 2 + 2, 0, self.view_w // 2 - 2, self.view_h), self.designs[self.cmp].label)
        else:
            lab = self.designs[self.sel].label + ("  [YENİDEN OYNATMA]" if rq is not None else "")
            self.render_view(self.ep, view, lab, rq)
        self.draw_status(pg.Rect(0, self.view_h, self.view_w, self.H - self.view_h))
        panel = pg.Rect(self.view_w + 6, 0, self.W - self.view_w - 6, self.H)
        {1: self.panel_genome, 2: self.panel_pareto, 3: self.panel_lineage, 4: self.panel_compare, 5: self.panel_records}[self.panel](panel)

    def draw_status(self, rect):
        pg, t = self.pg, self.theme
        from aether.viz.inspector import card
        card(self.screen, rect.inflate(-8, -8), f"Telemetri — {self.ep.course.name()}  t = {self.ep.t:5.1f} s"
             f"{'  (MANUEL)' if self.manual else ''}{'  (DURAKLADI)' if self.paused else ''}", self.font)
        ep = self.ep
        d = ep.d
        R = d.xmat[ep.chassis].reshape(3, 3)
        v = float((R.T @ d.qvel[0:3])[0])
        pitch = math.degrees(math.asin(max(-1, min(1, R[2, 0]))))
        roll = math.degrees(math.asin(max(-1, min(1, R[2, 1]))))
        x0, y0 = rect.x + 16, rect.y + 34
        lines = [f"hız {v:+5.2f} m/s   yunuslama {pitch:+5.1f}°   yatış {roll:+5.1f}°   eğim (parkur) {ep.course.slope_deg:g}°",
                 f"batarya {ep.E_batt / 3600:6.3f} Wh / {ep.robot.battery_wh:.0f} Wh   ({100 * ep.E_batt / ep.capacity_J:5.2f} %)   "
                 f"kayma {ep._slip_now:4.2f}   eğiklik {ep._tilt_now:4.1f}°   çarpışma {ep.collisions}",
                 "durum: " + ("HEDEF ✓" if ep.success else "devrildi" if ep.tipped else "bitti" if ep.done else "sürüyor")]
        for i, s in enumerate(lines):
            self.screen.blit(self.font.render(s, True, t.TEXT), (x0, y0 + 18 * i))
        # motor torkları (sınıra oranla)
        tau = d.actuator_force[:4]
        tmax = ep.drive.tau_max
        bx = x0
        for i, nm in enumerate(("fl", "fr", "rl", "rr")):
            f = float(tau[i] / tmax)
            r = pg.Rect(bx + i * 110, y0 + 62, 100, 12)
            pg.draw.rect(self.screen, t.GRID, r, 1)
            w = int(abs(f) * 49)
            col = t.POS if f >= 0 else t.NEG
            pg.draw.rect(self.screen, col, (r.centerx - (w if f < 0 else 0), r.y + 1, w, 10))
            self.screen.blit(self.small.render(f"τ {nm} {tau[i]:+.2f} N·m", True, t.TEXT_DIM), (r.x, r.y + 14))
        ev = ", ".join(f"{tt:.1f}s {e}" for tt, e in self.events[-6:])
        self.screen.blit(self.small.render("olaylar: " + (ev or "—"), True, t.TEXT_DIM), (x0, y0 + 98))
        self.screen.blit(self.small.render("  ".join(f"{k}:{v}" for k, v in KEYS_HELP[:6]), True, t.TEXT_DIM), (x0, y0 + 116))

    # ------------------------------------------------------------ paneller
    def _header(self, rect, title):
        from aether.viz.inspector import card
        card(self.screen, rect.inflate(-8, -8), title, self.font)
        return rect.x + 16, rect.y + 34

    def _text(self, x, y, s, col=None, font=None):
        self.screen.blit((font or self.font).render(s, True, col or self.theme.TEXT), (x, y))

    def panel_genome(self, rect):
        from aether.morpho.genome import GENES, decode
        t = self.theme
        x, y = self._header(rect, f"1 · Genom — {self.designs[self.sel].label} ({self.designs[self.sel].arm})")
        g = decode(self.designs[self.sel].body)
        for gene in GENES:
            v = g[gene.name]
            s = f"{gene.name:16s} {v:9.4g} {gene.unit}" if gene.scale != "int" else f"{gene.name:16s} {self.robot.motor.name}"
            self._text(x, y, s, font=self.small)
            y += 15
        s = self.robot.summary()
        tip = s["tip_angles_deg"]
        y += 6
        rows = [f"kütle {s['mass']:.2f} kg   maliyet {s['cost']:.0f} € (varsayımsal)",
                f"KM (mm) x {s['com'][0] * 1000:+.0f}  y {s['com'][1] * 1000:+.0f}  z {s['com'][2] * 1000:+.0f}  yer {tip['com_height'] * 1000:.0f}",
                f"atalet (kg·m²) {s['inertia'][0][0]:.3f} {s['inertia'][1][1]:.3f} {s['inertia'][2][2]:.3f}",
                f"devrilme ileri {tip['forward']:.0f}° geri {tip['backward']:.0f}° yan {tip['left']:.0f}°",
                f"en büyük hız {s['top_speed_flat']:.2f} m/s   " + (f"tork sınırlı eğim {s['max_slope_torque_deg']:.0f}°"
                                                                    if s['max_slope_torque_deg'] < 89.9 else "tork eğimi sınırlamıyor (çekiş sınırlar)"),
                f"tekerlek torku ≤ {s['wheel_torque_max']:.2f} N·m  dişli {s['gear_ratio']:.1f}:1 η {s['gear_eff']:.2f}",
                f"batarya {s['battery_wh']:.0f} Wh, akım ≤ {s['battery_max_current']:.1f} A   sabit yük {s['power_static_W']:.1f} W",
                "kısıtlar: " + ("sağlanıyor" if s["feasible"] else ", ".join(k for k, v in s["violations"].items() if v > 0))]
        for r_ in rows:
            self._text(x, y, r_, font=self.small, col=t.TEXT if "kısıt" not in r_ or s["feasible"] else t.WARN)
            y += 15
        y += 8
        self._text(x, y, f"tasarımlar ({len(self.designs)}): ←/→ seç", t.TEXT_DIM, self.small)
        y += 16
        for i, dz in enumerate(self.designs[:18]):
            F = dz.meta.get("F")
            extra = "" if F is None else f"  f=({F[0]:.2f}, {F[1]:.2f}, {F[2]:.2f}) başarı {dz.meta.get('n_success', '?')}"
            self._text(x, y, ("▶ " if i == self.sel else "  ") + dz.label + extra, t.ACCENT if i == self.sel else t.TEXT_DIM, self.small)
            y += 14

    def panel_pareto(self, rect):
        pg, t = self.pg, self.theme
        from aether.morpho.pareto import pareto_indices
        x, y = self._header(rect, "2 · Pareto — süre/t_max ↔ log10 J/m (eğitim)")
        arch = [a for a in self.data.get("archive", []) if a.get("cost", 0) > 0 and a.get("cv", 1) <= 0]
        plot = pg.Rect(x + 30, y + 10, rect.w - 80, rect.h - 140)
        pg.draw.rect(self.screen, t.GRID, plot, 1)
        self.pareto_pts = []
        if not arch:
            self._text(x, y + 30, "arşiv yok (bir koşu JSON'u ile aç: --run)", t.TEXT_DIM)
            return
        F = np.array([a["F"] for a in arch])
        xs, ys = F[:, 1], F[:, 2]
        x0, x1 = 0.0, 1.0
        y0, y1 = float(np.percentile(ys, 1)) - 0.05, float(np.percentile(ys, 99)) + 0.05
        nd = set(pareto_indices(F).tolist())
        sel_id = self.designs[self.sel].meta.get("id")
        for i, a in enumerate(arch):
            px = plot.x + int((xs[i] - x0) / (x1 - x0) * plot.w)
            py = plot.bottom - int((min(max(ys[i], y0), y1) - y0) / (y1 - y0) * plot.h)
            ns = a.get("ns", 0)
            col = t.energy_color(ns / 3.0)
            pg.draw.circle(self.screen, col, (px, py), 4 if i in nd else 2)
            if a["id"] == sel_id:
                pg.draw.circle(self.screen, t.SELECT, (px, py), 8, 2)
            self.pareto_pts.append((px, py, i))
        self._text(plot.x, plot.bottom + 6, "süre / t_max →   (renk: eğitim başarısı 0–3; büyük nokta: Pareto cephesi f1–f3)", t.TEXT_DIM, self.small)
        self._text(plot.x, plot.y - 18, f"log10 J/m [{y0:.2f}, {y1:.2f}] ↑   {len(arch)} uygulanabilir aday, {len(nd)} cephede", t.TEXT_DIM, self.small)

    def panel_lineage(self, rect):
        pg, t = self.pg, self.theme
        x, y = self._header(rect, "3 · Soy ağacı ve ebeveyn–yavru farkı")
        lin = self.data.get("lineage", {})
        me = self.designs[self.sel].meta.get("id")
        if me is None or str(me) not in lin:
            self._text(x, y, "soy kaydı yok (referans tasarım ya da --run verilmedi)", t.TEXT_DIM)
            return
        # atalar: kuşak kuşak (en çok 8)
        layers = [[int(me)]]
        seen = {int(me)}
        for _ in range(8):
            nxt = []
            for i in layers[-1]:
                for p in lin.get(str(i), {}).get("parents", []):
                    if p not in seen:
                        seen.add(p)
                        nxt.append(p)
            if not nxt:
                break
            layers.append(nxt[:7])  # kuşak başına en çok 7 ata (okunabilirlik)
        area = pg.Rect(x, y, rect.w - 40, 260)
        pos = {}
        for li, layer in enumerate(layers):
            for k, i in enumerate(layer):
                px = area.x + int((k + 0.5) / len(layer) * area.w)
                py = area.y + 12 + li * (area.h - 24) // max(1, len(layers) - 1 if len(layers) > 1 else 1)
                pos[i] = (px, py)
        for i, (px, py) in pos.items():
            for p in lin.get(str(i), {}).get("parents", []):
                if p in pos:
                    pg.draw.line(self.screen, t.GRID, (px, py), pos[p], 1)
        for i, (px, py) in pos.items():
            op = lin.get(str(i), {}).get("op", "")
            col = t.ACCENT if i == int(me) else (t.GOOD if op.startswith("sbx") else t.SERIES_ENERGY if op == "mut" else t.TEXT_DIM)
            pg.draw.circle(self.screen, col, (px, py), 5)
            lay = next(len(L) for L in layers if i in L)
            lab = f"{i} g{lin.get(str(i), {}).get('generation', '?')}" if lay <= 4 else f"{i}"
            self._text(px + 6, py - 6, lab, t.TEXT_DIM, self.small)
        self._text(area.x, area.bottom - 2, "mavi: seçili · yeşil: çaprazlama · turuncu: mutasyon · kuşak başına ≤ 7 ata",
                   t.TEXT_DIM, self.small)
        # ebeveyn–yavru farkı
        y = area.bottom + 12
        parents = lin.get(str(me), {}).get("parents", [])
        arch = {a["id"]: a for a in self.data.get("archive", [])}
        if parents and parents[0] in arch:
            from aether.morpho.genome import GENES, decode
            cg, pgs = decode(self.designs[self.sel].body), decode(np.array(arch[parents[0]]["b"]))
            self._text(x, y, f"yavru #{me} − ebeveyn #{parents[0]} (değişen genler):", t.TEXT, self.small)
            y += 16
            for gene in GENES:
                a, b = cg[gene.name], pgs[gene.name]
                if (gene.scale == "int" and a != b) or (gene.scale != "int" and abs(a - b) > 1e-4 * (gene.hi - gene.lo)):
                    self._text(x, y, f"  {gene.name:16s} {b:9.4g} → {a:9.4g} {gene.unit}", t.TEXT_DIM, self.small)
                    y += 14
        else:
            self._text(x, y, "ebeveyn arşivde yok (ilk nesil)", t.TEXT_DIM, self.small)

    def panel_compare(self, rect):
        t = self.theme
        from aether.morpho.body import build_robot
        from aether.morpho.genome import GENES, decode
        x, y = self._header(rect, "4 · Yan yana karşılaştırma (P: ebeveyn, C: listeden ikinci)")
        if self.cmp is None:
            self._text(x, y, "C ile ikinci tasarımı seç (iki bölüm aynı parkurda koşar)", t.TEXT_DIM)
            return
        a, b = self.designs[self.sel], self.designs[self.cmp]
        ga, gb = decode(a.body), decode(b.body)
        self._text(x, y, f"{'gen':16s} {a.label[:14]:>14s} {b.label[:14]:>14s}", t.TEXT, self.small)
        y += 16
        for gene in GENES:
            va, vb = ga[gene.name], gb[gene.name]
            diff = (va != vb) if gene.scale == "int" else abs(va - vb) > 1e-4 * (gene.hi - gene.lo)
            self._text(x, y, f"{gene.name:16s} {va:14.4g} {vb:14.4g}", t.ACCENT if diff else t.TEXT_DIM, self.small)
            y += 14
        ra, rbb = build_robot(a.body), build_robot(b.body)
        y += 6
        for lab, fa, fb in (("kütle (kg)", ra.mass, rbb.mass), ("maliyet (€)", ra.cost, rbb.cost),
                            ("en büyük hız", ra.top_speed_flat(), rbb.top_speed_flat())):
            self._text(x, y, f"{lab:16s} {fa:14.4g} {fb:14.4g}", t.TEXT, self.small)
            y += 14
        for lab, ep in (("A", self.ep), ("B", self.ep2)):
            if ep is not None:
                self._text(x, y, f"{lab}: t={ep.t:5.1f}s  E={ep.E_batt:7.0f} J  {'HEDEF' if ep.success else 'devrildi' if ep.tipped else ''}",
                           t.TEXT, self.small)
                y += 14

    def panel_records(self, rect):
        t = self.theme
        x, y = self._header(rect, "5 · Kayıtlı bölümler (S kaydeder; ↑/↓ seç, ENTER oynat, ,/. kare)")
        if self.replay is not None:
            self._text(x, y, f"oynatılıyor: kare {self.replay_i + 1}/{len(self.replay['qpos'])}", t.ACCENT)
            y += 18
        for i, p in enumerate(self.recordings[-25:]):
            self._text(x, y, ("▶ " if i == getattr(self, "rec_sel", 0) else "  ") + p.name, t.TEXT_DIM, self.small)
            y += 14

    # ------------------------------------------------------------ kayıt
    def save_replay(self) -> Path:
        out = Path("runs/studio")
        out.mkdir(parents=True, exist_ok=True)
        p = out / f"replay_{time.strftime('%Y%m%d_%H%M%S')}_{self.env}_{self.course_i}.npz"
        tr = self.ep.trace
        d = self.designs[self.sel]
        meta = {"env": self.env, "course": self.ep.course.to_dict(), "arm": d.arm, "label": d.label, "manual": self.manual}
        np.savez_compressed(p, qpos=np.array(tr["qpos"]), u=np.array(tr["u"]), t=np.array(tr["t"]), E=np.array(tr["E"]),
                            body=d.body, brain=np.zeros(0) if d.brain is None else d.brain, meta=json.dumps(meta, ensure_ascii=False))
        self.recordings.append(p)
        return p

    def load_replay(self, path):
        z = np.load(path, allow_pickle=False)
        meta = json.loads(str(z["meta"]))
        brain = z["brain"] if z["brain"].size else None
        self.designs = [Design(z["body"], brain, meta["arm"], meta.get("label", "kayıt"))] + self.designs
        self.sel = 0
        self.env = meta["env"]
        from aether.morpho.worlds import Course
        self.ep, self.robot = self._episode(self.designs[0])
        c = Course.from_dict(meta["course"])
        from aether.morpho.sim import Episode, SimSettings
        from aether.morpho.optim import make_controller
        self.ep = Episode(self.robot, make_controller(meta["arm"], self.robot, brain), c, settings=SimSettings(record=True, stuck_stop=False))
        self.replay = {"qpos": z["qpos"], "t": z["t"]}
        self.replay_i = 0
        self.paused = True

    # ------------------------------------------------------------ olaylar
    def handle(self, e) -> bool:
        pg = self.pg
        if e.type == pg.QUIT:
            return False
        if e.type == pg.KEYDOWN:
            k = e.key
            if k == pg.K_ESCAPE:
                return False
            if k == pg.K_SPACE:
                self.paused = not self.paused
            elif k == pg.K_r:
                self.reset()
            elif k in (pg.K_n, pg.K_b):
                self.course_i += 1 if k == pg.K_n else -1
                self.reset()
            elif k == pg.K_e:
                self.env = ENV_CYCLE[(ENV_CYCLE.index(self.env) + 1) % len(ENV_CYCLE)] if self.env in ENV_CYCLE else "A"
                self.reset()
            elif k == pg.K_m:
                self.manual = not self.manual
            elif pg.K_1 <= k <= pg.K_5:
                self.panel = k - pg.K_0
            elif k == pg.K_RIGHT and not self.manual:
                self.sel = (self.sel + 1) % len(self.designs)
                self.reset()
            elif k == pg.K_LEFT and not self.manual:
                self.sel = (self.sel - 1) % len(self.designs)
                self.reset()
            elif k == pg.K_c:
                self.cmp = None if self.cmp is not None else (self.sel + 1) % len(self.designs)
                self.reset()
            elif k == pg.K_p:
                self._compare_parent()
            elif k == pg.K_s:
                self.events.append((self.ep.t, f"kaydedildi: {self.save_replay().name}"))
            elif k == pg.K_l:
                self.show_rays = not self.show_rays
            elif k == pg.K_k:
                self.show_contacts = not self.show_contacts
            elif k == pg.K_g:
                self.show_com = not self.show_com
            elif k in (pg.K_PLUS, pg.K_EQUALS, pg.K_KP_PLUS):
                self.speed = min(8.0, self.speed * 2)
            elif k in (pg.K_MINUS, pg.K_KP_MINUS):
                self.speed = max(0.25, self.speed / 2)
            elif k == pg.K_RETURN and self.panel == 5 and self.recordings:
                self.load_replay(self.recordings[-25:][getattr(self, "rec_sel", 0)])
            elif k == pg.K_DOWN and self.panel == 5:
                self.rec_sel = min(getattr(self, "rec_sel", 0) + 1, len(self.recordings[-25:]) - 1)
            elif k == pg.K_UP and self.panel == 5:
                self.rec_sel = max(getattr(self, "rec_sel", 0) - 1, 0)
            elif k == pg.K_PERIOD and self.replay is not None:
                self.replay_i = min(self.replay_i + 5, len(self.replay["qpos"]) - 1)
            elif k == pg.K_COMMA and self.replay is not None:
                self.replay_i = max(self.replay_i - 5, 0)
        if e.type == pg.MOUSEBUTTONDOWN:
            if e.button == 1 and e.pos[0] < self.view_w and e.pos[1] < self.view_h:
                self.drag = e.pos
            elif e.button == 1 and self.panel == 2:
                self._pick_pareto(e.pos)
            elif e.button in (4, 5):
                self.cam_dist *= 0.9 if e.button == 4 else 1.1
        if e.type == pg.MOUSEBUTTONUP and e.button == 1:
            self.drag = None
        if e.type == pg.MOUSEMOTION and self.drag:
            dx, dy = e.pos[0] - self.drag[0], e.pos[1] - self.drag[1]
            self.cam_az -= dx * 0.4
            self.cam_el = float(np.clip(self.cam_el - dy * 0.3, -89, -2))
            self.drag = e.pos
        return True

    def _compare_parent(self):
        me = self.designs[self.sel].meta
        arch = {a["id"]: a for a in self.data.get("archive", [])}
        ps = (me or {}).get("parents") or []
        if ps and ps[0] in arch:
            a = arch[ps[0]]
            self.designs.append(Design(np.array(a["b"]), None, "body" if self.designs[self.sel].arm == "body" else self.designs[self.sel].arm,
                                       f"ebeveyn #{ps[0]}", {"id": a["id"], "parents": a["p"], "F": a["F"], "n_success": a["ns"]}))
            if self.designs[-1].arm in ("brain", "coevo", "random"):  # ebeveynin beyni arşivde yok: gövde klasik kontrolcüyle
                self.designs[-1].arm = "ref"
                self.designs[-1].label += " (gövde; klasik kontrolcü)"
            self.cmp = len(self.designs) - 1
            self.panel = 4
            self.reset()

    def _pick_pareto(self, pos):
        if not self.pareto_pts:
            return
        d2 = [(px - pos[0]) ** 2 + (py - pos[1]) ** 2 for px, py, _ in self.pareto_pts]
        k = int(np.argmin(d2))
        if d2[k] > 100:
            return
        a = self.data["archive"][[i for i, aa in enumerate(self.data["archive"]) if aa.get("cost", 0) > 0 and aa.get("cv", 1) <= 0][self.pareto_pts[k][2]]]
        match = [i for i, dz in enumerate(self.designs) if dz.meta.get("id") == a["id"]]
        if match:
            self.sel = match[0]
        else:
            arm = self.data.get("arm", "body")
            lab = f"#{a['id']} (arşiv)"
            if arm in ("brain", "coevo", "random", "coevo_classic"):
                arm, lab = "ref", lab + " gövde; klasik kontrolcü"
            self.designs.append(Design(np.array(a["b"]), None, arm, lab, {"id": a["id"], "parents": a["p"], "F": a["F"], "n_success": a["ns"]}))
            self.sel = len(self.designs) - 1
        self.reset()

    def update_manual(self):
        pg = self.pg
        k = pg.key.get_pressed()
        fwd = (k[pg.K_UP] - k[pg.K_DOWN]) * 0.8
        turn = (k[pg.K_LEFT] - k[pg.K_RIGHT]) * 0.6
        self.manual_u = np.clip(np.array([fwd - turn, fwd + turn]), -1, 1)

    def frame(self, dt_wall: float = 1 / 30):
        if self.manual:
            self.update_manual()
        if self.replay is not None:
            if not self.paused:
                self.replay_i = min(self.replay_i + max(1, round(self.speed * dt_wall / 0.02)), len(self.replay["qpos"]) - 1)
        elif not self.paused:
            self.step(max(1, round(self.speed * dt_wall / 0.02)))
        self.draw()

    def loop(self):
        pg = self.pg
        clock = pg.time.Clock()
        running = True
        while running:
            for e in pg.event.get():
                running = self.handle(e) and running
            self.frame(1 / 30)
            pg.display.flip()
            clock.tick(30)
        pg.quit()


def _add_sphere(scn, pos, r, rgba):
    import mujoco
    if scn.ngeom >= scn.maxgeom:
        return
    g = scn.geoms[scn.ngeom]
    mujoco.mjv_initGeom(g, mujoco.mjtGeom.mjGEOM_SPHERE, np.array([r, r, r]), np.asarray(pos, float), np.eye(3).ravel(),
                        np.asarray(rgba, np.float32))
    scn.ngeom += 1


def _add_line(scn, a, b, rgba, width: float = 2.0):
    import mujoco
    if scn.ngeom >= scn.maxgeom:
        return
    g = scn.geoms[scn.ngeom]
    mujoco.mjv_initGeom(g, mujoco.mjtGeom.mjGEOM_LINE, np.zeros(3), np.zeros(3), np.eye(3).ravel(), np.asarray(rgba, np.float32))
    mujoco.mjv_connector(g, mujoco.mjtGeom.mjGEOM_LINE, width, np.asarray(a, float), np.asarray(b, float))
    scn.ngeom += 1


def main(argv=None):
    ap = argparse.ArgumentParser(prog="aether studio", description="V0.5 Morphogenesis Studio")
    ap.add_argument("--run", help="koşu sonucu JSON (results/v0.5/main/runs/…)")
    ap.add_argument("--design", help="dışa aktarılmış genome.json")
    ap.add_argument("--replay", help="kayıtlı bölüm (.npz)")
    ap.add_argument("--env", default=None, help="ortam: A, B, C10, C20, C30, D")
    a = ap.parse_args(argv)
    designs, data = [], {}
    env = a.env or "A"
    if a.run:
        designs, data = load_run(a.run)
        env = a.env or data.get("env", "A")
    if a.design:
        g = json.loads(Path(a.design).read_text())
        designs.insert(0, Design(np.array(g["body_genes"]), None if g.get("brain") is None else np.array(g["brain"]),
                                 g.get("meta", {}).get("arm", "ref"), f"dosya #{g['id']}", {"id": g["id"], "parents": g["parents"]}))
    designs += reference_designs()
    os.environ.setdefault("MUJOCO_GL", "glfw")
    Studio(designs, data, env, replay=a.replay).loop()


if __name__ == "__main__":
    main()
