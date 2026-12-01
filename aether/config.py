"""Simülasyon parametreleri.

Tüm sayısal sabitler tek bir yerde durur: bir deneyde neyi değiştirdiğini
bilmek, sonucu tekrar üretebilmenin ön koşuludur.

`frozen=True` sayesinde bir çalıştırma sırasında parametreler yanlışlıkla
değiştirilemez. Farklı bir deney için yeni bir nesne üretilir:

    from dataclasses import replace
    cfg2 = replace(cfg, food_spawn_rate=2.0)

Birimler: uzunluk = "birim" (ekranda ≈ piksel), zaman = simülasyon saniyesi,
enerji = soyut enerji birimi.
"""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class SimConfig:
    # ------------------------------------------------------------------ deney
    seed: int = 42

    # ------------------------------------------------------------------ dünya
    world_width: float = 1000.0
    world_height: float = 700.0
    dt: float = 1.0 / 30.0  # sabit zaman adımı Δt (s). Bkz. docs/MATEMATIK.md §1

    # --------------------------------------------------------------- canlılar
    n_creatures: int = 30
    creature_radius: float = 7.0
    max_accel: float = 120.0  # ileri itki üst sınırı a_max (birim/s²)
    drag: float = 1.5  # doğrusal sürtünme katsayısı k (1/s)
    max_speed: float = 80.0  # güvenlik sınırı; fiziksel terminal hız a_max/k = 80
    max_turn_rate: float = 4.0  # ω_max (rad/s)

    energy_max: float = 100.0
    energy_init_min: float = 50.0
    energy_init_max: float = 80.0
    basal_cost: float = 1.0  # bazal metabolizma c₀ (enerji/s)
    move_cost: float = 4.0e-4  # hareket maliyeti c₁, v² ile çarpılır (enerji·s/birim²)

    # --------------------------------------------------------------- algılama
    vision_range: float = 130.0  # görüş yarıçapı R
    vision_fov: float = math.radians(120.0)  # görüş açısı φ (koni, toplam açı)

    # ---------------------------------------------- davranış (kural tabanlı)
    cruise_accel: float = 50.0  # besin görmezken itki → v ≈ 50/1.5 ≈ 33 birim/s
    seek_gain: float = 3.0  # P-kontrol kazancı K_p (1/s): ω = K_p · α
    wander_tau: float = 1.0  # OU sürecinin ilinti süresi τ (s)
    wander_sigma: float = 1.5  # OU gürültü şiddeti σ (rad/s^1.5)
    avoid_distance: float = 30.0  # bu mesafeden yakın komşudan kaçın
    avoid_gain: float = 3.0  # kaçınma dönüş şiddeti (rad/s)

    # ------------------------------------------------------------------ besin
    food_init: int = 60
    food_max: int = 120  # taşıma kapasitesi K
    food_spawn_rate: float = 2.5  # λ: dünya boşken saniyede doğan ortalama besin
    food_energy: float = 25.0
    food_radius: float = 3.0

    # ---------------------------------------------------------------- sayısal
    collision_iterations: int = 2  # çarpışma çözücüsünün Jacobi iterasyon sayısı
    stats_interval: int = 5  # kaç adımda bir istatistik kaydedilir

    # ---------------------------------------------------------- V0.2 beyinler
    # LogicBrain: E < θ·E_max ise "aç". θ* = 1 − food_energy/energy_max = 0.75
    # israfsız en yüksek eşik (bkz. docs/MATEMATIK_V02.md §2). Instinct ve
    # NeuralBrain bu parametreyi KULLANMAZ.
    hunger_threshold: float = 0.75
    # ------------------------------------------------------- V0.4 performans
    # "brute": tüm çiftler (V0.1–V0.3 yolu). "kdtree": KD-ağacıyla yalnızca menzil
    # içi çiftler; sonuçlar bit düzeyinde aynı (aether/spatial.py, tests/test_spatial.py).
    neighbor_search: str = "brute"

    def __post_init__(self) -> None:
        if self.dt <= 0:
            raise ValueError("dt pozitif olmalı")
        # v ← v + (a − k v)Δt güncellemesinde v'nin çarpanı (1 − kΔt).
        # kΔt ≥ 1 olursa hız işaret değiştirir/salınır → fiziksel değil.
        if self.drag * self.dt >= 1.0:
            raise ValueError("drag·dt < 1 olmalı (sayısal kararlılık)")
        if self.wander_tau <= self.dt:
            raise ValueError("wander_tau, dt'den büyük olmalı")
        if self.n_creatures < 0 or self.food_init < 0 or self.food_max < 0:
            raise ValueError("sayılar negatif olamaz")
        if self.food_init > self.food_max:
            raise ValueError("food_init ≤ food_max olmalı")
        if not (0 < self.energy_init_min <= self.energy_init_max <= self.energy_max):
            raise ValueError("0 < energy_init_min ≤ energy_init_max ≤ energy_max olmalı")
        if not (0 < self.vision_fov <= 2 * math.pi):
            raise ValueError("vision_fov (0, 2π] aralığında olmalı")
        if self.hunger_threshold <= 0:
            raise ValueError("hunger_threshold pozitif olmalı (>1 ⇒ her zaman aç)")
        if self.neighbor_search not in ("brute", "kdtree"):
            raise ValueError("neighbor_search: brute | kdtree")
