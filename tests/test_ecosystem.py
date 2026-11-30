"""Ekosistem: üreme, kalıtım, soy, enerji, sıra, yok oluş, checkpoint, müdahale, performans."""

import time
import tracemalloc

import numpy as np
import pytest

from aether.brain import BrainSpec
from aether.config import SimConfig
from aether.ecosystem import EcoConfig, EvoWorld, load_checkpoint, replay, save_checkpoint
from aether.genome import FounderSpec
from aether.world import World

S2 = "models/neural_v02_s2.npz"
NEURAL30 = (FounderSpec("neural", 30, S2),)


def _evo(seed=31_000, steps=0, eco=None, founders=NEURAL30, cfg=None):
    w = EvoWorld(cfg or SimConfig(seed=seed), eco or EcoConfig(), founders)
    if steps:
        w.run(steps, stop_on_extinction=False)
    return w


@pytest.fixture(scope="module")
def evolved():
    """Doğum ve ölümlerin olduğu, paylaşılan 300 s'lik bir koşu."""
    return _evo(seed=31_002, steps=9000)


# ------------------------------------------------- geriye uyumluluk
def test_no_reproduction_instinct_equals_v02_world_bitwise():
    w0 = World(SimConfig(seed=7))
    w0.run(1500, stop_on_extinction=False)
    e0 = EvoWorld(SimConfig(seed=7), EcoConfig(capacity=30, reproduction=False), (FounderSpec("instinct", 30),))
    e0.run(1500, stop_on_extinction=False)
    a, b = w0.snapshot(), e0.snapshot()
    for k in ("pos", "heading", "speed", "energy", "alive", "food", "wander", "ledger_gross"):
        np.testing.assert_array_equal(a[k], b[k], err_msg=k)


def test_neural_clone_population_matches_v02_neural_world_short_horizon():
    """Toplu (einsum) ileri yayılım ile V0.2 matris çarpımı ≤ 1e-9 farkla aynı."""
    w0 = World(SimConfig(seed=3), brain=BrainSpec("neural", weights=S2).factory())
    e0 = EvoWorld(SimConfig(seed=3), EcoConfig(capacity=30, reproduction=False), NEURAL30)
    w0.run(60)
    e0.run(60)
    np.testing.assert_allclose(e0.population.pos, w0.population.pos, atol=1e-9)


def test_rng_streams_are_independent_of_reproduction_params():
    a = _evo(eco=EcoConfig(mutation_prob=0.0))
    b = _evo(eco=EcoConfig(mutation_prob=0.5, mutation_sigma=0.3, repro_energy=95))
    np.testing.assert_array_equal(a.population.pos, b.population.pos)
    np.testing.assert_array_equal(a.food.pos, b.food.pos)


# ------------------------------------------------------- kimlik ve soy
def test_unique_ids_and_slot_mapping(evolved):
    reg = evolved.registry
    assert len(reg) > evolved.n_founders  # doğum oldu
    live = evolved.living()
    ids = evolved.slot_id[live]
    assert len(set(ids.tolist())) == len(ids)
    for s, i in zip(live, ids):
        assert reg.slot[i] == s and np.isnan(reg.death[i])
    assert set(reg.alive_ids()) == set(ids.tolist())


def test_lineage_consistency(evolved):
    reg = evolved.registry
    for i in range(len(reg)):
        p = reg.parent[i]
        if p < 0:
            assert reg.generation[i] == 0 and reg.root[i] == i
            continue
        assert p < i
        assert reg.generation[i] == reg.generation[p] + 1
        assert reg.root[i] == reg.root[p]
        assert reg.birth[p] < reg.birth[i]
        assert np.isnan(reg.death[p]) or reg.death[p] >= reg.birth[i]  # ebeveyn doğumda yaşıyordu
        assert i in reg.children[p]
    for p, kids in reg.children.items():
        assert reg.n_offspring[p] == len(kids)
        assert len(reg.repro_times[p]) == len(kids)
    chain = reg.ancestry(len(reg) - 1)
    assert reg.parent[chain[0]] == -1 and len(chain) == reg.generation[len(reg) - 1] + 1


def test_inheritance_without_mutation_is_exact():
    w = _evo(seed=31_003, steps=6000, eco=EcoConfig(mutation_prob=0.0))
    reg = w.registry
    assert len(reg) > w.n_founders
    for i in range(w.n_founders, len(reg)):
        np.testing.assert_array_equal(reg.genome[i], reg.genome[reg.parent[i]])
        assert reg.n_mutated[i] == 0
    assert w.evo.series["diversity"][-1] == 0.0  # klonlar + mutasyon yok ⇒ çeşitlilik 0


