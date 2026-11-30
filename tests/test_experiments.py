"""İstatistik, ölçümler ve toplu koşucu."""

import csv
import json
import math

import numpy as np
import pytest

from aether.brain import BrainSpec
from aether.config import SimConfig
from aether.experiments.batch import compare, summarize, write_outputs
from aether.experiments.metrics import episode_metrics
from aether.experiments.stats import band, describe, paired_difference, t_crit95
from aether.learning.fitness import survival_fitness
from aether.world import World


# ------------------------------------------------------------ istatistik
def test_t_critical_values():
    assert t_crit95(29) == 2.045
    assert t_crit95(35) == 2.042  # tablo arası → küçük df (ihtiyatlı)
    assert t_crit95(10_000) == 1.960
    assert math.isnan(t_crit95(0))


def test_describe_known_values():
    d = describe([1, 2, 3, 4, 5])
    assert d["mean"] == 3 and d["sd"] == pytest.approx(math.sqrt(2.5))
    assert d["ci95_hi"] - d["mean"] == pytest.approx(2.776 * math.sqrt(2.5) / math.sqrt(5))


def test_paired_beats_independent_when_correlated():
    rng = np.random.default_rng(0)
    env = rng.normal(0, 10, 30)  # ortak ortam etkisi
    a = env + 1.0 + rng.normal(0, 0.5, 30)
    b = env + rng.normal(0, 0.5, 30)
    p = paired_difference(a, b)
    da, db = describe(a), describe(b)
    assert p["significant"] and p["ci95_lo"] > 0
    assert (p["ci95_hi"] - p["ci95_lo"]) < 0.2 * ((da["ci95_hi"] - da["ci95_lo"]) + (db["ci95_hi"] - db["ci95_lo"]))


def test_band_shape():
    m = np.arange(12, dtype=float).reshape(3, 4)
    mean, lo, hi = band(m)
    np.testing.assert_allclose(mean, m.mean(axis=0))
    assert (lo <= mean).all() and (hi >= mean).all()


# --------------------------------------------------------------- ölçümler
def test_equivalent_initial_conditions_across_brains():
    cfg = SimConfig(seed=10_001)
    worlds = [World(cfg, brain=BrainSpec(k).factory()) for k in ("instinct", "logic", "neural")]
    for w in worlds[1:]:
        np.testing.assert_array_equal(w.population.pos, worlds[0].population.pos)
        np.testing.assert_array_equal(w.population.energy, worlds[0].population.energy)
        np.testing.assert_array_equal(w.food.pos, worlds[0].food.pos)


def test_episode_metrics_consistency():
    w = World(SimConfig(seed=5))
    w.run(3000)
    m = episode_metrics(w, 100.0)
    assert m["useful"] == pytest.approx(m["gross"] - m["waste"])
    assert m["waste_pct"] == pytest.approx(100 * m["waste"] / m["gross"])
    assert m["rmst_s"] == pytest.approx(100.0 * survival_fitness(w, 100.0))
    assert abs(m["ledger_error"]) < 1e-6 and m["food_error"] == 0
    assert 0 <= m["death_rate"] <= 100


# ------------------------------------------------------------ toplu koşu
def test_batch_compare_outputs(tmp_path):
    specs = [BrainSpec("instinct"), BrainSpec("logic", hunger_threshold=0.75)]
    cfg = SimConfig()
    res = compare(specs, [10_000, 10_001], cfg, steps=600, workers=1, log=lambda *_: None)
    assert len(res) == 4
    s = summarize(res, baseline="instinct")
    assert set(s["brains"]) == {"instinct", "logic(θ=0.75)"}
    assert "waste_pct" in s["paired_vs_baseline"]["logic(θ=0.75)"]
    write_outputs(tmp_path, res, s, cfg, specs, 600)
    rows = list(csv.DictReader((tmp_path / "runs.csv").open()))
    assert len(rows) == 4 and {"brain", "seed", "waste_pct", "rmst_s"} <= set(rows[0])
    summary = json.loads((tmp_path / "summary.json").read_text())
    assert summary["meta"]["seeds"] == [10_000, 10_001]
    assert (tmp_path / "population.csv").exists() and (tmp_path / "raw.npz").exists()

    pytest.importorskip("matplotlib")
    from aether.experiments.plots import comparison_figures

    for p in comparison_figures(tmp_path):
        assert p.exists() and p.stat().st_size > 10_000


# ---------------------------------------------------------------- yoklama
def test_probe_detects_energy_dependent_turning(tmp_path):
    """Elle kurulan ağ: h₀ = tanh(E), dönüş = ω·tanh(−3·h₀ + 1) → enerji arttıkça besinden uzaklaşır."""
    from aether.brain.neural import save_model, unpack
    from aether.experiments.probe import network_outputs

    theta = np.zeros(83)
    (W1, b1), (W2, b2) = unpack(theta, (6, 8, 3))  # görünümler: θ'ya yazar
    W1[0, 0] = 1.0
    W2[1, 0], b2[1] = -3.0, 1.0
    path = save_model(tmp_path / "m.npz", theta, "proximity", (8,), {})
    out = network_outputs(path, np.array([0.0, 0.5, 1.0]), 60.0, 30.0, 0.3)
    assert out["turn"][0] > 0 > out["turn"][2]
    np.testing.assert_allclose(out["eat_logit"], 0.0)


def test_contact_profile_instinct_always_intends_to_eat():
    from aether.experiments.probe import contact_eat_profile

    p = contact_eat_profile(BrainSpec("instinct"), [10_000], 600, np.arange(0, 105, 5.0))
    f = np.asarray(p["fraction"])
    assert np.nansum(p["contact"]) > 0
    np.testing.assert_allclose(f[np.isfinite(f)], 1.0)
