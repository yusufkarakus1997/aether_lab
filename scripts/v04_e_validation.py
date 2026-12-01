"""V0.4 §2 — V0.3 Deney E'nin doğrulaması: ORTALAMA HIZ eşleştirmesi.

V0.3 ön kaydı (§3) yavaş kolları "yaşayan-canlı-zamanı ağırlıklı ortalama hız"
neural-s2'ninkine eşit olacak şekilde ayarlamayı söylüyordu. Uygulanan
kalibrasyon ise HAREKET MALİYETİNİ (c₁·⟨v²⟩) eşitledi (k* = 0,3654). Bu betik:

  1. Pilot seed'lerinde (31 000–31 009) yavaş Logic'in ortalama hızını
     neural-s2'ninkine eşitleyen k_v'yi ikiye bölmeyle bulur.
  2. YENİ seed'lerde (32 100–32 129; V0.3'te hiç kullanılmadı) 2×2 tasarımı iki
     eşleştirmeyle birden koşar: {Instinct, Logic θ=0,75} × {normal, yavaş(k_v),
     yavaş(k*)} + neural-s2.
  3. Her eşleştirme için hız ve kısıtlama ana etkilerini, etkileşimi ve
     "neural − eşleştirilmiş yavaş Logic" artığını hesaplar.

Karar kuralı V0.4_TEKNIK_KARAR.md §2'de (koşmadan önce yazıldı).

    .venv/bin/python scripts/v04_e_validation.py
"""

import json
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

from aether.brain import BrainSpec  # noqa: E402
from aether.config import SimConfig  # noqa: E402
from aether.experiments.metrics import episode_metrics  # noqa: E402
from aether.experiments.stats import describe  # noqa: E402
from aether.learning.train import Evaluator, default_workers  # noqa: E402
from aether.world import World  # noqa: E402

STEPS = 27_000
S2 = str(ROOT / "models" / "neural_v02_s2.npz")
PILOT = tuple(range(31_000, 31_010))
VALID = tuple(range(32_100, 32_130))
K_COST = 0.3654  # V0.3 (hareket maliyeti eşleştirmesi)


def run_one(args) -> dict:
    spec, seed = args
    w = World(replace(SimConfig(), seed=int(seed)), brain=spec.factory())
    v_sum = 0.0
    n_sum = 0
    for _ in range(STEPS):
        w.step()
        a = w.population.alive
        v_sum += float(w.population.speed[a].sum())
        n_sum += int(a.sum())
    m = episode_metrics(w, STEPS * w.cfg.dt)
    m["mean_speed"] = v_sum / n_sum if n_sum else float("nan")  # yaşayan-canlı-zamanı ağırlıklı
    return {"arm": spec.label, "seed": int(seed), "metrics": m}


def run(specs, seeds, ev) -> list[dict]:
    return ev.map([(s, sd) for s in specs for sd in seeds])


def mean_of(res, arm, key):
    return float(np.mean([r["metrics"][key] for r in res if r["arm"] == arm]))


def factorial(res, slow_suffix: str) -> dict:
    def get(arm, key):
        return np.array([r["metrics"][key] for r in sorted((r for r in res if r["arm"] == arm), key=lambda r: r["seed"])])

    out = {}
    for key in ("rmst_s", "waste_pct", "movement_per_life_s", "mean_speed", "death_rate"):
        In, Is = get("I-normal", key), get(f"I-yavaş-{slow_suffix}", key)
        Ln, Ls = get("L-normal", key), get(f"L-yavaş-{slow_suffix}", key)
        nn = get("neural-s2", key)
        speed = 0.5 * ((Is - In) + (Ls - Ln))
        restraint = 0.5 * ((Ln - In) + (Ls - Is))
        d = {"speed_effect": describe(speed), "restraint_effect": describe(restraint),
             "restraint_minus_speed": describe(restraint - speed), "interaction": describe((Ls - Is) - (Ln - In)),
             "neural_minus_slow_logic": describe(nn - Ls)}
        for v in d.values():
            v["d_z"] = v["mean"] / v["sd"] if v.get("sd") and v["sd"] > 0 else float("nan")
        out[key] = d
    return out


