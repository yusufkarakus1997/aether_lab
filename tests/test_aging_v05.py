"""V0.5: yaşlanma adım kayması düzeltmesi (AgingConfig.model = "v0.5").

V0.4'te yaş adım sonundaki zamandan ölçülüyordu (bkz. aether/aging.py). Eski model
varsayılan olarak korunur; V0.4 deneyleri bit düzeyinde aynı kalır
(tests/test_aging.py ve V0.4 testleri değiştirilmedi)."""

import numpy as np
import pytest

import aether.civilization as civmod
from aether.aging import AgingConfig, aging_deaths, cumulative_hazard, step_ages, step_death_prob, survival
from aether.civilization import CivConfig, CivWorld
from aether.config import SimConfig
from aether.ecosystem import EcoConfig
from aether.experiments.evo_batch import S2
from aether.genome import FounderSpec

DT = 1 / 30
V4 = AgingConfig(True, alpha=1e-3, beta=1 / 50)
V5 = AgingConfig(True, alpha=1e-3, beta=1 / 50, model="v0.5")


def test_default_is_legacy_and_model_validated():
    assert AgingConfig().model == "v0.4"
    with pytest.raises(ValueError):
        AgingConfig(True, model="v9")


def test_step_ages_exact():
    birth = np.array([0.0, 7 * DT, 9 * DT])
    # 10. adım: zaman 9Δt → 10Δt. Adım 9'da doğan bu adımda [0, Δt) yaşını yaşar.
    np.testing.assert_array_equal(step_ages(10, DT, birth, V5), np.array([9 * DT, 9 * DT - 7 * DT, 0.0]))
    np.testing.assert_array_equal(step_ages(10, DT, birth, V4), 10 * DT - birth)
    assert step_ages(10, DT, birth, V5)[2] == 0.0  # kayan noktada tam sıfır


@pytest.mark.parametrize("cfg,shifted", [(V5, False), (V4, True)])
def test_discrete_process_survival(cfg, shifted):
    """Doğumdan sonraki k adımın hayatta kalma çarpımı: v0.5 → S(kΔt) (tam); v0.4 → S(kΔt+Δt)/S(Δt)."""
    k = np.arange(1, 6001)
    q = step_death_prob(np.maximum(step_ages(k, DT, 0.0, cfg), 0.0), DT, cfg)
    s_sim = np.cumprod(1 - q)
    a = k * DT
    expect = survival(a + DT, cfg) / survival(DT, cfg) if shifted else survival(a, cfg)
    np.testing.assert_allclose(s_sim, expect, rtol=1e-9)
    if not shifted:  # ilk adımın riski uygulanıyor: 1 − S(Δt) = 1 − e^{−H(Δt)}
        assert 1 - s_sim[0] == pytest.approx(-np.expm1(-cumulative_hazard(DT, cfg)), rel=1e-12)


def _capture(monkeypatch):
    seen = []
    real = civmod.aging_deaths

    def spy(ages, alive, dt, cfg, rng):
        seen.append(np.array(ages, copy=True))
        return real(ages, alive, dt, cfg, rng)

    monkeypatch.setattr(civmod, "aging_deaths", spy)
    return seen


@pytest.mark.parametrize("cfg,first", [(V5, 0.0), (V4, DT)])
def test_world_first_step_age(monkeypatch, cfg, first):
    """Dünya düzeyi: kurucuların (doğum t = 0) ilk adımdaki risk yaşı v0.5'te 0, v0.4'te Δt."""
    seen = _capture(monkeypatch)
    w = CivWorld(SimConfig(seed=41_905), EcoConfig(capacity=40), (FounderSpec("neural", 20, S2),),
                 civ=CivConfig(aging=cfg))
    w.step()
    alive = w.population.birth_time == 0.0
    assert np.all(seen[0][alive[: len(seen[0])]] == first)


def test_world_newborn_first_step_age_zero(monkeypatch):
    """v0.5: bir adımda doğan, bir sonraki adımda tam 0 yaşıyla riske girer."""
    seen = _capture(monkeypatch)
    w = CivWorld(SimConfig(seed=41_906, food_spawn_rate=5.0), EcoConfig(capacity=60),
                 (FounderSpec("neural", 30, S2),), civ=CivConfig(aging=V5))
    found = False
    for _ in range(6000):
        prev = w.population.birth_time.copy()
        prev_alive = w.population.alive.copy()
        w.step()
        n = min(len(prev), len(w.population.birth_time))
        born = np.flatnonzero(w.population.alive[:n] & (~prev_alive[:n] | (w.population.birth_time[:n] != prev[:n])))
        if born.size:
            w.step()
            assert np.all(seen[-1][born] == 0.0)
            found = True
            break
    assert found, "6000 adımda doğum olmadı"


def test_models_consume_same_random_stream():
    """Düzeltme yalnızca risk aralığını değiştirir; rastgele sayı akışı aynı kalır."""
    rng4, rng5 = np.random.default_rng(1), np.random.default_rng(1)
    ages = np.linspace(0, 300, 64)
    alive = np.ones(64, bool)
    aging_deaths(step_ages(5, DT, ages, V4), alive, DT, V4, rng4)
    aging_deaths(step_ages(5, DT, ages, V5), alive, DT, V5, rng5)
    assert rng4.bit_generator.state == rng5.bit_generator.state
