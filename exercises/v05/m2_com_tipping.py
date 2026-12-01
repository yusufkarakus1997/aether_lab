"""M2 — Bileşenlerden ağırlık merkezi, atalet ve statik devrilme açısı.

Matematik: docs/MATEMATIK_V05.md (ağırlık merkezi, atalet momenti, devrilme geometrisi).
Görev: docs/V0.5_GOREVLER.md · M2. Testler: exercises/v05/test_m2_com_tipping.py

Bileşen: (kütle, konum (x, y, z), kendi kütle merkezine göre 3×3 atalet tensörü).
Çerçeve: x ileri, y sol, z yukarı; orijin aks yüksekliğinde şasi merkezi.
"""

from __future__ import annotations

import numpy as np


def center_of_mass(masses, positions) -> np.ndarray:
    """Bileşik kütle merkezi (3,)."""
    raise NotImplementedError


def box_inertia(m: float, sx: float, sy: float, sz: float) -> np.ndarray:
    """Katı kutunun kendi kütle merkezine göre atalet tensörü (tam boyutlar sx, sy, sz)."""
    raise NotImplementedError


def cylinder_inertia(m: float, r: float, h: float, axis: str) -> np.ndarray:
    """Katı silindir; ekseni "x", "y" ya da "z"."""
    raise NotImplementedError


def composite_inertia(masses, positions, inertias) -> np.ndarray:
    """Bileşik kütle merkezine göre toplam atalet tensörü (paralel eksen teoremi)."""
    raise NotImplementedError


def tip_angle(edge_distance: float, com_height: float) -> float:
    """Destek kenarına yatay uzaklık d ve KM'nin zemine yüksekliği h için statik devrilme açısı (derece)."""
    raise NotImplementedError


def robot_tip_angles(com, wheel_radius: float, wheelbase: float, track: float, wheel_width: float) -> dict:
    """Dört tekerlekli robot (rijit tekerlek, eğik düzlemde gövde düzleme paralel) için
    {"forward", "backward", "left", "right"} statik devrilme açıları (derece).

    Destek: ön/arka için aks altı temas çizgisi; yanal için tekerleğin DIŞ alt kenarı.
    com: aks yüksekliğine göre KM (x, y, z)."""
    raise NotImplementedError
