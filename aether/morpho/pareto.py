"""Pareto baskınlığı, baskınlanmayan sıralama, kalabalık mesafesi, hiperhacim. Bütün amaçlar KÜÇÜLTÜLÜR.

a, b'yi baskınlar (a ≺ b)  ⇔  ∀i aᵢ ≤ bᵢ  ve  ∃j aⱼ < bⱼ

Kısıtlı baskınlık (Deb 2000; NSGA-II'de kullanılan kural), ihlal CV ≥ 0:
    1. uygulanabilir (CV = 0) her zaman uygulanamazı yener;
    2. ikisi de uygulanamazsa CV'si küçük olan yener;
    3. ikisi de uygulanabilirse Pareto baskınlığı.

Hızlı baskınlanmayan sıralama (Deb ve ark. 2002): her birey için "beni baskınlayan sayısı"
nᵢ ve "benim baskınladıklarım" Sᵢ; nᵢ = 0 olanlar 1. cephe; onları çıkarınca sıfıra
düşenler 2. cephe… Karmaşıklık O(M·N²).

Kalabalık mesafesi: bir cephe içinde her amaçta komşuların normalleştirilmiş farkı
toplanır; uç noktalar sonsuz. Cephede sabit olan amaç atlanır (Deb ve ark. 2002'nin
uygulamasında o amaçta da uçlara sonsuz verilir; burada sıralama keyfi olduğu için verilmez).
Çeşitliliği korumak için seçimde ikincil ölçüt.

Hiperhacim: cephenin baskınladığı ve referans noktası r ile sınırlanan bölgenin hacmi.
Kesin hesap, amaç sayısı üzerinden özyinelemeli dilimleme (küçük cepheler için).
"""

from __future__ import annotations

import numpy as np


def dominates(a, b) -> bool:
    a, b = np.asarray(a, float), np.asarray(b, float)
    return bool(np.all(a <= b) and np.any(a < b))


def constrained_dominates(a, b, cva: float, cvb: float) -> bool:
    if cva <= 0 and cvb > 0:
        return True
    if cva > 0 and cvb > 0:
        return cva < cvb
    if cva > 0 and cvb <= 0:
        return False
    return dominates(a, b)


def nondominated_sort(F, CV=None) -> list[list[int]]:
    """Cepheler (indeks listeleri), en iyiden başlayarak."""
    F = np.asarray(F, float)
    n = len(F)
    cv = np.zeros(n) if CV is None else np.asarray(CV, float)
    S = [[] for _ in range(n)]
    cnt = np.zeros(n, dtype=int)
    for i in range(n):
        for j in range(i + 1, n):
            if constrained_dominates(F[i], F[j], cv[i], cv[j]):
                S[i].append(j)
                cnt[j] += 1
            elif constrained_dominates(F[j], F[i], cv[j], cv[i]):
                S[j].append(i)
                cnt[i] += 1
    fronts = [[i for i in range(n) if cnt[i] == 0]]
    while fronts[-1]:
        nxt = []
        for i in fronts[-1]:
            for j in S[i]:
                cnt[j] -= 1
                if cnt[j] == 0:
                    nxt.append(j)
        fronts.append(nxt)
    return fronts[:-1]


def pareto_indices(F) -> np.ndarray:
    """Baskınlanmayan noktaların indeksleri (kısıtsız)."""
    F = np.asarray(F, float)
    keep = []
    for i in range(len(F)):
        if not any(dominates(F[j], F[i]) for j in range(len(F)) if j != i):
            keep.append(i)
    return np.array(keep, dtype=int)


def crowding_distance(F) -> np.ndarray:
    F = np.asarray(F, float)
    n, m = F.shape
    d = np.zeros(n)
    if n <= 2:
        return np.full(n, np.inf)
    for k in range(m):
        o = np.argsort(F[:, k], kind="stable")
        lo, hi = F[o[0], k], F[o[-1], k]
        if hi - lo <= 0:  # cephede sabit amaç: uç yok, katkı yok (keyfi iki üyeyi korumaz)
            continue
        d[o[0]] = d[o[-1]] = np.inf
        d[o[1:-1]] += (F[o[2:], k] - F[o[:-2], k]) / (hi - lo)
    return d


def hypervolume(F, ref) -> float:
    """Kesin hiperhacim (küçültme). Referansı baskınlamayan noktalar yok sayılır."""
    F = np.asarray(F, float)
    ref = np.asarray(ref, float)
    if F.size == 0:
        return 0.0
    F = F[np.all(F < ref, axis=1)]
    if len(F) == 0:
        return 0.0
    F = F[pareto_indices(F)]
    return _hv(F, ref)


def _hv(F: np.ndarray, ref: np.ndarray) -> float:
    m = F.shape[1]
    if m == 1:
        return float(ref[0] - F[:, 0].min())
    if m == 2:
        o = np.argsort(F[:, 0])
        P = F[o]
        hv, y = 0.0, ref[1]
        for x, yy in P:
            if yy < y:
                hv += (ref[0] - x) * (y - yy)
                y = yy
        return float(hv)
    # son amaç üzerinden dilimleme
    o = np.argsort(F[:, -1])
    P = F[o]
    hv = 0.0
    for i in range(len(P)):
        z_lo = P[i, -1]
        z_hi = P[i + 1, -1] if i + 1 < len(P) else ref[-1]
        if z_hi <= z_lo:
            continue
        sub = P[: i + 1, :-1]
        sub = sub[pareto_indices(sub)]
        hv += _hv(sub, ref[:-1]) * (z_hi - z_lo)
    return float(hv)
