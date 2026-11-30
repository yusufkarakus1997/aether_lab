"""V0.3 analizi: ön kayıtlı kararlar (V0.3_TEKNIK_KARAR §5) + tablolar + grafikler.

Karar kuralları burada KOD olarak yazılıdır; sonuçlar görülünce değiştirilmez.

    .venv/bin/python scripts/v03_analysis.py [--main results/v0.3/main]
"""

import argparse
import csv
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

from aether.evolution_stats import wilson_interval  # noqa: E402
from aether.experiments import evo_plots as P  # noqa: E402
from aether.experiments.stats import describe  # noqa: E402

LN30 = math.log(30)


def load_runs(path: Path) -> dict[str, dict[int, dict]]:
    out: dict[str, dict[int, dict]] = {}
    if not (path / "runs.csv").exists():
        return out
    for r in csv.DictReader((path / "runs.csv").open()):
        m = {k: float(v) if v not in ("", "nan") else float("nan") for k, v in r.items() if k not in ("condition", "seed")}
        out.setdefault(r["condition"], {})[int(r["seed"])] = m
    return out


def vals(runs, cond, key):
    return np.array([runs[cond][s][key] for s in sorted(runs[cond])], dtype=float)


def paired(runs, a, b, key):
    seeds = sorted(set(runs[a]) & set(runs[b]))
    d = np.array([runs[a][s][key] - runs[b][s][key] for s in seeds], dtype=float)
    out = describe(d)
    out["d_z"] = out["mean"] / out["sd"] if out.get("sd") and np.isfinite(out["sd"]) and out["sd"] > 0 else float("nan")
    return out


def direction(d: dict, predicted: str) -> str:
    """predicted: 'pos' ya da 'neg'. GA öngörülen yönde 0'ı dışlıyorsa destekleniyor."""
    if not np.isfinite(d.get("ci95_lo", np.nan)):
        return "test edilemedi"
    if predicted == "pos":
        return "destekleniyor" if d["ci95_lo"] > 0 else ("ters yönde anlamlı" if d["ci95_hi"] < 0 else "desteklenmiyor")
    return "destekleniyor" if d["ci95_hi"] < 0 else ("ters yönde anlamlı" if d["ci95_lo"] > 0 else "desteklenmiyor")


def extinction(runs, cond):
    e = vals(runs, cond, "extinct")
    k, n = int(np.nansum(e)), int(np.isfinite(e).sum())
    p, lo, hi = wilson_interval(k, n)
    return {"k": k, "n": n, "p": p, "lo": lo, "hi": hi}


def neutral_ri_curves(max_gen: int = 60, n_lineages: int = 4000, seed: int = 123) -> dict[tuple[float, float], np.ndarray]:
    """SONRADAN EKLENEN ANALİZ (önceden kayıtlı değil): seçilimsiz, yalnızca mutasyonla beklenen RI(g).

    s2 genomundan başlayan n_lineages bağımsız soy hattı her nesilde aynı Bernoulli/Gauss
    mutasyonuyla kopyalanır; RI her nesilde ortalanır. Popülasyonda gözlenen RI bunun altındaysa
    düşük RI'yı (bencil beslenmeyi) kayıran seçilim, üstündeyse kısıtlamayı koruyan seçilim vardır.
    """
    from aether.config import SimConfig
    from aether.evolution_stats import restraint_index
    from aether.experiments.evo_batch import S2
    from aether.genome import FounderSpec, GenomeLayout, founder_genomes, mutate

    lay, cfg = GenomeLayout(), SimConfig()
    g0 = founder_genomes((FounderSpec("neural", 1, S2),), lay, np.random.default_rng(0))[0].values
    out = {}
    for p, s in ((0.05, 0.02), (0.1, 0.05), (0.2, 0.15)):
        rng = np.random.default_rng(seed)
        G = np.tile(g0[: lay.n_brain], (n_lineages, 1))
        curve = np.empty(max_gen + 1)
        for g in range(max_gen + 1):
            curve[g] = restraint_index(G, lay, cfg).mean()
            G, _ = mutate(G, p, s, rng)
        out[(p, s)] = curve
    return out


