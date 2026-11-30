"""Genom: kopya semantiği, mutasyon, serileştirme, kurucular, fiziksel genlerin maliyeti."""

import numpy as np
import pytest

from aether.config import SimConfig
from aether.genome import (
    KIND_LOGIC,
    KIND_NEURAL,
    FounderSpec,
    Genome,
    GenomeLayout,
    clip_genes,
    founder_genomes,
    load_genomes,
    mutate,
    save_genomes,
    trait_phenotype,
)

LAY = GenomeLayout()


def test_layout_sizes():
    assert LAY.n_brain == 83 and LAY.size == 84 and LAY.theta_index == 83
    lt = GenomeLayout(traits=("vision", "motor", "metabolism"))
    assert lt.size == 87 and lt.trait_index("motor") == 85
    with pytest.raises(ValueError):
        GenomeLayout(traits=("kanat",))


def test_genome_owns_its_memory():
    src = np.arange(84, dtype=float)
    g = Genome(KIND_NEURAL, src)
    src[0] = 999.0
    assert g.values[0] == 0.0  # yapıcı kopyalar
    h = g.copy()
    h.values[1] = -5.0
    assert g.values[1] == 1.0 and not np.shares_memory(g.values, h.values)


def test_mutation_free_child_is_identical_and_parent_unchanged():
    rng = np.random.default_rng(0)
    parent = rng.normal(size=84)
    before = parent.copy()
    child, mask = mutate(parent, 0.0, 0.5, rng)
    np.testing.assert_array_equal(child, parent)
    assert not mask.any() and not np.shares_memory(child, parent)
    child2, _ = mutate(parent, 1.0, 0.5, rng)
    np.testing.assert_array_equal(parent, before)  # ebeveyn hiçbir koşulda değişmez
    assert np.all(child2 != parent)


def test_mutation_distribution():
    """Maske ~ Bernoulli(p); artışlar ~ N(0, σ²)."""
    rng = np.random.default_rng(1)
    G, p, sigma = 200_000, 0.1, 0.05
    parent = np.zeros(G)
    child, mask = mutate(parent, p, sigma, rng)
    k = mask.sum()
    assert abs(k - p * G) < 4 * np.sqrt(G * p * (1 - p))  # binom: 4σ içinde
    d = child[mask]
    assert abs(d.mean()) < 4 * sigma / np.sqrt(k)
    assert d.std() == pytest.approx(sigma, rel=0.02)
    np.testing.assert_array_equal(child[~mask], 0.0)


def test_mutation_is_deterministic_and_uses_segment_sigmas():
    s = LAY.sigma_vector(0.05, 0.2, 0.0)
    assert s[0] == 0.05 and s[LAY.theta_index] == 0.2
    a = mutate(np.zeros(84), 0.5, s, np.random.default_rng(3))
    b = mutate(np.zeros(84), 0.5, s, np.random.default_rng(3))
    np.testing.assert_array_equal(a[0], b[0])


def test_clip_genes():
    lt = GenomeLayout(traits=("vision",))
    v = np.zeros(lt.size)
    v[lt.theta_index], v[lt.trait_index("vision")], v[0] = 9.0, -3.0, 50.0
    clip_genes(v, lt)
    assert v[lt.theta_index] == 1.5 and v[lt.trait_index("vision")] == -1.0 and v[0] == 50.0


def test_serialization_roundtrip(tmp_path):
    g = Genome(KIND_LOGIC, np.random.default_rng(2).normal(size=84))
    g2, lay2 = Genome.from_dict(g.to_dict(LAY))
    np.testing.assert_array_equal(g2.values, g.values)
    assert g2.kind == KIND_LOGIC and lay2 == LAY
    path = save_genomes(tmp_path / "g.json", [g, g2], LAY, {"not": 1})
    gs, lay3, meta = load_genomes(path)
    assert len(gs) == 2 and lay3 == LAY and meta == {"not": 1}
    np.testing.assert_array_equal(gs[1].values, g.values)
    bad = g.to_dict(LAY)
    bad["values"] = bad["values"][:-1]
    with pytest.raises(ValueError):
        Genome.from_dict(bad)


def test_founders():
    rng = np.random.default_rng(0)
    gs = founder_genomes([FounderSpec("neural", 3, "random"), FounderSpec("logic", 2, theta=0.6),
                          FounderSpec("neural", 2, "models/neural_v02_s2.npz")], LAY, rng)
    assert [g.kind for g in gs] == [2, 2, 2, 1, 1, 2, 2]
    assert not np.array_equal(gs[0].values, gs[1].values)  # her rastgele kurucu kendi çekilişi
    np.testing.assert_array_equal(gs[5].values, gs[6].values)
    assert gs[3].values[LAY.theta_index] == 0.6


def test_trait_costs_prevent_free_lunch():
    """Fiziksel genler: fayda artarken maliyet de artmalı (bedava hız/algı/enerji yok)."""
    cfg = SimConfig()
    lt = GenomeLayout(traits=("vision", "motor", "metabolism"))

    def ph(**g):
        v = np.zeros(lt.size)
        for k, x in g.items():
            v[lt.trait_index(k)] = x
        return trait_phenotype(v, lt, cfg)

    base = ph()
    assert base == {"vision_range": cfg.vision_range, "accel_limit": cfg.max_accel,
                    "speed_limit": cfg.max_speed, "basal_rate": cfg.basal_cost}
    hi_v, lo_v = ph(vision=0.5), ph(vision=-0.5)
    assert hi_v["vision_range"] > base["vision_range"] and hi_v["basal_rate"] > base["basal_rate"]
    assert lo_v["basal_rate"] < base["basal_rate"]
    hi_m = ph(motor=0.5)
    assert hi_m["accel_limit"] > base["accel_limit"] and hi_m["basal_rate"] > base["basal_rate"]
    thrifty = ph(metabolism=-0.5)
    assert thrifty["basal_rate"] < base["basal_rate"] and thrifty["accel_limit"] < base["accel_limit"]
    for g in np.linspace(-1, 1, 9):  # her durumda bazal maliyet pozitif
        assert ph(vision=g, motor=g, metabolism=g)["basal_rate"] > 0
    # köşeler dahil hiçbir kombinasyon bazal maliyeti c₀·e⁻¹'in altına indiremez (neredeyse bedava yaşam yok)
    grid = np.linspace(-1, 1, 5)
    floor = min(ph(vision=a, motor=b, metabolism=c)["basal_rate"] for a in grid for b in grid for c in grid)
    assert floor >= cfg.basal_cost * np.exp(-1.0) - 1e-12
    # hız bedava değil: daha güçlü motor her zaman daha yüksek bazal maliyet
    for m in grid:
        assert ph(motor=0.5, metabolism=m)["basal_rate"] >= ph(motor=0.0, metabolism=m)["basal_rate"]
