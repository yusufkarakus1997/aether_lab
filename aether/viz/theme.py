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