MUT = {"A-v": (0.1, 0.05), "C-dusuk": (0.1, 0.05), "C-yuksek": (0.1, 0.05), "D-dusuk": (0.05, 0.02),
       "D-yuksek": (0.2, 0.15)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--main", type=Path, default=ROOT / "results/v0.3/main")
    ap.add_argument("--out", type=Path, default=ROOT / "results/v0.3")
    a = ap.parse_args()
    runs = load_runs(a.main)
    cap = load_runs(ROOT / "results/v0.3/capacity")
    pat = load_runs(ROOT / "results/v0.3/patches")
    trt = load_runs(ROOT / "results/v0.3/traits")
    figs = a.out / "figures"
    figs.mkdir(parents=True, exist_ok=True)
    R: dict = {"source": str(a.main), "conditions": {}, "verdicts": {}}

    keys = ["extinct", "final_pop", "pop_mean_late", "births", "birth_rate", "death_rate", "waste_early", "waste_late",
            "eat75_early", "eat75_late", "ri_end", "d_ri", "er_end", "diversity_end", "eff_lineages_end", "n_lineages_end",
            "offspring_mean", "offspring_gini", "rmst_600", "rho_life_offspring", "price_ri", "useful_per_food",
            "births_per_1000_food", "max_gen", "mean_speed_late", "movement_per_ind_s", "share_instinct", "share_logic",
            "share_neural", "theta_end", "cap_blocked", "pop_max", "wall_s", "ledger_error", "top_lineage_share_end",
            "waste_total", "useful_total", "extinction_time", "eff_lineages_end", "mean_gen_end"]
    for c in runs:
        R["conditions"][c] = {k: describe(vals(runs, c, k)) for k in keys}
        R["conditions"][c]["extinction"] = extinction(runs, c)

    V = R["verdicts"]
    # ---------------------------------------------------------------- H1
    if "A-v" in runs:
        dri = describe(vals(runs, "A-v", "d_ri"))
        dw = describe(vals(runs, "A-v", "waste_late") - vals(runs, "A-v", "waste_early"))
        de = describe(vals(runs, "A-v", "eat75_late") - vals(runs, "A-v", "eat75_early"))
        if dri["ci95_hi"] < 0 and dw["ci95_lo"] > 0:
            v = "Bencil beslenme baskın hale geldi"
        elif dri["ci95_lo"] > -0.1 and dw["ci95_lo"] <= 0:
            v = "Kısıtlama korundu"
        else:
            v = "Karışık / sonuçsuz"
        V["H1"] = {"verdict": v, "d_ri": dri, "d_waste_late_minus_early": dw, "d_eat75_late_minus_early": de,
                   "price_ri": describe(vals(runs, "A-v", "price_ri")),
                   "ri_component": "düştü" if dri["ci95_hi"] < 0 else ("korundu" if dri["ci95_lo"] > -0.1 else "belirsiz"),
                   "waste_component": "arttı" if dw["ci95_lo"] > 0 else ("azaldı" if dw["ci95_hi"] < 0 else "değişmedi")}
    # ------------------------------------- sonradan: seçilim mi, mutasyonla aşınma mı?
    neutral = neutral_ri_curves()
    R["neutral_ri_posthoc"] = {"note": "Önceden kayıtlı değil. RI_son − RI_nötr(ortalama nesil derinliği): "
                                       "< 0 bencilliği kayıran seçilim, > 0 kısıtlamayı koruyan seçilim.",
                               "curves": {f"p={p} σ={s}": c.tolist() for (p, s), c in neutral.items()}}
    for c, ps in MUT.items():
        if c not in runs:
            continue
        g = vals(runs, c, "mean_gen_end")
        ri = vals(runs, c, "ri_end")
        curve = neutral[ps]
        expected = np.interp(g, np.arange(curve.size), curve)
        R["neutral_ri_posthoc"][c] = {"ri_end": describe(ri), "ri_neutral_expected": describe(expected),
                                      "excess": describe(ri - expected), "mean_gen_end": describe(g),
                                      "d_ri_observed": describe(vals(runs, c, "d_ri")),
                                      "d_ri_neutral": describe(expected - curve[0])}
    # ------------- Deney A (betimsel, eşleştirilmiş): rastgele kurucular − V0.2 (s2) kurucuları
    if {"A-r", "A-v"} <= set(runs):
        ak = ("pop_mean_late", "rmst_600", "births", "waste_early", "waste_late", "eat75_late", "ri_end", "d_ri",
              "mean_speed_late", "movement_per_ind_s", "diversity_end", "max_gen", "births_per_1000_food", "extinct")
        R["A"] = {"A-r−A-v": {k: paired(runs, "A-r", "A-v", k) for k in ak},
                  "extinction": {c: extinction(runs, c) for c in ("A-r", "A-v")},
                  "A-r_waste_late_minus_early": describe(vals(runs, "A-r", "waste_late") - vals(runs, "A-r", "waste_early"))}
    # ------------- ikincil: evrim (A-v) − evrimsiz kontrol (D-0, mutasyon yok), aynı seed'ler
    if {"A-v", "D-0"} <= set(runs):
        sk = ("pop_mean_late", "rmst_600", "birth_rate", "death_rate", "waste_late", "eat75_late", "mean_speed_late",
              "movement_per_ind_s", "useful_per_food", "births_per_1000_food", "offspring_gini", "max_gen", "births")
        R["evolution_vs_none"] = {k: paired(runs, "A-v", "D-0", k) for k in sk}
    # ------------- sonradan: hız farkı evrimsel mi, plastik mi? (ilk 10 dk'da fark var mıydı?)
    zs = np.load(a.main / "series.npz") if (a.main / "series.npz").exists() else None
    if zs is not None and "A-v__mean_speed" in zs.files:
        t = np.arange(zs["A-v__pop"].shape[1]) * 10.0
        early, late = (t >= 60) & (t <= 600), t >= 2 * t[-1] / 3

        def win(c, k, m):
            with np.errstate(all="ignore"):
                return np.array([np.nanmean(r[m]) if np.isfinite(r[m]).any() else np.nan for r in zs[f"{c}__{k}"]])

        sp = {"note": "Önceden kayıtlı değil. Erken = 60–600 s (evrim öncesi), geç = son üçte bir."}
        for c in [c for c in ("C-dusuk", "A-v", "C-yuksek", "D-0", "D-dusuk", "D-yuksek", "B") if f"{c}__mean_speed" in zs.files]:
            sp[c] = {"speed_early": describe(win(c, "mean_speed", early)), "speed_late": describe(win(c, "mean_speed", late)),
                     "speed_late_minus_early": describe(win(c, "mean_speed", late) - win(c, "mean_speed", early)),
                     "food_late": describe(win(c, "food", late)), "pop_early": describe(win(c, "pop", early)),
                     "pop_late": describe(win(c, "pop", late)), "energy_late": describe(win(c, "mean_energy", late))}
        if {"C-dusuk", "C-yuksek"} <= set(sp):
            sp["C-dusuk−C-yuksek_early"] = describe(win("C-dusuk", "mean_speed", early) - win("C-yuksek", "mean_speed", early))
            sp["C-dusuk−C-yuksek_late"] = describe(win("C-dusuk", "mean_speed", late) - win("C-yuksek", "mean_speed", late))
        R["speed_plasticity_posthoc"] = sp
    # --------------------------------------------------------------- SQ1
    if {"A-v", "D-0"} <= set(runs):
        d = paired(runs, "A-v", "D-0", "waste_late")
        V["SQ1"] = {"prediction": "israf_son(mutasyonlu) − israf_son(mutasyonsuz) > 0 (seçilim israfı azaltmaz)",
                    "diff": d, "result": direction(d, "pos"),
                    "d_ri_mut_minus_nomut": paired(runs, "A-v", "D-0", "d_ri")}
    # --------------------------------------------------------------- SQ2
    if "A-v" in runs:
        rho = describe(vals(runs, "A-v", "rho_life_offspring"))
        V["SQ2"] = {"prediction": "koşu içi ρ(yaşam süresi, yavru) > 0", "rho": rho, "result": direction(rho, "pos"),
                    "rho_all_conditions": {c: describe(vals(runs, c, "rho_life_offspring")) for c in runs}}
    # --------------------------------------------------------------- SQ3
    if {"C-dusuk", "C-yuksek"} <= set(runs):
        ext_d = paired(runs, "C-dusuk", "C-yuksek", "extinct")
        sp = paired(runs, "C-dusuk", "C-yuksek", "mean_speed_late")
        V["SQ3"] = {"prediction": "yok oluş(düşük) > yok oluş(yüksek); hız(düşük) − hız(yüksek) < 0",
                    "extinction": {c: extinction(runs, c) for c in ("C-dusuk", "A-v", "C-yuksek") if c in runs},
                    "extinction_diff": ext_d, "extinction_result": direction(ext_d, "pos"),
                    "speed_diff": sp, "speed_result": direction(sp, "neg"),
                    "d_ri": {c: describe(vals(runs, c, "d_ri")) for c in ("C-dusuk", "A-v", "C-yuksek") if c in runs}}
    # --------------------------------------------------------------- SQ4
    if {"D-0", "D-dusuk", "A-v", "D-yuksek"} <= set(runs):
        steps = [("D-dusuk", "D-0"), ("A-v", "D-dusuk"), ("D-yuksek", "A-v")]
        diffs = {f"{x}−{y}": paired(runs, x, y, "diversity_end") for x, y in steps}
        mono = all(direction(d, "pos") == "destekleniyor" for d in diffs.values())
        ent = {c: describe(vals(runs, c, "lineage_entropy_end")) if "lineage_entropy_end" in runs[c][next(iter(runs[c]))]
               else describe(np.log(vals(runs, c, "eff_lineages_end"))) for c in runs}
        ent_dec = all(e["ci95_hi"] < LN30 for e in ent.values() if np.isfinite(e["ci95_hi"]))
        V["SQ4"] = {"prediction": "çeşitlilik mutasyonla monoton artar; soy entropisi her koşulda ln 30'un altına düşer",
                    "diversity_steps": diffs, "monotonic_result": "destekleniyor" if mono else "desteklenmiyor",
                    "lineage_entropy_end": ent, "entropy_result": "destekleniyor" if ent_dec else "desteklenmiyor"}
    # --------------------------------------------------------------- SQ5 (E)
    ef = ROOT / "results/v0.3/E/runs.csv"
    if ef.exists():
        rows = list(csv.DictReader(ef.open()))
        get = lambda b, k: np.array([float(r[k]) for r in sorted((r for r in rows if r["brain"] == b), key=lambda r: int(r["seed"]))])
        In, Is, Ln, Ls = (get(n, "rmst_s") for n in ("I-normal", "I-yavaş", "L-normal", "L-yavaş"))
        speed = 0.5 * ((Is - In) + (Ls - Ln))
        restr = 0.5 * ((Ln - In) + (Ls - Is))
        d = describe(speed - restr)
        fact = json.loads((ROOT / "results/v0.3/E/factorial.json").read_text())
        V["SQ5"] = {"prediction": "RMST'de hız ana etkisi > kısıtlama ana etkisi", "speed_minus_restraint": d,
                    "result": direction(d, "pos"), "factorial": fact["factorial"], "k_star": fact["k_star"]}
        summ = json.loads((ROOT / "results/v0.3/E/summary.json").read_text())
        P.factorial_figure(fact["factorial"], summ["brains"], figs / "E_factorial.png")
    # ------------------------------------------------------------------ B
    if "B" in runs:
        sh = {k: describe(vals(runs, "B", f"share_{k}")) for k in ("instinct", "logic", "neural")}
        fix = {k: int(np.nansum(vals(runs, "B", f"share_{k}") == 1.0)) for k in ("instinct", "logic", "neural")}
        th = vals(runs, "B", "theta_end")
        V["B"] = {"prediction": "son pay: neural > logic > instinct; logic sürerse θ > 0,75",
                  "shares_end": sh, "fixations": fix, "n_runs": len(runs["B"]),
                  "theta_end": describe(th), "n_runs_with_logic": int(np.isfinite(th).sum()),
                  "ranking_result": "destekleniyor" if sh["neural"]["mean"] > sh["logic"]["mean"] > sh["instinct"]["mean"] else "desteklenmiyor",
                  "extinction": extinction(runs, "B")}
    # --------------------------------------------------- kapasite, keşif
    if {"K-60", "A-v", "K-240"} <= set(cap):
        R["capacity"] = {f"{x}−A-v": {k: paired(cap, x, "A-v", k) for k in ("pop_mean_late", "pop_max", "d_ri", "waste_late", "births", "max_gen", "diversity_end", "cap_blocked")}
                         for x in ("K-60", "K-240")}
        R["capacity"]["conditions"] = {c: {k: describe(vals(cap, c, k)) for k in ("pop_max", "pop_mean_late", "cap_blocked", "d_ri")} for c in cap}
        R["capacity"]["cap_binding_runs"] = {c: int(np.sum(vals(cap, c, "cap_blocked") > 0)) for c in cap}
    if cap:  # kapasite bağlayıcı değilse yörüngeler aynıdır; toplamlar yalnızca toplama sırasından (dizi boyu) ~1e-16 farklı
        def same(x, y):
            return (math.isnan(x) and math.isnan(y)) or math.isclose(x, y, rel_tol=1e-9, abs_tol=1e-9)

        R.setdefault("capacity", {})["identical_to_A-v"] = {
            c: all(all(same(cap[c][sd][k], cap["A-v"][sd][k]) for k in cap[c][sd] if k != "wall_s") for sd in cap[c])
            for c in cap if c != "A-v"}
    cb = load_runs(ROOT / "results/v0.3/capacity_binding")
    if {"K-60-bol", "C-yuksek"} <= set(cb):
        ck = ("pop_max", "pop_mean_late", "cap_blocked", "births", "birth_rate", "death_rate", "rmst_600", "d_ri", "waste_late",
              "eat75_late", "mean_speed_late", "diversity_end", "max_gen", "offspring_gini", "eff_lineages_end")
        R["capacity_binding_exploratory"] = {
            "conditions": {c: {k: describe(vals(cb, c, k)) for k in ck} for c in cb},
            "K-60-bol−C-yuksek": {k: paired(cb, "K-60-bol", "C-yuksek", k) for k in ck},
            "binding_runs": int(np.sum(vals(cb, "K-60-bol", "cap_blocked") > 0)),
        }
    if {"P-yama", "A-v"} <= set(pat):
        R["patches_exploratory"] = {k: paired(pat, "P-yama", "A-v", k) for k in ("pop_mean_late", "d_ri", "waste_late", "mean_speed_late", "rmst_600", "diversity_end")}

    if {"T-dusuk", "T-orta", "T-yuksek"} <= set(trt):
        tk = ("trait_vision_end", "trait_motor_end", "trait_metabolism_end", "vision_range_end", "accel_limit_end",
              "basal_rate_end", "mean_speed_late", "pop_mean_late", "d_ri", "waste_late", "rmst_600", "max_gen")
        R["traits_exploratory"] = {
            "conditions": {c: {k: describe(vals(trt, c, k)) for k in tk} | {"extinction": extinction(trt, c)} for c in trt},
            "T-dusuk−T-yuksek": {k: paired(trt, "T-dusuk", "T-yuksek", k) for k in tk},
        }

    (a.out / "analysis.json").write_text(json.dumps(R, indent=1, ensure_ascii=False, default=float))

    # ---------------------------------------------------------- grafikler
    z = np.load(a.main / "series.npz") if (a.main / "series.npz").exists() else None
    if z is not None:
        have = lambda cs: [c for c in cs if f"{c}__pop" in z.files]
        P.series_figure(z, have(["A-r", "A-v", "B"]), "pop", "Popülasyon — A ve B", "yaşayan canlı", figs / "pop_AB.png")
        P.series_figure(z, have(["C-dusuk", "A-v", "C-yuksek"]), "pop", "Popülasyon — kaynak kıtlığı (C)", "yaşayan canlı",
                        figs / "pop_C.png", label_map={**P.LABELS, "A-v": "λ = 2,5 (A-v)"})
        P.series_figure(z, have(["A-v", "C-dusuk", "C-yuksek", "D-yuksek"]), "ri_mean", "Kısıtlama indeksi RI — zaman",
                        "RI (yaşayan neural ort.)", figs / "ri_time.png", ref=(0.495, "s2 kurucu 0,495"))
        P.series_figure(z, have(["D-0", "D-dusuk", "A-v", "D-yuksek"]), "diversity", "Genetik çeşitlilik — mutasyon (D)",
                        "RMS genom mesafesi", figs / "diversity_D.png", label_map={**P.LABELS, "A-v": "p=0,1 σ=0,05 (A-v)"})
        P.series_figure(z, have(["A-r", "A-v", "D-0", "D-yuksek", "C-dusuk"]), "lineage_entropy",
                        "Soy entropisi H (kurucu soylar)", "H (nat)", figs / "lineage_entropy.png", ref=(LN30, "ln 30"))
        P.series_figure(z, have(["A-r", "A-v"]), "mean_speed", "Ortalama hız — A", "birim/s", figs / "speed_A.png")
        P.ri_generation_figure(z, have(["A-v", "C-dusuk", "C-yuksek", "D-yuksek"]), figs / "ri_generation.png")
        P.ri_generation_figure(z, have(["D-dusuk", "A-v", "D-yuksek"]), figs / "ri_generation_neutral.png",
                               max_gen=60, neutral={c: neutral[MUT[c]] for c in have(["D-dusuk", "A-v", "D-yuksek"])})
        if "B__pop" in z.files:
            P.strategy_figure(z, figs / "strategy_B.png")
    zt = ROOT / "results/v0.3/traits/series.npz"
    if zt.exists():
        zz = np.load(zt)
        P.trait_figure(zz, [c for c in ("T-dusuk", "T-orta", "T-yuksek") if f"{c}__pop" in zz.files], figs / "traits_T.png")
    if runs:
        summ = {"conditions": {c: R["conditions"][c] for c in runs}}
        conds = [c for c in ["A-r", "A-v", "B", "C-dusuk", "C-yuksek", "D-0", "D-dusuk", "D-yuksek"] if c in runs]
        P.dots_figure(summ, conds, [("pop_mean_late", "Popülasyon (son 1/3)"), ("waste_late", "İsraf % (son 1/3)"),
                                    ("d_ri", "ΔRI"), ("diversity_end", "Genetik çeşitlilik"), ("rmst_600", "RMST₆₀₀ (s)")],
                      "Koşullar — ortalama ve %95 GA (30 bağımsız koşu)", figs / "conditions.png")
    for k, v in V.items():
        res = v.get("verdict") or v.get("result") or v.get("ranking_result")
        if k == "SQ3":
            res = f"yok oluş: {v['extinction_result']} · hız: {v['speed_result']}"
        if k == "SQ4":
            res = f"monotonluk: {v['monotonic_result']} · entropi: {v['entropy_result']}"
        print(f"{k}: {res}")
    print(f"[analiz] → {a.out / 'analysis.json'} ve {figs}")


if __name__ == "__main__":
    main()
