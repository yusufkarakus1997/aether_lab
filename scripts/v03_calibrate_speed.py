"""Deney E hız eşleştirmesi (V0.3_TEKNIK_KARAR §3): k* kalibrasyonu, PİLOT seed'lerinde.

Hedef: yavaş Logic'in birey-saniye başına hareket maliyeti (= c₁·⟨v²⟩)
neural-s2'ninkine eşit olsun. Hareket maliyeti ⟨v²⟩ ile orantılı olduğundan bu,
"enerji tasarrufu" hipotezini sınamak için doğru eşleştirmedir. Maliyet k ile
monoton arttığı için ikiye bölme (bisection) yeterli.

    .venv/bin/python scripts/v03_calibrate_speed.py
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

from aether.brain import BrainSpec  # noqa: E402
from aether.config import SimConfig  # noqa: E402
from aether.experiments.batch import compare  # noqa: E402
from aether.experiments.evo_batch import V03_PILOT_SEEDS  # noqa: E402

STEPS = 27_000
S2 = str(ROOT / "models" / "neural_v02_s2.npz")


def movement_rate(spec: BrainSpec) -> float:
    res = compare([spec], V03_PILOT_SEEDS, SimConfig(), STEPS, log=lambda *_: None)
    return float(np.mean([r["metrics"]["movement_per_life_s"] for r in res]))


if __name__ == "__main__":
    target = movement_rate(BrainSpec("neural", weights=S2, name="neural-s2"))
    print(f"hedef (neural-s2) hareket maliyeti: {target:.4f} E/(birey·s)")
    lo, hi = 0.05, 1.0
    history = []
    for it in range(12):
        k = 0.5 * (lo + hi)
        m = movement_rate(BrainSpec("logic", hunger_threshold=0.75, speed_scale=k))
        history.append({"k": k, "movement_rate": m})
        print(f"  iter {it:2d}: k = {k:.4f} → {m:.4f}")
        if m > target:
            hi = k
        else:
            lo = k
        if abs(m - target) / target < 0.01:
            break
    k_star = round(0.5 * (lo + hi), 4)
    inst = movement_rate(BrainSpec("instinct", speed_scale=k_star))
    out = {"target_neural_s2": target, "k_star": k_star, "history": history,
           "instinct_at_k_star": inst, "seeds": list(V03_PILOT_SEEDS), "steps": STEPS}
    path = ROOT / "results" / "v0.3" / "speed_calibration.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=1))
    print(f"k* = {k_star}  (yavaş instinct hareket maliyeti {inst:.4f}) → {path}")
