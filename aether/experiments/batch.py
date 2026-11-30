"""Headless toplu koşucu: beyinler × değerlendirme seed'leri.

    ./run.sh compare --out results/v0.2
    ./run.sh compare --seeds 30 --steps 27000 --neural s0=runs/train/proximity_s0/champion.npz

Eşdeğer başlangıç koşulları: her seed için tüm beyinler AYNI başlangıç
canlı konumları, enerjileri ve besinleriyle başlar (World içindeki
SeedSequence alt akışları; tests/test_experiments.py doğrular).

Çıktılar (--out klasörü):
    runs.csv         beyin × seed başına tüm ölçümler
    summary.json     ortalama, ss, %95 GA; Instinct'e göre eşleştirilmiş farklar
    population.csv   zaman başına canlı sayısı: ortalama ve %95 GA bandı
    raw.npz          seed başına popülasyon eğrileri ve yeme anı enerjileri
    figures/*.png    karşılaştırma grafikleri (matplotlib varsa)
"""

from __future__ import annotations

import argparse
import csv
import json
import time
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np

from aether.brain import DEFAULT_MODEL, BrainSpec
from aether.config import SimConfig
from aether.experiments.metrics import METRICS, episode_metrics
from aether.experiments.stats import band, describe, paired_difference
from aether.learning.seeds import TEST_SEEDS
from aether.learning.train import Evaluator, default_workers
from aether.world import World


def _run(args) -> dict:
    spec, seed, cfg, steps = args
    world = World(replace(cfg, seed=int(seed)), brain=spec.factory())
    world.run(steps, stop_on_extinction=False)
    m = episode_metrics(world, steps * cfg.dt)
    return {
        "brain": spec.label,
        "seed": int(seed),
        "metrics": m,
        "alive": np.asarray(world.stats.alive, dtype=np.int16),
        "time": np.asarray(world.stats.time),
        "eat_energy": world.ledger.eat_energy.astype(np.float32),
    }


def compare(specs: list[BrainSpec], seeds, cfg: SimConfig | None = None, steps: int = 27000, workers: int = 0, log=print):
    cfg = cfg or SimConfig()
    tasks = [(s, seed, cfg, steps) for s in specs for seed in seeds]
    log(f"[compare] {len(specs)} beyin × {len(seeds)} seed = {len(tasks)} koşu, {steps * cfg.dt:g} s/koşu")
    t0 = time.perf_counter()
    with Evaluator(workers or default_workers(), task=_run) as ev:
        results = ev.map(tasks)
    log(f"[compare] bitti: {time.perf_counter() - t0:.0f} s")
    return results


def summarize(results: list[dict], baseline: str | None = None) -> dict:
    brains = list(dict.fromkeys(r["brain"] for r in results))
    baseline = baseline or brains[0]
    by = {b: sorted((r for r in results if r["brain"] == b), key=lambda r: r["seed"]) for b in brains}
    keys = list(results[0]["metrics"])
    out = {"baseline": baseline, "brains": {}, "paired_vs_baseline": {}}
    for b in brains:
        out["brains"][b] = {k: describe([r["metrics"][k] for r in by[b]]) for k in keys}
    base_seeds = [r["seed"] for r in by[baseline]]
    for b in brains:
        if b == baseline:
            continue
        assert [r["seed"] for r in by[b]] == base_seeds, "eşleştirme için seed'ler aynı olmalı"
        out["paired_vs_baseline"][b] = {
            k: paired_difference([r["metrics"][k] for r in by[b]], [r["metrics"][k] for r in by[baseline]])
            for k in keys
        }
    return out


def write_outputs(out: Path, results: list[dict], summary: dict, cfg: SimConfig, specs, steps: int) -> None:
    out.mkdir(parents=True, exist_ok=True)
    keys = list(results[0]["metrics"])
    with (out / "runs.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["brain", "seed", *keys])
        for r in results:
            w.writerow([r["brain"], r["seed"], *(r["metrics"][k] for k in keys)])

    meta = {"sim": asdict(cfg), "steps": steps, "specs": [asdict(s) for s in specs], "seeds": sorted({r["seed"] for r in results})}
    (out / "summary.json").write_text(json.dumps({"meta": meta, **summary}, indent=2, ensure_ascii=False))

    brains = list(summary["brains"])
    t = results[0]["time"]
    curves = {}
    with (out / "population.csv").open("w", newline="") as f:
        w = csv.writer(f)
        header = ["time"]
        for b in brains:
            mat = np.stack([r["alive"] for r in results if r["brain"] == b]).astype(float)
            curves[b] = band(mat)
            header += [f"{b}_mean", f"{b}_lo", f"{b}_hi"]
        w.writerow(header)
        for i in range(len(t)):
            w.writerow([f"{t[i]:.4f}", *(f"{v:.4f}" for b in brains for v in (curves[b][0][i], curves[b][1][i], curves[b][2][i]))])

    raw = {"time": t}
    for b in brains:
        raw[f"alive__{b}"] = np.stack([r["alive"] for r in results if r["brain"] == b])
        raw[f"eat__{b}"] = np.concatenate([r["eat_energy"] for r in results if r["brain"] == b])
    np.savez_compressed(out / "raw.npz", **raw)


def print_table(summary: dict, log=print) -> None:
    brains = list(summary["brains"])
    log(f"{'ölçüm':30s}" + "".join(f"{b:>26s}" for b in brains))
    for k, (name, unit, _) in METRICS.items():
        row = f"{name + ' (' + unit + ')':30s}"
        for b in brains:
            d = summary["brains"][b][k]
            row += f"{d['mean']:>12.2f} ± {d['ci95_hi'] - d['mean']:<8.2f}    "
        log(row)


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="aether compare", description="Beyin modellerini karşılaştır (test seed'leri)")
    p.add_argument("--seeds", type=int, default=len(TEST_SEEDS), help=f"kaç test seed'i (en çok {len(TEST_SEEDS)})")
    p.add_argument("--steps", type=int, default=27000, help="koşu başına adım (27000 = 900 s)")
    p.add_argument("--hunger", type=float, default=0.75, help="LogicBrain açlık eşiği")
    p.add_argument("--neural", action="append", default=[], metavar="AD=YOL",
                   help="karşılaştırılacak NeuralBrain modeli (birden çok verilebilir)")
    p.add_argument("--workers", type=int, default=0)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--no-plots", action="store_true")
    a = p.parse_args(argv)
    if not 2 <= a.seeds <= len(TEST_SEEDS):
        p.error(f"--seeds 2…{len(TEST_SEEDS)} aralığında olmalı")

    specs = [BrainSpec("instinct"), BrainSpec("logic", hunger_threshold=a.hunger)]
    neural = [n.split("=", 1) for n in a.neural] or ([["neural", str(DEFAULT_MODEL)]] if DEFAULT_MODEL.exists() else [])
    specs += [BrainSpec("neural", weights=path, name=name) for name, path in neural]
    cfg = SimConfig()
    results = compare(specs, TEST_SEEDS[: a.seeds], cfg, a.steps, a.workers)
    summary = summarize(results, baseline="instinct")
    write_outputs(a.out, results, summary, cfg, specs, a.steps)
    print_table(summary)
    if not a.no_plots:
        try:
            from aether.experiments.plots import comparison_figures
        except ImportError as e:  # matplotlib yoksa
            print(f"[compare] grafikler atlandı: {e}")
        else:
            for path in comparison_figures(a.out):
                print(f"[compare] grafik → {path}")
    print(f"[compare] çıktılar → {a.out}")


if __name__ == "__main__":
    main()
