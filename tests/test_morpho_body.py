"""V0.5: genom → fiziksel robot, kısıtlar, kütle/atalet (iki bağımsız yol), mutasyon sonrası geçerlilik, serileştirme."""

import math

import mujoco
import numpy as np
import pytest

from aether.morpho import catalog as C
from aether.morpho.body import Part, box_inertia, build_robot, composite, cyl_inertia
from aether.morpho.genome import (GENES, N_GENES, REFERENCES, Individual, Lineage, crossover_uniform, decode, encode, mutate,
                                  random_genes)
from aether.morpho.mjcf import robot_xml


def test_decode_encode_roundtrip_and_ranges():
    rng = np.random.default_rng(0)
    for x in rng.random((200, N_GENES)):
        g = decode(x)
        for gene in GENES:
            v = g[gene.name]
            assert gene.lo - 1e-12 <= v <= gene.hi + 1e-12
        # int gen bin merkezine döner; sürekliler tam
        y = encode(g)
        g2 = decode(y)
        for gene in GENES:
            assert g2[gene.name] == pytest.approx(g[gene.name], rel=1e-12, abs=1e-12)
    for ref in REFERENCES.values():
        assert decode(encode(ref)) == pytest.approx(ref)


def test_references_feasible_and_physically_consistent():
    for name, ref in REFERENCES.items():
        rb = build_robot(encode(ref))
        assert rb.feasible, (name, rb.violations)
        m, c, I = rb.mass_props()
        assert m == pytest.approx(sum(p.mass for p in rb.parts))
        assert np.all(np.linalg.eigvalsh(I) > 0)
        e = np.linalg.eigvalsh(I)  # üçgen eşitsizliği (fiziksel atalet)
        assert e[0] + e[1] >= e[2] - 1e-12
        # motor sabitleri tutarlı: stall torku ve boşta hız aynı (V, R, k)'dan
        mot = rb.motor
        assert mot.stall_torque == pytest.approx(mot.k * C.V_BUS / mot.R)
        assert mot.omega0 == pytest.approx(C.V_BUS / mot.k)
        assert mot.p_max == pytest.approx(mot.stall_torque * mot.omega0 / 4)


def test_no_zero_mass_parts_and_battery_mass_coupled():
    rng = np.random.default_rng(1)
    for x in rng.random((100, N_GENES)):
        rb = build_robot(x)
        assert all(p.mass > 0 for p in rb.parts)
        b = next(p for p in rb.parts if p.name == "batarya")
        assert b.mass == pytest.approx(rb.battery_wh / C.BATT_WH_PER_KG + C.BATT_FIXED_MASS)


def test_parallel_axis_known_values():
    # iki eşit nokta-benzeri kutu, x = ±1: Iyy = Izz ≈ 2·m·1²
    p1 = Part("a", "box", (1e-3, 1e-3, 1e-3), np.array([1.0, 0, 0]), 1.0)
    p2 = Part("b", "box", (1e-3, 1e-3, 1e-3), np.array([-1.0, 0, 0]), 1.0)
    m, c, I = composite([p1, p2])
    assert m == 2 and np.allclose(c, 0)
    assert I[1, 1] == pytest.approx(2.0, rel=1e-5) and I[2, 2] == pytest.approx(2.0, rel=1e-5)
    np.testing.assert_allclose(box_inertia(12.0, 1, 2, 3), np.diag([13.0, 10.0, 5.0]))
    np.testing.assert_allclose(cyl_inertia(2.0, 1.0, 0.0, "z"), np.diag([0.5, 0.5, 1.0]))


