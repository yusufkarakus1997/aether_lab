"""Kontrolcüler. Giriş ve çıkışların anlamı BÜTÜN gövdelerde aynıdır.

Gözlem vektörü (14):
    0, 1   sin β, cos β         hedef yönü (gövde çerçevesinde, düzleme izdüşüm)
    2      tanh(d/5)            hedef uzaklığı (d, m)
    3      v_x / 2              ileri hız (m/s ÷ 2)
    4      ω_z / 2              sapma hızı (rad/s ÷ 2)
    5, 6   eğim, yuvarlanma     gövdenin yerçekimine göre yunuslama ve yatış açısı (rad ÷ 0,5)
    7–13   yakınlık             7 ışın: exp(−d / 2 m) (menzil dışı ya da görülmezse 0). Işın
                                açıları gövdenin görüş açısına yayılır; ölçek gövdeden bağımsız.
                                d = 0,5 m → 0,78; 1 m → 0,61; 2 m → 0,37; 8 m → 0,02.
Çıkış (2): sol ve sağ tekerlek sürücü görev oranı u ∈ [−1, 1] (PWM). Aynı u, farklı motor ve
dişliyle farklı tork ve hız üretir; çıkışın ANLAMI (gerilim oranı) aynıdır.
"""

from __future__ import annotations

import math

import numpy as np

from aether.morpho.catalog import SENSOR_RAYS

N_OBS = 7 + SENSOR_RAYS
N_ACT = 2
HIDDEN = 12


class NeuralController:
    """Tek gizli katmanlı tanh MLP: 14 → 12 → 2. Parametreler düz vektör θ."""

    n_params = N_OBS * HIDDEN + HIDDEN + HIDDEN * N_ACT + N_ACT  # 206

    def __init__(self, theta: np.ndarray):
        theta = np.asarray(theta, dtype=float)
        if theta.shape != (self.n_params,):
            raise ValueError(f"θ boyutu {self.n_params} olmalı")
        a = N_OBS * HIDDEN
        self.W1 = theta[:a].reshape(HIDDEN, N_OBS)
        self.b1 = theta[a:a + HIDDEN]
        b = a + HIDDEN
        self.W2 = theta[b:b + HIDDEN * N_ACT].reshape(N_ACT, HIDDEN)
        self.b2 = theta[b + HIDDEN * N_ACT:]
        self.theta = theta

    def __call__(self, obs: np.ndarray) -> np.ndarray:
        h = np.tanh(self.W1 @ obs + self.b1)
        return np.tanh(self.W2 @ h + self.b2)

    @staticmethod
    def init_params(rng: np.random.Generator, scale: float = 0.5) -> np.ndarray:
        """Giriş sayısına göre ölçekli Gauss başlangıcı (Xavier benzeri)."""
        a = N_OBS * HIDDEN
        th = np.zeros(NeuralController.n_params)
        th[:a] = rng.standard_normal(a) * scale / math.sqrt(N_OBS)
        b = a + HIDDEN
        th[b:b + HIDDEN * N_ACT] = rng.standard_normal(HIDDEN * N_ACT) * scale / math.sqrt(HIDDEN)
        return th


PROX_SCALE = 2.0  # m


def prox_to_dist(prox: np.ndarray) -> np.ndarray:
    with np.errstate(divide="ignore"):
        return np.where(prox > 0, -PROX_SCALE * np.log(np.maximum(prox, 1e-300)), np.inf)


