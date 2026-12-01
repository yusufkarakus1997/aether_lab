"""Bileşen kataloğu. **BÜTÜN DEĞERLER VARSAYIMSALDIR.**

Hiçbir satır gerçek bir ürünün veri sayfasından alınmadı. Değerler, ilgili ürün
sınıflarının tipik büyüklük aralıklarına göre seçildi ve **birbiriyle fiziksel olarak
tutarlı** olacak şekilde türetildi. Örneğin bir DC motorun stall torku ve boşta hızı
ayrı ayrı verilmez; ikisi de aynı (V, R, k) üçlüsünden hesaplanır:

    ω₀ = V/k            boşta hız (rad/s)
    τ_s = k·V/R         stall torku (N·m)
    P_max = V²/(4R)     en büyük mekanik güç (ω = ω₀/2'de)

Böylece "bağımsız tork ve hız genlerinden fiziksel olarak imkânsız güç" elde
edilemez (V0.5 görev tanımı §4). Gerçek bir robota aktarmadan önce her değer
seçilen gerçek ürünün veri sayfasıyla değiştirilmeli ve doğrulanmalıdır.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass

SOURCE = "varsayımsal (tipik ürün sınıfı aralıklarından türetildi; gerçek ürün değil)"

G = 9.81  # m/s²
V_BUS = 24.0  # V, sabit bara gerilimi (varsayımsal Li-ion paket; şarj durumuna bağlı düşüş modellenmedi)


@dataclass(frozen=True)
class Motor:
    """Fırçalı DC motor (24 V). SI birimleri; k_t = k_e = k (N·m/A = V·s/rad)."""

    name: str
    R: float  # sargı direnci, Ω
    k: float  # tork/zıt-EMK sabiti
    I0: float  # boşta akım, A (iç sürtünme: τ_f = k·I0)
    I_peak: float  # sürücü akım sınırı, A
    I_cont: float  # sürekli (ısıl) akım sınırı, A
    J: float  # rotor ataleti, kg·m²
    mass: float  # kg
    length: float  # m (eksen boyunca)
    diameter: float  # m
    cost: float  # € (varsayımsal)

    @property
    def omega0(self) -> float:
        return V_BUS / self.k

    @property
    def stall_torque(self) -> float:
        return self.k * V_BUS / self.R

    @property
    def stall_current(self) -> float:
        return V_BUS / self.R

    @property
    def p_max(self) -> float:
        """Teorik en büyük mekanik güç V²/(4R) (ω₀/2'de, akım V/(2R)). Akım sınırı I_peak < V/(2R) ise
        ulaşılamaz; ulaşılabilir değer `p_max_reachable` (M4, M5)."""
        return V_BUS**2 / (4 * self.R)

    @property
    def p_max_reachable(self) -> float:
        """Akım sınırıyla ulaşılabilir en büyük mekanik güç: i = min(I_peak, V/2R), P = k·i·(V − iR)/k."""
        i = min(self.I_peak, V_BUS / (2 * self.R))
        return i * (V_BUS - i * self.R)

    def to_dict(self) -> dict:
        d = asdict(self)
        d.update(omega0=self.omega0, stall_torque=self.stall_torque, p_max=self.p_max, p_max_reachable=self.p_max_reachable,
                 source=SOURCE)
        return d


MOTORS: tuple[Motor, ...] = (
    Motor("M1-küçük", R=8.0, k=0.022, I0=0.08, I_peak=3.0, I_cont=0.8, J=2.0e-6, mass=0.10, length=0.060, diameter=0.028, cost=15.0),
    Motor("M2-orta", R=2.0, k=0.030, I0=0.20, I_peak=8.0, I_cont=2.5, J=1.2e-5, mass=0.22, length=0.070, diameter=0.036, cost=25.0),
    Motor("M3-büyük", R=0.8, k=0.045, I0=0.40, I_peak=15.0, I_cont=5.0, J=5.0e-5, mass=0.40, length=0.090, diameter=0.045, cost=45.0),
    Motor("M4-güçlü", R=0.3, k=0.060, I0=0.80, I_peak=25.0, I_cont=10.0, J=1.5e-4, mass=0.90, length=0.110, diameter=0.060, cost=90.0),
    Motor("M5-verimli", R=0.5, k=0.050, I0=0.15, I_peak=18.0, I_cont=7.0, J=8.0e-5, mass=0.55, length=0.080, diameter=0.050, cost=120.0),
)

# ----------------------------------------------------------------- dişli kutusu
GEAR_STAGE_MAX = 7.0  # kademe başına en büyük oran
GEAR_STAGE_EFF = 0.90  # kademe başına verim (düz/planet dişli için tipik 0,90–0,95; ihtiyatlı)
GEAR_STAGE_LEN = 0.015  # m, kademe başına eksenel boy
GEAR_STAGE_MASS_FRAC = 0.30  # kademe kütlesi = 0,30 · motor kütlesi + 0,02 kg
GEAR_STAGE_COST_FRAC = 0.30


def gear_stages(ratio: float) -> int:
    return max(1, math.ceil(math.log(ratio) / math.log(GEAR_STAGE_MAX) - 1e-12))


def gear_efficiency(ratio: float) -> float:
    return GEAR_STAGE_EFF ** gear_stages(ratio)


# --------------------------------------------------------------------- batarya
BATT_WH_PER_KG = 130.0  # paket düzeyi (hücre + BMS + kutu)
BATT_WH_PER_L = 250.0
BATT_HEIGHT = 0.05  # m, düz paket
BATT_C_RATE = 3.0  # sürekli deşarj, C (güç elektroniği toplam akımı bununla sınırlar)
BATT_FIXED_MASS = 0.05  # kg (konnektör, kablo)
BATT_COST_PER_WH = 0.5
BATT_FIXED_COST = 10.0


def battery_mass(wh: float) -> float:
    return wh / BATT_WH_PER_KG + BATT_FIXED_MASS


def battery_volume(wh: float) -> float:
    return wh / BATT_WH_PER_L * 1e-3  # m³


def battery_max_current(wh: float) -> float:
    return BATT_C_RATE * wh / V_BUS  # A


MOTOR_THERMAL_TAU = 120.0  # s, sargı ısıl zaman sabiti (birinci dereceden model; varsayımsal, bütün motorlar)

# ----------------------------------------------------------------- elektronik
ELEC_MASS = 0.40  # kg (denetleyici + 4 sürücü + IMU)
ELEC_SIZE = (0.12, 0.08, 0.04)  # m
ELEC_POWER = 4.0  # W, sabit
DRIVER_EFF = 0.95  # motor sürücü verimi
ELEC_COST = 60.0
DRIVER_COST_PER_A = 2.0  # € / A (sürücü akım sınıfı)

# --------------------------------------------------------------------- sensör
# Mesafe tarayıcı (LiDAR benzeri): menzil ve görüş açısı genetik; kütle, güç, maliyet bunlardan.
SENSOR_RAYS = 7
SENSOR_RANGE_MAX = 8.0  # m (gen aralığının üstü; kontrolcü girişi bununla normalleşir)


def sensor_mass(range_m: float, fov_deg: float) -> float:
    return 0.05 + 0.015 * range_m + 0.0005 * fov_deg


def sensor_power(range_m: float, fov_deg: float) -> float:
    return 0.3 + 0.12 * range_m + 0.004 * fov_deg


def sensor_cost(range_m: float, fov_deg: float) -> float:
    return 20.0 + 12.0 * range_m + 0.3 * fov_deg


SENSOR_SIZE = (0.05, 0.05, 0.04)
MAST_LIN_DENSITY = 0.30  # kg/m (alüminyum boru)
MAST_RADIUS = 0.012  # m
MAST_COST_PER_M = 20.0

# ------------------------------------------------------------ şasi ve tekerlek
CHASSIS_HEIGHT = 0.08  # m (sabit platform yüksekliği; aks şasi ortasında)
SHEET_T = 0.002  # m, alüminyum sac
AL_DENSITY = 2700.0  # kg/m³
CHASSIS_COST_PER_KG = 15.0
WHEEL_DENSITY = 450.0  # kg/m³, etkin (lastik + jant ortalaması)
WHEEL_COST_FIXED = 5.0
WHEEL_COST_PER_M = 40.0  # € / m çap

PAYLOAD_MASS = 1.0  # kg, bütün tasarımlarda ortak görev yükü (şasi üstünde, ortada)
PAYLOAD_SIZE = (0.15, 0.15, 0.06)

# --------------------------------------------------------------- yer etkileşimi
ROLLING_RESISTANCE_LEN = 0.0015  # m: yuvarlanma direnci torku τ = μ_r·N (C_rr = μ_r/r). Tekerlek ekleminde Coulomb
#                                  sürtünmesi olarak, STATİK tekerlek yüküyle (× cos eğim) uygulanır. MuJoCo'nun
#                                  temas düzeyi yuvarlanma sürtünmesi (condim 6) düz sürüşte dikey titreşim
#                                  ürettiği için kullanılmadı (V0.5_FIZIK_DOGRULAMA Bölüm C).
BEARING_DAMPING = 0.002  # N·m·s/rad, tekerlek yatağı (viskoz)

# --------------------------------------------------------------- geometri payları
CLEARANCE = 0.010  # m, tekerlek–şasi ve tekerlek–tekerlek en küçük boşluk
GROUND_CLEARANCE_MIN = 0.015  # m
INNER_GAP = 0.005  # m, iç bileşenler arası


def catalog_dict() -> dict:
    return {
        "source": SOURCE,
        "V_bus": V_BUS,
        "motors": [m.to_dict() for m in MOTORS],
        "gear": {"stage_max": GEAR_STAGE_MAX, "stage_eff": GEAR_STAGE_EFF, "stage_len": GEAR_STAGE_LEN,
                 "stage_mass_frac": GEAR_STAGE_MASS_FRAC},
        "battery": {"Wh_per_kg": BATT_WH_PER_KG, "Wh_per_L": BATT_WH_PER_L, "height": BATT_HEIGHT, "C_rate": BATT_C_RATE,
                    "cost_per_Wh": BATT_COST_PER_WH},
        "electronics": {"mass": ELEC_MASS, "size": ELEC_SIZE, "power_W": ELEC_POWER, "driver_eff": DRIVER_EFF},
        "sensor": {"rays": SENSOR_RAYS, "range_max": SENSOR_RANGE_MAX, "mass": "0.05 + 0.015·R + 0.0005·FOV",
                   "power": "0.3 + 0.12·R + 0.004·FOV", "cost": "20 + 12·R + 0.3·FOV"},
        "chassis": {"height": CHASSIS_HEIGHT, "sheet_t": SHEET_T, "density": AL_DENSITY},
        "wheel": {"density": WHEEL_DENSITY},
        "payload": {"mass": PAYLOAD_MASS, "size": PAYLOAD_SIZE},
        "ground": {"rolling_len": ROLLING_RESISTANCE_LEN, "bearing_damping": BEARING_DAMPING},
    }
