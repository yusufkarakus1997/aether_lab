"""V0.3 evrim deneyleri: koşullar, koşu başına ölçümler, toplu koşucu, uzun tekil koşu.

    ./run.sh evolve --exp A --seeds 30 --duration 3600 --out results/v0.3/A
    ./run.sh evolve-run --condition A-v --seed 31000 --duration 7200 --checkpoint-every 600 --out runs/evo/uzun
    ./run.sh evolve-run --resume runs/evo/uzun/checkpoint.pkl --duration 7200 --out runs/evo/uzun

Analiz birimi BAĞIMSIZ KOŞUDUR (V0.3_TEKNIK_KARAR §4). Koşu içindeki
bireyler tekrar sayılmaz; her koşu tek bir satır özet üretir.
"""

from __future__ import annotations

import argparse
import csv
import json
import time
from dataclasses import asdict, dataclass, replace
from pathlib import Path

import numpy as np

from aether.config import SimConfig
from aether.ecosystem import EcoConfig, EvoWorld, load_checkpoint, save_checkpoint
from aether.evolution_stats import (
    eat_restraint,
    effective_number,
    gini,
    price_selection_differential,
    restraint_index,
    spearman,
)
from aether.experiments.stats import describe, paired_difference
from aether.genome import KIND_LOGIC, KIND_NEURAL, FounderSpec
from aether.learning.train import Evaluator, default_workers
from aether.stats import kaplan_meier

ROOT = Path(__file__).resolve().parents[2]
S2 = str(ROOT / "models" / "neural_v02_s2.npz")
V03_TEST_SEEDS = tuple(range(30_000, 30_030))
V03_PILOT_SEEDS = tuple(range(31_000, 31_010))
RMST_HORIZON = 600.0


@dataclass(frozen=True)
class EvoCondition:
    name: str
    eco: EcoConfig = EcoConfig()
    founders: tuple[FounderSpec, ...] = (FounderSpec("neural", 30, S2),)
    sim: tuple[tuple[str, float], ...] = ()  # SimConfig üzerine yazılanlar

    def sim_config(self, seed: int) -> SimConfig:
        return replace(SimConfig(seed=int(seed)), **dict(self.sim))


def conditions() -> dict[str, EvoCondition]:
    base = EcoConfig()
    s2 = (FounderSpec("neural", 30, S2),)
    c = {
        "A-r": EvoCondition("A-r", base, (FounderSpec("neural", 30, "random"),)),
        "A-v": EvoCondition("A-v", base, s2),  # = C-orta = D-orta (paylaşılan koşu)
        "B": EvoCondition("B", base, (FounderSpec("instinct", 10), FounderSpec("logic", 10, theta=0.75),
                                       FounderSpec("neural", 10, S2))),
        "C-dusuk": EvoCondition("C-dusuk", base, s2, (("food_spawn_rate", 1.25),)),
        "C-yuksek": EvoCondition("C-yuksek", base, s2, (("food_spawn_rate", 5.0),)),
        "D-0": EvoCondition("D-0", replace(base, mutation_prob=0.0, mutation_sigma=0.0, theta_sigma=0.0), s2),
        "D-dusuk": EvoCondition("D-dusuk", replace(base, mutation_prob=0.05, mutation_sigma=0.02), s2),
        "D-yuksek": EvoCondition("D-yuksek", replace(base, mutation_prob=0.2, mutation_sigma=0.15), s2),
        "K-60": EvoCondition("K-60", replace(base, capacity=60), s2),
        "K-240": EvoCondition("K-240", replace(base, capacity=240), s2),
        # Keşif: kapasitenin BAĞLAYICI olduğu durum (λ = 5'te popülasyon ~70–100'e çıkıyor)
        "K-60-bol": EvoCondition("K-60-bol", replace(base, capacity=60), s2, (("food_spawn_rate", 5.0),)),
        "P-yama": EvoCondition("P-yama", replace(base, food_pattern="patches"), s2),
    }
    # Keşif (önceden kayıtlı değil): fiziksel genler açık, üç besin düzeyi
    tr = replace(base, traits=("vision", "motor", "metabolism"), trait_sigma=0.1)
    for name, lam in (("T-dusuk", 1.25), ("T-orta", 2.5), ("T-yuksek", 5.0)):
        c[name] = EvoCondition(name, tr, s2, (("food_spawn_rate", lam),))
    return c


