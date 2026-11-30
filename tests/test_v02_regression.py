"""V0.2 deney sonuçlarının yeniden üretilebilirliği: kayıtlı bir test koşusu birebir aynı çıkmalı."""

import csv
from pathlib import Path

from aether.brain import BrainSpec
from aether.config import SimConfig
from aether.experiments.batch import _run

ROOT = Path(__file__).resolve().parents[1]


def test_saved_v02_comparison_run_reproduces_exactly():
    rows = {(r["brain"], r["seed"]): r for r in csv.DictReader((ROOT / "results/v0.2/compare/runs.csv").open())}
    saved = rows[("neural-s2", "10007")]
    m = _run((BrainSpec("neural", weights=str(ROOT / "models/neural_v02_s2.npz"), name="neural-s2"), 10_007,
              SimConfig(), 27_000))["metrics"]
    for k in ("waste_pct", "rmst_s", "food_eaten", "movement_cost", "useful", "death_rate"):
        assert float(saved[k]) == m[k], k
