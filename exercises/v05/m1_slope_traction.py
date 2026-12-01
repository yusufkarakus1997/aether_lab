"""M1 — Eğimde motor torku ve çekiş sınırı.

Matematik: docs/MATEMATIK_V05.md (motor hız–tork, sürtünme ve çekiş, eğim).
Görev: docs/V0.5_GOREVLER.md · M1. Testler: exercises/v05/test_m1_slope_traction.py

Bütün birimler SI. Açılar DERECE (giriş ve çıkış). Dört tekerlekten çekişli (4WD) robot;
yarı-statik (ivme yok), yük aktarımı ihmal.
"""

from __future__ import annotations


def required_wheel_torque(mass: float, theta_deg: float, r: float, n_wheels: int = 4, c_rr: float = 0.0,
                          g: float = 9.81) -> float:
    """Eğimde sabit hızla tırmanmak için TEKERLEK BAŞINA gereken tork (N·m).

    Yerçekiminin eğim boyunca bileşeni + yuvarlanma direnci (katsayı c_rr, normal kuvvetle orantılı)
    n tekerleğe eşit bölünür."""
    raise NotImplementedError


def wheel_torque_limit(k: float, V: float, R: float, G: float, eta: float, i_peak: float) -> float:
    """Duruşta (ω = 0) tekerlekte elde edilebilecek en büyük tork (N·m).

    Fırçalı DC motor: akım ya V/R (stall) ya da sürücü sınırı i_peak'tir — hangisi küçükse.
    Dişli: oran G, verim eta."""
    raise NotImplementedError


def traction_limit_angle(mu: float) -> float:
    """4WD robotun, tekerlekler kaymadan tırmanabileceği en büyük eğim (derece)."""
    raise NotImplementedError


def torque_limit_angle(mass: float, r: float, tau_wheel_max: float, n_wheels: int = 4, g: float = 9.81) -> float:
    """Yalnız motor torkunun sınırladığı en büyük eğim (derece), yuvarlanma direnci yok.

    Tork yetiyorsa (her açıda) 90.0 döndür."""
    raise NotImplementedError


def max_climb_angle(mass: float, r: float, mu: float, tau_wheel_max: float, n_wheels: int = 4, g: float = 9.81) -> tuple[float, str]:
    """(en büyük eğim derece, sınırlayan) — sınırlayan "tork" ya da "çekiş"."""
    raise NotImplementedError


def climbing_speed(theta_deg: float, mass: float, r: float, k: float, V: float, R: float, G: float, eta: float,
                   n_wheels: int = 4, u: float = 1.0, g: float = 9.81) -> float:
    """Görev oranı u ile eğimde kararlı tırmanma hızı (m/s); akım sınırı bağlamıyor, sürtünme kaybı yok.

    İpucu: tekerlek torku τ = η·G·k·(u·V − k·G·ω)/R ile gereken torku eşitle; v = ω·r.
    Tırmanamıyorsa (ω ≤ 0) 0.0 döndür."""
    raise NotImplementedError
