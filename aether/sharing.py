"""Enerji paylaşımı (V0.4).

Bir canlı, yakınındaki (merkezler arası ≤ `range`) en yakın başka canlıya
enerji aktarabilir. Ne kadar aktarılacağını kendi sinir ağı belirler:

    istenen  = pay_i · r_max · Δt                 pay_i ∈ [0, 1)  (ağ çıkışı)
    gönder   = min(istenen, E_i, (E_max − E_j)/η)  bağışçı olanı verir; alıcı dolarsa fazlası gönderilmez
    alıcı    += η · gönder
    kayıp    = (1 − η) · gönder                   deftere "share_loss" olarak

Korunum: Σ E değişimi = −kayıp ≤ 0. Paylaşım ENERJİ YARATAMAZ (η ≤ 1 zorunlu).

Kurallar:
  • kendine aktarım yok (alıcı her zaman başka bir canlı),
  • yardım zorunlu değil (pay = 0 olabilir; evrimle değişir),
  • iş birliğine yapay ödül YOK: fitness tanımı yok, seçilim yalnızca ekolojiden,
  • bağışçılar artan slot sırasıyla işlenir; her aktarım sonraki bağışçının
    gördüğü enerjiyi günceller (deterministik sıra).

Alıcı seçimi: en yakın yaşayan başka canlı (eşitlikte küçük indeks). Ağın
alıcı seçme yetkisi yoktur. Kime yardım edileceğini yalnızca KONUM belirler.
Bu yüzden akrabaya yönelik yardım ancak mekânsal yapıyla (akrabaların yakın
yaşamasıyla) mümkündür (Deney D).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from aether.spatial import cross_pairs


@dataclass(frozen=True)
class ShareConfig:
    enabled: bool = False
    rate_max: float = 10.0  # E/s
    efficiency: float = 0.9  # η: alıcıya ulaşan pay
    range: float = 21.0  # 3r (temas mesafesi civarı)

    def __post_init__(self):
        if not 0.0 <= self.efficiency <= 1.0:
            raise ValueError("efficiency [0, 1] olmalı (paylaşım enerji yaratamaz)")
        if self.rate_max < 0 or self.range <= 0:
            raise ValueError("geçersiz paylaşım parametresi")


def nearest_partner(pos: np.ndarray, alive: np.ndarray, rng_: float, method: str = "brute") -> np.ndarray:
    """(C,) her yaşayan canlı için menzildeki en yakın başka yaşayan canlının slotu; yoksa −1."""
    C = len(pos)
    out = np.full(C, -1, dtype=np.int64)
    idx = np.flatnonzero(alive)
    if idx.size < 2:
        return out
    if method == "kdtree":
        li, lj = cross_pairs(pos[idx], pos[idx], rng_)
    else:
        d0 = pos[idx][None, :, :] - pos[idx][:, None, :]
        li, lj = np.nonzero(np.hypot(d0[..., 0], d0[..., 1]) <= rng_ * (1 + 1e-9) + 1e-9)
    keep = li != lj
    li, lj = li[keep], lj[keep]
    d = pos[idx[lj]] - pos[idx[li]]
    dist = np.hypot(d[:, 0], d[:, 1])
    ok = dist <= rng_
    li, lj, dist = li[ok], lj[ok], dist[ok]
    if li.size == 0:
        return out
    o = np.lexsort((lj, dist, li))
    first = np.ones(o.size, bool)
    first[1:] = li[o][1:] != li[o][:-1]
    k = o[first]
    out[idx[li[k]]] = idx[lj[k]]
    return out


def transfer(energy: np.ndarray, alive: np.ndarray, pos: np.ndarray, share: np.ndarray, can_share: np.ndarray,
             cfg: ShareConfig, energy_max: float, dt: float, ledger=None, method: str = "brute"):
    """Paylaşımı uygular (energy yerinde değişir). Dönüş: [(bağışçı, alıcı, gönderilen, ulaşan), …]."""
    events: list[tuple[int, int, float, float]] = []
    want = np.where(alive & can_share, share, 0.0) * cfg.rate_max * dt
    donors = np.flatnonzero(want > 0)
    if donors.size == 0:
        return events
    partner = nearest_partner(pos, alive, cfg.range, method)
    eta = cfg.efficiency
    for d in donors:
        r = int(partner[d])
        if r < 0:
            continue
        give = min(float(want[d]), float(energy[d]))
        if eta > 0:
            give = min(give, (energy_max - float(energy[r])) / eta)
        if give <= 0:
            continue
        energy[d] -= give
        energy[r] += eta * give
        if ledger is not None:
            ledger.share_out[d] += give
            ledger.share_in[r] += eta * give
            ledger.share_loss[d] += (1.0 - eta) * give
        events.append((int(d), r, give, eta * give))
    return events
