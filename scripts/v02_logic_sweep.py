"""LogicBrain açlık eşiği taraması: θ ∈ {0.3 … 1.0}, 20 tarama seed'i, 900 s.

Hipotez (docs/MATEMATIK_V02.md §2): θ ≤ 0.75 iken israf ≈ 0; θ küçüldükçe
hayatta kalma bir noktadan sonra düşer (tampon enerji azalır).

Seed'ler: 20 000–20 019 ("tarama" kümesi). Eğitim, doğrulama ve test
kümelerinden ayrı; θ = 0.75 analitik olarak seçildiği için bu tarama
LogicBrain'i test setine göre ayarlamak anlamına gelmez.

    .venv/bin/python scripts/v02_logic_sweep.py
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from aether.brain import BrainSpec  # noqa: E402
from aether.config import SimConfig  # noqa: E402
from aether.experiments.batch import compare, summarize, write_outputs  # noqa: E402

THRESHOLDS = (0.3, 0.4, 0.5, 0.6, 0.7, 0.75, 0.8, 0.9, 1.0)
SWEEP_SEEDS = tuple(range(20_000, 20_020))
STEPS = 27_000

if __name__ == "__main__":
    out = ROOT / "results" / "v0.2" / "logic_sweep"
    specs = [BrainSpec("instinct")] + [BrainSpec("logic", hunger_threshold=t) for t in THRESHOLDS]
    cfg = SimConfig()
    res = compare(specs, SWEEP_SEEDS, cfg, STEPS)
    summary = summarize(res, baseline="instinct")
    write_outputs(out, res, summary, cfg, specs, STEPS)
    from aether.experiments.plots import threshold_sweep_figure

    print("[sweep] grafik →", threshold_sweep_figure(summary, THRESHOLDS, out / "figures" / "logic_sweep.png"))
    for t in THRESHOLDS:
        b = summary["brains"][f"logic(θ={t:g})"]
        print(f"θ={t:<5g} israf={b['waste_pct']['mean']:5.1f}%  RMST={b['rmst_s']['mean']:6.1f}s  "
              f"ölüm={b['death_rate']['mean']:5.1f}%  son canlı={b['final_alive']['mean']:5.1f}")
    i = summary["brains"]["instinct"]
    print(f"instinct  israf={i['waste_pct']['mean']:5.1f}%  RMST={i['rmst_s']['mean']:6.1f}s  ölüm={i['death_rate']['mean']:5.1f}%")
