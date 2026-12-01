"""CivWorld: eski davranış, checkpoint determinizmi (hafıza dahil), yok oluş, muhasebe, müdahale ve yeniden oynatma,
çevre senaryoları, uzun koşuda bellek."""

import time
import tracemalloc
from dataclasses import replace

import numpy as np
import pytest

from aether.brain.social import SocialLayout
from aether.civilization import CivWorld, MovingPatchFood, ScenarioConfig, cycle_scale, replay_civ
from aether.comm import CommConfig
from aether.config import SimConfig
from aether.ecosystem import EcoConfig, load_checkpoint, save_checkpoint
from aether.experiments.civ_batch import FULL, conditions, fork_metrics
from aether.experiments.evo_batch import S2
from aether.genome import FounderSpec

F30 = (FounderSpec("neural", 30, S2),)


def _full(seed, arch="rnn", steps=0, **civ_kw):
    w = CivWorld(SimConfig(seed=seed), EcoConfig(), F30, SocialLayout(arch=arch), replace(FULL, **civ_kw))
    if steps:
        w.run(steps, stop_on_extinction=False)
    return w


def test_full_world_conserves_energy_and_food():
    w = _full(41_907, steps=6000)
    assert abs(w.ledger.closure_error(w.population.energy)) < 1e-6
    assert w.food_balance_error() == 0
    assert w.ledger.share_out.sum() > 0 and w.ledger.signal.sum() > 0
    assert w.ledger.share_out.sum() - w.ledger.share_in.sum() == pytest.approx(w.ledger.share_loss.sum())


def test_checkpoint_resume_bitwise_including_hidden_state(tmp_path):
    a = _full(41_908, steps=3000)
    b = _full(41_908, steps=1500)
    c = load_checkpoint(save_checkpoint(b, tmp_path / "cp.pkl"))
    np.testing.assert_array_equal(c.brain.h, b.brain.h)
    c.run(1500, stop_on_extinction=False)
    sa, sc = a.snapshot(), c.snapshot()
    for k in sa:
        np.testing.assert_array_equal(sa[k], sc[k], err_msg=k)
    np.testing.assert_array_equal(a.brain.h, c.brain.h)
    np.testing.assert_array_equal(a.last_signals, c.last_signals)
    assert a.registry.parent == c.registry.parent
    assert a.social_rec.window("share", 0, 1e9) == c.social_rec.window("share", 0, 1e9)


def test_same_seed_same_result_and_comm_modes_share_initial_world():
    a, b = _full(41_909, steps=900), _full(41_909, steps=900)
    for k, v in a.snapshot().items():
        np.testing.assert_array_equal(v, b.snapshot()[k])
    c = _full(41_909, comm=CommConfig(mode="off"))
    np.testing.assert_array_equal(c.population.pos, _full(41_909).population.pos)  # ortak başlangıç


def test_extinction_recorded_and_nothing_added():
    w = CivWorld(SimConfig(seed=41_910, food_init=0, food_spawn_rate=0.0), EcoConfig(), F30, SocialLayout(), FULL)
    w.run(round(400 / w.cfg.dt), stop_on_extinction=False)
    assert w.extinct and len(w.events.of_type("extinction")) == 1
    n = len(w.registry)
    w.run(300, stop_on_extinction=False)
    assert len(w.registry) == n and not w.population.alive.any()


def test_controlled_mode_rejects_interventions_and_sandbox_replays():
    w = _full(41_911)
    with pytest.raises(RuntimeError):
        w.intervene(comm_mode="off")
    civ = replace(FULL, mode="sandbox")
    lay = SocialLayout(arch="rnn")
    s = CivWorld(SimConfig(seed=41_911), EcoConfig(), F30, lay, civ)
    s.run(300, stop_on_extinction=False)
    s.intervene(source="arayüz", comm_mode="scrambled", comm_noise=0.2)
    s.run(200, stop_on_extinction=False)
    s.intervene(source="arayüz", memory_reset=True, share_efficiency=0.5, food_spawn_rate=4.0, cycles=True)
    s.run(400, stop_on_extinction=False)
    ev = s.events.of_type("intervention")
    assert [e["param"] for e in ev] == ["comm_mode", "comm_noise", "memory_reset", "share_efficiency", "food_spawn_rate", "cycles"]
    assert all("wall" in e and "time" in e and "step" in e for e in ev)
    r = replay_civ(SimConfig(seed=41_911), EcoConfig(), F30, lay, civ, s.events.events, s.step_count)
    for k, v in s.snapshot().items():
        np.testing.assert_array_equal(v, r.snapshot()[k], err_msg=k)
    with pytest.raises(ValueError):
        s.intervene(source="arayüz", comm_mode="telepati")


