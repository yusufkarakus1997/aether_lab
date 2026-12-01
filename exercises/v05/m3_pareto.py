"""M3 — Pareto baskınlığı ve baskınlanmayan sıralama (NSGA-II'nin çekirdeği).

Matematik: docs/MATEMATIK_V05.md (Pareto optimalite, NSGA-II).
Görev: docs/V0.5_GOREVLER.md · M3. Testler: exercises/v05/test_m3_pareto.py

Bütün amaçlar KÜÇÜLTÜLÜR. F: (n, m) dizi — n aday, m amaç.
"""

from __future__ import annotations

import numpy as np


def dominates(a, b) -> bool:
    """a, b'yi Pareto anlamında baskınlıyor mu?"""
    raise NotImplementedError


def constrained_dominates(a, b, cv_a: float, cv_b: float) -> bool:
    """Kısıtlı baskınlık (Deb kuralları): cv = toplam kısıt ihlali (0 = uygulanabilir)."""
    raise NotImplementedError


def pareto_front(F) -> list[int]:
    """Baskınlanmayan adayların indeksleri (artan sırada)."""
    raise NotImplementedError


def nondominated_sort(F, cv=None) -> list[list[int]]:
    """Cepheler: [1. cephe indeksleri, 2. cephe, …] (her cephe artan sırada).

    cv verilirse kısıtlı baskınlık kullanılır. Hedef karmaşıklık O(m·n²) (hızlı sıralama)."""
    raise NotImplementedError


def crowding_distance(F) -> np.ndarray:
    """Bir cephe içindeki kalabalık mesafesi; uç noktalar sonsuz."""
    raise NotImplementedError