EXPERIMENTS = {
    "A": ["A-r", "A-v"],
    "B": ["B"],
    "C": ["C-dusuk", "A-v", "C-yuksek"],
    "D": ["D-0", "D-dusuk", "A-v", "D-yuksek"],
    "K": ["K-60", "A-v", "K-240"],
    "main": ["A-r", "A-v", "B", "C-dusuk", "C-yuksek", "D-0", "D-dusuk", "D-yuksek"],
    "T": ["T-dusuk", "T-orta", "T-yuksek"],
}


# ----------------------------------------------------------- ölçümler
def _window(series: dict, t0: float, t1: float, num: str, den: str) -> float:
    t = series["time"]
    i0 = int(np.searchsorted(t, t0, side="left"))
    i1 = int(np.searchsorted(t, t1, side="right")) - 1
    if i1 <= i0 or i0 >= len(t):
        return float("nan")
    dn = series[den][i1] - series[den][i0]
    return float(100.0 * (series[num][i1] - series[num][i0]) / dn) if dn > 0 else float("nan")


def evo_summary(w: EvoWorld, duration: float) -> dict:
    s = w.evo.arrays()
    reg, lay, cfg = w.registry, w.layout, w.cfg
    D = duration
    pop = s["pop"]
    ext = w.events.of_type("extinction")
    kinds = np.asarray(reg.kind)
    founder_neural = [i for i in range(w.n_founders) if kinds[i] == KIND_NEURAL]
    ri_founder = float(restraint_index(np.stack([reg.genome[i][: lay.n_brain] for i in founder_neural]), lay, cfg).mean()) if founder_neural else float("nan")
    live = w.living()
    live_neural = live[w.brain.kinds[live] == KIND_NEURAL]
    ri_end = float(restraint_index(w.genomes[live_neural, : lay.n_brain], lay, cfg).mean()) if live_neural.size else float("nan")
    er_end = float(eat_restraint(w.genomes[live_neural, : lay.n_brain], lay, cfg).mean()) if live_neural.size else float("nan")

    dur, obs = reg.durations(w.time)
    km_t, km_s = kaplan_meier(dur, obs)
    edges = np.append(np.minimum(km_t, RMST_HORIZON), RMST_HORIZON)
    rmst = float(np.sum(km_s * np.diff(edges)))
    offspring = np.asarray(reg.n_offspring, dtype=float)
    died = obs
    rho = spearman(dur[died], offspring[died]) if died.sum() >= 3 else float("nan")

    neural_ids = np.flatnonzero(kinds == KIND_NEURAL)
    if neural_ids.size >= 3:
        z = restraint_index(np.stack([reg.genome[i][: lay.n_brain] for i in neural_ids]), lay, cfg)
        price = price_selection_differential(offspring[neural_ids], z)
    else:
        price = float("nan")

    dt_samples = np.diff(s["time"], prepend=0.0)
    ind_seconds = float(np.sum(pop * dt_samples))
    births = len(reg) - w.n_founders
    n_dead = int(obs.sum())
    led = w.ledger
    eaten = float(led.eaten.sum())
    late = s["time"] >= 2 * D / 3
    final = int(pop[-1])
    kind_counts = {n: float(s[f"n_{n}"][-1]) for n in ("instinct", "logic", "neural")}
    lin = w.evo.lineage_counts[-1]
    th = s["theta_mean"]
    logic_live = live[w.brain.kinds[live] == KIND_LOGIC]
    gens = np.asarray(reg.generation)
    return {
        "extinct": int(bool(ext)),
        "extinction_time": float(ext[0]["time"]) if ext else float("nan"),
        "final_pop": final,
        "pop_mean_late": float(pop[late].mean()) if late.any() else float("nan"),
        "pop_max": int(pop.max()),
        "births": births,
        "deaths": n_dead,
        "birth_rate": births / ind_seconds if ind_seconds else float("nan"),  # doğum / birey·s
        "death_rate": n_dead / ind_seconds if ind_seconds else float("nan"),
        "waste_early": _window(s, 0.0, D / 3, "waste", "gross"),
        "waste_late": _window(s, 2 * D / 3, D, "waste", "gross"),
        "eat75_early": _window(s, 0.0, D / 3, "eats_above75", "eats"),
        "eat75_late": _window(s, 2 * D / 3, D, "eats_above75", "eats"),
        "waste_total": 100.0 * float(led.waste.sum() / led.gross.sum()) if led.gross.sum() > 0 else float("nan"),
        "useful_total": float(led.useful.sum()),
        "movement_total": float(led.movement.sum()),
        "movement_per_ind_s": float(led.movement.sum()) / ind_seconds if ind_seconds else float("nan"),
        "mean_speed_late": float(np.nanmean(s["mean_speed"][late])) if late.any() and np.isfinite(s["mean_speed"][late]).any() else float("nan"),
        "ri_founder": ri_founder,
        "ri_end": ri_end,
        "d_ri": ri_end - ri_founder,
        "er_end": er_end,
        "theta_start": float(th[0]) if np.isfinite(th[0]) else float("nan"),
        "theta_end": float(w.genomes[logic_live, lay.theta_index].mean()) if logic_live.size else float("nan"),
        "diversity_end": float(s["diversity"][-1]),
        "lineage_entropy_end": float(s["lineage_entropy"][-1]),
        "eff_lineages_end": effective_number(lin.values()) if lin else 0.0,
        "n_lineages_end": int(s["n_lineages"][-1]),
        "top_lineage_share_end": max(lin.values()) / final if (lin and final) else float("nan"),
        "share_instinct": kind_counts["instinct"] / final if final else float("nan"),
        "share_logic": kind_counts["logic"] / final if final else float("nan"),
        "share_neural": kind_counts["neural"] / final if final else float("nan"),
        "offspring_mean": float(offspring.mean()),
        "offspring_gini": gini(offspring),
        "rmst_600": rmst,
        "rho_life_offspring": rho,
        "price_ri": price,
        "useful_per_food": float(led.useful.sum()) / eaten if eaten else float("nan"),
        "births_per_1000_food": 1000.0 * births / eaten if eaten else float("nan"),
        "max_gen": int(gens.max()),
        "mean_gen_end": float(s["mean_gen"][-1]) if np.isfinite(s["mean_gen"][-1]) else float("nan"),
        **{f"trait_{t}_end": float(w.genomes[live, lay.trait_index(t)].mean()) if live.size else float("nan")
           for t in lay.traits},
        **{f"{k}_end": float(getattr(w.population, k)[live].mean()) if live.size else float("nan")
           for k in ("vision_range", "accel_limit", "basal_rate") if lay.traits},
        "cap_blocked": int(w.cap_blocked),
        "n_boom": len(w.events.of_type("boom")),
        "n_crash": len(w.events.of_type("crash")),
        "ledger_error": led.closure_error(w.population.energy),
        "food_error": w.food_balance_error(),
        "sim_time": w.time,
    }


