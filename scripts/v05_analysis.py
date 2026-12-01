"""V0.5 analiz: ön kayıtlı karar kuralları (V0.5_TEKNIK_KARAR §9), tablolar ve grafikler.

    .venv/bin/python scripts/v05_analysis.py [--main results/v0.5/main] [--slopes results/v0.5/slopes]

Analiz birimi: bağımsız optimizasyon koşusu. Eşleştirme: aynı koşu seed'i (ortak eğitim parkurları,
ortak ilk sinir ağları ve gövdeler). GA: t dağılımı, %95 (aether.experiments.stats).
Çıktı: results/v0.5/analysis.json, results/v0.5/figures/*.png
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from aether.experiments.stats import describe, paired_difference  # noqa: E402
from aether.morpho.body import build_robot  # noqa: E402
from aether.morpho.genome import GENES, decode  # noqa: E402
from aether.morpho.pareto import hypervolume, pareto_indices  # noqa: E402

MAIN_ENVS = ("A", "B", "C20", "D")
ARMS = ("brain", "body", "coevo", "coevo_classic", "random")
PRIMARY = "valid_success"


def load(dirpath: Path) -> list[dict]:
    if not dirpath.exists():
        return []
    return [json.loads(f.read_text()) for f in sorted((dirpath / "runs").glob("*.json"))]


def index(runs):
    by = defaultdict(dict)  # (arm, env) → seed → run
    for r in runs:
        by[(r["arm"], r["env"])][r["seed"]] = r
    return by


def metric(r, key=PRIMARY, where="home", sub=None):
    ev = r.get("eval")
    if not ev:
        return 0.0 if key in ("valid_success", "success") else math.nan  # seçilen tasarım yok = başarısız
    blk = ev.get(where) or {}
    h = blk if sub is None else blk.get(sub, {})
    v = h.get(key, math.nan)
    return math.nan if v is None else float(v)


def rule(name, d: dict, predicted: str, primary: bool) -> dict:
    lo, hi = d.get("ci95_lo", math.nan), d.get("ci95_hi", math.nan)
    if not (np.isfinite(lo) and np.isfinite(hi)):
        verdict = "hesaplanamadı"
    elif lo > 0:
        verdict = "pozitif"
    elif hi < 0:
        verdict = "negatif"
    else:
        verdict = "sonuçsuz"
    want = {"> 0": "pozitif", "< 0": "negatif"}.get(predicted)
    if want is None:
        dec = verdict
    elif verdict == want:
        dec = "destekleniyor"
    elif verdict == "sonuçsuz":
        dec = "sonuçsuz"
    elif verdict == "hesaplanamadı":
        dec = verdict
    else:
        dec = "ters yönde"
    return {"rule": name, "primary": primary, "predicted": predicted, **d, "verdict": verdict, "decision": dec}


def paired(by, a, b, envs=MAIN_ENVS, key=PRIMARY, where="home"):
    xa, xb = [], []
    for e in envs:
        for s, r in by.get((a, e), {}).items():
            o = by.get((b, e), {}).get(s)
            if o is not None:
                xa.append(metric(r, key, where))
                xb.append(metric(o, key, where))
    return paired_difference(xa, xb)


def vs_fixed(by, arm, fixed, envs=MAIN_ENVS, key=PRIMARY):
    """Koşu − sabit referans (aynı değerlendirme parkurları); tek örneklem GA."""
    d = []
    for e in envs:
        ref = by.get((fixed, e), {}).get(0)
        if ref is None:
            continue
        rv = metric(ref, key)
        for r in by.get((arm, e), {}).values():
            v = metric(r, key)
            if np.isfinite(v) and np.isfinite(rv):
                d.append(v - rv)
    return describe(d)


# ---------------------------------------------------------- morfoloji
def design_features(body) -> dict:
    g = decode(np.asarray(body))
    rb = build_robot(np.asarray(body))
    m, c, _ = rb.mass_props()
    return {**{k: (float(v) if not isinstance(v, int) else v) for k, v in g.items()},
            "outer_width": rb.outer_width, "outer_length": rb.outer_length, "mass": m, "cost": rb.cost,
            "com_height": rb.r + c[2], "specific_torque": 4 * rb.wheel_torque_max / (rb.r * m * 9.81),
            "top_speed": rb.top_speed_flat(), "wb_over_track": rb.wheelbase / rb.track,
            "tip_lateral": rb.static_tip_angles()["left"], "tip_forward": rb.static_tip_angles()["forward"]}


def morph_table(by, arms, envs=MAIN_ENVS):
    out = {}
    for e in envs:
        rows = []
        for a in arms:
            for r in by.get((a, e), {}).values():
                if r.get("best"):
                    rows.append(design_features(r["best"]["body"]))
        out[e] = rows
    return out


def welch(x, y) -> dict:
    x, y = np.asarray(x, float), np.asarray(y, float)
    if len(x) < 2 or len(y) < 2:
        return {"n_x": len(x), "n_y": len(y), "mean": math.nan, "ci95_lo": math.nan, "ci95_hi": math.nan}
    from scipy import stats
    d = x.mean() - y.mean()
    vx, vy = x.var(ddof=1) / len(x), y.var(ddof=1) / len(y)
    se = math.sqrt(vx + vy)
    df = (vx + vy) ** 2 / (vx**2 / (len(x) - 1) + vy**2 / (len(y) - 1)) if se > 0 else 1
    t = stats.t.ppf(0.975, df)
    return {"n_x": len(x), "n_y": len(y), "mean": d, "ci95_lo": d - t * se, "ci95_hi": d + t * se, "df": df}


def energy_distance_perm(groups: list[np.ndarray], n_perm=2000, seed=0) -> dict:
    """Çok değişkenli: gruplar arası enerji mesafesi toplamı, permütasyon p-değeri."""
    X = np.vstack(groups)
    lab = np.concatenate([np.full(len(g), i) for i, g in enumerate(groups)])
    Z = (X - X.mean(0)) / np.where(X.std(0) > 0, X.std(0), 1)
    D = np.linalg.norm(Z[:, None] - Z[None], axis=2)

    def stat(lb):
        tot = 0.0
        k = lb.max() + 1
        for i in range(k):
            for j in range(i + 1, k):
                a, b = lb == i, lb == j
                tot += 2 * D[np.ix_(a, b)].mean() - D[np.ix_(a, a)].mean() - D[np.ix_(b, b)].mean()
        return tot

    s0 = stat(lab)
    rng = np.random.default_rng(seed)
    ge = sum(stat(rng.permutation(lab)) >= s0 for _ in range(n_perm))
    return {"stat": s0, "p": (ge + 1) / (n_perm + 1), "n": len(lab)}


# ------------------------------------------------------------- Pareto
def archive_points(r):
    """Eğitimde 3/3 başarılı, CV = 0 adaylar: (f2, f3, kütle, maliyet)."""
    pts = [(a["F"][1], a["F"][2], a["mass"], a["eur"]) for a in r.get("archive", []) if a["cost"] > 0 and a["cv"] <= 0 and a["ns"] == r["cfg"]["k_train"]]
    return np.array(pts) if pts else np.zeros((0, 4))


def quad_c(P) -> float:
    if len(P) < 8 or np.ptp(P[:, 0]) < 1e-6:
        return math.nan
    x = (P[:, 0] - P[:, 0].mean()) / P[:, 0].std()
    A = np.c_[np.ones_like(x), x, x * x]
    coef, *_ = np.linalg.lstsq(A, P[:, 1], rcond=None)
    return float(coef[2])


def spearman(x, y) -> float:
    from scipy.stats import spearmanr
    if len(x) < 5:
        return math.nan
    v = spearmanr(x, y).statistic
    return float(v) if np.isfinite(v) else math.nan


# ---------------------------------------------------------- ana analiz
def analyze(main: list[dict], slopes: list[dict], pilot: list[dict]) -> dict:
    by = index(main + slopes)
    out = {"n_runs": len(main), "n_slope_runs": len(slopes), "rules": [], "tables": {}}
    R = out["rules"]
    # --- tablolar
    tab = {}
    for (a, e), d in sorted(by.items()):
        rs = list(d.values())
        tab[f"{a}|{e}"] = {k: describe([metric(r, k) for r in rs]) for k in
                           ("valid_success", "success", "time_succ", "jpm", "collisions", "tipped", "stuck", "v_max")}
        tab[f"{a}|{e}"]["n"] = len(rs)
        if not rs[0].get("fixed"):
            tab[f"{a}|{e}"]["used"] = describe([r["used"] for r in rs])
            tab[f"{a}|{e}"]["static_infeasible_frac"] = describe([r["n_static_infeasible"] / max(r["n_candidates"], 1) for r in rs])
            tab[f"{a}|{e}"]["train_best"] = describe([r["curve"][-1]["best_success"] for r in rs])
            tab[f"{a}|{e}"]["hv_final"] = describe([r["hv_final"] for r in rs])
            tab[f"{a}|{e}"]["mass"] = describe([design_features(r["best"]["body"])["mass"] for r in rs if r.get("best")])
    out["tables"]["arm_env"] = tab
    # --- A
    R.append(rule("A1 gövdenin katkısı: coevo − brain (geçerli başarı, havuz)", paired(by, "coevo", "brain"), "> 0", True))
    R.append(rule("A2 kontrolcünün katkısı (klasik aile): coevo_classic − body", paired(by, "coevo_classic", "body"), "> 0", True))
    R.append(rule("A3 sinir ağı ↔ klasik (gövde serbest): body − coevo", paired(by, "body", "coevo"), "> 0", True))
    for a in ("brain", "body", "coevo", "coevo_classic"):
        R.append(rule(f"A4 {a} − random", paired(by, a, "random"), "> 0", True))
    for e in MAIN_ENVS:
        R.append(rule(f"A1-{e} coevo − brain", paired(by, "coevo", "brain", (e,)), "> 0", False))
        R.append(rule(f"A3-{e} body − coevo", paired(by, "body", "coevo", (e,)), "> 0", False))
    for key in ("time_succ", "jpm"):
        R.append(rule(f"A-ikincil {key}: coevo − brain", paired(by, "coevo", "brain", key=key), "yön yok", False))
        R.append(rule(f"A-ikincil {key}: body − coevo", paired(by, "body", "coevo", key=key), "yön yok", False))
    used = [r["used"] for r in main if not r.get("fixed")]
    budgets = [r["cfg"]["budget"] for r in main if not r.get("fixed")]
    ks = [r["cfg"]["k_train"] for r in main if not r.get("fixed")]
    out["A5_budget"] = {"all_within": bool(all(b - k < u <= b for u, b, k in zip(used, budgets, ks))), "min": min(used, default=0),
                        "max": max(used, default=0)}
    # --- B: morfoloji (klasik kontrolcülü kollar, çalışan tasarımlar)
    mt = morph_table(by, ("body", "coevo_classic"))
    out["tables"]["morphology_classic"] = {e: {k: describe([row[k] for row in rows]) for k in rows[0]} if rows else {} for e, rows in mt.items()}
    mt_nn = morph_table(by, ("coevo",))
    out["tables"]["morphology_coevo"] = {e: {k: describe([row[k] for row in rows]) for k in rows[0]} if rows else {} for e, rows in mt_nn.items()}

    def col(e, k, t=mt):
        return [row[k] for row in t.get(e, [])]

    R.append(rule("B1 tekerlek çapı: B − A", welch(col("B", "wheel_diameter"), col("A", "wheel_diameter")), "> 0", True))
    R.append(rule("B2 dış genişlik: D − A", welch(col("D", "outer_width"), col("A", "outer_width")), "< 0", True))
    R.append(rule("B3 özgül tork (4τ/(r·m·g)): C20 − A", welch(col("C20", "specific_torque"), col("A", "specific_torque")), "> 0", True))
    genes = [g.name for g in GENES]
    groups = [np.array([[row[k] for k in genes] for row in mt[e]]) for e in MAIN_ENVS if mt.get(e)]
    out["B4_energy_distance"] = energy_distance_perm(groups) if len(groups) == 4 and all(len(g) >= 2 for g in groups) else None
    out["B_secondary"] = {k: {f"{e}-A": welch(col(e, k), col("A", k)) for e in ("B", "C20", "D")}
                          for k in ("wheel_diameter", "outer_width", "wheelbase", "track", "wb_over_track", "gear_ratio", "battery_wh",
                                    "com_height", "sensor_height", "sensor_range", "sensor_fov", "mass", "specific_torque", "top_speed")}
    # --- C: aktarım
    mat = {}
    for a in ("body", "coevo_classic", "coevo", "brain", "ref", "farm"):
        mat[a] = {}
        for h in MAIN_ENVS:
            rs = list(by.get((a, h), {}).values())
            mat[a][h] = {t: describe([metric(r, PRIMARY, "transfer", t) for r in rs]) for t in ("A", "B", "C0", "C10", "C20", "C30", "D")}
    out["tables"]["transfer"] = mat
    S = []
    for h in MAIN_ENVS:
        for r in by.get(("body", h), {}).values():
            home = metric(r, PRIMARY, "transfer", h)
            others = [metric(r, PRIMARY, "transfer", t) for t in MAIN_ENVS if t != h]
            S.append(home - np.nanmean(others))
    R.append(rule("C1 uzmanlaşma S = ev − diğerleri (body)", describe(S), "> 0", True))
    # --- D: dayanıklılık
    pert = None
    for r in main:
        if r.get("eval", {}).get("robust"):
            pert = [k for k in r["eval"]["robust"] if k != "nominal"]
            break
    if pert:
        def degr(r):
            if not r.get("eval"):
                return math.nan
            rb = r["eval"]["robust"]
            return rb["nominal"].get(PRIMARY, math.nan) - np.nanmean([rb[k].get(PRIMARY, math.nan) for k in pert])
        dd = []
        for h in MAIN_ENVS:
            ref = by.get(("ref", h), {}).get(0)
            if not ref:
                continue
            for r in by.get(("body", h), {}).values():
                dd.append(degr(r) - degr(ref))
        R.append(rule("D1 bozulma kırılganlığı: Δ(body) − Δ(ref)", describe(dd), "> 0", True))
        out["tables"]["robust"] = {a: {h: {k: describe([r["eval"]["robust"][k].get(PRIMARY, math.nan) for r in by.get((a, h), {}).values() if r.get("eval")])
                                           for k in ["nominal"] + pert} for h in MAIN_ENVS} for a in ("body", "coevo_classic", "coevo", "brain", "ref", "farm")}
    # --- E: Pareto
    cs, rho_m = [], []
    hv = defaultdict(list)
    for r in main:
        if r.get("fixed"):
            continue
        P = archive_points(r)
        if r["arm"] == "body":
            cs.append(quad_c(P))
            rho_m.append(spearman(P[:, 2], P[:, 1]) if len(P) else math.nan)
        hv[r["arm"]].append(r["hv_final"])
    R.append(rule("E1 J/m ↔ süre eğriliği c (body, arşiv; > 0: iç optimum)", describe(cs), "> 0", True))
    R.append(rule("E2 Spearman(kütle, J/m) (body, arşiv)", describe(rho_m), "> 0", True))
    out["tables"]["hv_final"] = {a: describe(v) for a, v in hv.items()}
    # --- F: mühendislik referansı
    for a in ("body", "coevo_classic", "coevo", "brain"):
        R.append(rule(f"F1 {a} − ref (geçerli başarı)", vs_fixed(by, a, "ref"), "≥ 0 (yön yok)", a == "body"))
        R.append(rule(f"F2 {a} − ref (J/m)", vs_fixed(by, a, "ref", key="jpm"), "< 0", a == "body"))
        R.append(rule(f"F3 {a} − ref (başarılı süre)", vs_fixed(by, a, "ref", key="time_succ"), "yön yok", False))
    R.append(rule("F4 ref − farm (geçerli başarı)", vs_fixed(by, "ref", "farm"), "yön yok", False))
    # --- eğim taraması
    sl = {}
    for a in ("ref", "farm", "body", "coevo_classic", "coevo", "brain"):
        sl[a] = {}
        for h in ("C20", "C10", "C30"):
            rs = list(by.get((a, h), {}).values())
            if rs:
                sl[a][h] = {t: describe([metric(r, PRIMARY, "transfer", t) for r in rs]) for t in ("C0", "C10", "C20", "C30")}
    out["tables"]["slopes"] = sl
    # --- pilot: ES ↔ NSGA-II
    pz = defaultdict(list)
    for r in pilot:
        pz[(r["arm"], r["env"], r["cfg"]["optimizer"])].append({"seed": r["seed"], "train_best": r["curve"][-1]["best_success"],
                                                                 "home_success": metric(r, "success"), "wall_s": r["wall_s"]})
    out["pilot"] = {"|".join(k): v for k, v in pz.items()}
    return out


# ------------------------------------------------------------ grafikler
def figures(out: dict, main: list[dict], figdir: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    from aether.experiments.civ_plots import effects_figure
    from aether.experiments.plots import SLOTS
    figdir.mkdir(parents=True, exist_ok=True)
    COL = {"brain": SLOTS[0], "body": SLOTS[1], "coevo": SLOTS[2], "coevo_classic": SLOTS[3], "random": SLOTS[6], "ref": SLOTS[4], "farm": SLOTS[5]}
    LAB = {"brain": "yalnız beyin (NN)", "body": "yalnız gövde (klasik)", "coevo": "birlikte (NN)", "coevo_classic": "birlikte (klasik)",
           "random": "rastgele arama", "ref": "referans", "farm": "tarım benzeri"}
    by = index(main)
    # 1) kol × ortam geçerli başarı
    fig, ax = plt.subplots(figsize=(9, 4.2))
    arms = ("ref", "farm", "random", "brain", "coevo", "body", "coevo_classic")
    w = 0.11
    for i, a in enumerate(arms):
        ys, lo, hi = [], [], []
        for e in MAIN_ENVS:
            d = describe([metric(r, PRIMARY) for r in by.get((a, e), {}).values()])
            ys.append(d["mean"])
            lo.append(d["mean"] - d["ci95_lo"] if np.isfinite(d["ci95_lo"]) else 0)
            hi.append(d["ci95_hi"] - d["mean"] if np.isfinite(d["ci95_hi"]) else 0)
        x = np.arange(len(MAIN_ENVS)) + (i - len(arms) / 2) * w
        ax.bar(x, ys, w, color=COL[a], label=LAB[a], yerr=[lo, hi], capsize=2, error_kw={"lw": 0.8})
    ax.set_xticks(range(len(MAIN_ENVS)), ["A düz", "B engebeli", "C 20°", "D koridor"])
    ax.set_ylabel("geçerli başarı (ayrık parkurlar)")
    ax.set_ylim(0, 1.05)
    ax.set_title("Deney A — kol × ortam (ortalama, %95 GA; koşu = birim)", loc="left")
    ax.legend(fontsize=7.5, ncol=4, loc="lower center", bbox_to_anchor=(0.5, -0.36))
    fig.tight_layout()
    fig.savefig(figdir / "A_success.png", dpi=150)
    plt.close(fig)
    # 2) öğrenme eğrileri
    fig, axs = plt.subplots(1, 4, figsize=(12, 3.2), sharey=True)
    for ax, e in zip(axs, MAIN_ENVS):
        for a in ("brain", "body", "coevo", "coevo_classic", "random"):
            rs = list(by.get((a, e), {}).values())
            if not rs:
                continue
            grid = np.linspace(0, rs[0]["cfg"]["budget"], 41)
            M = np.array([np.interp(grid, [c["used"] for c in r["curve"]], [c["best_success"] for c in r["curve"]]) for r in rs])
            ax.plot(grid, M.mean(0), color=COL[a], label=LAB[a])
        ax.set_title(e, loc="left")
        ax.set_xlabel("bölüm (bütçe)")
    axs[0].set_ylabel("en iyi eğitim başarısı (0–3)")
    axs[-1].legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(figdir / "learning_curves.png", dpi=150)
    plt.close(fig)
    # 3) aktarım ısı haritası (body)
    T = out["tables"]["transfer"]["body"]
    cols = ("A", "B", "C0", "C10", "C20", "C30", "D")
    M = np.array([[T[h][t]["mean"] for t in cols] for h in MAIN_ENVS])
    fig, ax = plt.subplots(figsize=(7, 3.4))
    im = ax.imshow(M, vmin=0, vmax=1, cmap="viridis")
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            ax.text(j, i, f"{M[i, j]:.2f}", ha="center", va="center", color="white" if M[i, j] < 0.6 else "black", fontsize=8)
    ax.set_xticks(range(len(cols)), cols)
    ax.set_yticks(range(len(MAIN_ENVS)), [f"evrildiği: {h}" for h in MAIN_ENVS])
    ax.set_title("Deney C — yalnız gövde tasarımlarının aktarımı (geçerli başarı)", loc="left", fontsize=10)
    fig.colorbar(im, ax=ax, fraction=0.03)
    fig.tight_layout()
    fig.savefig(figdir / "C_transfer.png", dpi=150)
    plt.close(fig)
    # 4) morfoloji
    keys = ("wheel_diameter", "outer_width", "specific_torque", "wb_over_track", "battery_wh", "sensor_fov")
    names = ("tekerlek çapı (m)", "dış genişlik (m)", "özgül tork", "dingil/iz", "batarya (Wh)", "görüş açısı (°)")
    mt = morph_table(by, ("body", "coevo_classic"))
    fig, axs = plt.subplots(1, len(keys), figsize=(14, 3.0))
    for ax, k, nm in zip(axs, keys, names):
        data = [[row[k] for row in mt[e]] for e in MAIN_ENVS]
        for i, dvals in enumerate(data):
            ax.scatter(np.full(len(dvals), i) + np.random.default_rng(i).uniform(-0.12, 0.12, len(dvals)), dvals, s=12, color=SLOTS[i])
            if dvals:
                ax.plot([i - 0.25, i + 0.25], [np.mean(dvals)] * 2, color="black", lw=1.5)
        for k2, rv in (("ref", SLOTS[4]),):
            pass
        ax.set_xticks(range(4), MAIN_ENVS)
        ax.set_title(nm, fontsize=9)
    fig.suptitle("Deney B — seçilen tasarımların morfolojisi (klasik kontrolcülü kollar; çizgi: ortalama)", x=0.01, ha="left", fontsize=10)
    fig.tight_layout()
    fig.savefig(figdir / "B_morphology.png", dpi=150)
    plt.close(fig)
    # 5) Pareto (A, body arşivleri havuzu)
    fig, axs = plt.subplots(1, 4, figsize=(13, 3.2))
    for ax, e in zip(axs, MAIN_ENVS):
        P = np.vstack([archive_points(r) for r in by.get(("body", e), {}).values()] or [np.zeros((0, 4))])
        if len(P):
            ax.scatter(P[:, 0], 10 ** P[:, 1], s=3, color=SLOTS[6], alpha=0.4, label="3/3 başarılı adaylar")
            nd = pareto_indices(P[:, :2])
            o = nd[np.argsort(P[nd, 0])]
            ax.plot(P[o, 0], 10 ** P[o, 1], "o-", color=SLOTS[1], ms=3, label="Pareto cephesi")
        ax.set_yscale("log")
        ax.set_title(e, loc="left")
        ax.set_xlabel("süre / t_max")
    axs[0].set_ylabel("J/m (eğitim)")
    axs[0].legend(fontsize=7)
    fig.suptitle("Deney E — süre ↔ enerji ödünleşimi (yalnız gövde, bütün koşular)", x=0.01, ha="left", fontsize=10)
    fig.tight_layout()
    fig.savefig(figdir / "E_pareto.png", dpi=150)
    plt.close(fig)
    # 6) eğim
    sl = out["tables"]["slopes"]
    fig, ax = plt.subplots(figsize=(7, 3.6))
    for a in ("ref", "farm", "body", "coevo_classic", "coevo", "brain"):
        if "C20" in sl.get(a, {}):
            ys = [sl[a]["C20"][t]["mean"] for t in ("C0", "C10", "C20", "C30")]
            ax.plot([0, 10, 20, 30], ys, "o-", color=COL[a], label=LAB[a] + ("" if a in ("ref", "farm") else " (C20'de evrildi)"))
    ax.set_xlabel("eğim (°)")
    ax.set_ylabel("geçerli başarı")
    ax.set_ylim(0, 1.05)
    ax.set_title("Eğim taraması 0–30°", loc="left")
    ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(figdir / "slopes.png", dpi=150)
    plt.close(fig)
    # 7) karar kuralları (standart etki: ortalama / sd)
    rows = []
    for r in out["rules"]:
        if r["primary"] and np.isfinite(r.get("mean", np.nan)):
            sd = r.get("sd", np.nan)
            if not np.isfinite(sd) or sd == 0:
                se = (r["ci95_hi"] - r["ci95_lo"]) / 3.92 if np.isfinite(r.get("ci95_hi", np.nan)) else np.nan
                sd = se * math.sqrt(max(r.get("n", r.get("n_x", 2)), 2)) if np.isfinite(se) else np.nan
            if np.isfinite(sd) and sd > 0:
                rows.append((r["rule"][:58], {"mean": r["mean"] / sd, "ci95_lo": r["ci95_lo"] / sd, "ci95_hi": r["ci95_hi"] / sd}))
    if rows:
        effects_figure(rows, "Birincil kurallar — standart etki (ortalama/sd, %95 GA)", "standart etki", figdir / "rules.png")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--main", default="results/v0.5/main")
    ap.add_argument("--slopes", default="results/v0.5/slopes")
    ap.add_argument("--pilot", default="results/v0.5/pilot")
    ap.add_argument("--out", default="results/v0.5/analysis.json")
    ap.add_argument("--figdir", default="results/v0.5/figures")
    a = ap.parse_args(argv)
    main_runs, slope_runs, pilot = load(Path(a.main)), load(Path(a.slopes)), load(Path(a.pilot))
    out = analyze(main_runs, slope_runs, pilot)
    Path(a.out).write_text(json.dumps(out, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)))
    figures(out, main_runs + slope_runs, Path(a.figdir))
    for r in out["rules"]:
        if r["primary"] or r["rule"].startswith(("A1-", "A3-")):
            print(f"{'*' if r['primary'] else ' '} {r['rule'][:62]:62s} {r.get('mean', math.nan):+.3f} "
                  f"[{r.get('ci95_lo', math.nan):+.3f}, {r.get('ci95_hi', math.nan):+.3f}] n={r.get('n', r.get('n_x'))} → {r['decision']}")
    print("A5 bütçe:", out["A5_budget"], " B4:", out["B4_energy_distance"])


if __name__ == "__main__":
    main()
