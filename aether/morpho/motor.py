"""DC motor + dişli kutusu modeli ve enerji muhasebesi.

Fırçalı DC motor (k_t = k_e = k, SI). Sürücü PWM görev oranı u ∈ [−1, 1], bara gerilimi V:

    e   = k·ω_m = k·G·ω                    zıt EMK (ω: tekerlek açısal hızı, G: redüksiyon)
    i   = clip((u·V − e)/R, ±I_peak)        motor akımı (sürücü akım sınırı)
    τ_w = η·G·k·i                           tekerlek torku (η: dişli verimi)

MuJoCo'da bu, afin kuvvet üreteci olarak C içinde, örtük (implicitfast) tümleştirmeyle
uygulanır:

    τ_w = gain·u + bias·ω,   gain = η·G·k·V/R,   bias = −η·G²·k²/R,   |τ_w| ≤ η·G·k·I_peak

Motorun iç sürtünmesi (boşta akım I0) eklem Coulomb sürtünmesi olarak, rotor ataleti
yansıtılmış atalet (armature = G²·J) olarak eklenir.

Enerji (her fizik adımında, adım öncesi ω ve MuJoCo'nun uyguladığı τ_w ile):

    i      = τ_w / (η·G·k)
    V_t    = i·R + e                       motor uç gerilimi (akım sınırında PWM düşer)
    P_t    = V_t·i                         motora giren elektrik gücü (negatif: üretim)
    P_bat  = max(P_t, 0)/η_sürücü           bataryadan çekilen (geri kazanım YOK)
    P_cu   = i²·R                          bakır kaybı
    P_em   = e·i                           elektromekanik güç (motor milinde)
    P_w    = τ_w·ω                         tekerleğe verilen mekanik güç

Özdeşlik (testli): Σ P_bat = Σ sürücü kaybı + Σ P_cu + Σ P_em + Σ üretilen-ve-harcanan,
burada üretilen-ve-harcanan = Σ max(−P_t, 0) (fren direnci/sürücüde ısı).

Batarya akım sınırlayıcı (güç elektroniği): her kontrol periyodunun başında, adım öncesi ω
ile öngörülen batarya akımı I_b(u) = (Σ max(V_t·i, 0)/η_s + P_sabit)/V sınırı (3C) aşarsa
görev oranları ortak bir s ∈ [0, 1] ile ölçeklenir (ikiye bölme). Küçük batarya böylece
fiziksel olarak zayıf ivme demektir.

Batarya akımı kısıtı: sınırlayıcı periyot başında çalıştığı için periyot içinde (ör. çarpışmada
ω düşünce) akım sınırı aşabilir. Gerçek paketlerin sürekli ve kısa süreli (tepe) sınırları vardır.
İhlal: 1 s kayan ortalama > 1,1 × 3C (sürekli) YA DA 20 ms ortalaması > 2 × 3C (tepe; ihtiyatlı).

Motor ısıl modeli (birinci dereceden): θ' = ((i/I_sürekli)² − θ)/τ_ıs, θ(0) = 0. θ > 1 ise
sargı sürekli sınırın üstünde ısınmıştır → kısıt ihlali. Kısa kalkış akımları ihlal değildir;
takılıp uzun süre zorlanmak ihlaldir.

Bilinen yaklaşıklık: dişli verimi iki yönde simetrik uygulanır (τ_w = η·G·τ_m). Geri
sürüşte gerçek fren torku G·τ_m/η olurdu; model frenlemeyi AZ tahmin eder (ihtiyatlı).
Batarya hiçbir koşulda enerji kazanmaz; mekanik sistem enerji yaratamaz.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from aether.morpho import catalog as C


@dataclass(frozen=True)
class Drive:
    k: float
    R: float
    G: float
    eta: float
    i_peak: float
    i_cont: float
    V: float = C.V_BUS
    eta_driver: float = C.DRIVER_EFF

    @classmethod
    def from_robot(cls, robot, eta_scale: float = 1.0) -> "Drive":
        m = robot.motor
        return cls(k=m.k, R=m.R, G=robot.gear_ratio, eta=robot.gear_eff * eta_scale, i_peak=m.I_peak, i_cont=m.I_cont)

    @property
    def gain(self) -> float:
        return self.eta * self.G * self.k * self.V / self.R

    @property
    def bias(self) -> float:
        return -self.eta * self.G**2 * self.k**2 / self.R

    @property
    def tau_max(self) -> float:
        return self.eta * self.G * self.k * self.i_peak

    @property
    def torque_per_amp(self) -> float:
        return self.eta * self.G * self.k

    def battery_current(self, u: np.ndarray, omega: np.ndarray, p_static: float) -> float:
        e = self.k * self.G * omega
        i = np.clip((u * self.V - e) / self.R, -self.i_peak, self.i_peak)
        p = np.maximum((i * self.R + e) * i, 0.0) / self.eta_driver
        return float((p.sum() + p_static) / self.V)

    def limit_duty(self, u: np.ndarray, omega: np.ndarray, p_static: float, i_max: float) -> tuple[np.ndarray, float]:
        """Öngörülen batarya akımı i_max'ı aşmayacak şekilde u'yu ölçekle. (ölçeklenmiş u, s)."""
        if self.battery_current(u, omega, p_static) <= i_max:
            return u, 1.0
        lo, hi = 0.0, 1.0
        for _ in range(12):
            mid = 0.5 * (lo + hi)
            if self.battery_current(u * mid, omega, p_static) <= i_max:
                lo = mid
            else:
                hi = mid
        return u * lo, lo

    def wheel_torque(self, u, omega):
        return np.clip(self.gain * np.asarray(u) + self.bias * np.asarray(omega), -self.tau_max, self.tau_max)

    def power_terms(self, omega: np.ndarray, tau: np.ndarray) -> dict:
        """Güç dizileri (aynı şekil). omega: tekerlek açısal hızı, tau: uygulanan tekerlek torku."""
        i = tau / self.torque_per_amp
        e = self.k * self.G * omega
        p_t = (i * self.R + e) * i
        p_pos = np.maximum(p_t, 0.0)
        return {"i": i, "p_term": p_t, "p_batt": p_pos / self.eta_driver, "p_driver": p_pos * (1 / self.eta_driver - 1),
                "p_cu": i * i * self.R, "p_em": e * i, "p_wheel": tau * omega, "p_dump": np.maximum(-p_t, 0.0)}


class EnergyLedger:
    """Bölüm boyunca birikimli enerji (J). Sabit yük (elektronik + sensör) ayrı."""

    KEYS = ("batt_motor", "driver", "copper", "em", "wheel", "dump", "static")

    def __init__(self, drive: Drive, p_static: float):
        self.drive = drive
        self.p_static = p_static
        self.E = {k: 0.0 for k in self.KEYS}
        self.i2_sum = np.zeros(4)  # motor akımı karesi × dt (RMS için)
        self.t = 0.0
        self.peak_batt_current = 0.0
        self.peak_motor_power = 0.0
        self.peak_wheel_torque = np.zeros(4)
        self.tau2_sum = np.zeros(4)
        self.theta = np.zeros(4)  # motor ısıl durumu (1 = sürekli sınır)
        self.theta_max = 0.0
        self.batt_current_max_avg = 0.0  # kontrol periyodu (20 ms) ortalaması
        self._ib_periods: list[np.ndarray] = []  # periyot ortalamaları (1 s'lik kayan ortalama için)
        self._period_dt = None
        self.limited_steps = 0

    def add(self, omega: np.ndarray, tau: np.ndarray, dt: float, period: int | None = None) -> None:
        """omega, tau: (adım, 4) dizileri, sabit dt. `period`: kontrol periyodu (adım); ortalamalar (batarya akımı,
        ısıl model) periyot başına alınır. Bir bölümün bütün adımları tek çağrıda verilebilir (vektörel)."""
        n = omega.shape[0]
        if n == 0:
            return
        period = n if period is None else period
        p = self.drive.power_terms(omega, tau)
        E = self.E
        E["batt_motor"] += float(p["p_batt"].sum()) * dt
        E["driver"] += float(p["p_driver"].sum()) * dt
        E["copper"] += float(p["p_cu"].sum()) * dt
        E["em"] += float(p["p_em"].sum()) * dt
        E["wheel"] += float(p["p_wheel"].sum()) * dt
        E["dump"] += float(p["p_dump"].sum()) * dt
        E["static"] += self.p_static * n * dt
        self.t += n * dt
        i2 = p["i"] ** 2
        self.i2_sum += i2.sum(axis=0) * dt
        self.tau2_sum += (tau**2).sum(axis=0) * dt
        ib = (p["p_batt"].sum(axis=1) + self.p_static) / self.drive.V
        self.peak_batt_current = max(self.peak_batt_current, float(ib.max()))
        self.peak_motor_power = max(self.peak_motor_power, float(p["p_term"].max()))
        self.peak_wheel_torque = np.maximum(self.peak_wheel_torque, np.abs(tau).max(axis=0))
        k = n // period
        if k * period != n:  # son eksik periyot ayrı
            self._periods(ib[: k * period], i2[: k * period], k, period, dt)
            self._periods(ib[k * period:], i2[k * period:], 1, n - k * period, dt)
        else:
            self._periods(ib, i2, k, period, dt)

    def _periods(self, ib, i2, k, period, dt):
        if k == 0:
            return
        ibm = ib.reshape(k, period).mean(axis=1)
        self.batt_current_max_avg = max(self.batt_current_max_avg, float(ibm.max()))
        if self._period_dt is None:
            self._period_dt = period * dt
        self._ib_periods.append(ibm)
        # ısıl: periyot ortalaması i² ile kesin üstel güncelleme θ_k = a·θ_{k−1} + (1 − a)·r²_k
        r2 = i2.reshape(k, period, 4).mean(axis=1) / self.drive.i_cont**2
        a = math.exp(-period * dt / C.MOTOR_THERMAL_TAU)
        th = self.theta.copy()
        if k == 1:
            th = a * th + (1 - a) * r2[0]
            self.theta_max = max(self.theta_max, float(th.max()))
        else:
            from scipy.signal import lfilter
            out = lfilter([1 - a], [1, -a], r2, axis=0, zi=(a * th)[None, :])[0]
            th = out[-1]
            self.theta_max = max(self.theta_max, float(out.max()))
        self.theta = th

    def batt_current_max_1s(self) -> float:
        """Batarya akımının 1 s'lik kayan ortalamasının en büyüğü (A)."""
        if not self._ib_periods:
            return 0.0
        x = np.concatenate(self._ib_periods)
        w = max(1, round(1.0 / (self._period_dt or 0.02)))
        if len(x) <= w:
            return float(x.mean())
        c = np.cumsum(np.r_[0.0, x])
        return float(((c[w:] - c[:-w]) / w).max())

    @property
    def battery_J(self) -> float:
        return self.E["batt_motor"] + self.E["static"]

    @property
    def closure_error(self) -> float:
        """Σ P_bat − (sürücü + bakır + em + boşaltılan): sıfır olmalı (yuvarlama)."""
        E = self.E
        return E["batt_motor"] - (E["driver"] + E["copper"] + E["em"] + E["dump"])

    def motor_rms_current(self) -> np.ndarray:
        return np.sqrt(self.i2_sum / max(self.t, 1e-12))

    def rms_wheel_torque(self) -> np.ndarray:
        return np.sqrt(self.tau2_sum / max(self.t, 1e-12))

    def to_dict(self) -> dict:
        return {"E": dict(self.E), "battery_J": self.battery_J, "closure_error": self.closure_error,
                "motor_rms_current": self.motor_rms_current().tolist(), "rms_wheel_torque": self.rms_wheel_torque().tolist(),
                "peak_wheel_torque": self.peak_wheel_torque.tolist(), "peak_batt_current": self.peak_batt_current,
                "batt_current_max_avg": self.batt_current_max_avg, "batt_current_max_1s": self.batt_current_max_1s(),
                "thermal_max": self.theta_max,
                "limited_steps": self.limited_steps, "peak_motor_power": self.peak_motor_power}
