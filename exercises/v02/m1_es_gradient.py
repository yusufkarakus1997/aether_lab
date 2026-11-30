"""Görev M1 — Evrim stratejisinin gradyan tahmincisi.

Bu dosyadaki iki fonksiyonu SEN yazacaksın. Test etmek için:

    ./test.sh exercises/v02/test_m1_es_gradient.py -v

Matematik: docs/MATEMATIK_V02.md §5.3–5.5, görev metni: docs/V0.2_GOREVLER.md
(Önce aether/learning/es.py'ye BAKMADAN dene.)
"""

from __future__ import annotations

import numpy as np


def centered_ranks(x: np.ndarray) -> np.ndarray:
    """Skorları [−0.5, 0.5] aralığında eşit aralıklı sıra değerlerine çevir.

    En küçük skor −0.5, en büyük +0.5 alır; aradakiler eşit aralıklı.
    Örnek: [3.0, −1.0, 10.0, 0.5] → [1/6, −1/2, 1/2, −1/6]

    İpucu: np.argsort'un argsort'u bir dizinin sıralarını verir.
    """
    raise NotImplementedError("Görev M1a: centered_ranks'i yaz (docs/V0.2_GOREVLER.md)")


def es_gradient(fitness: np.ndarray, eps_half: np.ndarray, sigma: float) -> np.ndarray:
    """Zıt çiftli, sıra tabanlı ES gradyan tahmini.

    Parametreler
    ------------
    fitness  : (P,)   — ilk P/2 eleman θ + σ·εᵢ adaylarının, son P/2 eleman
                        θ − σ·εᵢ adaylarının skoru (aynı i sırasıyla)
    eps_half : (P/2, d) — εᵢ ~ N(0, I) gürültü vektörleri
    sigma    : keşif gürültüsünün ölçeği σ

    Dönüş
    -----
    (d,) gradyan tahmini:  ĝ = (1/(P·σ)) · Σⱼ uⱼ · εⱼ
    burada u = centered_ranks(fitness) ve tam gürültü listesi ε = [eps_half; −eps_half].
    """
    raise NotImplementedError("Görev M1b: es_gradient'i yaz (docs/V0.2_GOREVLER.md)")
