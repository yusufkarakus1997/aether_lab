"""V0.5: Pareto baskınlığı, baskınlanmayan sıralama, hiperhacim; eşit bütçe; checkpoint'ten devam; dışa aktarma."""

import itertools
import json
import shutil

import mujoco
import numpy as np
import pytest

from aether.morpho.body import build_robot
from aether.morpho.control import NeuralController
from aether.morpho.export import export_design
from aether.morpho.genome import REFERENCES, encode
from aether.morpho.optim import OptConfig, Run, poly_mutation, sbx, select_best
from aether.morpho.pareto import (constrained_dominates, crowding_distance, dominates, hypervolume, nondominated_sort,
                                  pareto_indices)


def test_dominance_cases():
    assert dominates([1, 2], [2, 2]) and not dominates([2, 2], [1, 2])
    assert not dominates([1, 2], [1, 2])  # eşit: baskınlamaz
    assert not dominates([1, 3], [2, 2]) and not dominates([2, 2], [1, 3])
    assert constrained_dominates([9, 9], [0, 0], 0.0, 0.1)  # uygulanabilir her zaman kazanır
    assert constrained_dominates([9, 9], [0, 0], 0.1, 0.2)  # ikisi de değilse küçük ihlal
    assert not constrained_dominates([0, 0], [9, 9], 0.2, 0.1)


def _brute_fronts(F):
    left = set(range(len(F)))
    fronts = []
    while left:
        fr = [i for i in left if not any(dominates(F[j], F[i]) for j in left if j != i)]
        fronts.append(sorted(fr))
        left -= set(fr)
    return fronts


@pytest.mark.parametrize("seed", range(5))
def test_nondominated_sort_matches_brute_force(seed):
    rng = np.random.default_rng(seed)
    F = rng.integers(0, 6, (40, 3)).astype(float)  # eşitlikler dahil
    assert [sorted(f) for f in nondominated_sort(F)] == _brute_fronts(F)
    assert sorted(pareto_indices(F).tolist()) == _brute_fronts(F)[0]


def test_crowding_extremes_infinite():
    F = np.array([[0, 3], [1, 2], [2, 1], [3, 0]], float)
    d = crowding_distance(F)
    assert np.isinf(d[0]) and np.isinf(d[3]) and d[1] == pytest.approx(d[2])


def test_hypervolume_exact_values():
    assert hypervolume([[0, 0]], [1, 1]) == pytest.approx(1.0)
    assert hypervolume([[0, 0.5], [0.5, 0]], [1, 1]) == pytest.approx(0.75)
    assert hypervolume([[0.5, 0.5, 0.5]], [1, 1, 1]) == pytest.approx(0.125)
    rng = np.random.default_rng(0)
    P = rng.random((12, 3))
    mc = rng.random((200_000, 3))
    dom = np.zeros(len(mc), bool)
    for p in P:
        dom |= np.all(mc >= p, axis=1)
    assert hypervolume(P, [1, 1, 1]) == pytest.approx(dom.mean(), abs=4e-3)


def test_variation_operators_bounded():
    rng = np.random.default_rng(1)
    for _ in range(200):
        a, b = rng.random(15), rng.random(15)
        c1, c2 = sbx(a, b, rng)
        m = poly_mutation(c1, rng, p=0.5)
        assert np.all((c1 >= 0) & (c1 <= 1)) and np.all((m >= 0) & (m <= 1)) and np.all((c2 >= 0) & (c2 <= 1))


CFG = OptConfig(pop=6, k_train=2, budget=40)


@pytest.mark.parametrize("arm", ["brain", "body", "coevo", "random"])
def test_equal_budget_never_exceeded(arm):
    r = Run(arm, "A", 12, CFG).run()
    assert CFG.budget - CFG.k_train < r.used <= CFG.budget
    assert sum(c.cost for c in r.archive) == r.used
    assert all(c.cost in (0, CFG.k_train) for c in r.archive)


