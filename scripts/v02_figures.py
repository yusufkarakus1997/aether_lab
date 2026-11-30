"""Eğitim grafikleri ve özet: öğrenme eğrileri, kodlama ablasyonu, 900 s ince ayar.

    .venv/bin/python scripts/v02_figures.py

Referans çizgileri (Instinct, Logic) DOĞRULAMA seed'lerinde, eğitimle aynı
T = 300 s ile hesaplanır — test seed'leri kullanılmaz.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from aether.brain import BrainSpec  # noqa: E402
from aether.experiments.batch import compare, summarize  # noqa: E402
from aether.experiments.plots import ablation_figure, learning_curves_figure  # noqa: E402
from aether.learning.seeds import VALIDATION_SEEDS  # noqa: E402

T = ROOT / "runs" / "train"
OUT = ROOT / "results" / "v0.2"

if __name__ == "__main__":
    ref = {}
    for steps, tag in ((9000, "300"), (27000, "900")):
        s = summarize(compare([BrainSpec("instinct"), BrainSpec("logic", hunger_threshold=0.75)], VALIDATION_SEEDS,
                              steps=steps, log=lambda *_: None))
        for b, name in (("instinct", "instinct"), ("logic(θ=0.75)", "logic")):
            ref[f"{name}_fitness_{tag}"] = s["brains"][b]["survival_frac"]["mean"]
            ref[f"{name}_waste_{tag}"] = s["brains"][b]["waste_pct"]["mean"]
    print("referans (doğrulama):", json.dumps(ref, indent=1))
    pick = lambda tag: {k.replace(f"_{tag}", ""): v for k, v in ref.items() if k.endswith(tag)}

    main = {f"s{i}": T / f"proximity_s{i}" / "history.csv" for i in range(3) if (T / f"proximity_s{i}" / "history.csv").exists()}
    p1 = learning_curves_figure(main, OUT / "figures" / "learning_curves.png", reference=pick("300"),
                                title="NeuralBrain öğrenme eğrileri — 3 bağımsız çalıştırma (T = 300 s)")
    print("→", p1)
    summary = {"reference_validation": ref, "main_runs": {}}
    for k, path in main.items():
        meta = json.loads((path.parent / "train_config.json").read_text())
        import csv
        rows = list(csv.DictReader(path.open()))
        vals = [(int(r["generation"]), float(r["val_fitness"]), float(r["val_waste"])) for r in rows if r["val_fitness"]]
        best = max(vals, key=lambda v: v[1])
        summary["main_runs"][k] = {"val_by_gen": vals, "champion_gen": best[0], "champion_val_F": best[1],
                                   "champion_val_waste": best[2], "train": meta["train"]}

    ft = T / "finetune900_s0" / "history.csv"
    if ft.exists():
        p2 = learning_curves_figure({"ince ayar 900 s": ft}, OUT / "figures" / "finetune900.png", reference=pick("900"),
                                    title="Keşif deneyi: s0 şampiyonunun 900 s ufukla ince ayarı (doğrulama, T = 900 s)")
        print("→", p2)

    groups = {}
    for enc in ("proximity", "distance", "masked", "degrees"):
        paths = [T / f"{enc}_s{i}" / "history.csv" for i in (0, 1)]
        if all(p.exists() for p in paths):
            groups[enc] = paths
    if len(groups) > 1:
        p3, table = ablation_figure(groups, OUT / "figures" / "ablation.png", max_gen=20)
        summary["ablation"] = table
        print("→", p3)
        for enc, t in table.items():
            g = t["val_F_by_gen"]
            print(f"  {enc:10s} F@5={g.get(5, float('nan')):.3f}  F@10={g.get(10, float('nan')):.3f}  "
                  f"F@20={g.get(20, float('nan')):.3f}  eğri ort.={t['mean_val_F_over_curve']:.3f}")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "training_summary.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False))
