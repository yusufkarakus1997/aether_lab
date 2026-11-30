"""Algılama: her canlı, görüş konisindeki en yakın besini ve komşuyu görür.

Görüş konisi = merkez p, yön u = (cos θ, sin θ), yarıçap R, toplam açı φ.
Bir hedef q için  d = q − p  vektörü:

    mesafe      |d| = √(dx² + dy²)
    işaretli açı α = atan2(u × d, u · d)       ∈ (−π, π]
        u · d = ux·dx + uy·dy      (iç çarpım:  |u||d| cos α)
        u × d = ux·dy − uy·dx      (2B dış çarpım: |u||d| sin α)

    görünür  ⇔  |d| ≤ R  ve  |α| ≤ φ/2

α > 0 → hedef solda (saat yönü tersi), α < 0 → sağda. atan2(cross, dot)
formu açı sarmaya (wrap) gerek bırakmadan doğrudan işaretli açıyı verir.

Çıktı, beynin girdisidir. V0.2'de bu alanlar normalize edilip bir sinir
ağına beslenecek; algı ve karar katmanlarını ayırmamızın nedeni bu.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from aether.config import SimConfig
from aether.creatures import Population


@dataclass
class Perception:
    food_seen: np.ndarray  # (N,) bool
    food_dist: np.ndarray  # (N,) görülmediyse inf
    food_angle: np.ndarray  # (N,) rad, görülmediyse 0
    food_index: np.ndarray  # (N,) int, görülmediyse −1
    neighbor_seen: np.ndarray
    neighbor_dist: np.ndarray
    neighbor_angle: np.ndarray
    neighbor_index: np.ndarray


def nearest_visible(
    origins: np.ndarray,
    headings: np.ndarray,
    targets: np.ndarray,
    max_range: float,
    fov: float,
    target_mask: np.ndarray | None = None,
    exclude_self: bool = False,
):
    """Her gözlemci için koni içindeki en yakın hedefi bulur.

    Yayınlama (broadcasting) ile tüm gözlemci–hedef çiftleri bir kerede
    hesaplanır: (N,1,2) − (1,M,2) → (N,M,2). Karmaşıklık O(N·M).

    Dönüş: (seen, dist, angle, index), her biri (N,) boyutlu.
    """
    n, m = len(origins), len(targets)
    seen = np.zeros(n, dtype=bool)
    dist_out = np.full(n, np.inf)
    angle_out = np.zeros(n)
    index_out = np.full(n, -1, dtype=np.int64)
    if n == 0 or m == 0:
        return seen, dist_out, angle_out, index_out

    d = targets[None, :, :] - origins[:, None, :]
    ux = np.cos(headings)[:, None]
    uy = np.sin(headings)[:, None]
    dot = ux * d[..., 0] + uy * d[..., 1]
    cross = ux * d[..., 1] - uy * d[..., 0]
    dist = np.hypot(d[..., 0], d[..., 1])
    angle = np.arctan2(cross, dot)

    visible = (dist <= max_range) & (np.abs(angle) <= 0.5 * fov)
    if target_mask is not None:
        visible &= target_mask[None, :]
    if exclude_self:
        visible &= ~np.eye(n, m, dtype=bool)

    masked = np.where(visible, dist, np.inf)
    j = np.argmin(masked, axis=1)  # eşitlikte ilk indeks → deterministik
    rows = np.arange(n)
    best = masked[rows, j]
    seen = np.isfinite(best)
    dist_out[seen] = best[seen]
    angle_out[seen] = angle[rows, j][seen]
    index_out[seen] = j[seen]
    return seen, dist_out, angle_out, index_out


def sense(pop: Population, food_pos: np.ndarray, cfg: SimConfig) -> Perception:
    R, fov = cfg.vision_range, cfg.vision_fov
    f_seen, f_dist, f_ang, f_idx = nearest_visible(pop.pos, pop.heading, food_pos, R, fov)
    n_seen, n_dist, n_ang, n_idx = nearest_visible(
        pop.pos, pop.heading, pop.pos, R, fov, target_mask=pop.alive, exclude_self=True
    )
    # Ölüler algılamaz.
    dead = ~pop.alive
    for seen, dist, ang, idx in ((f_seen, f_dist, f_ang, f_idx), (n_seen, n_dist, n_ang, n_idx)):
        seen[dead] = False
        dist[dead] = np.inf
        ang[dead] = 0.0
        idx[dead] = -1
    return Perception(f_seen, f_dist, f_ang, f_idx, n_seen, n_dist, n_ang, n_idx)
