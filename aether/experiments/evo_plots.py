"""V0.3 evrim grafikleri (matplotlib, Agg). Renkler V0.2 paletinden; çift eksen yok.

Her grafik: koşu (seed) başına seri → zaman başına ortalama ve %95 GA bandı.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from aether.experiments.plots import SLOTS, TEXT, TEXT2, _end_label, plt
from aether.experiments.stats import band

COND_COLORS = {
    "A-r": SLOTS[3], "A-v": SLOTS[2], "B": SLOTS[0],
    "C-dusuk": SLOTS[1], "C-yuksek": SLOTS[0],
    "D-0": SLOTS[6], "D-dusuk": SLOTS[3], "D-yuksek": SLOTS[4],  # C ve A ile aynı grafikte çakışmasın
    "K-60": SLOTS[1], "K-240": SLOTS[0], "P-yama": SLOTS[4], "K-60-bol": SLOTS[1],
    "T-dusuk": SLOTS[1], "T-orta": SLOTS[2], "T-yuksek": SLOTS[0],
}
LABELS = {
    "A-r": "A-r rastgele kurucu", "A-v": "A-v V0.2 (s2) kurucu", "C-dusuk": "λ = 1,25", "C-yuksek": "λ = 5,0",
    "D-0": "mutasyon yok", "D-dusuk": "p=0,05 σ=0,02", "D-yuksek": "p=0,2 σ=0,15", "K-60": "kapasite 60",
    "K-240": "kapasite 240", "P-yama": "yama besin", "K-60-bol": "kapasite 60 · λ = 5,0",
    "T-dusuk": "genler açık · λ = 1,25", "T-orta": "genler açık · λ = 2,5", "T-yuksek": "genler açık · λ = 5,0",
}


def _time(z, cond):
    n = z[f"{cond}__pop"].shape[1]
    return np.arange(n) * 10.0  # sample_every_s = 10


def _band_nan(m: np.ndarray):
    """NaN içeren (seed, t) matrisinden: zaman başına mevcut seed'lerle ortalama ve GA."""
    from aether.experiments.stats import t_crit95

    mean = np.full(m.shape[1], np.nan)
    lo, hi = mean.copy(), mean.copy()
    for j in range(m.shape[1]):
        v = m[:, j][np.isfinite(m[:, j])]
        if v.size >= 2:
            mu, h = v.mean(), t_crit95(v.size - 1) * v.std(ddof=1) / np.sqrt(v.size)
            mean[j], lo[j], hi[j] = mu, mu - h, mu + h
        elif v.size == 1:
            mean[j] = lo[j] = hi[j] = v[0]
    return mean, lo, hi


