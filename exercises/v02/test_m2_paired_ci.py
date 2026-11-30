"""Görev M2 testleri. Çalıştır:  ./test.sh exercises/v02/test_m2_paired_ci.py -v"""

import csv
import json
import math
from pathlib import Path

import numpy as np
import pytest

import m2_paired_ci as m
from aether.experiments.stats import paired_difference

ROOT = Path(__file__).resolve().parents[2]


def test_mean_sd_known_values():
    mean, sd = m.mean_sd(np.array([1, 2, 3, 4, 5], dtype=float))
    assert mean == 3.0
    assert sd == pytest.approx(math.sqrt(2.5)), "paydada n − 1 olmalı (Bessel)"


def test_paired_hand_example():
    # d = [2, 3, 4] → ortalama 3, s = 1, n = 3, t(2) = 4.303
    mean, lo, hi = m.paired_ci95(np.array([3, 5, 7.0]), np.array([1, 2, 3.0]))
    half = 4.303 / math.sqrt(3)
    assert (mean, lo, hi) == pytest.approx((3.0, 3.0 - half, 3.0 + half))


@pytest.mark.parametrize("n", [5, 12, 30, 35, 200])
def test_matches_reference(n):
    """n = 35 → tabloda df 34 yok, df 30 kullanılmalı; n = 200 → 1.960."""
    rng = np.random.default_rng(n)
    a, b = rng.normal(1.0, 2.0, n), rng.normal(0.0, 2.0, n)
    mean, lo, hi = m.paired_ci95(a, b)
    r = paired_difference(a, b)
    assert (mean, lo, hi) == pytest.approx((r["mean"], r["ci95_lo"], r["ci95_hi"]))


def test_pairing_narrows_interval_when_correlated():
    rng = np.random.default_rng(7)
    env = rng.normal(0, 10, 30)  # ortak "ortam zorluğu"
    a = env + 1.0 + rng.normal(0, 0.5, 30)
    b = env + rng.normal(0, 0.5, 30)
    _, lo, hi = m.paired_ci95(a, b)
    assert lo > 0, "fark eşleştirilmiş analizde anlamlı olmalı"
    _, sa = m.mean_sd(a)
    _, sb = m.mean_sd(b)
    independent_half = 2.045 * math.sqrt(sa**2 / 30 + sb**2 / 30)
    assert (hi - lo) / 2 < 0.2 * independent_half


def test_reproduces_v02_report_number():
    """V0.2 raporu: neural-s1 − instinct israf farkı −30.48 [−31.44, −29.52]."""
    rows = list(csv.DictReader((ROOT / "results/v0.2/compare/runs.csv").open()))

    def get(brain):
        return np.array([float(r["waste_pct"]) for r in sorted((r for r in rows if r["brain"] == brain), key=lambda r: int(r["seed"]))])

    mean, lo, hi = m.paired_ci95(get("neural-s1"), get("instinct"))
    s = json.loads((ROOT / "results/v0.2/compare/summary.json").read_text())["paired_vs_baseline"]["neural-s1"]["waste_pct"]
    assert (mean, lo, hi) == pytest.approx((s["mean"], s["ci95_lo"], s["ci95_hi"]), abs=1e-9)
