"""Görev M2 — İki ayrık değişken arasındaki karşılıklı bilgi.

    ./test.sh exercises/v04/test_m2_mutual_info.py -v

Matematik: docs/MATEMATIK_V04.md §3–§4 · görev: docs/V0.4_GOREVLER.md
(Önce aether/social_graph.py'ye BAKMADAN dene.)
"""

from __future__ import annotations

import numpy as np


def entropy_bits(counts) -> float:
    """Sayımlardan Shannon entropisi H (bit). Sıfır sayılar katkı vermez."""
    raise NotImplementedError("Görev M2a")


def joint_counts(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """İki etiket dizisinden (0..Kx−1 ve 0..Ky−1 tamsayı) ortak sayım tablosu (Kx, Ky). K'ler veriden."""
    raise NotImplementedError("Görev M2b")


def mutual_information(joint: np.ndarray) -> float:
    """Ortak sayım tablosundan I(X; Y) (bit), düzeltmesiz (plug-in)."""
    raise NotImplementedError("Görev M2c")


def mutual_information_mm(joint: np.ndarray) -> float:
    """Miller–Madow düzeltmeli I(X; Y) (bit), negatifse 0."""
    raise NotImplementedError("Görev M2d")
