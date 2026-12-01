"""V0.4 performans ölçümleri (makine BOŞTAYKEN koş; ana deneylerden önce koşuldu).

1. Headless adım süresi: N = 30, 120, 240, 1000 × {V0.3 EvoWorld, V0.4 tam (RNN + iletişim + paylaşım)}
   × {brute, kdtree}. Üreme kapalı (sabit N); dünya aynı, besin N ile ölçeklenir.
2. Arayüz açıkken kare süresi (SDL dummy sürücü): simülasyon adımı + çizim, brain ve medeniyet görünümü.
3. Uzun koşuda bellek (tracemalloc) ve checkpoint boyutu/süresi (tam V0.4, 3600 s).

V0.3 karşılaştırma noktaları: N = 30 → 0,52 ms/adım, N = 240 → 13,1 ms/adım (results/v0.3/performance.json).

    .venv/bin/python scripts/v04_performance.py
"""

import json
import os
import sys
import tempfile
import time
import tracemalloc
from dataclasses import replace
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

from aether.brain.social import SocialLayout  # noqa: E402
from aether.civilization import CivConfig, CivWorld  # noqa: E402
from aether.config import SimConfig  # noqa: E402
from aether.ecosystem import EcoConfig, load_checkpoint, save_checkpoint  # noqa: E402
from aether.experiments.civ_batch import FULL  # noqa: E402
from aether.experiments.evo_batch import S2  # noqa: E402
from aether.genome import FounderSpec, GenomeLayout  # noqa: E402


def make(n: int, kind: str, method: str, seed: int = 1) -> CivWorld:
    cfg = SimConfig(seed=seed, food_init=2 * n, food_max=max(120, 4 * n), food_spawn_rate=2.5 * n / 30,
                    neighbor_search=method)
    eco = EcoConfig(capacity=n, reproduction=False)
    f = (FounderSpec("neural", n, S2),)
    if kind == "v03":
        return CivWorld(cfg, eco, f, GenomeLayout(), CivConfig())
    return CivWorld(cfg, eco, f, SocialLayout(arch="rnn"), FULL)


def ms_per_step(w, steps: int, warm: int = 30) -> float:
    w.run(warm, stop_on_extinction=False)
    t0 = time.perf_counter()
    w.run(steps, stop_on_extinction=False)
    return 1000 * (time.perf_counter() - t0) / steps


def ui_frame_ms(n: int, mode: str, frames: int = 40) -> dict:
    import pygame

    from aether.app import App
    from aether.experiments.civ_batch import CivCondition

    cond = CivCondition("perf", replace(FULL, mode="sandbox"), EcoConfig(capacity=n, reproduction=False),
                        (FounderSpec("neural", n, S2),), SocialLayout(arch="rnn"),
                        sim=(("food_init", 2 * n), ("food_max", max(120, 4 * n)), ("food_spawn_rate", 2.5 * n / 30),
                             ("neighbor_search", "kdtree" if n >= 240 else "brute")))
    app = App(SimConfig(seed=1), evo=cond)
    app.world.run(300, stop_on_extinction=False)
    app.ui.inspector_mode = mode
    app.select_next()
    app.renderer.civ_state.update(app.world)
    t_sim = t_draw = 0.0
    for _ in range(frames):
        t0 = time.perf_counter()
        app.world.step()
        t1 = time.perf_counter()
        app.render()
        t_sim += t1 - t0
        t_draw += time.perf_counter() - t1
    pygame.quit()
    return {"step_ms": 1000 * t_sim / frames, "draw_ms": 1000 * t_draw / frames}


if __name__ == "__main__":
    out = {"headless_ms_per_step": {}, "ui_ms_per_frame": {}, "memory": [], "checkpoint": {},
           "v03_reference": {"N30": 0.519, "N240": 13.099}}
    for n in (30, 120, 240, 1000):
        steps = {30: 1500, 120: 600, 240: 300, 1000: 60}[n]
        for kind in ("v03", "v04"):
            for method in ("brute", "kdtree"):
                ms = ms_per_step(make(n, kind, method), steps)
                out["headless_ms_per_step"][f"{kind} N={n} {method}"] = ms
                print(f"{kind} N={n:5d} {method:6s} {ms:8.3f} ms/adım", flush=True)
    for n in (30, 120, 240, 1000):
        for mode in ("brain", "civ"):
            r = ui_frame_ms(n, mode, frames={30: 60, 120: 40, 240: 30, 1000: 10}[n])
            out["ui_ms_per_frame"][f"N={n} {mode}"] = r
            print(f"arayüz N={n:5d} {mode:5s} adım {r['step_ms']:7.2f} ms  çizim {r['draw_ms']:7.2f} ms", flush=True)
    w = CivWorld(SimConfig(seed=33_005), EcoConfig(), (FounderSpec("neural", 30, S2),), SocialLayout(arch="rnn"), FULL)
    tracemalloc.start()
    base = tracemalloc.get_traced_memory()[0]
    t0 = time.perf_counter()
    for _ in range(6):  # 6 × 600 s = 3600 s
        w.run(18_000, stop_on_extinction=False)
        cur = tracemalloc.get_traced_memory()[0]
        row = {"sim_s": w.time, "wall_s": time.perf_counter() - t0, "mem_mb": (cur - base) / 1e6,
               "individuals": len(w.registry), "pop": int(w.population.alive.sum())}
        out["memory"].append(row)
        print(f"t={row['sim_s']:6.0f}s  duvar {row['wall_s']:6.1f}s  bellek +{row['mem_mb']:6.2f} MB  birey {row['individuals']:5d}", flush=True)
    tracemalloc.stop()
    m0, m1 = out["memory"][0], out["memory"][-1]
    out["memory_per_1000_individuals_mb"] = 1000 * (m1["mem_mb"] - m0["mem_mb"]) / max(1, m1["individuals"] - m0["individuals"])
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "cp.pkl"
        t = time.perf_counter()
        save_checkpoint(w, p)
        ts = time.perf_counter() - t
        t = time.perf_counter()
        c = load_checkpoint(p)
        tl = time.perf_counter() - t
        assert np.array_equal(c.brain.h, w.brain.h)
        out["checkpoint"] = {"size_mb": p.stat().st_size / 1e6, "save_s": ts, "load_s": tl, "sim_s": w.time,
                             "individuals": len(w.registry)}
    print(f"checkpoint {out['checkpoint']['size_mb']:.2f} MB, kaydet {ts:.2f} s, yükle {tl:.2f} s; "
          f"1000 birey başına ≈ {out['memory_per_1000_individuals_mb']:.2f} MB")
    (ROOT / "results/v0.4").mkdir(parents=True, exist_ok=True)
    (ROOT / "results/v0.4/performance.json").write_text(json.dumps(out, indent=1))
