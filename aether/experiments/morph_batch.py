"""V0.5 Morphogenesis deneyleri: koşu = bağımsız optimizasyon tekrarı (istatistik birimi).

Her görev (kol, ortam, koşu seed'i):
    1. eğitim: Run(...).run() — K eğitim parkuru, eşit bölüm bütçesi
    2. seçilen tasarım (ön kayıtlı kural) → ev ortamının değerlendirme parkurları (ayrık seed'ler)
    3. Deney C: aynı tasarım bütün ortamların değerlendirme parkurlarında (A, B, C0–C30, D)
    4. Deney D: ev ortamında model belirsizliği (kütle, sürtünme, verim, gürültü, gecikme)
Referans görevleri (ref, farm) optimizasyonsuz yalnız 2–4'ü yapar.

    .venv/bin/python -m aether.experiments.morph_batch --exp pilot
    .venv/bin/python -m aether.experiments.morph_batch --exp main --workers 14
"""

from __future__ import annotations

import argparse
import json
import math
import os
import time
from dataclasses import replace
from multiprocessing import get_context
from pathlib import Path

import numpy as np

from aether.morpho.genome import REFERENCES, encode
from aether.morpho.optim import ARMS, OptConfig, Run, evaluate
from aether.morpho.worlds import ENVIRONMENTS, Perturb

MAIN_SEEDS = tuple(range(70_000, 70_008))  # 8 bağımsız tekrar (pilottan sonra; V0.5_TEKNIK_KARAR §9)
SLOPE_SEEDS = MAIN_SEEDS[:6]
BUDGET = 6000
PILOT_SEEDS = tuple(range(79_000, 79_004))
HOME_ENVS = ("A", "B", "C20", "D")
TRANSFER_ENVS = ("A", "B", "C0", "C10", "C20", "C30", "D")
N_EVAL = 20  # ev ortamı değerlendirme parkuru
N_TRANSFER = 10  # diğer ortamlar
N_ROBUST = 10
PERTURBS = {
    "nominal": Perturb(),
    "kütle+20%": Perturb(mass_scale=1.2), "kütle−20%": Perturb(mass_scale=0.8),
    "sürtünme×0.7": Perturb(friction_scale=0.7), "sürtünme×1.3": Perturb(friction_scale=1.3),
    "verim×0.85": Perturb(eta_scale=0.85), "gürültü×3": Perturb(noise_scale=3.0),
    "gecikme 40 ms": Perturb(latency_steps=2), "gecikme 100 ms": Perturb(latency_steps=5),
}
FIXED = {"ref": ("ref", encode(REFERENCES["conventional"])), "farm": ("ref", encode(REFERENCES["farmerbot_like"]))}


def _agg(r: dict) -> dict:
    eps = r["episodes"]
    if not eps:
        return {"success": 0.0, "n": 0, "feasible_static": r["feasible_static"]}
    succ = [e for e in eps if e["success"]]
    return {
        "n": len(eps), "success": float(np.mean([e["success"] for e in eps])),
        "valid_success": float(np.mean([e["valid_success"] for e in eps])),
        "v_max": float(max(e["v_max"] for e in eps)),
        "viol_kinds": sorted({k for e in eps for k in e["viol_kinds"]}),
        "time_succ": float(np.mean([e["time"] for e in succ])) if succ else math.nan,
        "jpm": r.get("jpm", math.nan), "energy_succ": float(np.mean([e["energy_J"] for e in succ])) if succ else math.nan,
        "shortfall": float(np.mean([e["shortfall"] for e in eps])), "tipped": float(np.mean([e["tipped"] for e in eps])),
        "stuck": float(np.mean([e["stuck"] for e in eps])), "collisions": float(np.mean([e["collisions"] for e in eps])),
        "slip": float(np.mean([e["slip_mean"] for e in eps])), "viol": float(np.mean([e["violation"] > 0 for e in eps])),
        "anomaly": float(np.mean([bool(e["anomaly"]) for e in eps])),
        "peak_torque": float(max(e["peak_wheel_torque"] for e in eps)), "rms_torque": float(max(e["rms_wheel_torque"] for e in eps)),
        "peak_power": float(max(e["peak_motor_power"] for e in eps)), "thermal_max": float(max(e["thermal_max"] for e in eps)),
        "peak_batt_current": float(max(e["peak_batt_current"] for e in eps)),
        "energy_max": float(max(e["energy_J"] for e in eps)),
    }


def evaluate_design(arm: str, body, brain, home: str, transfer: bool = True, robust: bool = True) -> dict:
    out = {}
    env = ENVIRONMENTS[home]
    r = evaluate(arm, np.asarray(body), None if brain is None else np.asarray(brain), env.evaluation(N_EVAL), keep_episodes=True)
    out["home"] = _agg(r)
    out["home_episodes"] = r["episodes"]
    if transfer:
        out["transfer"] = {}
        for e in TRANSFER_ENVS:
            rr = evaluate(arm, np.asarray(body), None if brain is None else np.asarray(brain), ENVIRONMENTS[e].evaluation(N_TRANSFER),
                          keep_episodes=True)
            out["transfer"][e] = _agg(rr)
    if robust:
        out["robust"] = {}
        cs = env.evaluation(N_ROBUST)
        for name, p in PERTURBS.items():
            rr = evaluate(arm, np.asarray(body), None if brain is None else np.asarray(brain), cs, perturb=p, keep_episodes=True)
            out["robust"][name] = _agg(rr)
    return out