def test_checkpoint_resume_identical(tmp_path):
    full = Run("coevo", "A", 13, CFG).run()
    ck = str(tmp_path / "ck.pkl")
    part = Run("coevo", "A", 13, CFG, ckpt=ck)
    part.step()
    part.step()
    del part
    resumed = Run.load(ck).run()
    assert [c.id for c in resumed.archive] == [c.id for c in full.archive]
    assert all(np.array_equal(a.F, b.F) and np.array_equal(a.brain, b.brain) for a, b in zip(resumed.archive, full.archive))
    assert select_best(resumed.archive).id == select_best(full.archive).id


def test_same_seed_shares_training_courses_and_initial_brains():
    a, b = Run("brain", "D", 21, CFG), Run("coevo", "D", 21, CFG)
    assert [c.name() for c in a.courses] == [c.name() for c in b.courses]
    assert np.array_equal(a._random_brain(), b._random_brain())


def test_export_and_reload(tmp_path):
    body = encode(REFERENCES["conventional"])
    rb = build_robot(body)
    brain = NeuralController.init_params(np.random.default_rng(0))
    out = export_design(tmp_path / "x", body, brain, "coevo", {"id": 3, "env": "A"})
    g = json.loads((out / "genome.json").read_text())
    assert np.allclose(g["body_genes"], body) and np.allclose(g["brain"], brain)
    for f in ("robot_mjcf.xml", "robot.urdf"):
        m = mujoco.MjModel.from_xml_path(str(out / f))
        assert sum(m.body_mass) == pytest.approx(rb.mass, rel=1e-6)
    ctl = json.loads((out / "controller.json").read_text())
    nn = NeuralController(brain)
    assert np.allclose(ctl["W1"], nn.W1) and ctl["layers"] == [14, 12, 2]
    stl = (out / "robot.stl").read_text()
    assert stl.startswith("solid") and stl.count("facet normal") > 100
    assert "üretime hazır DEĞİLDİR" in (out / "report.md").read_text()
    if shutil.which("check_urdf") or __import__("os").path.exists("/opt/ros/jazzy/bin/check_urdf"):
        import os
        import subprocess
        env = dict(os.environ)
        env["LD_LIBRARY_PATH"] = ":".join(str(p) for p in __import__("pathlib").Path("/opt/ros/jazzy/opt").glob("*/lib")) + ":/opt/ros/jazzy/lib"
        r = subprocess.run(["/opt/ros/jazzy/bin/check_urdf", str(out / "robot.urdf")], capture_output=True, text=True, env=env)
        assert "Successfully Parsed" in r.stdout


def test_export_report_handles_no_success(tmp_path):
    """Hiç başarılı parkuru olmayan tasarım (JSON'da time_succ = null) raporu bozmamalı; geçerli başarı gösterilmeli."""
    h = {"n": 10, "success": 0.0, "valid_success": 0.0, "time_succ": None, "jpm": 950.0, "energy_succ": None, "tipped": 0.0,
         "stuck": 1.0, "collisions": 3.0, "viol_kinds": [], "peak_torque": 1.0, "rms_torque": 0.5, "peak_power": 50.0,
         "thermal_max": 0.1, "peak_batt_current": 2.0, "energy_max": 3000.0}
    ev = {"home": h, "transfer": {"A": {**h, "success": 1.0, "valid_success": 0.0, "time_succ": 3.1, "viol_kinds": ["hız sınırı"]}},
          "robust": {"nominal": h}}
    out = export_design(tmp_path / "y", encode(REFERENCES["conventional"]), None, "body", {"env": "D"}, ev)
    rep = (out / "report.md").read_text()
    assert "| ev (D) | 0.00 | 0.00 | — | 950 |" in rep
    assert "| A | 0.00 | 1.00 | 3.1 |" in rep and "hız sınırı" in rep


def test_pareto_of_random_points_is_mutually_nondominated():
    rng = np.random.default_rng(9)
    F = rng.random((60, 3))
    idx = pareto_indices(F)
    for i, j in itertools.permutations(idx, 2):
        assert not dominates(F[i], F[j])
