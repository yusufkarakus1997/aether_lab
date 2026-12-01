"""Sosyal etkileşim kaydı ve ağ ölçümleri (V0.4). Saf NumPy + networkx.

Kayıt (SocialRecorder)
----------------------
Kimlikler kalıcı birey kimlikleridir (slot değil). Kenarlar zaman kutularında
(varsayılan 300 s) toplanır; böylece "ilk üçte bir" ve "son üçte bir" gibi
pencereler ve zaman ağırlıklı grafikler sonradan kurulabilir.

    temas    (yönsüz)  |p_i − p_j| ≤ temas yarıçapı olduğu örnek sayısı × örnek aralığı (s)
    iletişim (yönlü)   gönderici → alıcı, alınan sinyal ağırlığı Σ w_ij (s_j1 + s_j2)
    paylaşım (yönlü)   bağışçı → alıcı, gönderilen enerji (her adım, kesin)

Ayrıca sinyal–durum ortak histogramları (karşılıklı bilgi için) örnek başına.

Ölçümler (fonksiyonlar)
-----------------------
    karşılıklılık  ρ_w = Σ_{i<j} 2·min(w_ij, w_ji) / Σ_{i≠j} w_ij      ∈ [0, 1]
    yoğunluk       |E| / (n(n−1)/2)   (yönsüz)
    topluluklar    Louvain (networkx, sabit seed) ve modülerlik Q
    boş modeller   (1) mekânsal: her bağışçının toplam yardımı TEMAS süresiyle
                       orantılı dağıtılsaydı (yakınlık her şeyi açıklıyorsa)
                   (2) rastgele: ağırlıklar aynı, alıcılar karıştırılmış
    karşılıklı bilgi  I(S; X) = Σ p(s,x) log₂ p(s,x)/(p(s)p(x))  + Miller–Madow
                      düzeltmesi; G-testi: 2N·I_nat ~ χ²((|S|−1)(|X|−1))

Bkz. docs/MATEMATIK_V04.md §4 (karşılıklı bilgi), §9–§11 (karşılıklılık, ağlar, graf).
"""

from __future__ import annotations

import math
from collections import defaultdict

import numpy as np

SIG_EDGES = (0.05, 1.0 / 3.0, 2.0 / 3.0)  # sinyal nicemleme: sessiz / düşük / orta / yüksek
N_SIG = len(SIG_EDGES) + 1
E_EDGES = (0.4, 0.75)  # enerji: düşük / orta / tok
N_E = len(E_EDGES) + 1


def quantize_signal(s: np.ndarray) -> np.ndarray:
    return np.searchsorted(np.asarray(SIG_EDGES), s, side="right")


def quantize_energy(e_frac: np.ndarray) -> np.ndarray:
    return np.searchsorted(np.asarray(E_EDGES), e_frac, side="right")


def _float_dict():  # modül düzeyinde: checkpoint (pickle) için lambda kullanılmaz
    return defaultdict(float)


def _int_dict():
    return defaultdict(int)