def test_parent_genome_unchanged_and_children_mutated(evolved):
    reg = evolved.registry
    # kurucu genomları başlangıçtaki modelle aynı kalmış olmalı (yavrular kopya)
    from aether.brain.neural import load_model

    model = load_model(S2)["params"]
    for i in range(evolved.n_founders):
        np.testing.assert_array_equal(reg.genome[i][:83], model)
    for s in evolved.living():
        np.testing.assert_array_equal(evolved.genomes[s], reg.genome[evolved.slot_id[s]])
    changed = [i for i in range(evolved.n_founders, len(reg)) if reg.n_mutated[i] > 0]
    assert changed
    i = changed[0]
    diff = np.flatnonzero(reg.genome[i] != reg.genome[reg.parent[i]])
    assert len(diff) == reg.n_mutated[i]


# ------------------------------------------------------- enerji
def test_reproduction_energy_accounting_unit():
    eco = EcoConfig(maturity_age=0.0, cooldown=0.0)
    w = _evo(eco=eco)
    p = w.population
    p.energy[:30] = 50.0  # yalnızca yaşayan slotlar
    p.energy[0] = 95.0
    w.ledger.initial[:] = p.energy  # elle ayarı deftere başlangıç olarak bildir
    w.step()
    child = w.living()[-1]
    assert w.population.alive.sum() == 31 and child == 30
    assert w.population.energy[child] == eco.offspring_energy
    assert w.ledger.repro_cost[0] == eco.repro_cost
    # ebeveyn: 95 − metabolizma − (40 + 10)
    assert w.population.energy[0] < 95.0 - 50.0 + 1e-9
    assert abs(w.ledger.closure_error(w.population.energy)) < 1e-9


def test_energy_conservation_over_evolution(evolved):
    assert abs(evolved.ledger.closure_error(evolved.population.energy)) < 1e-6
    assert evolved.food_balance_error() == 0
    assert evolved.ledger.repro_cost.sum() == pytest.approx(10.0 * (len(evolved.registry) - evolved.n_founders))


# ------------------------------------------------ sıra, kapasite, yok oluş
def test_deaths_free_slots_before_births_in_same_step():
    eco = EcoConfig(capacity=30, maturity_age=0.0, cooldown=0.0)
    w = _evo(eco=eco)
    p = w.population
    p.energy[:30] = 50.0
    p.energy[5] = 1e-6  # bu adımda ölecek
    p.energy[9] = 95.0  # bu adımda üreyecek; kapasite dolu
    old_id = int(w.slot_id[5])
    w.step()
    assert not np.isnan(w.registry.death[old_id])
    new_id = int(w.slot_id[5])
    assert new_id != old_id and w.registry.parent[new_id] == int(w.slot_id[9])
    assert w.registry.death[old_id] == w.registry.birth[new_id] == w.time


def test_capacity_is_respected_and_reported():
    w = _evo(seed=31_004, steps=6000, eco=EcoConfig(capacity=32, maturity_age=5.0, cooldown=5.0, repro_energy=60))
    assert w.evo.arrays()["pop"].max() <= 32
    assert w.cap_blocked > 0 and w.events.of_type("capacity_reached")


def test_extinction_is_recorded_and_nothing_is_added():
    cfg = SimConfig(seed=31_005, food_init=0, food_spawn_rate=0.0)
    w = _evo(cfg=cfg)
    w.run(4000, stop_on_extinction=False)
    assert w.extinct
    n = len(w.registry)
    w.run(500, stop_on_extinction=False)
    assert len(w.registry) == n and not w.population.alive.any()
    assert len(w.events.of_type("extinction")) == 1
    assert len(w.events.of_type("lineage_extinct")) == 30


# --------------------------------------------- checkpoint ve müdahale
def test_checkpoint_resume_is_bitwise_identical(tmp_path):
    a = _evo(seed=31_006, steps=1200)
    b = _evo(seed=31_006, steps=600)
    path = save_checkpoint(b, tmp_path / "cp.pkl")
    c = load_checkpoint(path)
    c.run(600, stop_on_extinction=False)
    sa, sc = a.snapshot(), c.snapshot()
    for k in sa:
        np.testing.assert_array_equal(sa[k], sc[k], err_msg=k)
    assert a.registry.parent == c.registry.parent and a.registry.birth == c.registry.birth
    np.testing.assert_array_equal(a.evo.arrays()["pop"], c.evo.arrays()["pop"])


