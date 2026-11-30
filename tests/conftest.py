import numpy as np
import pytest

from aether.config import SimConfig
from aether.creatures import Population


def make_population(pos, heading=None, speed=None, energy=None, radius=7.0) -> Population:
    """Testler için elle kurulmuş küçük popülasyon."""
    pos = np.asarray(pos, dtype=float).reshape(-1, 2).copy()
    n = len(pos)

    def arr(v, default):
        return np.full(n, default, dtype=float) if v is None else np.asarray(v, dtype=float).copy()

    return Population(
        pos=pos,
        heading=arr(heading, 0.0),
        speed=arr(speed, 0.0),
        energy=arr(energy, 50.0),
        alive=np.ones(n, dtype=bool),
        birth_time=np.zeros(n),
        death_time=np.full(n, np.nan),
        radius=radius,
    )


@pytest.fixture
def cfg() -> SimConfig:
    return SimConfig()


@pytest.fixture
def make_pop():
    return make_population
