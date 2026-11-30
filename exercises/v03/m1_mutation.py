"""Görev M1 — Mutasyon fonksiyonu (Bernoulli maske + Gauss gürültü).

    ./test.sh exercises/v03/test_m1_mutation.py -v

Matematik: docs/MATEMATIK_V03.md §1–2 · görev: docs/V0.3_GOREVLER.md
(Önce aether/genome.py'ye BAKMADAN dene.)
"""

from __future__ import annotations

import numpy as np


def mutate(parent: np.ndarray, p: float, sigma, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """Ebeveyn genomundan mutasyonlu bir yavru üret.

    - Her gen bağımsız olarak p olasılıkla mutasyona uğrar (Bernoulli maske).
    - Mutasyona uğrayan gene N(0, σ²) eklenir. sigma skaler ya da gen başına dizi olabilir.
    - EBEVEYN DİZİSİ DEĞİŞMEMELİ ve yavru ebeveynle bellek PAYLAŞMAMALI.

    Dönüş: (yavru, maske)   — maske: hangi genler mutasyona uğradı (bool dizi)
    """
    raise NotImplementedError("Görev M1a: mutate'i yaz (docs/V0.3_GOREVLER.md)")


def expected_sq_displacement(G: int, p: float, sigma: float) -> float:
    """Bir yavrunun ebeveynden beklenen kare uzaklığı E|yavru − ebeveyn|² (formülü türet)."""
    raise NotImplementedError("Görev M1b: expected_sq_displacement'i yaz")