if __name__ == "__main__":
    out_dir = ROOT / "results" / "v0.4" / "E_validation"
    out_dir.mkdir(parents=True, exist_ok=True)
    with Evaluator(default_workers(), task=run_one) as ev:
        target = mean_of(run(([BrainSpec("neural", weights=S2, name="neural-s2")]), PILOT, ev), "neural-s2", "mean_speed")
        print(f"hedef (neural-s2, pilot) ortalama hız: {target:.3f} birim/s")
        lo, hi, hist = 0.05, 1.0, []
        for it in range(14):
            k = 0.5 * (lo + hi)
            m = mean_of(run([BrainSpec("logic", hunger_threshold=0.75, speed_scale=k, name="L")], PILOT, ev), "L", "mean_speed")
            hist.append({"k": k, "mean_speed": m})
            print(f"  iter {it:2d}: k = {k:.4f} → {m:.3f}")
            if m > target:
                hi = k
            else:
                lo = k
            if abs(m - target) / target < 0.005:
                break
        k_v = round(0.5 * (lo + hi), 4)
        print(f"k_v = {k_v}  (V0.3 maliyet eşleştirmesi k* = {K_COST})")
        specs = [
            BrainSpec("instinct", name="I-normal"),
            BrainSpec("instinct", speed_scale=k_v, name="I-yavaş-hız"),
            BrainSpec("instinct", speed_scale=K_COST, name="I-yavaş-maliyet"),
            BrainSpec("logic", hunger_threshold=0.75, name="L-normal"),
            BrainSpec("logic", hunger_threshold=0.75, speed_scale=k_v, name="L-yavaş-hız"),
            BrainSpec("logic", hunger_threshold=0.75, speed_scale=K_COST, name="L-yavaş-maliyet"),
            BrainSpec("neural", weights=S2, name="neural-s2"),
        ]
        res = run(specs, VALID, ev)
    arms = [s.label for s in specs]
    summary = {a: {k: describe([r["metrics"][k] for r in res if r["arm"] == a])
                   for k in ("rmst_s", "waste_pct", "mean_speed", "movement_per_life_s", "death_rate", "food_eaten")}
               for a in arms}
    result = {"target_mean_speed": target, "k_v": k_v, "k_cost": K_COST, "calibration": hist,
              "pilot_seeds": list(PILOT), "validation_seeds": list(VALID), "summary": summary,
              "factorial_speed_matched": factorial(res, "hız"), "factorial_cost_matched": factorial(res, "maliyet")}
    (out_dir / "result.json").write_text(json.dumps(result, indent=1, ensure_ascii=False))
    with (out_dir / "runs.csv").open("w") as f:
        keys = list(res[0]["metrics"])
        f.write("arm,seed," + ",".join(keys) + "\n")
        for r in res:
            f.write(f"{r['arm']},{r['seed']}," + ",".join(str(r["metrics"][k]) for k in keys) + "\n")
    for name in ("factorial_speed_matched", "factorial_cost_matched"):
        f = result[name]["rmst_s"]
        print(f"{name}: hız {f['speed_effect']['mean']:+.1f} [{f['speed_effect']['ci95_lo']:+.1f}, {f['speed_effect']['ci95_hi']:+.1f}]"
              f"  kısıtlama {f['restraint_effect']['mean']:+.1f} [{f['restraint_effect']['ci95_lo']:+.1f}, {f['restraint_effect']['ci95_hi']:+.1f}]"
              f"  kısıtlama−hız {f['restraint_minus_speed']['mean']:+.1f} [{f['restraint_minus_speed']['ci95_lo']:+.1f}, {f['restraint_minus_speed']['ci95_hi']:+.1f}]"
              f"  artık {f['neural_minus_slow_logic']['mean']:+.1f}")
    print(f"[E-doğrulama] → {out_dir}")
