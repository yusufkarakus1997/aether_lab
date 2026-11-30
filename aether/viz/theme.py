"""Renkler ve yazı tipleri."""

from __future__ import annotations

import pygame

BG = (13, 16, 22)
WORLD_BG = (20, 25, 33)
WORLD_BORDER = (52, 62, 78)
PANEL_BG = (24, 29, 38)
GRID = (42, 50, 64)
TEXT = (214, 220, 230)
TEXT_DIM = (130, 140, 156)
ACCENT = (110, 180, 255)
WARN = (255, 120, 100)

FOOD = (98, 214, 112)
HEADING = (235, 240, 250)
SELECT = (255, 255, 255)
VISION_FILL = (110, 180, 255, 22)
VISION_EDGE = (110, 180, 255, 70)
SENSE_LINE = (98, 214, 112)

SERIES_ALIVE = (110, 180, 255)
SERIES_FOOD = (98, 214, 112)
SERIES_ENERGY = (255, 196, 84)
SERIES_SURVIVAL = (226, 120, 210)

# Enerji renk skalası: düşük → kırmızı, orta → sarı, yüksek → turkuaz
_STOPS = ((0.0, (232, 72, 72)), (0.5, (240, 200, 70)), (1.0, (80, 222, 170)))


def energy_color(frac: float) -> tuple[int, int, int]:
    f = min(max(frac, 0.0), 1.0)
    for (f0, c0), (f1, c1) in zip(_STOPS, _STOPS[1:]):
        if f <= f1:
            t = (f - f0) / (f1 - f0)
            return tuple(round(a + (b - a) * t) for a, b in zip(c0, c1))
    return _STOPS[-1][1]


def load_font(size: int, bold: bool = False) -> pygame.font.Font:
    # DejaVu Sans Mono Türkçe karakterleri (ç ğ ı ö ş ü) ve okları destekler.
    return pygame.font.SysFont("dejavusansmono,liberationmono,monospace", size, bold=bold)

# --------------------------------------------------------------- V0.2
POS = (80, 200, 255)  # pozitif ağırlık / aktivasyon
NEG = (255, 140, 70)  # negatif ağırlık / aktivasyon
NODE_ZERO = (44, 52, 66)
GOOD = (98, 214, 112)
BAD = (255, 110, 96)
CARD = (28, 34, 45)
CARD_EDGE = (46, 56, 72)


def diverging(a: float) -> tuple[int, int, int]:
    """[−1, 1] → turuncu … koyu gri … camgöbeği."""
    a = max(-1.0, min(1.0, float(a)))
    end = POS if a >= 0 else NEG
    t = abs(a)
    return tuple(round(z + (e - z) * t) for z, e in zip(NODE_ZERO, end))
