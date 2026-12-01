"""Yerel iletişim kanalı (V0.4).

Her canlı her adımda K = 2 sürekli sinyal yayar: s_k ∈ [0, 1). Sinyallerin
ANLAMI kodlanmamıştır: değerleri sinir ağının çıkışıdır ve evrimle şekillenir.

Alım (alıcı i, menzil içindeki göndericiler j ≠ i):

    w_ij = 1 − d_ij / R_c                      mesafeyle doğrusal sönüm, d ≤ R_c
    r_ik = tanh( Σ_j w_ij · s_jk ) + ε_ik      ε ~ N(0, σ²)  (alıcı gürültüsü)
    yön_i = açı( Σ_j w_ij (s_j1 + s_j2) · (p_j − p_i)/d_ij ) − θ_i     ∈ (−π, π]

Alıcı yalnızca yerel bir yoğunluk ve "sesin geldiği yön" duyar; göndericinin
kimliğini ya da dünyanın küresel durumunu bilmez.

Zamanlama ve determinizm
------------------------
Adım t'nin sonunda yayılan sinyaller adım t + 1 + gecikme'de alınır
(`delay` = ek gecikme adımı). Aynı adımda bütün alımlar sinyallerin TEK bir
anlık görüntüsünden hesaplanır: işlem sırası sonucu değiştirmez. Toplama
np.add.at ile (alıcı, gönderici) sözlük sırasında yapılır.

Paket kaybı: menzil içindeki her (gönderici, alıcı) çifti p olasılıkla düşer.
Bu çekiliş yalnızca p > 0 iken ve yalnızca menzil içi çiftler için yapılır.

Modlar
------
    "off"        kanal yok: alım 0, sinyal maliyeti 0 (kapasite yok)
    "on"         normal
    "scrambled"  sinyaller yaşayan göndericiler arasında her adımda rastgele
                 karıştırılır. Dağılım ve maliyet aynı kalır, gönderici
                 durumuyla ilişki (bilgi) yok olur.

Maliyet: yaşayan her gönderici c_s · Σ_k s_k · Δt enerji öder ("off" hariç).
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass

import numpy as np

from aether.spatial import cross_pairs

COMM_MODES = ("off", "on", "scrambled")


@dataclass(frozen=True)
class CommConfig:
    mode: str = "off"
    channels: int = 2
    range: float = 150.0
    noise: float = 0.05  # alıcı gürültüsü σ
    delay: int = 0  # ek gecikme (adım)
    loss: float = 0.0  # çift başına paket kaybı olasılığı
    cost: float = 0.3  # E/s, kanal başına birim genlik

    def __post_init__(self):
        if self.mode not in COMM_MODES:
            raise ValueError(f"mode: {COMM_MODES}")
        if self.channels != 2:
            raise ValueError("V0.4: 2 kanal")
        if self.range <= 0 or self.noise < 0 or self.delay < 0 or not 0 <= self.loss < 1 or self.cost < 0:
            raise ValueError("geçersiz iletişim parametresi")

    @property
    def active(self) -> bool:
        return self.mode != "off"


@dataclass
class Reception:
    received: np.ndarray  # (C, 2) alınan yoğunluk (gürültülü)
    direction: np.ndarray  # (C,) normalize yön ∈ [−1, 1], duyulmadıysa 0
    heard: np.ndarray  # (C,) bool, en az bir gönderici
    recv: np.ndarray  # çift listesi: alıcı slotu
    send: np.ndarray  # çift listesi: gönderici slotu (yayın anındaki)
    send_id: np.ndarray  # gönderici birey kimliği
    weight: np.ndarray  # w_ij · (s_j1 + s_j2)


def _empty(C: int) -> Reception:
    z = np.zeros(0, np.int64)
    return Reception(np.zeros((C, 2)), np.zeros(C), np.zeros(C, bool), z, z, z, np.zeros(0))


class CommChannel:
    def __init__(self, capacity: int, cfg: CommConfig, rng: np.random.Generator):
        self.C = capacity
        self.cfg = cfg
        self.rng = rng
        self.buffer: deque = deque(maxlen=cfg.delay + 1)
        self.last = _empty(capacity)

    def set_config(self, cfg: CommConfig) -> None:
        """Müdahale: mod/gürültü/kayıp değişebilir. Gecikme değişirse tampon yeniden kurulur."""
        if cfg.delay != self.cfg.delay:
            self.buffer = deque(list(self.buffer)[-(cfg.delay + 1):], maxlen=cfg.delay + 1)
        self.cfg = cfg

    # ------------------------------------------------------------ yayın
    def emit(self, pos: np.ndarray, signals: np.ndarray, alive: np.ndarray, ids: np.ndarray) -> None:
        s = np.where(alive[:, None], signals, 0.0)
        self.buffer.append((pos.copy(), s.copy(), alive.copy(), ids.copy()))

    def cost_rate(self, signals: np.ndarray, alive: np.ndarray) -> np.ndarray:
        """(C,) E/s. Kanal kapalıyken 0."""
        if not self.cfg.active:
            return np.zeros(self.C)
        return np.where(alive, self.cfg.cost * signals.sum(axis=1), 0.0)

    # ------------------------------------------------------------- alım
    def receive(self, pos: np.ndarray, heading: np.ndarray, alive: np.ndarray, ids: np.ndarray,
                method: str = "brute") -> Reception:
        cfg = self.cfg
        if not cfg.active or len(self.buffer) < cfg.delay + 1:
            self.last = _empty(self.C)
            return self.last
        s_pos, s_sig, s_alive, s_ids = self.buffer[0]
        senders = np.flatnonzero(s_alive)
        receivers = np.flatnonzero(alive)
        if cfg.mode == "scrambled" and senders.size > 1:
            s_sig = s_sig.copy()
            s_sig[senders] = s_sig[senders[self.rng.permutation(senders.size)]]
        out = _empty(self.C)
        if senders.size and receivers.size:
            if method == "kdtree":
                li, lj = cross_pairs(pos[receivers], s_pos[senders], cfg.range)
            else:
                d0 = s_pos[senders][None, :, :] - pos[receivers][:, None, :]
                li, lj = np.nonzero(np.hypot(d0[..., 0], d0[..., 1]) <= cfg.range * (1 + 1e-9) + 1e-9)
            i, j = receivers[li], senders[lj]
            d = s_pos[j] - pos[i]
            dist = np.hypot(d[:, 0], d[:, 1])
            keep = (dist <= cfg.range) & (s_ids[j] != ids[i])
            i, j, d, dist = i[keep], j[keep], d[keep], dist[keep]
            if cfg.loss > 0 and i.size:
                ok = self.rng.random(i.size) >= cfg.loss
                i, j, d, dist = i[ok], j[ok], d[ok], dist[ok]
            w = 1.0 - dist / cfg.range
            agg = np.zeros((self.C, 2))
            np.add.at(agg, i, w[:, None] * s_sig[j])
            loud = w * s_sig[j].sum(axis=1)
            safe = np.where(dist > 0, dist, 1.0)
            vec = np.zeros((self.C, 2))
            np.add.at(vec, i, loud[:, None] * d / safe[:, None])
            heard = np.zeros(self.C, bool)
            heard[i[loud > 0]] = True
            ang = np.arctan2(vec[:, 1], vec[:, 0]) - heading
            ang = (ang + np.pi) % (2 * np.pi) - np.pi
            out = Reception(np.tanh(agg), np.where(heard, ang / np.pi, 0.0), heard, i, j, s_ids[j], loud)
        if cfg.noise > 0:
            out.received = out.received + cfg.noise * self.rng.standard_normal((self.C, 2))
        out.received = np.where(alive[:, None], np.clip(out.received, -1.0, 1.0), 0.0)
        self.last = out
        return out
