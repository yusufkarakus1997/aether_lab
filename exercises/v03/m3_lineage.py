"""Görev M3 — Soy ağacı ve nesil derinliği.

    ./test.sh exercises/v03/test_m3_lineage.py -v

`parent[i]` = i'nin ebeveyninin kimliği, kurucular için −1.
DİKKAT: kimlikler sıralı OLMAYABİLİR (ebeveynin kimliği yavrudan büyük olabilir).
Geçersiz ağaçlar (döngü, var olmayan ebeveyn) için ValueError fırlat.

Görev: docs/V0.3_GOREVLER.md (önce aether/ecosystem.py Registry'ye BAKMADAN dene.)
"""

from __future__ import annotations

import numpy as np


def generation_depths(parent: np.ndarray) -> np.ndarray:
    """Her bireyin nesil derinliği: kurucu 0, yavrusu 1, …  (O(N) olmalı: her bireyi bir kez çöz)."""
    raise NotImplementedError("Görev M3a")


def roots(parent: np.ndarray) -> np.ndarray:
    """Her bireyin kurucu atası (kurucu soy kimliği)."""
    raise NotImplementedError("Görev M3b")


def ancestry(parent: np.ndarray, i: int) -> list[int]:
    """[kurucu, …, ebeveyn, i]"""
    raise NotImplementedError("Görev M3c")


def lineage_shares(parent: np.ndarray, alive: np.ndarray) -> dict[int, int]:
    """Yaşayan bireylerin kurucu soylarına göre sayısı: {kurucu_id: yaşayan_sayısı}."""
    raise NotImplementedError("Görev M3d")
