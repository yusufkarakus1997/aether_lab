"""Görev M1 — Elman RNN ileri geçiş fonksiyonu.

    ./test.sh exercises/v04/test_m1_rnn.py -v

Matematik: docs/MATEMATIK_V04.md §1 · görev: docs/V0.4_GOREVLER.md
(Önce aether/brain/social.py'ye BAKMADAN dene.)

Boyutlar: girdi D, gizli H, çıkış O.
    W_x (H, D), W_h (H, H), b (H,), W_o (O, H), b_o (O,)
"""

from __future__ import annotations

import numpy as np


def elman_step(x: np.ndarray, h_prev: np.ndarray, W_x, W_h, b, W_o, b_o) -> tuple[np.ndarray, np.ndarray]:
    """Bir zaman adımı. x: (D,), h_prev: (H,).

    Dönüş: (h, y) — h yeni gizli durum (H,), y ham çıkış (O,) (aktivasyonsuz, doğrusal).
    h_prev DEĞİŞTİRİLMEMELİ.
    """
    raise NotImplementedError("Görev M1a: elman_step'i yaz (docs/V0.4_GOREVLER.md)")


def run_sequence(xs: np.ndarray, h0: np.ndarray, W_x, W_h, b, W_o, b_o) -> tuple[np.ndarray, np.ndarray]:
    """xs: (T, D) dizisini sırayla işle. Dönüş: (hs (T, H), ys (T, O)). h0 başlangıç durumu."""
    raise NotImplementedError("Görev M1b: run_sequence'i yaz")


def elman_step_batch(X: np.ndarray, H_prev: np.ndarray, W_x, W_h, b, W_o, b_o) -> tuple[np.ndarray, np.ndarray]:
    """N canlı, HER BİRİ KENDİ ağırlıklarıyla (AETHER'deki gibi). Döngü kullanmadan dene (ipucu: np.einsum).

    X (N, D), H_prev (N, H), W_x (N, H, D), W_h (N, H, H), b (N, H), W_o (N, O, H), b_o (N, O).
    Dönüş: (H, Y) — (N, H), (N, O).
    """
    raise NotImplementedError("Görev M1c: elman_step_batch'i yaz")
