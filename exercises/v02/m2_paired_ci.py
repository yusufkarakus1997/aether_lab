"""Görev M2 — Eşleştirilmiş fark için %95 güven aralığı (Student t).

    ./test.sh exercises/v02/test_m2_paired_ci.py -v

Matematik: docs/MATEMATIK_V02.md §7, görev metni: docs/V0.2_GOREVLER.md
(Önce aether/experiments/stats.py'ye BAKMADAN dene.)
"""

from __future__ import annotations

import numpy as np

# İki yanlı %95 için t_{0.975, df}. Tabloda olmayan df için bir KÜÇÜK df'yi kullan
# (ihtiyatlı: aralık biraz geniş olur). df > 120 → 1.960.
T95 = {
    1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262, 10: 2.228,
    11: 2.201, 12: 2.179, 13: 2.160, 14: 2.145, 15: 2.131, 16: 2.120, 17: 2.110, 18: 2.101, 19: 2.093,
    20: 2.086, 21: 2.080, 22: 2.074, 23: 2.069, 24: 2.064, 25: 2.060, 26: 2.056, 27: 2.052, 28: 2.048,
    29: 2.045, 30: 2.042, 40: 2.021, 60: 2.000, 120: 1.980,
}


def mean_sd(x: np.ndarray) -> tuple[float, float]:
    """Örneklem ortalaması ve standart sapması (paydada n − 1: Bessel düzeltmesi)."""
    raise NotImplementedError("Görev M2a: mean_sd'yi yaz (docs/V0.2_GOREVLER.md)")


def paired_ci95(a: np.ndarray, b: np.ndarray) -> tuple[float, float, float]:
    """a ve b aynı seed sırasıyla ölçülmüş. d = a − b farklarının:

        (ortalama, %95 GA alt sınır, %95 GA üst sınır)

    GA = d̄ ± t_{0.975, n−1} · s_d / √n
    """
    raise NotImplementedError("Görev M2b: paired_ci95'i yaz (docs/V0.2_GOREVLER.md)")
