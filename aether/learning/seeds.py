"""Seed ayrımı: eğitim, doğrulama ve test kümeleri ASLA kesişmez.

Makine öğrenmesindeki train/validation/test ayrımının aynısı:

    TRAIN       her nesilde rastgele çekilen ortamlar  → gradyan tahmini
    VALIDATION  sabit 6 ortam                          → şampiyon seçimi
    TEST        sabit 30 ortam                         → yalnızca nihai rapor

Şampiyonu TEST ile seçseydik, raporladığımız skor iyimser yanlı olurdu
(seçim yanlılığı / "test setine aşırı uyum"). Test seed'leri eğitim kodunda
hiç kullanılmaz; tests/test_learning.py bunu doğrular.
"""

from __future__ import annotations

import numpy as np

TRAIN_RANGE = range(1_000_000, 2_000_000)
VALIDATION_SEEDS = tuple(range(500_000, 500_006))
TEST_SEEDS = tuple(range(10_000, 10_030))


def draw_train_seeds(rng: np.random.Generator, k: int) -> list[int]:
    return [int(s) for s in rng.integers(TRAIN_RANGE.start, TRAIN_RANGE.stop, size=k)]


def assert_disjoint() -> None:
    v, t = set(VALIDATION_SEEDS), set(TEST_SEEDS)
    assert not v & t
    for s in v | t:
        assert s not in TRAIN_RANGE


assert_disjoint()
