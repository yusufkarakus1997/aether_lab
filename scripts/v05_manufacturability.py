"""V0.5 üretilebilirlik kontrolü: seçilen tasarımların parametrelerini standart değerlere yuvarla, performansı yeniden ölç.

Evrimsel optimizasyon sürekli değerler üretir (ör. Ø 0,2137 m tekerlek, 23,4:1 dişli). Gerçekte bileşenler
ayrık kataloglardan gelir. Bu betik her seçilen tasarımı en yakın "standart" değerlere yuvarlar ve ev
ortamının değerlendirme parkurlarında (aynı 20 parkur) eşleştirilmiş olarak karşılaştırır.

Standart değer listeleri VARSAYIMSALDIR (tipik ürün aralıkları; belirli bir üreticinin kataloğu değil).

    .venv/bin/python scripts/v05_manufacturability.py [--main results/v0.5/main] [--arms body coevo_classic]
Çıktı: results/v0.5/manufacturability.json
"""

from __future__ import annotations

import argparse
import json
import sys
from multiprocessing import get_context
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from aether.experiments.stats import describe, paired_difference  # noqa: E402
from aether.morpho.body import build_robot  # noqa: E402
from aether.morpho.genome import decode, encode  # noqa: E402
from aether.morpho.optim import evaluate  # noqa: E402
from aether.morpho.worlds import ENVIRONMENTS  # noqa: E402

STANDARD = {  # varsayımsal standart değerler
    "wheel_diameter": (0.10, 0.125, 0.15, 0.175, 0.20, 0.25, 0.30, 0.35, 0.40, 0.50),
    "wheel_width": (0.03, 0.04, 0.05, 0.06, 0.08, 0.10, 0.12, 0.15),
    "gear_ratio": (3.7, 5.2, 6.9, 10.0, 13.7, 19.2, 26.9, 37.0, 51.0, 71.0),
    "battery_wh": (25, 50, 75, 100, 150, 200, 300, 400, 500, 600),
    "sensor_range": (1.0, 2.0, 4.0, 6.0, 8.0),
    "sensor_fov": (60.0, 90.0, 120.0, 180.0, 270.0),
}
ROUND_CM = ("chassis_length", "chassis_width", "wheelbase", "track", "sensor_height")


def snap(body) -> tuple[np.ndarray, dict]:
    g = decode(np.asarray(body))
    h = dict(g)
    for k, vals in STANDARD.items():
        h[k] = float(min(vals, key=lambda v: abs(v - g[k])))
    for k in ROUND_CM:
        h[k] = round(g[k] * 100) / 100
    return encode(h), {k: (g[k], h[k]) for k in g if g[k] != h[k]}


def task(args):
    arm, env, seed, body, brain = args
    cs = ENVIRONMENTS[env].evaluation(20)
    sb, changes = snap(body)
    rb = build_robot(sb)
    out = {"arm": arm, "env": env, "seed": seed, "changes": changes, "snapped_feasible": rb.feasible,
           "snapped_violations": [k for k, v in rb.violations.items() if v > 0]}
    for lab, b in (("orig", np.asarray(body)), ("snap", sb)):
        r = evaluate(arm, b, None if brain is None else np.asarray(brain), cs, keep_episodes=True)
        eps = r["episodes"]
        out[lab] = {"valid_success": float(np.mean([e["valid_success"] for e in eps])) if eps else 0.0,
                    "success": float(np.mean([e["success"] for e in eps])) if eps else 0.0,
                    # hız sınırı dışında ihlal yok (hız sınırının katkısını ayırmak için; karar ölçütü değil)
                    "nospeed": float(np.mean([e["success"] and not [k for k in e["viol_kinds"] if k != "hız sınırı"] for e in eps]))
                    if eps else 0.0,
                    "v_max": float(max((e["v_max"] for e in eps), default=float("nan"))),
                    "jpm": r.get("jpm", float("nan")), "mass": r["mass"], "cost": r["cost_eur"]}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--main", default="results/v0.5/main")
    ap.add_argument("--arms", nargs="+", default=["body", "coevo_classic", "coevo"])
    ap.add_argument("--workers", type=int, default=14)
    ap.add_argument("--out", default="results/v0.5/manufacturability.json")
    a = ap.parse_args(argv)
    runs = [json.loads(f.read_text()) for f in sorted(Path(a.main, "runs").glob("*.json"))]
    tasks = [(r["arm"], r["env"], r["seed"], r["best"]["body"], r["best"].get("brain")) for r in runs
             if r["arm"] in a.arms and r.get("best") and r["env"] in ("A", "B", "C20", "D")]
    with get_context("spawn").Pool(a.workers) as pool:
        res = pool.map(task, tasks, chunksize=1)
    summ = {}
    for arm in a.arms:
        rs = [r for r in res if r["arm"] == arm]
        if not rs:
            continue
        summ[arm] = {
            "n": len(rs), "snapped_infeasible": sum(not r["snapped_feasible"] for r in rs),
            "valid_success_orig": describe([r["orig"]["valid_success"] for r in rs]),
            "valid_success_snap": describe([r["snap"]["valid_success"] for r in rs]),
            "delta_valid_success": paired_difference([r["snap"]["valid_success"] for r in rs], [r["orig"]["valid_success"] for r in rs]),
            "delta_success": paired_difference([r["snap"]["success"] for r in rs], [r["orig"]["success"] for r in rs]),
            "delta_nospeed": paired_difference([r["snap"]["nospeed"] for r in rs], [r["orig"]["nospeed"] for r in rs]),
            "delta_success_feasible_only": paired_difference([r["snap"]["success"] for r in rs if r["snapped_feasible"]],
                                                             [r["orig"]["success"] for r in rs if r["snapped_feasible"]]),
            "delta_jpm_rel": describe([(r["snap"]["jpm"] - r["orig"]["jpm"]) / r["orig"]["jpm"] for r in rs
                                       if np.isfinite(r["snap"]["jpm"]) and np.isfinite(r["orig"]["jpm"]) and r["orig"]["jpm"] > 0]),
            "worst_drop": min((r["snap"]["valid_success"] - r["orig"]["valid_success"], r["env"], r["seed"]) for r in rs),
        }
        d = summ[arm]["delta_valid_success"]
        print(f"{arm:14s} n={len(rs)}  geçerli başarı {summ[arm]['valid_success_orig']['mean']:.2f} → "
              f"{summ[arm]['valid_success_snap']['mean']:.2f}  Δ {d['mean']:+.3f} [{d['ci95_lo']:+.3f}, {d['ci95_hi']:+.3f}]  "
              f"yuvarlanınca uygulanamaz {summ[arm]['snapped_infeasible']}")
        for k in ("delta_success", "delta_nospeed", "delta_success_feasible_only"):
            d = summ[arm][k]
            print(f"{'':14s} {k:28s} Δ {d['mean']:+.3f} [{d['ci95_lo']:+.3f}, {d['ci95_hi']:+.3f}] n={d['n']}")
    Path(a.out).write_text(json.dumps({"standard_values": STANDARD, "round_cm": ROUND_CM, "summary": summ, "runs": res}, indent=1,
                                      default=float))
    print("→", a.out)


if __name__ == "__main__":
    main()
