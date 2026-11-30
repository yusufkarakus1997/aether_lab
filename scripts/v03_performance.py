"""V0.3 performans ölçümleri (makine boştayken koş).

1. Adım süresi ~ popülasyon büyüklüğü (üreme kapalı, sabit N)
2. Uzun koşuda bellek büyümesi (tracemalloc) ve kayıt defteri boyutu
3. Checkpoint boyutu, kaydetme/yükleme süresi

    .venv/bin/python scripts/v03_performance.py
"""

import json
import sys
import tempfile
import time
import tracemalloc
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from aether.brain import BrainSpec  # noqa: E402
from aether.config import SimConfig  # noqa: E402
from aether.ecosystem import EcoConfig, EvoWorld, load_checkpoint, save_checkpoint  # noqa: E402
from aether.genome import FounderSpec  # noqa: E402
from aether.world import World  # noqa: E402

S2 = str(ROOT / "models/neural_v02_s2.npz")


def ms_per_step(w, steps=1500, warm=100):
    w.run(warm, stop_on_extinction=False)
    t0 = time.perf_counter()
    w.run(steps, stop_on_extinction=False)
    return 1000 * (time.perf_counter() - t0) / steps


if __name__ == "__main__":
    out = {"step_time_ms": {}, "memory": [], "checkpoint": {}}
    out["step_time_ms"]["V0.2 World neural N=30"] = ms_per_step(World(SimConfig(seed=1), brain=BrainSpec("neural", weights=S2).factory()))
    for n in (30, 60, 120, 240):
        cfg = SimConfig(seed=1, food_init=min(120, 2 * n), food_max=max(120, 2 * n))
        w = EvoWorld(cfg, EcoConfig(capacity=n, reproduction=False), (FounderSpec("neural", n, S2),))
        out["step_time_ms"][f"EvoWorld N={n} (üreme yok)"] = ms_per_step(w)
    for k, v in out["step_time_ms"].items():
        print(f"{k:32s} {v:6.3f} ms/adım")

    w = EvoWorld(SimConfig(seed=31_005), EcoConfig(), (FounderSpec("neural", 30, S2),))
    tracemalloc.start()
    base = tracemalloc.get_traced_memory()[0]
    t0 = time.perf_counter()
    for i in range(1, 13):  # 12 × 600 s = 7200 s
        w.run(18_000, stop_on_extinction=False)
        cur = tracemalloc.get_traced_memory()[0]
        row = {"sim_s": w.time, "wall_s": time.perf_counter() - t0, "mem_mb": (cur - base) / 1e6,
               "individuals": len(w.registry), "pop": int(w.population.alive.sum())}
        out["memory"].append(row)
        print(f"t={row['sim_s']:6.0f}s  duvar {row['wall_s']:6.1f}s  bellek +{row['mem_mb']:6.2f} MB  birey {row['individuals']:5d}  pop {row['pop']}")
    tracemalloc.stop()
    m0, m1 = out["memory"][0], out["memory"][-1]
    out["memory_per_1000_individuals_mb"] = 1000 * (m1["mem_mb"] - m0["mem_mb"]) / max(1, m1["individuals"] - m0["individuals"])
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "cp.pkl"
        t = time.perf_counter()
        save_checkpoint(w, p)
        ts = time.perf_counter() - t
        t = time.perf_counter()
        load_checkpoint(p)
        tl = time.perf_counter() - t
        out["checkpoint"] = {"size_mb": p.stat().st_size / 1e6, "save_s": ts, "load_s": tl, "sim_s": w.time,
                             "individuals": len(w.registry)}
    print(f"checkpoint: {out['checkpoint']['size_mb']:.2f} MB, kaydet {ts:.2f} s, yükle {tl:.2f} s; "
          f"1000 birey başına bellek ≈ {out['memory_per_1000_individuals_mb']:.2f} MB")
    (ROOT / "results/v0.3/performance.json").write_text(json.dumps(out, indent=1))
