"""V0.5 performans ölçümleri: CPU (bölüm, ölçekleme, bellek) ve GPU (MuJoCo Warp, RTX 4060).

Makine BOŞKEN koşulmalı. Çıktı: results/v0.5/performance.json

    .venv/bin/python scripts/v05_performance.py            # CPU + GPU
    .venv/bin/python scripts/v05_performance.py --no-gpu
    .venv/bin/python scripts/v05_performance.py --gpu-only   # yalnız GPU bölümünü yenile

GPU bölümü isteğe bağlı bağımlılıklar ister (requirements-gpu.txt: mujoco-warp, warp-lang).
"""

from __future__ import annotations

import argparse
import json
import os
import resource
import sys
import time
from multiprocessing import get_context
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from aether.morpho.body import build_robot  # noqa: E402
from aether.morpho.control import ClassicController, NeuralController  # noqa: E402
from aether.morpho.genome import REFERENCES, encode  # noqa: E402
from aether.morpho.mjcf import compile_scene  # noqa: E402
from aether.morpho.sim import Episode, SimSettings  # noqa: E402
from aether.morpho.validation import flat  # noqa: E402
from aether.morpho.worlds import ENVIRONMENTS  # noqa: E402

REF = encode(REFERENCES["conventional"])


def raw_step_us(n=5000) -> float:
    import mujoco
    rb = build_robot(REF)
    m = compile_scene(rb, flat())
    d = mujoco.MjData(m)
    d.ctrl[:4] = (1, 0.6, 1, 0.6)
    for _ in range(200):
        mujoco.mj_step(m, d)
    t = time.perf_counter()
    for _ in range(n):
        mujoco.mj_step(m, d)
    return (time.perf_counter() - t) / n * 1e6


def episode_profile() -> dict:
    """Bir bölümün süre dağılımı: derleme, fizik (mj_step), Python (kontrol, gözlem, ölçüt)."""
    import mujoco
    rb = build_robot(REF)
    out = {}
    for env in ("A", "B", "C20", "D"):
        c = ENVIRONMENTS[env].evaluation(20)[0]
        t0 = time.perf_counter()
        m = compile_scene(rb, c)
        t_comp = time.perf_counter() - t0
        ep = Episode(rb, ClassicController(rb.genes["sensor_fov"]), c, model=m)
        step = mujoco.mj_step
        acc = [0.0]

        def timed(mm, dd, _s=step, _a=acc):
            t = time.perf_counter()
            _s(mm, dd)
            _a[0] += time.perf_counter() - t

        mujoco.mj_step = timed
        try:
            t0 = time.perf_counter()
            r = ep.run()
            tot = time.perf_counter() - t0
        finally:
            mujoco.mj_step = step
        out[env] = {"compile_ms": t_comp * 1e3, "episode_s": tot, "sim_s": r["t_end"], "realtime_x": r["t_end"] / tot,
                    "physics_frac": acc[0] / tot, "steps": ep.k, "us_per_physics_step_total": tot / ep.k * 1e6}
    return out


def _episodes_task(args):
    n, seed = args
    rb = build_robot(REF)
    rng = np.random.default_rng(seed)
    cs = ENVIRONMENTS["A"].evaluation(20)
    t = time.perf_counter()
    sim = 0.0
    for i in range(n):
        ctl = NeuralController(NeuralController.init_params(rng)) if i % 2 else ClassicController(rb.genes["sensor_fov"])
        sim += Episode(rb, ctl, cs[i % 20]).run()["t_end"]
    cpu = time.process_time()
    return time.perf_counter() - t, sim, cpu, resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024


def scaling(workers=(1, 2, 4, 8, 14), n_per=24) -> dict:
    out = {}
    for w in workers:
        t0 = time.perf_counter()
        with get_context("spawn").Pool(w) as pool:
            res = pool.map(_episodes_task, [(n_per, s) for s in range(w)])
        wall = time.perf_counter() - t0
        sim = sum(r[1] for r in res)
        out[w] = {"wall_s": wall, "episodes": w * n_per, "episodes_per_s": w * n_per / wall, "sim_s_per_wall_s": sim / wall,
                  "worker_rss_mb": float(np.mean([r[3] for r in res]))}
        print(f"  {w:2d} işçi: {out[w]['episodes_per_s']:.1f} bölüm/s, {out[w]['sim_s_per_wall_s']:.0f} sim-s/s, "
              f"işçi bellek {out[w]['worker_rss_mb']:.0f} MB")
    return out


