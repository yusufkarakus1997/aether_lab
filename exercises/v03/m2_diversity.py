"""Görev M2 — Genetik çeşitlilik ölçümü.

    ./test.sh exercises/v03/test_m2_diversity.py -v

Matematik: docs/MATEMATIK_V03.md §6–7 · görev: docs/V0.3_GOREVLER.md
(Önce aether/evolution_stats.py'ye BAKMADAN dene.)
"""

from __future__ import annotations

import numpy as np


def rms_pairwise_distance_bruteforce(G: np.ndarray) -> float:
    """√( (1/M²) Σᵢ Σⱼ |gᵢ − gⱼ|² ) — tüm çiftleri gezerek (O(M²·d))."""
    raise NotImplementedError("Görev M2a")


def rms_pairwise_distance(G: np.ndarray) -> float:
    """Aynı değer, çiftleri gezmeden (O(M·d)): kovaryansın izi ile. Özdeş genomlar TAM 0 vermeli."""
    raise NotImplementedError("Görev M2b")


def shannon_entropy(counts) -> float:
    """H = −Σ pᵢ ln pᵢ (nat). Sıfır sayılar katkı vermez."""
    raise NotImplementedError("Görev M2c")


def effective_number(counts) -> float:
    """Etkin soy sayısı e^H."""
    raise NotImplementedError("Görev M2d")