def task(args) -> dict:
    kind, env, seed, cfg, ckpt_dir, extra = args
    t0 = time.perf_counter()
    if kind in FIXED:
        arm, body = FIXED[kind]
        res = {"arm": kind, "env": env, "seed": seed, "fixed": True}
        res["eval"] = evaluate_design(arm, body, None, env)
        res["wall_s"] = time.perf_counter() - t0
        return res
    ck = None
    if ckpt_dir:
        Path(ckpt_dir).mkdir(parents=True, exist_ok=True)
        ck = str(Path(ckpt_dir) / f"{kind}_{env}_{seed}_{cfg.optimizer}.pkl")
    run = Run.load(ck) if ck and os.path.exists(ck) else Run(kind, env, seed, cfg, ckpt=ck)
    run.run()
    res = run.result()
    b = res["best"]
    if b is not None:
        res["eval"] = evaluate_design(kind, b["body"], b["brain"], env, transfer=extra.get("transfer", True),
                                      robust=extra.get("robust", True))
    res["wall_s"] = time.perf_counter() - t0
    if ck and os.path.exists(ck):
        os.remove(ck)  # başarıyla bitti
    return res


def experiments(name: str, budget: int | None = None):
    """(görevler, açıklama)."""
    if name == "pilot":
        # Bütçe 4500; daha küçük bütçelerin sonucu öğrenme eğrisinden okunur (aynı seed'le yörünge aynı).
        cfg = OptConfig(budget=budget or 4500)
        tasks = [(arm, env, s, cfg, None, {"transfer": False, "robust": False})
                 for s in PILOT_SEEDS[:2] for arm in ("brain", "coevo", "body") for env in ("A", "D")]
        tasks += [("brain", "A", s, replace(cfg, optimizer="es"), None, {"transfer": False, "robust": False}) for s in PILOT_SEEDS[:2]]
        return tasks
    if name == "main":
        cfg = OptConfig(budget=budget or BUDGET)
        tasks = [(k, e, 0, cfg, None, {}) for k in ("ref", "farm") for e in HOME_ENVS + ("C10", "C30")]
        for s in MAIN_SEEDS:
            for env in HOME_ENVS:
                for arm in ("brain", "body", "coevo", "coevo_classic", "random"):
                    tasks.append((arm, env, s, cfg, "runs/v05_ckpt", {}))
        return tasks
    if name == "slopes":
        cfg = OptConfig(budget=budget or BUDGET)
        return [(arm, env, s, cfg, "runs/v05_ckpt", {}) for s in SLOPE_SEEDS for env in ("C10", "C30") for arm in ("brain", "body", "coevo")]
    raise ValueError(name)


def run_tasks(tasks, out: Path, workers: int, log=print) -> list[dict]:
    out.mkdir(parents=True, exist_ok=True)
    done_dir = out / "runs"
    done_dir.mkdir(exist_ok=True)
    todo, results = [], []
    for t in tasks:
        f = done_dir / _fname(t)
        if f.exists():
            results.append(json.loads(f.read_text()))
        else:
            todo.append(t)
    log(f"[morph] {len(tasks)} görev, {len(results)} hazır, {len(todo)} koşulacak, {workers} işçi")
    t0 = time.perf_counter()
    for var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ.setdefault(var, "1")
    with get_context("spawn").Pool(workers) as pool:
        for i, r in enumerate(pool.imap_unordered(task, _longest_first(todo), chunksize=1)):
            t = (r["arm"], r["env"], r["seed"], None, None, None)
            f = done_dir / _fname(t, r.get("cfg", {}).get("optimizer", "nsga2"), r.get("cfg", {}).get("budget"))
            f.write_text(json.dumps(_clean(r)))
            results.append(r)
            h = r.get("eval", {}).get("home", {})
            log(f"  [{i + 1}/{len(todo)}] {r['arm']:13s} {r['env']:4s} {r['seed']} başarı(ev)={h.get('success', float('nan')):.2f} "
                f"{r['wall_s']:.0f}s  (geçen {time.perf_counter() - t0:.0f}s)")
    return results


def _longest_first(tasks):
    order = {"coevo": 0, "brain": 1, "random": 2, "coevo_classic": 3, "body": 4, "ref": 5, "farm": 6}
    return sorted(tasks, key=lambda t: (order.get(t[0], 9), t[1] != "D"))


def _fname(t, optimizer=None, budget=None) -> str:
    kind, env, seed, cfg = t[0], t[1], t[2], t[3]
    if kind in FIXED:
        return f"{kind}_{env}_{seed}_fixed.json"
    opt = optimizer or (cfg.optimizer if cfg is not None else "nsga2")
    bud = budget or (cfg.budget if cfg is not None else 0)
    return f"{kind}_{env}_{seed}_{opt}_{bud}.json"


def _clean(o):
    if isinstance(o, dict):
        return {str(k): _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    if isinstance(o, np.ndarray):
        return _clean(o.tolist())
    if isinstance(o, (np.floating, np.integer, np.bool_)):
        return o.item()
    if isinstance(o, float) and not math.isfinite(o):
        return None
    return o


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", required=True, choices=("pilot", "main", "slopes"))
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    ap.add_argument("--budget", type=int, default=None)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    out = Path(a.out or f"results/v0.5/{a.exp}")
    tasks = experiments(a.exp, a.budget)
    t0 = time.perf_counter()
    run_tasks(tasks, out, a.workers)
    print(f"[morph] bitti: {time.perf_counter() - t0:.0f} s → {out}")


if __name__ == "__main__":
    main()


__all__ = ["ARMS", "replace", "experiments", "run_tasks", "task", "evaluate_design"]