@pytest.mark.parametrize("seed", [0, 1, 2])
def test_mass_com_inertia_match_mujoco(seed):
    """İki bağımsız yol: Python bileşik hesabı ↔ MuJoCo'nun geometrilerden derlediği cisim ataleti."""
    rng = np.random.default_rng(seed)
    while True:
        rb = build_robot(rng.random(N_GENES))
        if rb.feasible:
            break
    body, acts, _ = robot_xml(rb)
    m = mujoco.MjModel.from_xml_string(f"<mujoco><worldbody>{body}</worldbody><actuator>{acts}</actuator></mujoco>")
    d = mujoco.MjData(m)
    mujoco.mj_forward(m, d)
    ch = m.body("chassis").id
    mc, cc, Ic = rb.mass_props(include_wheels=False)
    assert m.body_mass[ch] == pytest.approx(mc, rel=1e-9)
    np.testing.assert_allclose(m.body_ipos[ch], cc, atol=1e-9)
    R = np.zeros(9)
    mujoco.mju_quat2Mat(R, m.body_iquat[ch])
    R = R.reshape(3, 3)
    I_mj = R @ np.diag(m.body_inertia[ch]) @ R.T
    np.testing.assert_allclose(I_mj, Ic, rtol=1e-6, atol=1e-9)
    # bütün robot (tekerlekler dahil)
    assert sum(m.body_mass) == pytest.approx(rb.mass, rel=1e-9)
    com = (m.body_mass[:, None] * d.xipos).sum(0) / m.body_mass.sum()
    np.testing.assert_allclose(com, rb.mass_props()[1], atol=1e-9)


def test_violations_detect_overlaps():
    ref = dict(REFERENCES["conventional"])
    bad = {**ref, "track": ref["chassis_width"]}  # tekerlek şasinin içinde
    assert build_robot(bad).violations["tekerlek-şasi çakışması"] > 0
    bad = {**ref, "wheelbase": ref["wheel_diameter"]}  # ön ve arka tekerlek değiyor
    assert build_robot(bad).violations["ön-arka tekerlek çakışması"] > 0
    bad = {**ref, "wheelbase": ref["chassis_length"] + 0.1}  # aks şasi dışında
    assert build_robot(bad).violations["aks şasi dışında"] > 0
    bad = {**ref, "wheel_diameter": 0.10}  # yerden yükseklik 1 cm
    assert build_robot(bad).violations["yerden yükseklik"] > 0
    bad = {**ref, "battery_x": 0.0, "electronics_x": 0.0}  # ikisi de arkada
    assert build_robot(bad).violations["batarya-elektronik çakışması"] > 0
    assert not build_robot(bad).feasible


def test_mutation_and_crossover_keep_genes_valid():
    rng = np.random.default_rng(3)
    x = random_genes(rng)
    changed = 0
    for _ in range(500):
        y = mutate(x, rng, sigma=0.3, p_gene=0.5, p_discrete=0.3)
        assert np.all((y >= 0) & (y <= 1))
        rb = build_robot(y)  # her zaman kurulabilir; uygulanabilirlik ayrı raporlanır
        assert isinstance(rb.feasible, bool) and all(np.isfinite(v) for v in rb.violations.values())
        changed += int(not np.array_equal(x, y))
        a, b = crossover_uniform(x, y, rng)
        assert np.all((a >= 0) & (a <= 1)) and np.all(np.sort(np.r_[a, b]) == np.sort(np.r_[x, y]))
    assert changed > 400


def test_individual_json_roundtrip_and_lineage():
    rng = np.random.default_rng(4)
    ind = Individual(7, random_genes(rng), rng.standard_normal(5), (3, 4), 2, "sbx+mut", {"not": "x"})
    back = Individual.from_json(ind.to_json())
    assert np.array_equal(back.body, ind.body) and np.array_equal(back.brain, ind.brain)
    assert back.parents == (3, 4) and back.generation == 2 and back.op == "sbx+mut"
    lin = Lineage()
    for i, par in enumerate([(), (), (0,), (0, 1), (2, 3)]):
        lin.add(Individual(i, np.zeros(N_GENES), None, par, 0))
    assert set(lin.ancestors(4)) == {0, 1, 2, 3}
    assert Lineage.from_dict(lin.to_dict()).ancestors(4) == lin.ancestors(4)


def test_static_tip_angle_formula():
    rb = build_robot(encode(REFERENCES["conventional"]))
    _, c, _ = rb.mass_props()
    h = rb.r + c[2]
    t = rb.static_tip_angles()
    assert t["left"] == pytest.approx(math.degrees(math.atan2(rb.track / 2 + rb.wheel_width / 2 - c[1], h)))
    assert t["forward"] == pytest.approx(math.degrees(math.atan2(rb.wheelbase / 2 - c[0], h)))
    fl, rl = rb.axle_loads()
    assert fl + rl == pytest.approx(rb.mass * C.G)
    assert rb.wheel_static_loads().sum() == pytest.approx(rb.mass * C.G)