def ri_by_generation(w: EvoWorld, max_gen: int = 60) -> np.ndarray:
    """Nesil derinliğine göre ortalama RI (neural bireyler; o nesilde hiç birey yoksa NaN)."""
    reg, lay = w.registry, w.layout
    kinds = np.asarray(reg.kind)
    gens = np.asarray(reg.generation)
    out = np.full(max_gen + 1, np.nan)
    idx = np.flatnonzero(kinds == KIND_NEURAL)
    if idx.size == 0:
        return out
    z = restraint_index(np.stack([reg.genome[i][: lay.n_brain] for i in idx]), lay, w.cfg)
    for g in range(max_gen + 1):
        m = gens[idx] == g
        if m.any():
            out[g] = z[m].mean()
    return out


SERIES_KEYS = ("pop", "births", "deaths", "ri_mean", "diversity", "lineage_entropy", "n_lineages", "n_instinct",
               "n_logic", "n_neural", "mean_speed", "mean_gen", "theta_mean", "mean_energy", "food")


def _run_task(args) -> dict:
    cond, seed, duration = args
    w = EvoWorld(cond.sim_config(seed), cond.eco, cond.founders)
    steps = round(duration / w.cfg.dt)
    t0 = time.perf_counter()
    w.run(steps, stop_on_extinction=True)
    wall = time.perf_counter() - t0
    m = evo_summary(w, duration)
    m["wall_s"] = wall
    s = w.evo.arrays()
    n_full = int(round(duration / cond.eco.sample_every_s)) + 1
    series = {}
    for k in SERIES_KEYS:
        v = s[k]
        pad = n_full - len(v)
        fill = 0.0 if k in ("pop", "n_instinct", "n_logic", "n_neural", "n_lineages") else (v[-1] if k in ("births", "deaths") else np.nan)
        series[k] = np.concatenate([v, np.full(max(pad, 0), fill)])[:n_full]
    # en büyük kurucu soyunun popülasyon payı (soy payları zaman serisi)
    top = np.array([max(lc.values()) / sum(lc.values()) if lc else np.nan for lc in w.evo.lineage_counts])
    series["top_lineage_share"] = np.concatenate([top, np.full(max(n_full - len(top), 0), np.nan)])[:n_full]
    for t in w.layout.traits:
        v = s[f"trait_{t}"]
        series[f"trait_{t}"] = np.concatenate([v, np.full(max(n_full - len(v), 0), np.nan)])[:n_full]
    return {"condition": cond.name, "seed": int(seed), "metrics": m, "series": series,
            "ri_by_gen": ri_by_generation(w), "events": w.events.events}


