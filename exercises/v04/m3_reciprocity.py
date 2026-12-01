"""Görev M3 — Sosyal etkileşim grafiğinin karşılıklılık metriği.

    ./test.sh exercises/v04/test_m3_reciprocity.py -v

Grafik, yönlü ve ağırlıklı bir sözlük: {(verici, alıcı): miktar}. Kendine
kenarlar (a, a) yok sayılır. Matematik: docs/MATEMATIK_V04.md §9–§11.
(Önce aether/social_graph.py'ye BAKMADAN dene.)
"""

from __future__ import annotations


def reciprocity_binary(edges: dict) -> float:
    """Tersi de bulunan (ağırlığı > 0) yönlü kenarların oranı. Kenar yoksa nan."""
    raise NotImplementedError("Görev M3a")


def reciprocity_weighted(edges: dict) -> float:
    """ρ_w = Σ_{i<j} 2·min(w_ij, w_ji) / Σ_{i≠j} w_ij. Toplam 0 ise nan."""
    raise NotImplementedError("Görev M3b")


def flow_decomposition(edges: dict) -> dict:
    """{"total", "reciprocated", "unreciprocated"}: toplam akışın karşılıklı ve karşılıksız kısımları."""
    raise NotImplementedError("Görev M3c")


def proximity_null(share: dict, contact: dict) -> dict:
    """Mekânsal boş model: bağışçı i'nin toplam yardımı G_i, yönsüz temas süreleriyle orantılı dağıtılır.

    e_ij = G_i · c_ij / Σ_k c_ik. Temasları olmayan bağışçının yardımı dağıtılmaz.
    """
    raise NotImplementedError("Görev M3d")
