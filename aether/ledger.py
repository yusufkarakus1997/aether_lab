"""Enerji ve besin muhasebesi (V0.2).

Her canlı için enerji akışları ayrı ayrı biriktirilir. Korunum yasası:

    Σ E_son = Σ E_başlangıç + U − B − M + D

    G (gross)     : yenen besinin brüt enerjisi = yenen_sayısı · e_besin
    W (waste)     : tavanda (energy_max) kırpılan, boşa giden enerji
    U = G − W     : faydalı kazanç
    B (basal)     : bazal metabolizma  Σ c₀·Δt
    M (movement)  : hareket maliyeti   Σ c₁·v²·Δt
    D (overdraft) : ölüm anında E < 0 olan "eksi bakiye" (sıfırlanınca geri eklenir)
    C (repro_cost): üremede kaybolan enerji (V0.3). Yavruya AKTARILAN enerji
                    toplamı değiştirmez (ebeveynden düşer, yavruda belirir).

    V0.3 ile tam denklem:  Σ E_son = Σ E_başlangıç + U − B − M − C + D

Defter yalnızca GÖZLEMLER; simülasyonun hiçbir sayısını değiştirmez. Bu
yüzden V0.1 davranışı bit düzeyinde aynı kalır (tests/test_v01_regression.py).
"""

from __future__ import annotations

import numpy as np


class EnergyLedger:
    def __init__(self, initial_energy: np.ndarray):
        n = len(initial_energy)
        self.initial = np.asarray(initial_energy, dtype=float).copy()
        self.eaten = np.zeros(n, dtype=np.int64)
        self.gross = np.zeros(n)
        self.waste = np.zeros(n)
        self.basal = np.zeros(n)
        self.movement = np.zeros(n)
        self.overdraft = np.zeros(n)
        self.repro_cost = np.zeros(n)
        # Besine temas ettiği halde "yeme" kararı verdiği adım sayısı
        self.declined = np.zeros(n, dtype=np.int64)
        # Her yeme olayından hemen önceki enerji (israf davranışını incelemek için)
        self._eat_energy: list[np.ndarray] = []

    # ------------------------------------------------------------- kayıt
    def record_eating(
        self, eaters: np.ndarray, before: np.ndarray, uncapped: np.ndarray, capped: np.ndarray, food_energy: float
    ) -> None:
        counts = np.bincount(eaters, minlength=len(self.gross))
        self.eaten += counts
        self.gross += counts * food_energy
        self.waste += uncapped - capped  # yemeyenlerde 0
        self._eat_energy.append(before[eaters])

    def record_metabolism(self, alive: np.ndarray, speed: np.ndarray, basal_cost: float, move_cost: float, dt: float) -> None:
        self.basal[alive] += basal_cost * dt
        self.movement[alive] += move_cost * np.square(speed) * dt

    def record_deaths(self, dying: np.ndarray, energy: np.ndarray) -> None:
        self.overdraft[dying] += -energy[dying]

    # ----------------------------------------------------------- türetilen
    @property
    def useful(self) -> np.ndarray:
        return self.gross - self.waste

    @property
    def eat_energy(self) -> np.ndarray:
        return np.concatenate(self._eat_energy) if self._eat_energy else np.empty(0)

    def waste_fraction(self) -> float:
        g = self.gross.sum()
        return float(self.waste.sum() / g) if g > 0 else float("nan")

    def closure_error(self, final_energy: np.ndarray) -> float:
        """Korunum yasasının sağ tarafı ile gerçek son enerji arasındaki fark."""
        expected = (
            self.initial.sum()
            + self.useful.sum()
            - self.basal.sum()
            - self.movement.sum()
            - self.repro_cost.sum()
            + self.overdraft.sum()
        )
        return float(np.sum(final_energy) - expected)

    def totals(self) -> dict[str, float]:
        return {
            "eaten": int(self.eaten.sum()),
            "gross": float(self.gross.sum()),
            "waste": float(self.waste.sum()),
            "useful": float(self.useful.sum()),
            "basal": float(self.basal.sum()),
            "movement": float(self.movement.sum()),
            "overdraft": float(self.overdraft.sum()),
            "repro_cost": float(self.repro_cost.sum()),
            "declined": int(self.declined.sum()),
        }
