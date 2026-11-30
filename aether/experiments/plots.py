"""Karşılaştırma ve eğitim grafikleri (matplotlib, Agg — ekransız).

Renk kuralı: renk VARLIĞI izler (Instinct hep mavi, Logic hep turuncu,
NeuralBrain hep aqua), sırayı değil. Palet renk körlüğü için doğrulandı
(dataviz validator: tüm çiftler CVD ΔE ≥ 12.6). Kontrast düşük renkler için
her çizgi/nokta doğrudan etiketlenir; sayılar raporun tablolarında da var.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from aether.experiments.metrics import METRICS  # noqa: E402
from aether.experiments.stats import band  # noqa: E402

TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"
SLOTS = ("#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2")
_FIXED = {"instinct": SLOTS[0], "logic": SLOTS[1]}

plt.rcParams.update(
    {
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "axes.edgecolor": "#bdbdbd",
        "axes.labelcolor": TEXT2,
        "axes.titlecolor": TEXT,
        "axes.titlesize": 11,
        "axes.titleweight": "bold",
        "axes.grid": True,
        "grid.color": GRID,
        "grid.linewidth": 0.8,
        "xtick.color": TEXT2,
        "ytick.color": TEXT2,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "font.size": 10,
        "legend.frameon": False,
        "lines.linewidth": 2.0,
    }
)


def colors_for(labels: list[str]) -> dict[str, str]:
    """Sabit eşleme: instinct/logic sabit, diğerleri sırayla 3., 4., … slot."""
    out, k = {}, 2
    for lab in labels:
        base = lab.split("(")[0]
        if base in _FIXED:
            out[lab] = _FIXED[base]
        else:
            out[lab] = SLOTS[min(k, len(SLOTS) - 1)]
            k += 1
    return out


def _end_label(ax, x, y, text, color):
    ax.plot([x], [y], "o", ms=5, color=color, mec="white", mew=1.5, zorder=4)
    ax.annotate(text, (x, y), xytext=(6, 0), textcoords="offset points", va="center", color=TEXT, fontsize=9)


# ------------------------------------------------------------ karşılaştırma
def population_figure(raw: dict, brains: list[str], out: Path) -> Path:
    t = raw["time"]
    col = colors_for(brains)
    fig, ax = plt.subplots(figsize=(8.4, 4.4))
    for b in brains:
        mean, lo, hi = band(raw[f"alive__{b}"].astype(float))
        ax.fill_between(t, lo, hi, color=col[b], alpha=0.15, lw=0)
        ax.plot(t, mean, color=col[b], label=b)
        _end_label(ax, t[-1], mean[-1], f"{b}  {mean[-1]:.1f}", col[b])
    n = raw[f"alive__{brains[0]}"].shape[0]
    ax.set_title(f"Popülasyon eğrisi — ortalama ve %95 GA ({n} test seed'i)", loc="left")
    ax.set_xlabel("zaman (s)")
    ax.set_ylabel("yaşayan canlı")
    ax.set_xlim(0, t[-1] * 1.22)
    ax.set_ylim(0, None)
    ax.legend(loc="lower left")
    fig.tight_layout()
    path = out / "population.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def metrics_figure(summary: dict, out: Path, keys: list[str] | None = None) -> Path:
    keys = keys or ["waste_pct", "waste_pct_eq", "rmst_s", "death_rate", "food_eaten", "useful", "movement_cost", "mean_eat_energy"]
    brains = list(summary["brains"])
    col = colors_for(brains)
    ncol = 4
    nrow = int(np.ceil(len(keys) / ncol))
    fig, axes = plt.subplots(nrow, ncol, figsize=(14, 1.3 + 0.48 * len(brains) * nrow), squeeze=False)
    for ax, k in zip(axes.flat, keys):
        name, unit, _ = METRICS[k]
        for i, b in enumerate(brains):
            d = summary["brains"][b][k]
            y = len(brains) - 1 - i
            ax.plot([d["ci95_lo"], d["ci95_hi"]], [y, y], color=col[b], lw=2, solid_capstyle="round")
            ax.plot([d["mean"]], [y], "o", ms=8, color=col[b], mec="white", mew=1.5, zorder=3)
            ax.annotate(f"{d['mean']:.1f}", (d["mean"], y), xytext=(0, 8), textcoords="offset points",
                        ha="center", fontsize=8.5, color=TEXT)
        ax.set_yticks(range(len(brains)))
        ax.set_yticklabels(list(reversed(brains)))
        ax.set_ylim(-0.6, len(brains) - 0.2)
        ax.set_title(f"{name} ({unit})", loc="left", fontsize=9.5)
        ax.grid(axis="y", visible=False)
        ax.margins(x=0.25)
    for ax in axes.flat[len(keys):]:
        ax.set_visible(False)
    n = summary["brains"][brains[0]][keys[0]]["n"]
    fig.suptitle(f"Ölçümler — ortalama (nokta) ve %95 güven aralığı (çizgi), n = {n} seed", x=0.01, ha="left",
                 fontweight="bold", color=TEXT)
    fig.tight_layout()
    path = out / "metrics.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def eat_energy_figure(raw: dict, brains: list[str], out: Path, threshold: float = 75.0) -> Path:
    col = colors_for(brains)
    fig, axes = plt.subplots(len(brains), 1, figsize=(8.4, 1.7 * len(brains) + 0.6), sharex=True, squeeze=False)
    bins = np.arange(0, 102.5, 2.5)
    for ax, b in zip(axes[:, 0], brains):
        e = raw[f"eat__{b}"]
        ax.hist(e, bins=bins, color=col[b], alpha=0.85, rwidth=0.88, density=True)
        ax.axvline(threshold, color=TEXT2, lw=1, ls="--")
        above = 100 * np.mean(e > threshold) if e.size else float("nan")
        ax.set_title(f"{b} — E > {threshold:g} iken yeme oranı: %{above:.0f}  (n = {e.size} yeme)", loc="left", fontsize=10)
        ax.set_yticks([])
        ax.grid(axis="y", visible=False)
    axes[0, 0].annotate("israfsız eşik θ*·E_max = 75", (threshold, 1), xycoords=("data", "axes fraction"),
                        xytext=(-4, -4), textcoords="offset points", ha="right", va="top", fontsize=8.5, color=TEXT2)
    axes[-1, 0].set_xlabel("yemeden hemen önceki enerji E")
    axes[-1, 0].set_xlim(0, 100)
    fig.tight_layout()
    path = out / "eat_energy.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def comparison_figures(out: Path) -> list[Path]:
    out = Path(out)
    summary = json.loads((out / "summary.json").read_text())
    brains = list(summary["brains"])
    with np.load(out / "raw.npz") as z:
        raw = {k: z[k] for k in z.files}
    figs = out / "figures"
    figs.mkdir(exist_ok=True)
    return [population_figure(raw, brains, figs), metrics_figure(summary, figs), eat_energy_figure(raw, brains, figs)]


# ----------------------------------------------------------------- eğitim
def _read_history(path: Path) -> dict[str, np.ndarray]:
    with Path(path).open() as f:
        rows = list(csv.DictReader(f))
    cols = rows[0].keys()
    return {c: np.array([float(r[c]) if r[c] != "" else np.nan for r in rows]) for c in cols}


def learning_curves_figure(runs: dict[str, Path], out: Path, reference: dict[str, float] | None = None,
                           title: str = "NeuralBrain öğrenme eğrileri") -> Path:
    """runs: {etiket: history.csv}. Sol: doğrulama fitness'ı, sağ: doğrulama israfı (ayrı eksenler)."""
    labels = list(runs)
    col = dict(zip(labels, SLOTS[2:] + SLOTS[:2]))
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.2))
    for lab in labels:
        h = _read_history(runs[lab])
        g = h["generation"]
        ok = np.isfinite(h["val_fitness"])
        a1.plot(g[1:], h["fit_mean"][1:], color=col[lab], lw=1, alpha=0.35)
        a1.plot(g[ok], h["val_fitness"][ok], color=col[lab], label=lab, marker="o", ms=4)
        a2.plot(g[ok], h["val_waste"][ok], color=col[lab], label=lab, marker="o", ms=4)
        _end_label(a2, g[ok][-1], h["val_waste"][ok][-1], lab, col[lab])
    for name, val in (reference or {}).items():
        if name.endswith("_fitness"):
            a1.axhline(val, color=TEXT2, lw=1, ls="--")
            a1.annotate(name.replace("_fitness", ""), (0, val), xytext=(2, 3), textcoords="offset points", fontsize=8.5, color=TEXT2)
        if name.endswith("_waste"):
            a2.axhline(val, color=TEXT2, lw=1, ls="--")
            a2.annotate(name.replace("_waste", ""), (0, val), xytext=(2, 3), textcoords="offset points", fontsize=8.5, color=TEXT2)
    a1.set_title("Fitness F = RMST/T (nokta: doğrulama, ince: eğitim pop. ort.)", loc="left", fontsize=10)
    a2.set_title("İsraf % (doğrulama seed'leri) — fitness'ta YOK", loc="left", fontsize=10)
    for a in (a1, a2):
        a.set_xlabel("nesil")
        a.margins(x=0.12)
    a1.legend(loc="lower right")
    fig.suptitle(title, x=0.01, ha="left", fontweight="bold", color=TEXT)
    fig.tight_layout()
    path = Path(out)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def threshold_sweep_figure(summary: dict, thresholds, out: Path) -> Path:
    """LogicBrain eşik taraması: israf ve hayatta kalma, iki ayrı eksen (çift eksen yok)."""
    th = np.asarray(thresholds, float)
    col = SLOTS[1]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.0))
    for ax, key, title in ((a1, "waste_pct", "Enerji israfı (%)"), (a2, "rmst_s", "Ort. hayatta kalma RMST (s)")):
        m = np.array([summary["brains"][f"logic(θ={t:g})"][key]["mean"] for t in th])
        lo = np.array([summary["brains"][f"logic(θ={t:g})"][key]["ci95_lo"] for t in th])
        hi = np.array([summary["brains"][f"logic(θ={t:g})"][key]["ci95_hi"] for t in th])
        ax.fill_between(th, lo, hi, color=col, alpha=0.15, lw=0)
        ax.plot(th, m, color=col, marker="o", ms=6, label="logic(θ)")
        ref = summary["brains"]["instinct"][key]["mean"]
        ax.axhline(ref, color=SLOTS[0], lw=1.5, ls="--")
        ax.annotate(f"instinct {ref:.1f}", (th[0], ref), xytext=(2, 4), textcoords="offset points", fontsize=8.5, color=TEXT)
        ax.axvline(0.75, color=TEXT2, lw=1, ls=":")
        ax.annotate("θ* = 0.75", (0.75, 1), xycoords=("data", "axes fraction"), xytext=(4, -12),
                    textcoords="offset points", fontsize=8.5, color=TEXT2)
        ax.set_title(title, loc="left", fontsize=10)
        ax.set_xlabel("açlık eşiği θ  (E < θ·E_max ise ye)")
    n = summary["brains"]["instinct"]["waste_pct"]["n"]
    fig.suptitle(f"LogicBrain eşik taraması — ortalama ve %95 GA, n = {n} tarama seed'i, 900 s",
                 x=0.01, ha="left", fontweight="bold", color=TEXT)
    fig.tight_layout()
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def ablation_figure(groups: dict[str, list[Path]], out: Path, max_gen: int) -> tuple[Path, dict]:
    """Kodlama ablasyonu: doğrulama fitness'ı vs nesil. İnce çizgi = tek çalıştırma, kalın = ortalama."""
    labels = list(groups)
    col = dict(zip(labels, (SLOTS[2], SLOTS[0], SLOTS[3], SLOTS[6])))
    fig, ax = plt.subplots(figsize=(8.4, 4.4))
    table = {}
    for lab in labels:
        curves = []
        for path in groups[lab]:
            h = _read_history(path)
            ok = np.isfinite(h["val_fitness"]) & (h["generation"] <= max_gen)
            g, f = h["generation"][ok], h["val_fitness"][ok]
            ax.plot(g, f, color=col[lab], lw=1, alpha=0.45)
            curves.append(f)
        n = min(len(c) for c in curves)
        mean = np.mean([c[:n] for c in curves], axis=0)
        ax.plot(g[:n], mean, color=col[lab], lw=2.5, label=f"{lab}  (son: {mean[-1]:.3f})", marker="o", ms=5)
        table[lab] = {
            "runs": len(curves),
            "val_F_by_gen": {int(gi): float(m) for gi, m in zip(g[:n], mean)},
            "mean_val_F_over_curve": float(mean.mean()),
        }
    ax.set_title("Girdi kodlaması ablasyonu — doğrulama F (6 seed); kalın: 2 çalıştırmanın ortalaması", loc="left", fontsize=10)
    ax.set_xlabel("nesil")
    ax.set_ylabel("F = RMST/T")
    ax.set_xlim(0, max_gen * 1.03)
    ax.legend(loc="lower right")
    fig.tight_layout()
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out, table