def test_scenarios():
    sc = ScenarioConfig(food="moving", move_period=100.0)
    w = CivWorld(SimConfig(seed=41_912), EcoConfig(), F30, SocialLayout(), replace(FULL, scenario=sc))
    assert isinstance(w.food, MovingPatchFood)
    c0 = w.food.centers.copy()
    w.run(round(25 / w.cfg.dt), stop_on_extinction=False)
    assert not np.allclose(c0, w.food.centers)
    cyc = ScenarioConfig(food="cycles", cycle_period=100.0, cycle_amplitude=0.6)
    ts = np.arange(0, 1000, 0.5)
    assert np.mean([cycle_scale(t, cyc) for t in ts]) == pytest.approx(1.0)  # ortalama λ korunur
    hz = ScenarioConfig(hazards=((500.0, 350.0, 2000.0, 0.5),))  # bütün dünya tehlikeli
    w = CivWorld(SimConfig(seed=41_913), EcoConfig(), F30, SocialLayout(), replace(FULL, scenario=hz))
    w.run(600, stop_on_extinction=False)
    assert w.ledger.hazard.sum() > 0 and abs(w.ledger.closure_error(w.population.energy)) < 1e-6


def test_random_placement_breaks_parent_offspring_proximity():
    def mean_parent_dist(placement):
        w = _full(41_914, arch="ff", placement=placement)
        d = []
        n0 = 0
        for _ in range(60):
            w.run(150, stop_on_extinction=False)
            reg = w.registry
            for i in range(n0, len(reg)):
                p = reg.parent[i]
                if p >= 0 and reg.slot[i] >= 0 and reg.slot[p] >= 0 and abs(reg.birth[i] - w.time) < 5:
                    d.append(np.hypot(*(w.population.pos[reg.slot[i]] - w.population.pos[reg.slot[p]])))
            n0 = len(reg)
        return np.mean(d) if d else np.nan
    assert mean_parent_dist("near") < 60 < mean_parent_dist("random")


def test_fork_arms_do_not_touch_original():
    w = _full(41_915, steps=1200)
    snap = w.snapshot()
    m = fork_metrics(w, "memory_reset", seconds=20)
    fork_metrics(w, "comm_off", seconds=20)
    for k, v in snap.items():
        np.testing.assert_array_equal(v, w.snapshot()[k])
    assert m["ind_s"] > 0


def test_conditions_are_well_formed():
    c = conditions()
    assert c["B-RNN"].layout.n_brain == c["B-FF12"].layout.n_brain  # parametre eşleşmesi
    assert c["AG-Av-acik"].civ.aging.enabled and not c["AG-Av-kapali"].civ.aging.enabled


def test_long_run_memory_and_speed():
    w = _full(41_916, arch="rnn", steps=300)
    tracemalloc.start()
    m0 = tracemalloc.get_traced_memory()[0]
    t0 = time.perf_counter()
    w.run(6000, stop_on_extinction=False)
    dt = (time.perf_counter() - t0) / 6000
    grow = (tracemalloc.get_traced_memory()[0] - m0) / 1e6
    tracemalloc.stop()
    assert dt < 10e-3, f"adım başına {dt * 1e3:.2f} ms"  # boşta ~1 ms; tam yük altında bile < 10 ms
    assert grow < 40.0, f"200 s'de {grow:.1f} MB büyüme"