def run_conditions(conds: list[EvoCondition], seeds, duration: float, workers: int = 0, log=print) -> list[dict]:
    tasks = [(c, s, duration) for c in conds for s in seeds]
    log(f"[evolve] {len(conds)} koşul × {len(seeds)} seed = {len(tasks)} koşu, {duration:g} s/koşu")
    t0 = time.perf_counter()
    with Evaluator(workers or default_workers(), task=_run_task) as ev:
        res = ev.map(tasks)
    log(f"[evolve] bitti: {time.perf_counter() - t0:.0f} s")
    return res


def summarize_evo(results: list[dict], baseline: str | None = None) -> dict:
    conds = list(dict.fromkeys(r["condition"] for r in results))
    by = {c: sorted((r for r in results if r["condition"] == c), key=lambda r: r["seed"]) for c in conds}
    keys = list(dict.fromkeys(k for r in results for k in r["metrics"]))  # koşullar farklı ölçüm içerebilir
    nan = float("nan")
    out = {"conditions": {}, "paired_vs_baseline": {}, "baseline": baseline}
    for c in conds:
        out["conditions"][c] = {k: describe([r["metrics"].get(k, nan) for r in by[c]]) for k in keys}
    if baseline in by:
        for c in conds:
            if c == baseline:
                continue
            assert [r["seed"] for r in by[c]] == [r["seed"] for r in by[baseline]]
            out["paired_vs_baseline"][c] = {}
            for k in keys:
                d = paired_difference([r["metrics"].get(k, nan) for r in by[c]], [r["metrics"].get(k, nan) for r in by[baseline]])
                d["d_z"] = d["mean"] / d["sd"] if d.get("sd") and np.isfinite(d["sd"]) and d["sd"] > 0 else float("nan")
                out["paired_vs_baseline"][c][k] = d
    return out


def write_evo_outputs(out: Path, results: list[dict], summary: dict, duration: float, seeds) -> None:
    out.mkdir(parents=True, exist_ok=True)
    keys = list(dict.fromkeys(k for r in results for k in r["metrics"]))
    with (out / "runs.csv").open("w", newline="") as f:
        wr = csv.writer(f)
        wr.writerow(["condition", "seed", *keys])
        for r in results:
            wr.writerow([r["condition"], r["seed"], *(r["metrics"].get(k, float("nan")) for k in keys)])
    conds = list(summary["conditions"])
    meta = {"duration_s": duration, "seeds": list(seeds),
            "conditions": {c.name: {"eco": asdict(c.eco), "founders": [asdict(f) for f in c.founders], "sim": dict(c.sim)}
                           for c in conditions().values() if c.name in conds}}
    (out / "summary.json").write_text(json.dumps({"meta": meta, **summary}, indent=1, ensure_ascii=False, default=float))
    arrays = {}
    for c in conds:
        rs = [r for r in results if r["condition"] == c]
        extra = [k for k in rs[0]["series"] if k not in SERIES_KEYS]  # top_lineage_share, trait_* …
        for k in (*SERIES_KEYS, *extra):
            arrays[f"{c}__{k}"] = np.stack([r["series"][k] for r in rs])
        arrays[f"{c}__ri_by_gen"] = np.stack([r["ri_by_gen"] for r in rs])
        arrays[f"{c}__seeds"] = np.array([r["seed"] for r in rs])
    np.savez_compressed(out / "series.npz", **arrays)
    with (out / "events.jsonl").open("w") as f:
        for r in results:
            for e in r["events"]:
                f.write(json.dumps({"condition": r["condition"], "seed": r["seed"], **e}, ensure_ascii=False) + "\n")