def test_checkpoint_rejects_foreign_files(tmp_path):
    import pickle

    p = tmp_path / "x.pkl"
    p.write_bytes(pickle.dumps({"format": "başka"}))
    with pytest.raises(ValueError):
        load_checkpoint(p)


def test_interventions_are_logged_and_replayable():
    cfg, eco = SimConfig(seed=31_007), EcoConfig()
    w = EvoWorld(cfg, eco, NEURAL30)
    w.run(300)
    w.intervene(source="ui", mutation_prob=0.3, food_spawn_rate=4.0)
    w.run(300)
    w.intervene(source="ui", repro_energy=80.0)
    w.run(300)
    ev = w.events.of_type("intervention")
    assert [e["param"] for e in ev] == ["mutation_prob", "food_spawn_rate", "repro_energy"]
    assert ev[0]["step"] == 300 and ev[0]["old"] == 0.1 and ev[0]["new"] == 0.3 and "wall" in ev[0]
    r = replay(cfg, eco, NEURAL30, w.events.events, 900)
    for k, v in w.snapshot().items():
        np.testing.assert_array_equal(r.snapshot()[k], v, err_msg=k)
    with pytest.raises(ValueError):
        w.intervene(radius=3)
    with pytest.raises(ValueError):
        w.intervene(repro_energy=10.0)  # ebeveyn üreyince ölürdü


def test_eco_config_validation():
    with pytest.raises(ValueError):
        EcoConfig(repro_energy=45, offspring_energy=40, repro_cost=10)
    with pytest.raises(ValueError):
        EcoConfig(mutation_prob=1.5)
    with pytest.raises(ValueError):
        EvoWorld(SimConfig(), EcoConfig(capacity=10), NEURAL30)


# -------------------------------------------- strateji, besin, fiziksel gen
def test_mixed_strategies_and_theta_gene():
    founders = (FounderSpec("instinct", 10), FounderSpec("logic", 10, theta=0.75), FounderSpec("neural", 10, S2))
    w = EvoWorld(SimConfig(seed=31_008), EcoConfig(), founders)
    w.run(3000, stop_on_extinction=False)
    s = w.evo.arrays()
    assert s["n_instinct"][0] == s["n_logic"][0] == s["n_neural"][0] == 10
    reg = w.registry
    for i in range(w.n_founders, len(reg)):
        assert reg.kind[i] == reg.kind[reg.parent[i]]  # strateji kalıtılır, mutasyona uğramaz
    assert np.isfinite(s["theta_mean"][0]) and s["theta_mean"][0] == pytest.approx(0.75)


def test_patch_food_concentrates_and_density_sums_to_one():
    w = EvoWorld(SimConfig(seed=31_009), EcoConfig(food_pattern="patches", patch_sigma=60.0), NEURAL30)
    f = w.food
    d = np.min(np.linalg.norm(f.pos[:, None, :] - f.centers[None], axis=-1), axis=1)
    assert np.mean(d < 120.0) > 0.6  # uniform'da bu oran ~%25 olurdu
    grid = f.density_grid(40, 28)
    assert grid.shape == (28, 40) and grid.sum() == pytest.approx(1.0)
    m = f.cfg.food_radius
    assert (f.pos >= m).all() and (f.pos[:, 0] <= f.cfg.world_width - m).all()


def test_trait_genes_drive_individual_physics():
    eco = EcoConfig(traits=("vision", "motor", "metabolism"), trait_sigma=0.3, maturity_age=10, cooldown=10)
    w = EvoWorld(SimConfig(seed=31_010), eco, NEURAL30)
    w.run(3000, stop_on_extinction=False)
    p = w.population
    a = p.alive
    assert p.speed_limit is not None
    assert (p.speed[a] <= p.speed_limit[a] + 1e-12).all()
    assert abs(w.ledger.closure_error(p.energy)) < 1e-6
    if len(w.registry) > w.n_founders:
        assert np.std(p.vision_range[a]) > 0 or np.std(p.basal_rate[a]) > 0


# -------------------------------------------------- uzun koşu: bellek ve süre
def test_long_run_memory_and_speed():
    w = _evo(seed=31_011, steps=600)
    tracemalloc.start()
    m0 = tracemalloc.get_traced_memory()[0]
    t0 = time.perf_counter()
    w.run(6000, stop_on_extinction=False)
    dt = (time.perf_counter() - t0) / 6000
    grow = (tracemalloc.get_traced_memory()[0] - m0) / 1e6
    tracemalloc.stop()
    assert dt < 3e-3, f"adım başına {dt * 1e3:.2f} ms"
    assert grow < 25.0, f"200 s'de {grow:.1f} MB büyüme"
