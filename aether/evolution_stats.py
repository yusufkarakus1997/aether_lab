"""Popülasyon genetiği ve fenotip ölçümleri (V0.3). Saf NumPy, simülasyondan bağımsız.

Matematik: docs/MATEMATIK_V03.md
"""

from __future__ import annotations

import math

import numpy as np

from aether.brain.genome_brain import forward_batched
from aether.brain.neural import encode_inputs, unpack
from aether.config import SimConfig
from aether.sensors import Perception

RI_ANGLES = (-30.0, -15.0, 15.0, 30.0)
RI_ENERGIES = (0.3, 0.95)


def _unpack_many(brains: np.ndarray, sizes) -> tuple[list[np.ndarray], list[np.ndarray]]:
    per = [unpack(row, sizes) for row in brains]
    W = [np.stack([p[l][0] for p in per]) for l in range(len(sizes) - 1)]
    b = [np.stack([p[l][1] for p in per]) for l in range(len(sizes) - 1)]
    return W, b


def _probe_outputs(brains: np.ndarray, layout, cfg: SimConfig, energies, angles_deg, food_dist: float, speed_frac: float):
    """(M genom) × (energies × angles) yoklama → ham çıkışlar (M, nE, nA, 3)."""
    M = len(brains)
    if M == 0:
        return np.zeros((0, len(energies), len(angles_deg), 3))
    social = getattr(layout, "encoding", "") == "social"  # V0.4: 9 girdi, 6 çıkış; sosyal girdiler 0, h = 0
    if social:
        brains = np.asarray(brains)[:, : layout.n_mlp]
    W, b = _unpack_many(brains, layout.brain_sizes)
    E, A = np.meshgrid(np.asarray(energies), np.radians(angles_deg), indexing="ij")
    n = E.size
    per = Perception(
        food_seen=np.ones(n, bool), food_dist=np.full(n, food_dist), food_angle=A.ravel(), food_index=np.zeros(n, int),
        neighbor_seen=np.zeros(n, bool), neighbor_dist=np.full(n, np.inf), neighbor_angle=np.zeros(n),
        neighbor_index=np.full(n, -1),
    )

    class _P:
        energy = E.ravel() * cfg.energy_max
        speed = np.full(n, speed_frac * cfg.max_speed)

    x = encode_inputs(per, _P, cfg, "proximity" if social else layout.encoding)  # (n, D) — tüm genomlar için aynı yoklama
    if social:
        x = np.column_stack([x, np.zeros((n, 3))])
    X = np.broadcast_to(x, (M, n, x.shape[1])).reshape(M * n, x.shape[1])
    Wr = [np.repeat(w, n, axis=0) for w in W]
    br = [np.repeat(v, n, axis=0) for v in b]
    y = forward_batched(X, Wr, br)[-1][:, :3]
    return y.reshape(M, len(energies), len(angles_deg), 3)


def restraint_index(brains: np.ndarray, layout, cfg: SimConfig) -> np.ndarray:
    """Kısıtlama indeksi RI(g) = A(g, 0.3) − A(g, 0.95)   (V0.3_TEKNIK_KARAR §4).

    A(g, E) = ortalama_α sign(α)·dönüş/ω_max ; besin 60 birim, α ∈ {±15°, ±30°}, v = 0.3·v_max.
    RI > 0: tokken besine daha az yönelir.
    """
    brains = np.atleast_2d(brains)
    y = _probe_outputs(brains, layout, cfg, RI_ENERGIES, RI_ANGLES, 60.0, 0.3)
    turn = np.tanh(y[..., 1])  # = dönüş / ω_max
    A = (np.sign(np.asarray(RI_ANGLES))[None, None, :] * turn).mean(axis=2)  # (M, nE)
    return A[:, 0] - A[:, 1]


def eat_restraint(brains: np.ndarray, layout, cfg: SimConfig) -> np.ndarray:
    """ER(g) = y₂(temas, E=0.3) − y₂(temas, E=0.95)."""
    brains = np.atleast_2d(brains)
    y = _probe_outputs(brains, layout, cfg, RI_ENERGIES, (0.0,), 5.0, 0.3)
    return y[:, 0, 0, 2] - y[:, 1, 0, 2]


# --------------------------------------------------------------- çeşitlilik
def rms_pairwise_distance(G: np.ndarray) -> float:
    """√( (1/M²) Σᵢ Σⱼ |gᵢ − gⱼ|² ) = √( 2 · iz(Cov) ),  Cov popülasyon kovaryansı (1/M).

    O(M·d) — tüm çiftleri gezmeden tam sonuç (MATEMATIK_V03 §5).
    """
    G = np.atleast_2d(np.asarray(G, dtype=float))
    if len(G) < 2:
        return 0.0
    G = G - G[0]  # varyans kaydırmaya değişmez; özdeş genomlar TAM 0 verir, yuvarlama azalır
    return float(math.sqrt(2.0 * np.sum(np.var(G, axis=0))))


def shannon_entropy(counts) -> float:
    """H = −Σ pᵢ ln pᵢ (nat). Sıfır sayılar katkı vermez (0·ln 0 = 0)."""
    c = np.asarray(list(counts), dtype=float)
    c = c[c > 0]
    if c.size == 0:
        return 0.0
    p = c / c.sum()
    return float(-(p * np.log(p)).sum())


def effective_number(counts) -> float:
    """Etkin tür/soy sayısı (Hill sayısı, q = 1): e^H."""
    return float(math.exp(shannon_entropy(counts)))


def gini(x) -> float:
    """Gini katsayısı ∈ [0, 1): 0 tam eşit, →1 tek birey her şeyi alır."""
    x = np.sort(np.asarray(x, dtype=float))
    n = x.size
    if n == 0 or x.sum() == 0:
        return 0.0
    i = np.arange(1, n + 1)
    return float((2 * np.sum(i * x) / (n * x.sum())) - (n + 1) / n)


def wilson_interval(k: int, n: int, z: float = 1.96) -> tuple[float, float, float]:
    """Oran için Wilson %95 GA: (p̂, alt, üst). Küçük n ve uç oranlarda normal yaklaşımdan iyi."""
    if n == 0:
        return float("nan"), float("nan"), float("nan")
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return p, max(0.0, centre - half), min(1.0, centre + half)


def price_selection_differential(w, z) -> float:
    """Price denkleminin seçilim terimi: S = Cov(w, z) / w̄  (w: uyum/yavru sayısı, z: özellik)."""
    w = np.asarray(w, dtype=float)
    z = np.asarray(z, dtype=float)
    if w.size < 2 or w.mean() == 0:
        return float("nan")
    return float(np.mean((w - w.mean()) * (z - z.mean())) / w.mean())


def spearman(x, y) -> float:
    """Spearman sıra korelasyonu (bağlar ortalama sıra alır)."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    if x.size < 3:
        return float("nan")

    def ranks(a):
        order = np.argsort(a, kind="stable")
        r = np.empty(a.size)
        r[order] = np.arange(a.size)
        for v in np.unique(a):  # bağlar
            m = a == v
            if m.sum() > 1:
                r[m] = r[m].mean()
        return r

    rx, ry = ranks(x), ranks(y)
    if rx.std() == 0 or ry.std() == 0:
        return float("nan")
    return float(np.corrcoef(rx, ry)[0, 1])