# ----------------------------------------------------------------- CLI
def main(argv=None) -> None:
    p = argparse.ArgumentParser(prog="aether evolve", description="V0.3 evrim deneyleri (headless, paralel)")
    p.add_argument("--exp", choices=list(EXPERIMENTS), help="deney grubu")
    p.add_argument("--conditions", nargs="+", help="tek tek koşul adları (" + ", ".join(conditions()) + ")")
    p.add_argument("--seeds", type=int, default=30)
    p.add_argument("--seed-set", choices=["test", "pilot"], default="test")
    p.add_argument("--duration", type=float, default=3600.0, help="simülasyon süresi (s)")
    p.add_argument("--baseline", default="A-v")
    p.add_argument("--workers", type=int, default=0)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args(argv)
    names = a.conditions or EXPERIMENTS[a.exp or "main"]
    pool = V03_TEST_SEEDS if a.seed_set == "test" else V03_PILOT_SEEDS
    seeds = pool[: a.seeds]
    allc = conditions()
    res = run_conditions([allc[n] for n in names], seeds, a.duration, a.workers)
    summary = summarize_evo(res, baseline=a.baseline)
    write_evo_outputs(a.out, res, summary, a.duration, seeds)
    for c, m in summary["conditions"].items():
        print(f"{c:10s} yok oluş {m['extinct']['mean']:.2f}  son pop {m['final_pop']['mean']:6.1f}  "
              f"israf ilk/son {m['waste_early']['mean']:5.1f}/{m['waste_late']['mean']:5.1f}%  "
              f"ΔRI {m['d_ri']['mean']:+.3f}  çeşitlilik {m['diversity_end']['mean']:.3f}  max nesil {m['max_gen']['mean']:.1f}")
    print(f"[evolve] çıktılar → {a.out}")


def main_single(argv=None) -> None:
    """Uzun tekil koşu: periyodik checkpoint ve kaldığı yerden devam."""
    p = argparse.ArgumentParser(prog="aether evolve-run", description="Uzun tekil evrim koşusu (checkpoint/devam)")
    p.add_argument("--condition", default="A-v", choices=list(conditions()))
    p.add_argument("--seed", type=int, default=31_000)
    p.add_argument("--duration", type=float, default=3600.0, help="toplam hedef süre (s)")
    p.add_argument("--checkpoint-every", type=float, default=600.0)
    p.add_argument("--resume", type=Path, help="checkpoint dosyasından devam et")
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    if a.resume:
        w = load_checkpoint(a.resume)
        print(f"[evolve-run] devam: t = {w.time:.0f} s, birey = {len(w.registry)}")
    else:
        c = conditions()[a.condition]
        w = EvoWorld(c.sim_config(a.seed), c.eco, c.founders)
        (a.out / "config.json").write_text(json.dumps(w.describe(), indent=1, ensure_ascii=False))
    chunk = round(a.checkpoint_every / w.cfg.dt)
    target = round(a.duration / w.cfg.dt)
    while w.step_count < target and not w.extinct:
        w.run(min(chunk, target - w.step_count))
        save_checkpoint(w, a.out / "checkpoint.pkl")
        s = w.evo.series
        print(f"[evolve-run] t = {w.time:7.0f} s  pop = {s['pop'][-1]:4d}  birey = {len(w.registry):5d}  "
              f"max nesil = {s['max_gen'][-1]:4.0f}  RI = {s['ri_mean'][-1]:+.3f}", flush=True)
    m = evo_summary(w, w.time)
    (a.out / "summary.json").write_text(json.dumps(m, indent=1, default=float))
    with (a.out / "events.jsonl").open("w") as f:
        for e in w.events.events:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
    print(f"[evolve-run] bitti → {a.out}")


if __name__ == "__main__":
    main()
