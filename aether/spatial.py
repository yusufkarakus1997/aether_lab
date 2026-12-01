"""Uzamsal komşuluk araması (V0.4): KD-ağacı ile seyrek çift listeleri.

V0.1–V0.3 algı, çarpışma ve beslenme fonksiyonları TÜM çiftleri yayınlama
(broadcasting) ile hesaplar: O(N²) bellek ve süre. N = 1 000'de her adım
milyonlarca çift demektir. Bu modül aynı hesapları yalnızca menzil içindeki
ADAY çiftler üzerinde yapar:

    1. aday çiftler   KD-ağacı (scipy.spatial.cKDTree), yarıçap r·(1 + 10⁻⁹)
                      → gerçek kümenin üst kümesi (yuvarlama payı)
    2. kesin süzme    mesafe, açı ve koşullar yayınlı sürümle AYNI ifadelerle
                      (np.hypot, np.arctan2, aynı işlem sırası) hesaplanır
    3. seçim          "en yakın, eşitlikte küçük indeks" kuralı np.lexsort ile

Neden bit düzeyinde aynı? Eleman bazlı NumPy işlemleri (çarpma, toplama,
hypot, arctan2) her eleman için dizinin şeklinden bağımsız aynı sonucu verir.
Çarpışma düzeltmelerinin toplamı ise yayınlı sürümde eksen boyunca SIRALI
toplanır (sıfır eklemek tamdır); seyrek sürüm np.add.at ile aynı sırada
toplar. tests/test_spatial.py iki yolu rastgele durumlarda ve uzun koşularda
karşılaştırır.

Kullanım: `SimConfig(neighbor_search="kdtree")`. Varsayılan "brute"; eski
kod yolu hiç değişmez.
"""

from __future__ import annotations

import numpy as np
from scipy.spatial import cKDTree

_MARGIN = 1e-9


def _query_radius(r: float) -> float:
    return float(r) * (1.0 + _MARGIN) + _MARGIN


def cross_pairs(a: np.ndarray, b: np.ndarray, r: float) -> tuple[np.ndarray, np.ndarray]:
    """a ve b kümeleri arasında |a_i − b_j| ≤ r (üst küme) olan çiftler, (i, j) sözlük sırasında."""
    if len(a) == 0 or len(b) == 0:
        return np.zeros(0, np.int64), np.zeros(0, np.int64)
    lists = cKDTree(b).query_ball_point(a, _query_radius(r), return_sorted=True)
    counts = np.fromiter((len(x) for x in lists), dtype=np.int64, count=len(lists))
    i = np.repeat(np.arange(len(a), dtype=np.int64), counts)
    j = np.fromiter((v for x in lists for v in x), dtype=np.int64, count=int(counts.sum()))
    return i, j


def self_pairs(p: np.ndarray, r: float) -> tuple[np.ndarray, np.ndarray]:
    """Aynı küme içinde i < j ve |p_i − p_j| ≤ r (üst küme), (i, j) sözlük sırasında."""
    if len(p) < 2:
        return np.zeros(0, np.int64), np.zeros(0, np.int64)
    pr = cKDTree(p).query_pairs(_query_radius(r), output_type="ndarray")
    if pr.size == 0:
        return np.zeros(0, np.int64), np.zeros(0, np.int64)
    i, j = pr[:, 0].astype(np.int64), pr[:, 1].astype(np.int64)
    o = np.lexsort((j, i))
    return i[o], j[o]


def _first_per_group(group: np.ndarray, key: np.ndarray, tiebreak: np.ndarray) -> np.ndarray:
    """Her grup için en küçük `key`'li (eşitlikte en küçük `tiebreak`) elemanın konumu."""
    o = np.lexsort((tiebreak, key, group))
    g = group[o]
    first = np.ones(g.size, dtype=bool)
    first[1:] = g[1:] != g[:-1]
    return o[first]