class SocialRecorder:
    def __init__(self, bin_s: float = 300.0, contact_radius: float = 21.0):
        self.bin_s = bin_s
        self.contact_radius = contact_radius
        self.contact: dict[int, dict] = defaultdict(_float_dict)
        self.comm: dict[int, dict] = defaultdict(_float_dict)
        self.share: dict[int, dict] = defaultdict(_float_dict)
        self.share_n: dict[int, dict] = defaultdict(_int_dict)
        # (bin) → sayımlar [q1, q2, besin görüldü, enerji kutusu]
        self.sig_hist: dict[int, np.ndarray] = {}
        self.n_share_events = 0

    def _bin(self, t: float) -> int:
        return int(t // self.bin_s)

    # ------------------------------------------------------------- kayıt
    def on_share(self, events, slot_id: np.ndarray, t: float) -> None:
        if not events:
            return
        b = self._bin(t)
        S, N = self.share[b], self.share_n[b]
        for d, r, sent, _got in events:
            key = (int(slot_id[d]), int(slot_id[r]))
            S[key] += sent
            N[key] += 1
        self.n_share_events += len(events)

    def sample(self, t: float, dt_sample: float, pos: np.ndarray, alive: np.ndarray, slot_id: np.ndarray,
               reception=None, signals=None, net_mask=None, food_seen=None, energy_frac=None) -> None:
        b = self._bin(t)
        idx = np.flatnonzero(alive)
        if idx.size >= 2:
            p = pos[idx]
            d = p[:, None, :] - p[None, :, :]
            close = np.hypot(d[..., 0], d[..., 1]) <= self.contact_radius
            ii, jj = np.nonzero(np.triu(close, k=1))
            C = self.contact[b]
            for a_, c_ in zip(slot_id[idx[ii]].tolist(), slot_id[idx[jj]].tolist()):
                C[(a_, c_) if a_ < c_ else (c_, a_)] += dt_sample
        if reception is not None and reception.recv.size:
            M = self.comm[b]
            for s_id, r_slot, w in zip(reception.send_id.tolist(), reception.recv.tolist(), reception.weight.tolist()):
                if w > 0:
                    M[(int(s_id), int(slot_id[r_slot]))] += w * dt_sample
        if signals is not None and net_mask is not None:
            m = net_mask & alive
            if m.any():
                h = self.sig_hist.setdefault(b, np.zeros((N_SIG, N_SIG, 2, N_E), dtype=np.int64))
                np.add.at(h, (quantize_signal(signals[m, 0]), quantize_signal(signals[m, 1]),
                              food_seen[m].astype(int), quantize_energy(energy_frac[m])), 1)

    # ---------------------------------------------------------- pencere
    def window(self, kind: str, t0: float, t1: float) -> dict:
        """[t0, t1) penceresindeki kutuların toplamı (kenar → ağırlık)."""
        src = {"contact": self.contact, "comm": self.comm, "share": self.share}[kind]
        out: dict = defaultdict(float)
        for b, edges in src.items():
            if t0 <= b * self.bin_s < t1:
                for k, v in edges.items():
                    out[k] += v
        return dict(out)

    def signal_hist(self, t0: float, t1: float) -> np.ndarray:
        h = np.zeros((N_SIG, N_SIG, 2, N_E), dtype=np.int64)
        for b, arr in self.sig_hist.items():
            if t0 <= b * self.bin_s < t1:
                h += arr
        return h


# --------------------------------------------------------------- ölçümler
def reciprocity_weighted(edges: dict) -> float:
    """ρ_w = Σ_{i<j} 2·min(w_ij, w_ji) / Σ w. Karşılıksız tek yönlü akış 0, tam karşılıklı 1."""
    tot = sum(v for (a, b), v in edges.items() if v > 0 and a != b)  # kendine kenarlar yok sayılır
    if tot <= 0:
        return float("nan")
    recip = 0.0
    for (a, b), w in edges.items():
        if a < b:
            recip += 2.0 * min(w, edges.get((b, a), 0.0))
    return recip / tot


def reciprocity_binary(edges: dict) -> float:
    """Tersi de var olan yönlü kenarların oranı."""
    E = [k for k, v in edges.items() if v > 0 and k[0] != k[1]]
    if not E:
        return float("nan")
    s = set(E)
    return sum((b, a) in s for a, b in E) / len(E)


def flow_decomposition(edges: dict) -> dict:
    """Toplam akışı karşılıklı (Σ 2·min) ve karşılıksız (|w_ij − w_ji|) kısımlara ayırır."""
    tot = sum(v for (a, b), v in edges.items() if a != b)
    rec = 0.0
    for (a, b), w in edges.items():
        if a < b:
            rec += 2.0 * min(w, edges.get((b, a), 0.0))
    return {"total": tot, "reciprocated": rec, "unreciprocated": tot - rec}


def undirected(edges: dict) -> dict:
    out: dict = defaultdict(float)
    for (a, b), w in edges.items():
        if a != b:
            out[(a, b) if a < b else (b, a)] += w
    return dict(out)


def density(edges_undirected: dict, n_nodes: int) -> float:
    if n_nodes < 2:
        return float("nan")
    E = sum(1 for v in edges_undirected.values() if v > 0)
    return E / (n_nodes * (n_nodes - 1) / 2)


def communities(edges_undirected: dict, seed: int = 0):
    """Louvain toplulukları ve modülerlik Q (networkx). Dönüş: (topluluk listesi, Q)."""
    import networkx as nx

    G = nx.Graph()
    for (a, b), w in edges_undirected.items():
        if w > 0:
            G.add_edge(a, b, weight=float(w))
    if G.number_of_edges() == 0:
        return [], float("nan")
    comms = nx.algorithms.community.louvain_communities(G, weight="weight", seed=seed)
    Q = nx.algorithms.community.modularity(G, comms, weight="weight")
    return [sorted(c) for c in comms], float(Q)


def weight_shuffled(edges_undirected: dict, rng: np.random.Generator) -> dict:
    """Rastgele boş model: aynı kenar ağırlıkları, rastgele düğüm çiftleri (aynı düğüm kümesi)."""
    nodes = sorted({n for e in edges_undirected for n in e})
    w = [v for v in edges_undirected.values() if v > 0]
    if len(nodes) < 2:
        return {}
    out: dict = defaultdict(float)
    for v in w:
        a, b = rng.choice(len(nodes), 2, replace=False)
        a, b = nodes[a], nodes[b]
        out[(a, b) if a < b else (b, a)] += v
    return dict(out)


def proximity_null(share_edges: dict, contact_edges: dict) -> dict:
    """Mekânsal boş model: bağışçı i'nin toplam yardımı G_i, temas süresiyle orantılı dağıtılır.

        e_ij = G_i · c_ij / Σ_k c_ik        (c: yönsüz temas süresi)

    Gözlenen yardım bu beklenti gibi dağılıyorsa "yakınlık her şeyi açıklıyor" denir.
    """
    give: dict = defaultdict(float)
    for (a, _b), v in share_edges.items():
        give[a] += v
    partners: dict = defaultdict(list)
    for (a, b), c in contact_edges.items():
        if c > 0:
            partners[a].append((b, c))
            partners[b].append((a, c))
    out: dict = defaultdict(float)
    for a, G in give.items():
        ps = partners.get(a, [])
        tot = sum(c for _, c in ps)
        if tot <= 0:
            continue
        for b, c in ps:
            out[(a, b)] += G * c / tot
    return dict(out)


def same_group_fraction(edges: dict, group_of) -> float:
    """Akışın, iki ucu aynı gruptaki (ör. aynı kurucu soy) kenarlara düşen payı."""
    tot = sum(edges.values())
    if tot <= 0:
        return float("nan")
    return sum(v for (a, b), v in edges.items() if group_of(a) == group_of(b)) / tot


# ------------------------------------------------------ karşılıklı bilgi
def mutual_information(joint: np.ndarray, correction: bool = True) -> dict:
    """İki ayrık değişkenin ortak sayım tablosundan I(X; Y) (bit).

    Plug-in tahmin pozitif yanlıdır; Miller–Madow düzeltmesi
    (K_xy − K_x − K_y + 1)/(2N ln 2) çıkarılır (K: sıfır olmayan hücre sayısı).
    G-testi: G = 2N·I·ln2 ~ χ²((K_x−1)(K_y−1)) (bağımsızlık H0).
    """
    J = np.asarray(joint, dtype=float)
    N = J.sum()
    if N <= 0:
        return {"mi_bits": float("nan"), "mi_plugin": float("nan"), "n": 0, "p_value": float("nan")}
    P = J / N
    px, py = P.sum(axis=1), P.sum(axis=0)
    nz = P > 0
    mi = float((P[nz] * np.log2(P[nz] / np.outer(px, py)[nz])).sum())
    kx, ky, kxy = int((px > 0).sum()), int((py > 0).sum()), int(nz.sum())
    mm = (kxy - kx - ky + 1) / (2 * N * math.log(2)) if correction else 0.0
    dof = max(1, (kx - 1) * (ky - 1))
    G = 2 * N * mi * math.log(2)
    try:
        from scipy.stats import chi2

        p = float(chi2.sf(G, dof))
    except Exception:  # pragma: no cover
        p = float("nan")
    return {"mi_bits": max(0.0, mi - mm), "mi_plugin": mi, "n": int(N), "p_value": p, "dof": dof}


def entropy_bits(counts) -> float:
    c = np.asarray(counts, float).ravel()
    c = c[c > 0]
    if c.size == 0:
        return 0.0
    p = c / c.sum()
    return float(-(p * np.log2(p)).sum())


def signal_information(hist: np.ndarray) -> dict:
    """Sinyal histogramından: I(sinyal; besin görüldü), I(sinyal; enerji kutusu), H(sinyal).

    Sinyal = iki kanalın ortak nicemlenmiş değeri (16 durum)."""
    S = hist.reshape(N_SIG * N_SIG, 2, N_E)
    food = mutual_information(S.sum(axis=2))
    energy = mutual_information(S.sum(axis=1))
    return {"I_food": food, "I_energy": energy, "H_signal": entropy_bits(S.sum(axis=(1, 2))), "n": int(S.sum()),
            "frac_silent": float(hist[0, 0].sum() / hist.sum()) if hist.sum() else float("nan")}
