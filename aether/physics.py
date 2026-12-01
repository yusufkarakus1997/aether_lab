"""Hareket ve çarpışma.

Hareket modeli: tek tekerlek (unicycle) kinematiği + doğrusal sürtünme.
Mobil robotikte diferansiyel sürüşlü robotların standart modelidir:

    θ̇ = ω                       (dönüş hızı komutu)
    v̇ = a − k·v                 (itki − sürtünme)
    ṗ = v · (cos θ, sin θ)       (yalnızca baktığı yöne gidebilir)

Son denklem "holonomik olmayan" (non-holonomic) bir kısıttır: canlı yana
kayamaz, tıpkı bir araba gibi. Ayrıntılı türetme: docs/MATEMATIK.md §2.
"""

from __future__ import annotations

import numpy as np

from aether.config import SimConfig
from aether.creatures import Population

_EPS = 1e-9


def wrap_angle(a):
    """Açıyı [−π, π) aralığına indirger (modüler aritmetik).

    θ ile θ + 2πk aynı yönü gösterir; tek bir temsilci seçmek açı farklarını
    anlamlı kılar (ör. 350° − 10° = 340° değil, −20°).
    """
    return (np.asarray(a) + np.pi) % (2.0 * np.pi) - np.pi


def integrate_motion(
    pop: Population, thrust: np.ndarray, turn: np.ndarray, cfg: SimConfig
) -> None:
    """Bir Δt adımı ilerletir: yarı-örtük (semi-implicit / symplectic) Euler.

    Önce hız güncellenir, sonra konum *yeni* hızla güncellenir:
        v_{n+1} = v_n + Δt·(a_n − k·v_n)
        p_{n+1} = p_n + Δt·v_{n+1}·u(θ_{n+1})
    Açık Euler'e (konumu eski hızla güncellemek) göre enerji/salınım
    davranışı daha kararlıdır; maliyeti aynıdır.

    Eyleyici doygunluğu (actuator saturation) burada, yani "bedende" uygulanır:
    beyin ne isterse istesin, motor ±a_max ve ±ω_max'ı aşamaz. Böylece ileride
    sinir ağı gibi sınırsız çıktı üreten bir beyin de fiziği bozamaz.
    """
    dt = cfg.dt
    a = pop.alive
    # V0.3: genetik motor geni açıksa sınırlar bireyseldir; değilse ortak (V0.1 yolu)
    a_lim = cfg.max_accel if pop.accel_limit is None else pop.accel_limit[a]
    v_lim = cfg.max_speed if pop.speed_limit is None else pop.speed_limit[a]
    thrust = np.clip(thrust[a], -a_lim, a_lim)
    turn = np.clip(turn[a], -cfg.max_turn_rate, cfg.max_turn_rate)

    pop.heading[a] = wrap_angle(pop.heading[a] + turn * dt)
    v = pop.speed[a] + (thrust - cfg.drag * pop.speed[a]) * dt
    pop.speed[a] = np.clip(v, 0.0, v_lim)  # geri vites yok: v ≥ 0
    h = pop.heading[a]
    step = (pop.speed[a] * dt)[:, None] * np.column_stack((np.cos(h), np.sin(h)))
    pop.pos[a] += step


def resolve_walls(pop: Population, cfg: SimConfig) -> None:
    """Duvar çarpışması: konumu sınırla, yönü ayna gibi yansıt.

    Normali n olan bir duvarda yön vektörünün yansıması:
        u' = u − 2(u·n)n
    Dikey duvar (n = ±x̂): u' = (−cos θ, sin θ)  ⇒  θ' = π − θ
    Yatay duvar (n = ±ŷ): u' = (cos θ, −sin θ)  ⇒  θ' = −θ
    Yalnızca duvara doğru giden canlılar yansıtılır; duvardan uzaklaşan bir
    canlıyı yansıtmak onu tekrar duvara sokardı.
    """
    r = pop.radius
    a = pop.alive
    x, y = pop.pos[:, 0], pop.pos[:, 1]  # görünümler (view): yazınca pos değişir
    c, s = np.cos(pop.heading), np.sin(pop.heading)

    left = a & (x < r)
    right = a & (x > cfg.world_width - r)
    bottom = a & (y < r)
    top = a & (y > cfg.world_height - r)

    flip_x = (left & (c < 0)) | (right & (c > 0))
    flip_y = (bottom & (s < 0)) | (top & (s > 0))

    x[left] = r
    x[right] = cfg.world_width - r
    y[bottom] = r
    y[top] = cfg.world_height - r

    pop.heading[flip_x] = np.pi - pop.heading[flip_x]
    pop.heading[flip_y] = -pop.heading[flip_y]
    pop.heading[:] = wrap_angle(pop.heading)


def resolve_creature_collisions(pop: Population, iterations: int = 2, method: str = "brute") -> None:
    """Daire–daire çarpışmalarını konum projeksiyonu ile çözer.

    Kısıt: her (i, j) çifti için  C_ij = |p_i − p_j| − 2r ≥ 0.
    İhlal varsa (örtüşme δ = 2r − d > 0), iki canlı bağlantı doğrultusu
    n_ij = (p_i − p_j)/d boyunca δ/2 kadar zıt yönlere itilir:
        Δp_i = +(δ/2)·n_ij ,   Δp_j = −(δ/2)·n_ij
    Kütleler eşit olduğundan kütle merkezi korunur (Δp_i + Δp_j = 0).

    Tüm çiftler aynı anda düzeltilir (Jacobi iterasyonu). Bir çifti düzeltmek
    başka bir örtüşme yaratabileceği için birkaç iterasyon yapılır. Jacobi,
    sıralı (Gauss–Seidel) çözümden farklı olarak işlem sırasından bağımsızdır:
    simetrik, vektörize ve deterministiktir.

    Karmaşıklık: O(N²) — 30 canlı için 900 çift, ihmal edilebilir.
    """
    idx = np.flatnonzero(pop.alive)
    m = idx.size
    if m < 2:
        return
    if method == "kdtree":  # V0.4: aynı Jacobi adımı, seyrek çiftlerle (bit düzeyinde aynı)
        from aether.spatial import collisions_sparse

        pop.pos[idx] = collisions_sparse(pop.pos[idx], 2.0 * pop.radius, iterations, _EPS)
        return
    p = pop.pos[idx].copy()
    min_dist = 2.0 * pop.radius
    upper = np.triu(np.ones((m, m), dtype=bool), k=1)  # her çift bir kez (i < j)

    for _ in range(iterations):
        diff = p[:, None, :] - p[None, :, :]  # d_ij = p_i − p_j, şekil (m, m, 2)
        dist = np.hypot(diff[..., 0], diff[..., 1])
        overlap = min_dist - dist
        hit = upper & (overlap > 0)
        if not hit.any():
            break
        safe = np.where(dist > _EPS, dist, 1.0)
        normal = diff / safe[..., None]
        # Tam üst üste binme: yön tanımsız → deterministik bir yön seç (i, +x'e).
        normal[dist <= _EPS] = (1.0, 0.0)
        corr = np.where(hit[..., None], 0.5 * overlap[..., None] * normal, 0.0)
        # i satırında +corr[i, j], j sütununda −corr[i, j]
        p += corr.sum(axis=1) - corr.sum(axis=0)

    pop.pos[idx] = p
