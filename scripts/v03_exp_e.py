"""Deney E — V0.2 hız karıştırıcısı: 2×2 tasarım + neural-s2 referansı (V0.2 dünyası, üreme yok).

    beslenme ∈ {her zaman ye (Instinct), açken ye (Logic θ = 0.75)}
    hız      ∈ {normal (k = 1), eşleştirilmiş yavaş (k = k*)}

Ana etkiler (eşleştirilmiş, seed başına):
    hız etkisi       = ½[(I_yavaş − I_normal) + (L_yavaş − L_normal)]
    kısıtlama etkisi = ½[(L_normal − I_normal) + (L_yavaş − I_yavaş)]
    etkileşim        = (L_yavaş − I_yavaş) − (L_normal − I_normal)

    .venv/bin/python scripts/v03_exp_e.py
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

from aether.brain import BrainSpec  # noqa: E402
from aether.config import SimConfig  # noqa: E402
from aether.experiments.batch import compare, summarize, write_outputs  # noqa: E402
from aether.experiments.evo_batch import V03_TEST_SEEDS  # noqa: E402
from aether.experiments.stats import describe  # noqa: E402

STEPS = 27_000

if __name__ == "__main__":
    k = json.loads((ROOT / "results/v0.3/speed_calibration.json").read_text())["k_star"]
    specs = [
        BrainSpec("instinct", name="I-normal"),
        BrainSpec("instinct", speed_scale=k, name="I-yavaş"),
        BrainSpec("logic", hunger_threshold=0.75, name="L-normal"),
        BrainSpec("logic", hunger_threshold=0.75, speed_scale=k, name="L-yavaş"),
        BrainSpec("neural", weights=str(ROOT / "models/neural_v02_s2.npz"), name="neural-s2"),
    ]
    cfg = SimConfig()
    res = compare(specs, V03_TEST_SEEDS, cfg, STEPS)
    summary = summarize(res, baseline="I-normal")
    out = ROOT / "results/v0.3/E"
    write_outputs(out, res, summary, cfg, specs, STEPS)

    def get(name, key):
        return np.array([r["metrics"][key] for r in sorted((r for r in res if r["brain"] == name), key=lambda r: r["seed"])])

    factorial = {}
    for key in ("rmst_s", "waste_pct", "death_rate", "movement_cost", "useful", "movement_per_life_s"):
        In, Is, Ln, Ls = (get(n, key) for n in ("I-normal", "I-yavaş", "L-normal", "L-yavaş"))
        nn = get("neural-s2", key)
        speed = 0.5 * ((Is - In) + (Ls - Ln))
        restraint = 0.5 * ((Ln - In) + (Ls - Is))
        inter = (Ls - Is) - (Ln - In)
        factorial[key] = {
            "speed_effect": describe(speed),
            "restraint_effect": describe(restraint),
            "interaction": describe(inter),
            "neural_minus_slow_logic": describe(nn - Ls),
            "neural_minus_logic": describe(nn - Ln),
        }
        for k2 in ("speed_effect", "restraint_effect", "interaction", "neural_minus_slow_logic", "neural_minus_logic"):
            d = factorial[key][k2]
            d["d_z"] = d["mean"] / d["sd"] if d["sd"] and d["sd"] > 0 else float("nan")
    (out / "factorial.json").write_text(json.dumps({"k_star": k, "seeds": list(V03_TEST_SEEDS), "factorial": factorial},
                                                   indent=1, ensure_ascii=False))
    for key in ("rmst_s", "waste_pct"):
        f = factorial[key]
        print(f"{key}: hız etkisi {f['speed_effect']['mean']:+.1f} [{f['speed_effect']['ci95_lo']:+.1f}, {f['speed_effect']['ci95_hi']:+.1f}]  "
              f"kısıtlama etkisi {f['restraint_effect']['mean']:+.1f} [{f['restraint_effect']['ci95_lo']:+.1f}, {f['restraint_effect']['ci95_hi']:+.1f}]  "
              f"etkileşim {f['interaction']['mean']:+.1f}  neural−yavaşLogic {f['neural_minus_slow_logic']['mean']:+.1f} "
              f"[{f['neural_minus_slow_logic']['ci95_lo']:+.1f}, {f['neural_minus_slow_logic']['ci95_hi']:+.1f}]")
    print(f"[E] çıktılar → {out}")