# --------------------------------------------------------------------- algı
def nearest_visible_sparse(origins, headings, targets, max_range, fov, exclude_self: bool = False):
    """sensors.nearest_visible ile aynı sonuç (bit düzeyinde), yalnızca menzil içi çiftlerle.

    max_range skaler ya da gözlemci başına (A, 1) dizi olabilir (V0.3 algılama geni).
    """
    n = len(origins)
    seen = np.zeros(n, dtype=bool)
    dist_out = np.full(n, np.inf)
    angle_out = np.zeros(n)
    index_out = np.full(n, -1, dtype=np.int64)
    if n == 0 or len(targets) == 0:
        return seen, dist_out, angle_out, index_out
    R = np.asarray(max_range, dtype=float).reshape(-1)
    i, j = cross_pairs(origins, targets, float(R.max()))
    if exclude_self:
        keep = i != j
        i, j = i[keep], j[keep]
    if i.size == 0:
        return seen, dist_out, angle_out, index_out
    d = targets[j] - origins[i]
    ux = np.cos(headings)[i]
    uy = np.sin(headings)[i]
    dot = ux * d[:, 0] + uy * d[:, 1]
    cross = ux * d[:, 1] - uy * d[:, 0]
    dist = np.hypot(d[:, 0], d[:, 1])
    angle = np.arctan2(cross, dot)
    Ri = R[i] if R.size > 1 else R[0]
    visible = (dist <= Ri) & (np.abs(angle) <= 0.5 * fov)
    i, j, dist, angle = i[visible], j[visible], dist[visible], angle[visible]
    if i.size == 0:
        return seen, dist_out, angle_out, index_out
    k = _first_per_group(i, dist, j)
    o = i[k]
    seen[o] = True
    dist_out[o] = dist[k]
    angle_out[o] = angle[k]
    index_out[o] = j[k]
    return seen, dist_out, angle_out, index_out


# ---------------------------------------------------------------- çarpışma
def collisions_sparse(p: np.ndarray, min_dist: float, iterations: int, eps: float) -> np.ndarray:
    """physics.resolve_creature_collisions'ın Jacobi iterasyonu, seyrek çiftlerle (yerinde değil, kopya döner)."""
    p = p.copy()
    m = len(p)
    for _ in range(iterations):
        i, j = self_pairs(p, min_dist)
        if i.size == 0:
            break
        diff = p[i] - p[j]
        dist = np.hypot(diff[:, 0], diff[:, 1])
        overlap = min_dist - dist
        hit = overlap > 0
        if not hit.any():
            break
        i, j, diff, dist, overlap = i[hit], j[hit], diff[hit], dist[hit], overlap[hit]
        safe = np.where(dist > eps, dist, 1.0)
        normal = diff / safe[:, None]
        normal[dist <= eps] = (1.0, 0.0)
        corr = 0.5 * overlap[:, None] * normal
        s_row = np.zeros((m, 2))
        np.add.at(s_row, i, corr)  # (i, j) sırası = yayınlı sürümün satır toplamı sırası
        o = np.lexsort((i, j))
        s_col = np.zeros((m, 2))
        np.add.at(s_col, j[o], corr[o])  # (j, i) sırası = sütun toplamı sırası
        p += s_row - s_col
    return p


# ------------------------------------------------------------------ besin
def food_contact_sparse(pos: np.ndarray, alive: np.ndarray, food_pos: np.ndarray, reach: float) -> np.ndarray:
    contact = np.zeros(len(pos), dtype=bool)
    idx = np.flatnonzero(alive)
    if len(food_pos) == 0 or idx.size == 0:
        return contact
    i, j = cross_pairs(pos[idx], food_pos, reach)
    d = food_pos[j] - pos[idx][i]
    ok = np.hypot(d[:, 0], d[:, 1]) < reach
    contact[idx[i[ok]]] = True
    return contact


def food_eaters_sparse(pos_can_eat: np.ndarray, food_pos: np.ndarray, reach: float):
    """Her besin için en yakın (eşitlikte küçük yerel indeksli) yiyici. Dönüş: (eaten maskesi, yerel yiyici indeksleri)."""
    m = len(food_pos)
    eaten = np.zeros(m, dtype=bool)
    if m == 0 or len(pos_can_eat) == 0:
        return eaten, np.zeros(0, np.int64)
    i, j = cross_pairs(pos_can_eat, food_pos, reach)  # i: yiyici, j: besin
    d = food_pos[j] - pos_can_eat[i]
    dist = np.hypot(d[:, 0], d[:, 1])
    ok = dist < reach
    i, j, dist = i[ok], j[ok], dist[ok]
    if i.size == 0:
        return eaten, np.zeros(0, np.int64)
    k = _first_per_group(j, dist, i)
    eaten[j[k]] = True
    eater_of = np.full(m, -1, dtype=np.int64)
    eater_of[j[k]] = i[k]
    return eaten, eater_of[eaten]
