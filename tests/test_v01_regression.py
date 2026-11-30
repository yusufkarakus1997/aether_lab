"""V0.1 davranış koruması: InstinctBrain, v0.1 etiketindeki kodla bit düzeyinde aynı.

tests/data/v01_golden.npz, `git checkout v0.1` kodu ile üretildi (3 seed × 3000 adım).
"""

from pathlib import Path

import numpy as np
import pytest

from aether.brain import BrainSpec, InstinctBrain, LogicBrain
from aether.config import SimConfig
from aether.world import World

GOLDEN = np.load(Path(__file__).parent / "data" / "v01_golden.npz")
V01_KEYS = ("pos", "heading", "speed", "energy", "alive", "death_time", "food", "wander")


@pytest.mark.parametrize("seed", [0, 7, 42])
def test_instinct_is_bitwise_identical_to_v01(seed):
    w = World(SimConfig(seed=seed))
    w.run(3000, stop_on_extinction=False)
    s = w.snapshot()
    for k in V01_KEYS:
        np.testing.assert_array_equal(s[k], GOLDEN[f"s{seed}_{k}"], err_msg=k)
    np.testing.assert_array_equal(w.stats.alive, GOLDEN[f"s{seed}_alive_series"])
    np.testing.assert_array_equal(w.stats.mean_energy, GOLDEN[f"s{seed}_energy_series"])
    assert w.food_eaten == int(GOLDEN[f"s{seed}_food_eaten"])


def test_default_explicit_and_spec_instinct_agree():
    cfg = SimConfig(seed=5)
    worlds = [World(cfg), World(cfg, brain=InstinctBrain), World(cfg, brain=BrainSpec("instinct").factory())]
    for w in worlds:
        w.run(500)
    for w in worlds[1:]:
        for k in V01_KEYS:
            np.testing.assert_array_equal(w.snapshot()[k], worlds[0].snapshot()[k])


def test_logic_with_threshold_above_one_equals_instinct():
    """θ > 1 ⇒ herkes her zaman aç ⇒ LogicBrain ≡ InstinctBrain (aynı RNG tüketimi)."""
    cfg = SimConfig(seed=9)
    a = World(cfg)
    b = World(cfg, brain=BrainSpec("logic", hunger_threshold=2.0).factory())
    a.run(1500)
    b.run(1500)
    assert isinstance(b.brain, LogicBrain)
    for k in V01_KEYS:
        np.testing.assert_array_equal(a.snapshot()[k], b.snapshot()[k])