def series_figure(z, conds: list[str], key: str, title: str, ylabel: str, out: Path, ref: tuple[float, str] | None = None,
                  label_map=None) -> Path:
    fig, ax = plt.subplots(figsize=(8.6, 4.2))
    for c in conds:
        m = z[f"{c}__{key}"].astype(float)
        t = _time(z, c)
        mean, lo, hi = band(m) if np.isfinite(m).all() else _band_nan(m)
        col = COND_COLORS.get(c, SLOTS[5])
        lab = (label_map or LABELS).get(c, c)
        ax.fill_between(t, lo, hi, color=col, alpha=0.15, lw=0)
        ax.plot(t, mean, color=col, label=lab)
        last = np.flatnonzero(np.isfinite(mean))
        if last.size:
            _end_label(ax, t[last[-1]], mean[last[-1]], f"{mean[last[-1]]:.2f}", col)
    if ref:
        ax.axhline(ref[0], color=TEXT2, lw=1, ls="--")
        ax.annotate(ref[1], (0, ref[0]), xytext=(4, 4), textcoords="offset points", fontsize=8.5, color=TEXT2)
    ax.set_title(title, loc="left")
    ax.set_xlabel("zaman (s)")
    ax.set_ylabel(ylabel)
    ax.set_xlim(0, t[-1] * 1.12)
    ax.legend(loc="best", fontsize=8.5)
    fig.tight_layout()
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def strategy_figure(z, out: Path) -> Path:
    """Deney B: strateji payları (ortalama) ve en büyük soyun payı — strateji ≠ soy."""
    t = _time(z, "B")
    pops = z["B__pop"].astype(float)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.5, 4.0))
    cols = {"instinct": SLOTS[0], "logic": SLOTS[1], "neural": SLOTS[2]}
    with np.errstate(invalid="ignore", divide="ignore"):
        for k, col in cols.items():
            share = np.where(pops > 0, z[f"B__n_{k}"] / pops, np.nan)
            mean, lo, hi = _band_nan(share)
            a1.fill_between(t, lo, hi, color=col, alpha=0.15, lw=0)
            a1.plot(t, mean, color=col, label=k)
            if np.isfinite(mean[-1]) and mean[-1] > 0.05:  # sıfırdaki etiketler üst üste binmesin
                _end_label(a1, t[-1], mean[-1], f"{k} {mean[-1]:.2f}", col)
    a1.set_ylim(-0.02, 1.02)
    a1.set_title(f"Strateji payları ({pops.shape[0]} seed ortalaması, %95 GA)", loc="left", fontsize=10)
    a1.set_xlabel("zaman (s)")
    a1.set_xlim(0, t[-1] * 1.25)
    a1.legend(loc="center right", fontsize=8.5)
    ent = z["B__lineage_entropy"].astype(float)
    mean, lo, hi = band(ent)
    a2.fill_between(t, np.exp(lo), np.exp(hi), color=SLOTS[6], alpha=0.15, lw=0)
    a2.plot(t, np.exp(mean), color=SLOTS[6])
    a2.set_title("Etkin kurucu soy sayısı e^H (strateji ayrımı olmadan)", loc="left", fontsize=10)
    a2.set_xlabel("zaman (s)")
    a2.set_ylim(0, 31)
    fig.suptitle("Deney B — stratejilerin rekabeti", x=0.01, ha="left", fontweight="bold", color=TEXT)
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def dots_figure(summary: dict, conds: list[str], keys: list[tuple[str, str]], title: str, out: Path) -> Path:
    """Koşul başına ortalama ve %95 GA (nokta + çizgi), ölçüm başına ayrı panel."""
    fig, axes = plt.subplots(1, len(keys), figsize=(3.6 * len(keys), 1.0 + 0.5 * len(conds)), squeeze=False)
    for ax, (k, name) in zip(axes[0], keys):
        for i, c in enumerate(conds):
            d = summary["conditions"][c][k]
            y = len(conds) - 1 - i
            col = COND_COLORS.get(c, SLOTS[5])
            if np.isfinite(d["mean"]):
                ax.plot([d["ci95_lo"], d["ci95_hi"]], [y, y], color=col, lw=2, solid_capstyle="round")
                ax.plot([d["mean"]], [y], "o", ms=8, color=col, mec="white", mew=1.5, zorder=3)
                ax.annotate(f"{0.0 if abs(d['mean']) < 1e-12 else d['mean']:.3g}", (d["mean"], y), xytext=(0, 8), textcoords="offset points", ha="center",
                            fontsize=8.5, color=TEXT)
        ax.set_yticks(range(len(conds)))
        ax.set_yticklabels([LABELS.get(c, c) for c in reversed(conds)])
        ax.set_ylim(-0.6, len(conds) - 0.3)
        ax.set_title(name, loc="left", fontsize=10)
        ax.grid(axis="y", visible=False)
        ax.margins(x=0.25)
    fig.suptitle(title, x=0.01, ha="left", fontweight="bold", color=TEXT)
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def ri_generation_figure(z, conds: list[str], out: Path, max_gen: int = 45, neutral: dict | None = None) -> Path:
    """neutral: {koşul: RI_nötr(g)} — yalnızca mutasyonla (seçilimsiz) beklenen RI, kesikli çizgi."""
    fig, ax = plt.subplots(figsize=(8.6, 4.0))
    for c, curve in (neutral or {}).items():
        g = np.arange(min(len(curve), max_gen + 1))
        ax.plot(g, curve[: g.size], color=COND_COLORS.get(c, SLOTS[5]), lw=1.2, ls=(0, (4, 3)), alpha=0.9)
    for c in conds:
        m = z[f"{c}__ri_by_gen"][:, : max_gen + 1].astype(float)
        mean, lo, hi = _band_nan(m)
        g = np.arange(m.shape[1])
        ok = np.isfinite(mean) & (np.isfinite(m).sum(axis=0) >= 5)  # en az 5 koşuda o nesil var
        col = COND_COLORS.get(c, SLOTS[5])
        ax.fill_between(g[ok], lo[ok], hi[ok], color=col, alpha=0.15, lw=0)
        ax.plot(g[ok], mean[ok], color=col, label=LABELS.get(c, c), marker="o", ms=3)
    ax.axhline(0.495, color=TEXT2, lw=1, ls="--")
    ax.annotate("s2 kurucu RI = 0,495", (0, 0.495), xytext=(4, 4), textcoords="offset points", fontsize=8.5, color=TEXT2)
    title = "Kısıtlama indeksi RI — nesil derinliğine göre (o nesilde doğan neural bireyler)"
    if neutral:
        title += "\nkesikli: yalnızca mutasyonla beklenen RI (seçilim yok, aynı p ve σ)"
    ax.set_title(title, loc="left", fontsize=10)
    ax.set_xlabel("nesil")
    ax.set_ylabel("RI")
    ax.legend(loc="best", fontsize=8.5)
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def factorial_figure(fact: dict, means: dict, out: Path) -> Path:
    """Deney E: 2×2 etkileşim grafiği (RMST ve israf) + neural-s2 referansı."""
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.0))
    for ax, (key, name) in zip(axes, (("rmst_s", "RMST (s)"), ("waste_pct", "Enerji israfı (%)"))):
        for feed, col, lab in (("I", SLOTS[0], "her zaman ye (Instinct)"), ("L", SLOTS[1], "açken ye (Logic)")):
            ys = [means[f"{feed}-normal"][key], means[f"{feed}-yavaş"][key]]
            ax.plot([0, 1], [m["mean"] for m in ys], color=col, marker="o", ms=8, label=lab)
            for x, m in zip((0, 1), ys):
                ax.plot([x, x], [m["ci95_lo"], m["ci95_hi"]], color=col, lw=2)
                ax.annotate(f"{m['mean']:.1f}", (x, m["mean"]), xytext=(8, 0), textcoords="offset points", va="center",
                            fontsize=8.5, color=TEXT)
        nm = means["neural-s2"][key]
        ax.axhline(nm["mean"], color=SLOTS[2], lw=1.5, ls="--")
        ax.annotate(f"neural-s2 {nm['mean']:.1f}", (1.05, nm["mean"]), fontsize=8.5, color=TEXT, va="bottom")
        ax.set_xticks([0, 1])
        ax.set_xticklabels(["normal hız (k=1)", "eşleştirilmiş yavaş (k*)"])
        ax.set_xlim(-0.3, 1.5)
        ax.set_title(name, loc="left", fontsize=10)
        ax.legend(loc="best", fontsize=8.5)
    sp, rs = fact["rmst_s"]["speed_effect"], fact["rmst_s"]["restraint_effect"]
    fig.suptitle(f"Deney E — hız ve kısıtlama (V0.2 dünyası, 30 seed). RMST: hız etkisi {sp['mean']:+.0f} s, "
                 f"kısıtlama etkisi {rs['mean']:+.0f} s", x=0.01, ha="left", fontweight="bold", color=TEXT, fontsize=10.5)
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def trait_figure(z, conds: list[str], out: Path) -> Path:
    """Keşif T: fiziksel genlerin (yaşayanların ortalaması) zaman içindeki seyri, besin düzeyine göre."""
    traits = [("vision", "algılama geni"), ("motor", "motor geni"), ("metabolism", "metabolizma geni")]
    fig, axes = plt.subplots(1, 3, figsize=(13.5, 3.9), sharey=True)
    for ax, (tr, title) in zip(axes, traits):
        for c in conds:
            key = f"{c}__trait_{tr}"
            if key not in z.files:
                continue
            m = z[key].astype(float)
            t = _time(z, c)
            mean, lo, hi = _band_nan(m)
            col = COND_COLORS.get(c, SLOTS[5])
            ax.fill_between(t, lo, hi, color=col, alpha=0.15, lw=0)
            ax.plot(t, mean, color=col, label=LABELS.get(c, c))
        ax.axhline(0.0, color=TEXT2, lw=1, ls="--")
        ax.set_title(title, loc="left", fontsize=10)
        ax.set_xlabel("zaman (s)")
    axes[0].set_ylabel("ortalama gen değeri (0 = V0.2 fiziği)")
    axes[0].legend(loc="best", fontsize=8)
    fig.suptitle(f"Keşif T — fiziksel genlerin evrimi ({z[conds[0] + '__pop'].shape[0]} seed, %95 GA)",
                 x=0.01, ha="left", fontweight="bold", color=TEXT)
    fig.tight_layout()
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out
