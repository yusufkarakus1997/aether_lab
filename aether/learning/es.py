"""OpenAI-ES: Gauss yumuşatmalı evrim stratejisi (Salimans ve ark., 2017).

Bu modül simülasyon hakkında HİÇBİR ŞEY bilmez. Tek sözleşme:

    adaylar = es.ask()          # (P, d) parametre vektörleri
    skorlar = f(adaylar)        # dışarıda hesaplanır (simülasyon, test fonksiyonu…)
    es.tell(skorlar)            # θ güncellenir

Matematik (ayrıntı: docs/MATEMATIK_V02.md §5)
------------------------------------------------
Amaç J(θ) = E[F(θ)]. F gürültülü ve türevsiz (simülasyon). Gauss ile
yumuşatılmış hedef:

    J_σ(θ) = E_{ε~N(0,I)}[ F(θ + σε) ]

Gradyanı, log-olabilirlik hilesiyle beklenen değer olarak yazılabilir:

    ∇J_σ(θ) = (1/σ) · E[ F(θ + σε) · ε ]

Monte Carlo tahmini (P/2 zıt çift, "antithetic"):

    ĝ = 1/(P·σ) · Σᵢ [ u(θ + σεᵢ) − u(θ − σεᵢ) ] · εᵢ

u = merkezlenmiş sıralar: skorların kendisi yerine sıraları kullanılır →
skor ölçeğinden bağımsız, aykırı değerlere dayanıklı. Güncelleme Adam ile
yapılır; L2 ağırlık sönümü θ'yu küçük tutar (tanh doygunluğunu önler).
"""

from __future__ import annotations

import numpy as np


def centered_ranks(x: np.ndarray) -> np.ndarray:
    """Skorları [−0.5, 0.5] aralığında eşit aralıklı sıra değerlerine dönüştürür."""
    x = np.asarray(x, dtype=float)
    n = x.size
    if n < 2:
        return np.zeros(n)
    ranks = np.empty(n)
    ranks[np.argsort(x, kind="stable")] = np.arange(n)
    return ranks / (n - 1) - 0.5


class Adam:
    """Adam (Kingma & Ba, 2015): momentum + parametre başına uyarlanır adım.

        m ← β₁m + (1−β₁)g           (gradyanın üstel ortalaması)
        v ← β₂v + (1−β₂)g²          (karesinin üstel ortalaması)
        m̂ = m/(1−β₁ᵗ), v̂ = v/(1−β₂ᵗ) (başlangıç yanlılığı düzeltmesi)
        Δθ = lr · m̂ / (√v̂ + ε)
    """

    def __init__(self, dim: int, lr: float, beta1: float = 0.9, beta2: float = 0.999, eps: float = 1e-8):
        self.lr, self.beta1, self.beta2, self.eps = lr, beta1, beta2, eps
        self.m = np.zeros(dim)
        self.v = np.zeros(dim)
        self.t = 0

    def step(self, g: np.ndarray) -> np.ndarray:
        self.t += 1
        self.m = self.beta1 * self.m + (1 - self.beta1) * g
        self.v = self.beta2 * self.v + (1 - self.beta2) * g * g
        m_hat = self.m / (1 - self.beta1**self.t)
        v_hat = self.v / (1 - self.beta2**self.t)
        return self.lr * m_hat / (np.sqrt(v_hat) + self.eps)


class OpenAIES:
    def __init__(
        self,
        theta0: np.ndarray,
        sigma: float = 0.1,
        lr: float = 0.05,
        population: int = 32,
        weight_decay: float = 0.005,
        seed: int | np.random.SeedSequence = 0,
    ):
        if population < 2 or population % 2:
            raise ValueError("population çift ve ≥ 2 olmalı (zıt çiftler)")
        self.theta = np.array(theta0, dtype=float)
        self.sigma = sigma
        self.population = population
        self.weight_decay = weight_decay
        self.rng = np.random.default_rng(seed)
        self.adam = Adam(self.theta.size, lr)
        self._eps: np.ndarray | None = None

    def ask(self) -> np.ndarray:
        half = self.rng.standard_normal((self.population // 2, self.theta.size))
        self._eps = np.vstack((half, -half))
        return self.theta + self.sigma * self._eps

    def tell(self, fitness: np.ndarray) -> np.ndarray:
        """Skorları alır, θ'yu günceller; tahmin edilen gradyanı döndürür."""
        if self._eps is None:
            raise RuntimeError("önce ask() çağrılmalı")
        u = centered_ranks(fitness)
        grad = (u @ self._eps) / (self.population * self.sigma)
        grad = grad - self.weight_decay * self.theta
        self.theta = self.theta + self.adam.step(grad)  # gradyan YÜKSELİŞİ
        self._eps = None
        return grad
