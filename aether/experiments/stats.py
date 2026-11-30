"""Özet istatistikler ve güven aralıkları (yalnızca NumPy).

n bağımsız ölçüm x₁…xₙ için:

    ortalama   x̄ = (1/n) Σ xᵢ
    std. sapma s = √( Σ (xᵢ − x̄)² / (n − 1) )      (n−1: Bessel düzeltmesi)
    std. hata  SE = s / √n
    %95 GA     x̄ ± t_{0.975, n−1} · SE

Neden normal dağılımın 1.96'sı değil de t? σ bilinmiyor, s ile tahmin
ediliyor; bu ek belirsizlik küçük n'de kuyrukları kalınlaştırır (Student t).
n = 30 için t = 2.045, n → ∞ için 1.96.

Eşleştirilmiş karşılaştırma: iki beyin AYNI seed'lerde çalıştığı için
dᵢ = xᵢ(A) − xᵢ(B) farklarının GA'sı hesaplanır:

    Var(X − Y) = Var X + Var Y − 2 Cov(X, Y)

Aynı ortam iki ölçümü pozitif ilişkili yapar (Cov > 0) → fark, bağımsız
örneklemeye göre çok daha dar bir aralıkla ölçülür.
"""

from __future__ import annotations

import math

import numpy as np

# İki yanlı %95 için t_{0.975, df}
_T95 = {
    1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262, 10: 2.228,
    11: 2.201, 12: 2.179, 13: 2.160, 14: 2.145, 15: 2.131, 16: 2.120, 17: 2.110, 18: 2.101, 19: 2.093,
    20: 2.086, 21: 2.080, 22: 2.074, 23: 2.069, 24: 2.064, 25: 2.060, 26: 2.056, 27: 2.052, 28: 2.048,
    29: 2.045, 30: 2.042, 40: 2.021, 60: 2.000, 120: 1.980,
}


def t_crit95(df: int) -> float:
    if df < 1:
        return float("nan")
    if df > 120:
        return 1.960
    return _T95[max(k for k in _T95 if k <= df)]  # tablo arası: küçük df (ihtiyatlı, aralık geniş)


def describe(x) -> dict:
    x = np.asarray(x, dtype=float)
    x = x[np.isfinite(x)]
    n = x.size
    if n == 0:
        return {"n": 0, "mean": math.nan, "sd": math.nan, "ci95_lo": math.nan, "ci95_hi": math.nan}
    mean = float(x.mean())
    if n == 1:
        return {"n": 1, "mean": mean, "sd": math.nan, "ci95_lo": math.nan, "ci95_hi": math.nan}
    sd = float(x.std(ddof=1))
    half = t_crit95(n - 1) * sd / math.sqrt(n)
    return {"n": n, "mean": mean, "sd": sd, "ci95_lo": mean - half, "ci95_hi": mean + half}


def paired_difference(a, b) -> dict:
    """a − b (aynı seed sırasıyla). GA sıfırı içermiyorsa fark %95 düzeyinde anlamlı."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    ok = np.isfinite(a) & np.isfinite(b)
    d = describe(a[ok] - b[ok])
    d["significant"] = bool(d["n"] > 1 and (d["ci95_lo"] > 0 or d["ci95_hi"] < 0))
    return d


def band(matrix: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(seed, zaman) matrisinden zaman başına ortalama ve %95 GA."""
    m = np.asarray(matrix, dtype=float)
    n = m.shape[0]
    mean = m.mean(axis=0)
    if n < 2:
        return mean, mean, mean
    half = t_crit95(n - 1) * m.std(axis=0, ddof=1) / math.sqrt(n)
    return mean, mean - half, mean + half