def gpu_bench(worlds=(1, 64, 128, 256), steps=500) -> dict:
    try:
        import mujoco
        import mujoco_warp as mjw
        import warp as wp
    except ImportError as e:
        return {"error": f"GPU bağımlılıkları yok: {e}"}
    wp.config.quiet = True
    rb = build_robot(REF)
    m = compile_scene(rb, flat())
    d = mujoco.MjData(m)
    d.ctrl[:4] = (1, 0.6, 1, 0.6)
    mujoco.mj_forward(m, d)
    dc = mujoco.MjData(m)
    dc.ctrl[:4] = d.ctrl[:4]
    for _ in range(steps):
        mujoco.mj_step(m, dc)
    out = {"warp": wp.__version__, "device": str(wp.get_device()), "steps": steps, "worlds": {}}
    mw = mjw.put_model(m)
    # Tampon boyutları ilk GPU denemesindeki (çalışan) değerler; 10/24 ile 1 dünyada CUDA graph
    # oluşturulamadı (Ek B). Zamanlama graph ile; CPU sapması ve determinizm graph'sız iki koşuyla.
    size = lambda nw: dict(nworld=nw, nconmax=16 * nw, njmax=64 * nw)  # noqa: E731
    for nw in worlds:
        try:
            dw = mjw.put_data(m, d, **size(nw))
            mjw.step(mw, dw)
            wp.synchronize()
            with wp.ScopedCapture() as cap:
                mjw.step(mw, dw)
            t = time.perf_counter()
            for _ in range(steps):
                wp.capture_launch(cap.graph)
            wp.synchronize()
            el = time.perf_counter() - t
            runs = []
            for _ in range(2):  # aynı girdiyle iki graph'sız koşu: CPU sapması + GPU determinizmi
                dr = mjw.put_data(m, d, **size(nw))
                for _ in range(steps):
                    mjw.step(mw, dr)
                wp.synchronize()
                runs.append(dr.qpos.numpy())
            q = runs[0]
            out["worlds"][nw] = {"us_per_batch_step": el / steps * 1e6, "world_steps_per_s": nw * steps / el,
                                 "pos_diff_vs_cpu_m": float(np.linalg.norm(q[0, :3] - dc.qpos[:3])),
                                 "repeat_bitwise_equal": bool(np.array_equal(runs[0], runs[1]))}
            print(f"  GPU {nw:5d} dünya: {el / steps * 1e6:.0f} µs/toplu adım, {nw * steps / el / 1e3:.0f} bin "
                  f"dünya-adım/s, CPU'dan sapma {out['worlds'][nw]['pos_diff_vs_cpu_m'] * 1000:.1f} mm, "
                  f"tekrar eşit {out['worlds'][nw]['repeat_bitwise_equal']}")
        except Exception as e:  # noqa: BLE001
            out["worlds"][nw] = {"error": repr(e)[:200]}
            print(f"  GPU {nw}: {repr(e)[:120]}")
    return out


def nn_inference() -> dict:
    th = NeuralController.init_params(np.random.default_rng(0))
    nn = NeuralController(th)
    x = np.random.default_rng(1).standard_normal(14)
    t = time.perf_counter()
    for _ in range(20000):
        nn(x)
    cpu_us = (time.perf_counter() - t) / 20000 * 1e6
    out = {"numpy_single_us": cpu_us}
    try:
        import torch
        if torch.cuda.is_available():
            W1, W2 = torch.tensor(nn.W1, device="cuda"), torch.tensor(nn.W2, device="cuda")
            for b in (1, 32, 4096):
                X = torch.randn(b, 14, device="cuda", dtype=torch.float64)
                torch.cuda.synchronize()
                t = time.perf_counter()
                for _ in range(2000):
                    torch.tanh(torch.tanh(X @ W1.T) @ W2.T)
                torch.cuda.synchronize()
                out[f"torch_cuda_batch{b}_us"] = (time.perf_counter() - t) / 2000 * 1e6
    except Exception as e:  # noqa: BLE001
        out["torch_error"] = repr(e)[:200]
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-gpu", action="store_true")
    ap.add_argument("--gpu-only", action="store_true", help="yalnız GPU bölümünü yeniden ölç, --out içine yaz")
    ap.add_argument("--out", default="results/v0.5/performance.json")
    a = ap.parse_args(argv)
    if a.gpu_only:
        p = Path(a.out)
        res = json.loads(p.read_text()) if p.exists() else {}
        print("[perf] GPU (MuJoCo Warp), yalnız")
        res["gpu"] = gpu_bench()
        res["gpu"]["load_avg"] = os.getloadavg()
        p.write_text(json.dumps(res, indent=1, default=str))
        print("→", p)
        return
    res = {"cpu_count": os.cpu_count(), "load_avg_start": os.getloadavg()}
    print("[perf] ham mj_step")
    res["raw_mj_step_us"] = raw_step_us()
    print(f"  {res['raw_mj_step_us']:.1f} µs/adım")
    print("[perf] bölüm profili")
    res["episode_profile"] = episode_profile()
    for k, v in res["episode_profile"].items():
        print(f"  {k}: {v['realtime_x']:.0f}× gerçek zaman, fizik payı %{100 * v['physics_frac']:.0f}, derleme {v['compile_ms']:.1f} ms")
    print("[perf] NN çıkarımı")
    res["nn_inference"] = nn_inference()
    print(" ", {k: round(v, 1) for k, v in res["nn_inference"].items() if isinstance(v, float)})
    print("[perf] CPU ölçekleme")
    res["scaling"] = scaling()
    if not a.no_gpu:
        print("[perf] GPU (MuJoCo Warp)")
        res["gpu"] = gpu_bench()
    res["load_avg_end"] = os.getloadavg()
    p = Path(a.out)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(res, indent=1, default=str))
    print("→", p)


if __name__ == "__main__":
    main()