class ClassicController:
    """El ile tasarlanmış referans: hedefe (ya da rota havucuna) oransal yönelme + ışınlarla
    "boşluğu izle" engelden kaçınma. Bütün eşikler metre cinsinden.

        açıklıkᵢ = clip((min(d_{i−1}, dᵢ, d_{i+1}) − r_güv) / r_serb, 0, 1)
        hedef ışını açıksa yön = β, değilse yön = argmaxᵢ [açıklıkᵢ + k_g·cos(açıᵢ − β)]
        dönüş = k_β·yön − k_o·Σ exp(−dᵢ/0,5)·sin(açıᵢ)
        ileri = v·max(cos yön, 0)·clip((d_ön − 0,25)/0,75, f_min, 1)·min(1, d_hedef/d_yavaş)
        önü tamamen kapalıysa (d_ön < 0,3 m): hafif geri + açık tarafa dönüş
        u_sol = ileri − dönüş, u_sağ = ileri + dönüş, [−1, 1] kırpma

    Gövdeden bağımsızdır; yalnız gözlemi kullanır. Parametreler pilotta referans gövdede ve
    YALNIZ eğitim parkurlarında ayarlandı, sonra DONDURULDU (V0.5_TEKNIK_KARAR §7)."""

    # Ayar (son fizik modeliyle): 216 kombinasyonluk ızgara, referans gövde, 16 eğitim parkuru (A, B, C20, D × 4;
    # ayar koşu seed'i 999, ana deneylerde kullanılmaz). Seçilen: eğitim başarısı 16/16, kısıt ihlali 0. Değerler
    # ızgara kenarında: 16 parkura aşırı uyum riski; gerçek başarı ayrık değerlendirme parkurlarında ölçülür.
    DEFAULTS = {"k_beta": 2.5, "k_obs": 1.5, "v": 0.9, "d_slow": 1.5, "k_goal": 1.0, "r_safe": 0.55, "r_free": 1.0,
                "f_min": 0.15}

    def __init__(self, fov_deg: float, **kw):
        self.angles = ray_angles(fov_deg)
        self.front = np.abs(self.angles) < math.radians(35)
        self.p = {**self.DEFAULTS, **kw}

    def __call__(self, obs: np.ndarray) -> np.ndarray:
        p = self.p
        beta = math.atan2(obs[0], obs[1])
        d_goal = 5.0 * math.atanh(min(obs[2], 0.999999))
        dist = prox_to_dist(obs[7:])
        ang = self.angles
        clear = np.minimum(dist, np.minimum(np.r_[dist[1:], np.inf], np.r_[np.inf, dist[:-1]]))
        openness = np.clip((clear - p["r_safe"]) / p["r_free"], 0.0, 1.0)
        heading = beta
        if abs(beta) <= ang[-1] + 1e-9:
            j = int(np.argmin(np.abs(ang - beta)))
            if openness[j] < 0.6:
                heading = float(ang[int(np.argmax(openness + p["k_goal"] * np.cos(ang - beta)))])
        near = np.exp(-np.where(np.isfinite(dist), dist, 1e9) / 0.5)
        turn = p["k_beta"] * heading - p["k_obs"] * float(np.sum(near * np.sin(ang)))
        d_front = float(np.min(np.where(self.front, dist, np.inf))) if self.front.any() else np.inf
        if d_front < 0.3:
            side = 1.0 if float(np.sum(openness * np.sin(ang))) >= 0 else -1.0
            return np.clip(np.array([-0.2 - 0.5 * side, -0.2 + 0.5 * side]), -1.0, 1.0)
        f = min(1.0, max(p["f_min"], (d_front - 0.25) / 0.75)) if np.isfinite(d_front) else 1.0
        fwd = p["v"] * max(math.cos(heading), 0.0) * f * min(1.0, d_goal / p["d_slow"])
        return np.clip(np.array([fwd - turn, fwd + turn]), -1.0, 1.0)


class ManualController:
    """Stüdyoda klavye ile sürüş (u_sol, u_sağ dışarıdan yazılır)."""

    def __init__(self):
        self.u = np.zeros(2)

    def __call__(self, obs):
        return self.u.copy()


def ray_angles(fov_deg: float) -> np.ndarray:
    half = math.radians(fov_deg) / 2
    return np.linspace(-half, half, SENSOR_RAYS)
