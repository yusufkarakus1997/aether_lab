"""Pygame içinde hafif çizgi grafikleri.

matplotlib her karede çizim için çok yavaş; burada sadece pygame.draw.lines
kullanıyoruz. Uzun serilerde grafik genişliğinden fazla nokta çizmek
anlamsız olduğu için seriyi eşit aralıklı örnekliyoruz (downsampling).
"""

from __future__ import annotations

from typing import Sequence

import numpy as np
import pygame

from aether.viz import theme

Series = tuple[Sequence[float], Sequence[float], tuple[int, int, int], str]


def _sample_indices(n: int, max_points: int) -> np.ndarray:
    if n <= max_points:
        return np.arange(n)
    return np.linspace(0, n - 1, max_points).round().astype(int)


def step_points(t: Sequence[float], s: Sequence[float], x_end: float) -> tuple[list, list]:
    """Basamak fonksiyonu köşeleri: (t_i, S_{i−1}) → (t_i, S_i)."""
    xs, ys = [t[0]], [s[0]]
    for i in range(1, len(t)):
        xs += [t[i], t[i]]
        ys += [s[i - 1], s[i]]
    xs.append(max(x_end, xs[-1]))
    ys.append(ys[-1])
    return xs, ys


class LineChart:
    PAD_L, PAD_R, PAD_T, PAD_B = 40, 10, 30, 18

    def __init__(self, rect: pygame.Rect, title: str):
        self.rect = pygame.Rect(rect)
        self.title = title

    @property
    def plot_rect(self) -> pygame.Rect:
        r = self.rect
        return pygame.Rect(
            r.x + self.PAD_L,
            r.y + self.PAD_T,
            r.w - self.PAD_L - self.PAD_R,
            r.h - self.PAD_T - self.PAD_B,
        )

    def draw(
        self,
        surf: pygame.Surface,
        font: pygame.font.Font,
        series: list[Series],
        x_max: float,
        y_max: float,
        y_fmt: str = "{:.0f}",
        note: str = "",
    ) -> None:
        pygame.draw.rect(surf, theme.PANEL_BG, self.rect, border_radius=6)
        surf.blit(font.render(self.title, True, theme.TEXT), (self.rect.x + 8, self.rect.y + 5))
        area = self.plot_rect
        x_max = max(x_max, 1e-9)
        y_max = max(y_max, 1e-9)

        for frac in (0.0, 0.5, 1.0):
            y = area.bottom - frac * area.h
            pygame.draw.line(surf, theme.GRID, (area.x, y), (area.right, y), 1)
            lbl = font.render(y_fmt.format(frac * y_max), True, theme.TEXT_DIM)
            surf.blit(lbl, (area.x - lbl.get_width() - 4, y - lbl.get_height() // 2))
        surf.blit(font.render("0", True, theme.TEXT_DIM), (area.x, area.bottom + 2))
        xl = font.render(f"{x_max:.0f} s", True, theme.TEXT_DIM)
        surf.blit(xl, (area.right - xl.get_width(), area.bottom + 2))

        legend_x = self.rect.right - 8
        for xs, ys, color, label in reversed(series):
            if label:
                img = font.render(label, True, color)
                legend_x -= img.get_width()
                surf.blit(img, (legend_x, self.rect.y + 5))
                legend_x -= 10
            n = len(xs)
            if n < 2:
                continue
            idx = _sample_indices(n, area.w)
            pts = [
                (
                    area.x + area.w * min(xs[i] / x_max, 1.0),
                    area.bottom - area.h * min(max(ys[i] / y_max, 0.0), 1.0),
                )
                for i in idx
            ]
            pygame.draw.lines(surf, color, False, pts, 2)

        if note:
            img = font.render(note, True, theme.TEXT_DIM)
            surf.blit(img, (area.right - img.get_width(), area.y + 2))
