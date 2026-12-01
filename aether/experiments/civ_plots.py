"""V0.4 grafikleri (matplotlib, Agg). V0.3 evo_plots yardımcılarını ve paletini kullanır; çift eksen yok.

Her zaman serisi: koşu (seed) başına seri → zaman başına ortalama ve %95 GA bandı.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from aether.experiments.evo_plots import _band_nan
from aether.experiments.plots import SLOTS, TEXT, TEXT2, _end_label, plt

COLORS = {
    "FULL": SLOTS[2], "COMM-OFF": SLOTS[0], "SCRAMBLED": SLOTS[1], "SHARE-OFF": SLOTS[4], "NONE": SLOTS[6],
    "ETA-50": SLOTS[3], "RANDOM-BIRTH": SLOTS[5], "SIGNALER": SLOTS[1], "SIGNALER-DEAF": SLOTS[0],
    "B-FF": SLOTS[0], "B-RNN": SLOTS[2], "B-FF12": SLOTS[1], "F-V04": SLOTS[2], "AG-Av-acik": SLOTS[6],
    "AG-Av-kapali": SLOTS[3], "AG-K60-kapali": SLOTS[1], "AG-K60-acik": SLOTS[0],
    "S-patches": SLOTS[0], "S-moving": SLOTS[1], "S-cycles": SLOTS[3], "S-hazard": SLOTS[4],
}
LABELS = {
    "FULL": "tam (iletişim + paylaşım)", "COMM-OFF": "iletişim yok", "SCRAMBLED": "karıştırılmış sinyal",
    "SHARE-OFF": "paylaşım yok", "NONE": "ikisi de yok", "ETA-50": "paylaşım η = 0,5",
    "RANDOM-BIRTH": "rastgele doğum yeri", "SIGNALER": "sabit anlamlı çağrı", "SIGNALER-DEAF": "çağrı · sağır",
    "B-FF": "FF 9-8-6 (134)", "B-RNN": "RNN 9-8-6 (198)", "B-FF12": "FF 9-12-6 (198)",
    "F-V04": "V0.4 tam (RNN)", "AG-Av-acik": "V0.3 + yaşlanma", "AG-Av-kapali": "V0.3 (yaşlanma yok)",
    "AG-K60-kapali": "kap. 60 · λ 5 · yaşlanma yok", "AG-K60-acik": "kap. 60 · λ 5 · yaşlanma",
    "S-patches": "yamalar", "S-moving": "hareketli yamalar", "S-cycles": "bolluk–kıtlık", "S-hazard": "tehlikeli bölgeler",
}


DASHED = {"F-V04", "AG-Av-kapali"}  # renk paylaşan koşullar kesikli çizilir


def _t(z, c):
    return np.arange(z[f"{c}__pop"].shape[1]) * 10.0


def rate_from_cumulative(z, c, key: str) -> np.ndarray:
    """Birikimli seri → birey-saniye başına hız (10 s'lik adımlar)."""
    cum = z[f"{c}__{key}"].astype(float)
    pop = z[f"{c}__pop"].astype(float)
    with np.errstate(invalid="ignore", divide="ignore"):
        r = np.diff(cum, axis=1) / (10.0 * np.where(pop[:, 1:] > 0, pop[:, 1:], np.nan))
    return np.concatenate([np.full((r.shape[0], 1), np.nan), r], axis=1)


def smooth(m: np.ndarray, k: int = 12) -> np.ndarray:
    """Zaman ekseninde k örneklik hareketli ortalama (NaN'ları yok sayar)."""
    out = np.full_like(m, np.nan)
    for j in range(m.shape[1]):
        s = m[:, max(0, j - k + 1): j + 1]
        with np.errstate(all="ignore"):
            out[:, j] = np.nanmean(s, axis=1)
    return out


def series_figure(z, conds, key, title, ylabel, out: Path, rate: bool = False, smooth_k: int = 0, ref=None) -> Path:
    fig, ax = plt.subplots(figsize=(8.6, 4.2))
    for c in conds:
        if f"{c}__pop" not in z.files:
            continue
        m = rate_from_cumulative(z, c, key) if rate else z[f"{c}__{key}"].astype(float)
        if smooth_k:
            m = smooth(m, smooth_k)
        mean, lo, hi = _band_nan(m)
        t = _t(z, c)
        col = COLORS.get(c, SLOTS[5])
        ax.fill_between(t, lo, hi, color=col, alpha=0.15, lw=0)
        ax.plot(t, mean, color=col, label=LABELS.get(c, c), ls="--" if c in DASHED else "-")
        ok = np.flatnonzero(np.isfinite(mean))
        if ok.size:
            _end_label(ax, t[ok[-1]], mean[ok[-1]], f"{mean[ok[-1]]:.3g}", col)
    if ref:
        ax.axhline(ref[0], color=TEXT2, lw=1, ls="--")
        ax.annotate(ref[1], (0, ref[0]), xytext=(4, 4), textcoords="offset points", fontsize=8.5, color=TEXT2)
    ax.set_title(title, loc="left")
    ax.set_xlabel("zaman (s)")
    ax.set_ylabel(ylabel)
    ax.set_xlim(0, 7200 * 1.14)
    ax.legend(loc="best", fontsize=8.5)
    fig.tight_layout()
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def effects_figure(rows: list[tuple[str, dict]], title: str, xlabel: str, out: Path) -> Path:
    """Eşleştirilmiş farklar: (etiket, describe sözlüğü) satırları, ortalama ve %95 GA, sıfır çizgisi."""
    fig, ax = plt.subplots(figsize=(8.6, 0.9 + 0.42 * len(rows)))
    for i, (lab, d) in enumerate(rows):
        y = len(rows) - 1 - i
        if not np.isfinite(d.get("mean", np.nan)):
            continue
        sig = np.isfinite(d["ci95_lo"]) and (d["ci95_lo"] > 0 or d["ci95_hi"] < 0)
        col = SLOTS[2] if sig else SLOTS[6]
        ax.plot([d["ci95_lo"], d["ci95_hi"]], [y, y], color=col, lw=2.2, solid_capstyle="round")
        ax.plot([d["mean"]], [y], "o", ms=7, color=col, mec="white", mew=1.4, zorder=3)
        txt = f"{d['mean']:+.4f}" if abs(d["mean"]) < 0.1 else f"{d['mean']:+.3g}"
        ax.annotate(txt, (d["mean"], y), xytext=(0, 7), textcoords="offset points", ha="center",
                    fontsize=8.5, color=TEXT)
    ax.axvline(0, color=TEXT2, lw=1)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([lab for lab, _ in reversed(rows)], fontsize=9)
    ax.set_ylim(-0.6, len(rows) - 0.3)
    ax.set_xlabel(xlabel)
    ax.set_title(title, loc="left", fontsize=10.5)
    ax.grid(axis="y", visible=False)
    ax.margins(x=0.2)
    fig.tight_layout()
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def invasion_figure(runs: list[dict], out: Path, idx: int = 2, ylabel: str = "o 5 bireyin soyunun popülasyon payı") -> Path:
    """Deney E: bedavacı soyu payı ve işaretli (nötr) soy payı, zamanla (koşular üzerinden ortalama, %95 GA).

    idx 2: ön kayıtlı ölçüt (5 birey + bütün torunları, müdahaleden önce doğanlar dahil);
    idx 3: sonradan ölçüt (5 birey + müdahaleden sonra doğan torunları)."""
    fig, ax = plt.subplots(figsize=(8.6, 4.0))
    for arm, col, lab in (("marker", SLOTS[6], "işaretli (nötr kontrol)"), ("cheater", SLOTS[1], "bedavacı")):
        tr = [r["arms"][arm]["traj"] for r in runs if r.get("arms")]
        if not tr:
            continue
        n = min(len(x) for x in tr)
        t = np.array([p[0] for p in tr[0][:n]])
        frac = np.array([[p[idx] / p[1] if p[1] else np.nan for p in x[:n]] for x in tr])
        mean, lo, hi = _band_nan(frac)
        ax.fill_between(t, lo, hi, color=col, alpha=0.15, lw=0)
        ax.plot(t, mean, color=col, label=lab)
        _end_label(ax, t[-1], mean[-1], f"{mean[-1]:.3f}", col)
    ax.set_title(f"Deney E — 5 birey: bedavacı mı, yalnızca işaretli mi? ({len(runs)} koşu)", loc="left")
    ax.set_xlabel("istiladan sonra süre (s)")
    ax.set_ylabel(ylabel)
    ax.legend(loc="best", fontsize=9)
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out
