"""Görev M3 — Kaplan–Meier eğrisi ve kısıtlı ortalama hayatta kalma süresi (RMST).

    ./test.sh exercises/v02/test_m3_rmst.py -v

Matematik: docs/MATEMATIK.md §10 (KM), docs/MATEMATIK_V02.md §6.1 (RMST = ∫S),
görev metni: docs/V0.2_GOREVLER.md. (Önce aether/stats.py'ye BAKMADAN dene.)
"""

from __future__ import annotations

import numpy as np


def kaplan_meier(durations: np.ndarray, observed: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Kaplan–Meier basamak fonksiyonunun köşe noktaları.

    durations : (N,) süre (ölüm anındaki yaş ya da sansürlenme anı)
    observed  : (N,) bool, True = ölüm gözlendi, False = sansürlü

    Dönüş: (t, S) — t[0] = 0, S[0] = 1; sonra her FARKLI ölüm zamanı tᵢ için
           S(tᵢ) = Π_{tⱼ ≤ tᵢ} (1 − dⱼ / nⱼ)
    nⱼ: tⱼ anında risk altında olanlar (süresi ≥ tⱼ), dⱼ: tⱼ'de ölenler.
    """
    raise NotImplementedError("Görev M3a: kaplan_meier'i yaz (docs/V0.2_GOREVLER.md)")


def rmst(durations: np.ndarray, observed: np.ndarray, horizon: float) -> float:
    """KM eğrisinin [0, horizon] aralığındaki alanı: ∫₀^horizon S(t) dt.

    S bir basamak fonksiyonu: [tᵢ, tᵢ₊₁) aralığında sabit S(tᵢ).
    """
    raise NotImplementedError("Görev M3b: rmst'yi yaz (docs/V0.2_GOREVLER.md)")
