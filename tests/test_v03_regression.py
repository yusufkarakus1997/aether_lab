"""V0.3 davranışının korunması: `git tag v0.3` kodunun ürettiği anlık görüntüler (tests/data/v03_golden.npz)
bugünkü EvoWorld ve CivWorld (V0.4 özellikleri kapalı) ile bit düzeyinde aynı olmalı.
Altın veri v0.3 tag'inden ayrı bir çalışma ağacında üretildi (docs/V0.4_RAPOR.md §1)."""

from pathlib import Path

import numpy as np
import pytest

from aether.civilization import CivWorld
from aether.ecosystem import EvoWorld
from aether.experiments.evo_batch import conditions

GOLD = np.load(Path(__file__).parent / "data" / "v03_golden.npz")


@pytest.mark.parametrize("world_cls", [EvoWorld, CivWorld])
@pytest.mark.parametrize("name,seed", [("B", 31000), ("A-v", 31001), ("T-orta", 31002)])
def test_v03_snapshots_reproduce_bitwise(world_cls, name, seed):
    c = conditions()[name]
    w = world_cls(c.sim_config(seed), c.eco, c.founders)
    w.run(4500, stop_on_extinction=False)
    for k, v in w.snapshot().items():
        np.testing.assert_array_equal(v, GOLD[f"{name}__{k}"], err_msg=f"{name}:{k}")
    np.testing.assert_array_equal(np.asarray(w.registry.parent), GOLD[f"{name}__parent"])
    np.testing.assert_array_equal(np.asarray(w.registry.birth), GOLD[f"{name}__birth"])
