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
    """Yalnızca YAŞAYAN canlılar için hesaplanır (V0.3 optimizasyonu, ölçüme dayalı).

    Ölüler algılamaz ve algılanmaz; bu yüzden matrisler (A×M) ve (A×A) boyutludur
    (A: yaşayan sayısı). Her çiftin hesabı diğerlerinden bağımsız olduğundan
    sonuçlar tam boy hesapla aynıdır (V0.1 golden testleri doğrular).
    """
    fov = cfg.vision_fov
    n = pop.n
    alive_idx = np.flatnonzero(pop.alive)
    origins, headings = pop.pos[alive_idx], pop.heading[alive_idx]
    # V0.3: genetik algılama geni açıksa her gözlemcinin kendi menzili var (A,1) → yayınlama
    R = cfg.vision_range if pop.vision_range is None else pop.vision_range[alive_idx][:, None]
    if cfg.neighbor_search == "kdtree":  # V0.4: aynı sonuç, yalnızca menzil içi çiftler
        from aether.spatial import nearest_visible_sparse as nv
    else:
        nv = nearest_visible
    sub_f = nv(origins, headings, food_pos, R, fov)
    sub_n = nv(origins, headings, origins, R, fov, exclude_self=True)

    out = []
    for (seen, dist, ang, idx), remap in ((sub_f, None), (sub_n, alive_idx)):
        full_seen = np.zeros(n, dtype=bool)
        full_dist = np.full(n, np.inf)
        full_ang = np.zeros(n)
        full_idx = np.full(n, -1, dtype=np.int64)
        full_seen[alive_idx] = seen
        full_dist[alive_idx] = dist
        full_ang[alive_idx] = ang
        full_idx[alive_idx] = idx if remap is None else np.where(idx >= 0, remap[np.maximum(idx, 0)], -1)
        out += [full_seen, full_dist, full_ang, full_idx]
    return Perception(*out)
