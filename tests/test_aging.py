"""Yaşlanma: analitik doğrulama (Gompertz), kapalıyken eski davranış, ölüm nedeni, defter."""

import numpy as np
import pytest

from aether.aging import AgingConfig, aging_deaths, hazard, mean_lifespan, median_lifespan, step_death_prob, survival
from aether.brain.social import SocialLayout
from aether.civilization import CivConfig, CivWorld
from aether.config import SimConfig
from aether.ecosystem import EcoConfig
from aether.experiments.evo_batch import S2
from aether.genome import FounderSpec
from aether.stats import kaplan_meier

CFG = AgingConfig(True, alpha=1e-3, beta=1 / 50)


def test_closed_forms():
    a = np.array([0.0, 50.0, 100.0])
    np.testing.assert_allclose(hazard(a, CFG), 1e-3 * np.exp(a / 50))
    np.testing.assert_allclose(survival(a, CFG), np.exp(-(1e-3 * 50) * np.expm1(a / 50)))
    m = median_lifespan(CFG)
    assert survival(m, CFG) == pytest.approx(0.5, abs=1e-12)
    # E[ömür] = ∫S — sayısal integral ile Monte Carlo tutarlı (aşağıda)
    assert 0 < mean_lifespan(CFG) < 1000


def test_step_probabilities_telescope_to_survival():
    dt = 1 / 30
    ages = np.arange(0, 3000) * dt
    q = step_death_prob(ages, dt, CFG)
    S = np.concatenate([[1.0], np.cumprod(1 - q)])
    np.testing.assert_allclose(S[1:], survival(ages + dt, CFG), rtol=1e-9)


def test_cohort_matches_analytic_survival():
    """Analitik doğrulama: 20 000 bireylik kohort, ayrık adımlarla öldürülür; Kaplan–Meier ≈ S(a) (4 ss içinde)."""
    rng = np.random.default_rng(41_900)
    n, dt = 20_000, 1 / 30
    alive = np.ones(n, bool)
    death = np.full(n, np.nan)
    t = 0.0
    while alive.any() and t < 400:
        d = aging_deaths(np.full(n, t), alive, dt, CFG, rng)
        t += dt
        death[d] = t
        alive &= ~d
    obs = ~np.isnan(death)
    km_t, km_s = kaplan_meier(np.where(obs, death, t), obs)
    for a in (20.0, 50.0, 80.0, 110.0, 140.0):
        s_hat = km_s[np.searchsorted(km_t, a, side="right") - 1]
        s = survival(a, CFG)
        se = np.sqrt(s * (1 - s) / n)
        assert abs(s_hat - s) < 4 * se + 1e-3, (a, s_hat, s)
    assert np.nanmean(death) == pytest.approx(mean_lifespan(CFG), rel=0.02)


def test_disabled_draws_nothing_and_enabled_kills_with_cause():
    founders = (FounderSpec("neural", 30, S2),)
    eco = EcoConfig(capacity=60)
    cfg = SimConfig(seed=41_901, food_spawn_rate=5.0)
    w0 = CivWorld(cfg, eco, founders, civ=CivConfig())
    state = w0.rng_aging.bit_generator.state
    w0.run(3000, stop_on_extinction=False)
    assert w0.rng_aging.bit_generator.state == state and w0.n_aging_deaths == 0
    w = CivWorld(cfg, eco, founders, civ=CivConfig(aging=CFG))
    w.run(6000, stop_on_extinction=False)
    assert w.n_aging_deaths > 0
    causes = set(w.death_cause.values())
    assert "aging" in causes
    assert abs(w.ledger.closure_error(w.population.energy)) < 1e-6  # yaşlılık ölümü enerjisi deftere yazılır
    assert w.ledger.aging_loss.sum() > 0


def test_aging_restores_turnover_under_binding_capacity():
    """V0.3 bulgusu: bağlayıcı kapasite + bol besin + yaşlanma yok ⇒ ölüm yok ⇒ doğum yok. Yaşlanma bunu çözer."""
    eco, f = EcoConfig(capacity=30), (FounderSpec("neural", 30, S2),)
    cfg = SimConfig(seed=41_902, food_spawn_rate=5.0)
    off = CivWorld(cfg, eco, f)
    on = CivWorld(cfg, eco, f, civ=CivConfig(aging=AgingConfig(True, alpha=1e-3, beta=1 / 60)))
    off.run(9000, stop_on_extinction=False)
    on.run(9000, stop_on_extinction=False)
    assert len(on.registry) > len(off.registry) + 10


def test_social_layout_with_aging_runs():
    w = CivWorld(SimConfig(seed=41_903), EcoConfig(), (FounderSpec("neural", 20, S2),), SocialLayout(),
                 CivConfig(aging=AgingConfig(True, alpha=1e-3, beta=1 / 50)))
    w.run(3000, stop_on_extinction=False)
    assert abs(w.ledger.closure_error(w.population.energy)) < 1e-6
