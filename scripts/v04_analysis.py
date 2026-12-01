"""V0.4 analizi: ön kayıtlı karar kuralları (V0.4_TEKNIK_KARAR §5) + tablolar + grafikler.

Karar kuralları burada KOD olarak yazılıdır. Ana koşulardan ÖNCE yazıldı; sonuçlar görülünce değiştirilmez.
Sonradan eklenen her şey "posthoc" anahtarı altında ve raporda "sonradan" etiketiyle.

    .venv/bin/python scripts/v04_analysis.py
"""

import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

from aether.evolution_stats import wilson_interval  # noqa: E402
from aether.experiments import civ_plots as P  # noqa: E402
from aether.experiments.stats import describe  # noqa: E402

NAN = float("nan")


def load_runs(path: Path) -> dict:
    out: dict = {}
    if not path.exists():
        return out
    for r in csv.DictReader(path.open()):
        m = {}
        for k, v in r.items():
            if k in ("condition", "seed"):
                continue
            try:
                m[k] = float(v)
            except (TypeError, ValueError):
                m[k] = NAN
        out.setdefault(r["condition"], {})[int(r["seed"])] = m
    return out


def vals(R, c, k):
    return np.array([R[c][s].get(k, NAN) for s in sorted(R[c])], dtype=float)


def paired(R, a, b, k, ka=None):
    """a.k − b.k (aynı seed)."""
    seeds = sorted(set(R.get(a, {})) & set(R.get(b, {})))
    d = np.array([R[a][s].get(ka or k, NAN) - R[b][s].get(k, NAN) for s in seeds], float)
    return _dz(describe(d))


def one(R, c, k, sign=1.0):
    return _dz(describe(sign * vals(R, c, k)))


def _dz(d):
    d["d_z"] = d["mean"] / d["sd"] if d.get("sd") and np.isfinite(d["sd"]) and d["sd"] > 0 else NAN
    return d


def direction(d, predicted: str) -> str:
    """predicted 'pos' | 'neg'. GA öngörülen yönde 0'ı dışlıyorsa destekleniyor."""
    lo, hi = d.get("ci95_lo", NAN), d.get("ci95_hi", NAN)
    if not np.isfinite(lo):
        return "test edilemedi"
    if predicted == "pos":
        return "destekleniyor" if lo > 0 else ("ters yönde anlamlı" if hi < 0 else "sonuçsuz")
    return "destekleniyor" if hi < 0 else ("ters yönde anlamlı" if lo > 0 else "sonuçsuz")


def contains_zero(d) -> str:
    lo, hi = d.get("ci95_lo", NAN), d.get("ci95_hi", NAN)
    if not np.isfinite(lo):
        return "test edilemedi"
    return "0'ı içeriyor" if lo <= 0 <= hi else ("> 0" if lo > 0 else "< 0")


def extinction(R, c):
    e = vals(R, c, "extinct")
    k, n = int(np.nansum(e)), int(np.isfinite(e).sum())
    p, lo, hi = wilson_interval(k, n)
    return {"k": k, "n": n, "p": p, "lo": lo, "hi": hi}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--main", type=Path, default=ROOT / "results/v0.4/main")
    ap.add_argument("--out", type=Path, default=ROOT / "results/v0.4")
    a = ap.parse_args()
    R = load_runs(a.main / "runs.csv")
    S = load_runs(ROOT / "results/v0.4/S/runs.csv")
    figs = a.out / "figures"
    figs.mkdir(parents=True, exist_ok=True)
    out: dict = {"source": str(a.main), "conditions": {}, "rules": {}, "posthoc": {}}

    keys = ["extinct", "pop_mean_late", "rmst_600", "births", "max_gen", "mean_gen_end", "waste_late", "food_rate_early",
            "food_rate_late", "d_ri", "diversity_end", "births_per_1000_food", "useful_per_food", "aging_deaths",
            "starvation_deaths", "spi_founder", "spi_end", "d_spi", "price_spi", "share_rate_early", "share_rate_late",
            "siglevel_end", "signal_mean_late", "signal_cost_rate_late", "I_food_bits_early", "I_food_bits",
            "I_energy_bits_early", "I_energy_bits", "H_signal_bits", "share_reciprocity_late", "share_reciprocity_null",
            "share_reciprocity_excess", "share_reciprocated_frac", "share_closekin_frac", "share_closekin_null",
            "share_closekin_excess", "share_gdist", "share_gdist_null", "exploit_frac_received", "giving_gini",
            "contact_modularity", "contact_modularity_null", "contact_density", "rho_give_rate_offspring_rate",
            "rho_recv_rate_offspring_rate", "hidden_norm_late", "mean_speed_late", "wall_s", "ledger_error"]
    for c in R:
        out["conditions"][c] = {k: describe(vals(R, c, k)) for k in keys}
        out["conditions"][c]["extinction"] = extinction(R, c)
    # fork özetleri: bozulmamış − kol (pozitif = o yetenek beslenmeye katkı veriyor)
    fk = {}
    for c in R:
        for arm in ("scrambled", "comm_off", "memory_shuffle", "memory_reset", "share_off"):
            key = f"fork_{arm}_food_per_ind_s_diff"
            if key in next(iter(R[c].values())) and np.isfinite(vals(R, c, key)).any():
                d = one(R, c, key, sign=-1.0)
                base = describe(vals(R, c, "fork_intact_food_per_ind_s"))
                d["relative"] = d["mean"] / base["mean"] if base["mean"] else NAN
                fk[f"{c}:{arm}"] = d
    out["forks_intact_minus_arm_food_rate"] = fk

    V = out["rules"]
    have = lambda *cs: all(c in R for c in cs)  # noqa: E731
    if have("AG-K60-acik", "AG-K60-kapali"):
        d = paired(R, "AG-K60-acik", "AG-K60-kapali", "max_gen")
        V["AG1"] = {"diff": d, "result": direction(d, "pos"), "predicted": "pos",
                    "births_diff": paired(R, "AG-K60-acik", "AG-K60-kapali", "births"),
                    "d_ri_diff": paired(R, "AG-K60-acik", "AG-K60-kapali", "d_ri")}
    if have("AG-Av-acik", "AG-Av-kapali"):
        d = paired(R, "AG-Av-acik", "AG-Av-kapali", "d_ri")
        V["AG2"] = {"diff": d, "result": "duyarsız" if contains_zero(d) == "0'ı içeriyor" else f"duyarlı ({contains_zero(d)})",
                    "waste_late_diff": paired(R, "AG-Av-acik", "AG-Av-kapali", "waste_late"),
                    "pop_diff": paired(R, "AG-Av-acik", "AG-Av-kapali", "pop_mean_late"),
                    "rmst_diff": paired(R, "AG-Av-acik", "AG-Av-kapali", "rmst_600")}
    if have("FULL", "SCRAMBLED"):
        d = paired(R, "FULL", "SCRAMBLED", "rmst_600")
        V["A1"] = {"diff": d, "result": direction(d, "pos"), "predicted": "0'ı içerir",
                   "prediction_held": contains_zero(d) == "0'ı içeriyor",
                   "pop_diff": paired(R, "FULL", "SCRAMBLED", "pop_mean_late"),
                   "food_diff": paired(R, "FULL", "SCRAMBLED", "food_rate_late"),
                   "full_minus_commoff_rmst": paired(R, "FULL", "COMM-OFF", "rmst_600") if have("COMM-OFF") else None}
    if have("FULL"):
        d = one(R, "FULL", "fork_scrambled_food_per_ind_s_diff", sign=-1.0)
        V["A2"] = {"diff": d, "result": direction(d, "pos"), "predicted": "0'ı içerir",
                   "prediction_held": contains_zero(d) == "0'ı içeriyor",
                   "comm_off_fork": one(R, "FULL", "fork_comm_off_food_per_ind_s_diff", sign=-1.0),
                   "I_food_late": describe(vals(R, "FULL", "I_food_bits"))}
    if have("FULL", "NONE"):
        dI = lambda c: vals(R, c, "I_food_bits") - vals(R, c, "I_food_bits_early")  # noqa: E731
        d = _dz(describe(dI("FULL") - dI("NONE")))
        V["A2p"] = {"diff": d, "result": direction(d, "pos"), "dI_FULL": describe(dI("FULL")), "dI_NONE": describe(dI("NONE"))}
    if have("SIGNALER"):
        d = one(R, "SIGNALER", "fork_scrambled_food_per_ind_s_diff", sign=-1.0)
        V["AK"] = {"diff": d, "result": direction(d, "pos"),
                   "comm_off_fork": one(R, "SIGNALER", "fork_comm_off_food_per_ind_s_diff", sign=-1.0),
                   "vs_deaf_pop": paired(R, "SIGNALER", "SIGNALER-DEAF", "pop_mean_late") if have("SIGNALER-DEAF") else None,
                   "vs_deaf_rmst": paired(R, "SIGNALER", "SIGNALER-DEAF", "rmst_600") if have("SIGNALER-DEAF") else None,
                   "vs_deaf_food": paired(R, "SIGNALER", "SIGNALER-DEAF", "food_rate_late") if have("SIGNALER-DEAF") else None}
    if have("B-RNN"):
        d = one(R, "B-RNN", "fork_memory_shuffle_food_per_ind_s_diff", sign=-1.0)
        V["B1"] = {"diff": d, "result": direction(d, "pos"), "predicted": "pos",
                   "reset_fork": one(R, "B-RNN", "fork_memory_reset_food_per_ind_s_diff", sign=-1.0)}
    if have("B-RNN", "B-FF12"):
        d = paired(R, "B-RNN", "B-FF12", "food_rate_late")
        V["B2"] = {"diff": d, "result": direction(d, "pos"), "predicted": "pos",
                   "rnn_minus_ff8": paired(R, "B-RNN", "B-FF", "food_rate_late") if have("B-FF") else None,
                   "ff12_minus_ff8": paired(R, "B-FF12", "B-FF", "food_rate_late") if have("B-FF") else None,
                   "rnn_minus_ff12_rmst": paired(R, "B-RNN", "B-FF12", "rmst_600"),
                   "rnn_minus_ff12_pop": paired(R, "B-RNN", "B-FF12", "pop_mean_late")}
    if have("FULL", "SHARE-OFF"):
        d = paired(R, "FULL", "SHARE-OFF", "d_spi")
        V["C1"] = {"diff": d, "result": direction(d, "neg"), "predicted": "neg",
                   "d_spi_FULL": describe(vals(R, "FULL", "d_spi")), "d_spi_SHAREOFF": describe(vals(R, "SHARE-OFF", "d_spi")),
                   "price_spi_FULL": describe(vals(R, "FULL", "price_spi")),
                   "share_rate_early_late": {"early": describe(vals(R, "FULL", "share_rate_early")),
                                             "late": describe(vals(R, "FULL", "share_rate_late")),
                                             "late_minus_early": _dz(describe(vals(R, "FULL", "share_rate_late") - vals(R, "FULL", "share_rate_early")))}}
        V["C2"] = {"diff": paired(R, "FULL", "SHARE-OFF", "pop_mean_late"),
                   "rmst": paired(R, "FULL", "SHARE-OFF", "rmst_600"),
                   "births": paired(R, "FULL", "SHARE-OFF", "births")}
        V["C2"]["result"] = contains_zero(V["C2"]["diff"])
    if have("ETA-50", "FULL"):
        d = paired(R, "ETA-50", "FULL", "d_spi")
        V["C3"] = {"diff": d, "result": direction(d, "neg"), "share_rate_diff": paired(R, "ETA-50", "FULL", "share_rate_late")}
    if have("FULL"):
        d = one(R, "FULL", "rho_give_rate_offspring_rate")
        V["C4"] = {"diff": d, "result": direction(d, "pos"), "recv": one(R, "FULL", "rho_recv_rate_offspring_rate"),
                   "raw_rho_give": one(R, "FULL", "rho_give_offspring")}
    if have("RANDOM-BIRTH", "FULL"):
        d = paired(R, "RANDOM-BIRTH", "FULL", "d_spi")
        V["D1"] = {"diff": d, "result": direction(d, "neg"), "predicted": "neg",
                   "share_rate_diff": paired(R, "RANDOM-BIRTH", "FULL", "share_rate_late"),
                   "closekin_frac": {c: describe(vals(R, c, "share_closekin_frac")) for c in ("FULL", "RANDOM-BIRTH")}}
    if have("FULL"):
        d = one(R, "FULL", "share_closekin_excess")
        V["D2"] = {"diff": d, "result": direction(d, "pos"),
                   "gdist_minus_null": _dz(describe(vals(R, "FULL", "share_gdist") - vals(R, "FULL", "share_gdist_null"))),
                   "reciprocity_excess": one(R, "FULL", "share_reciprocity_excess")}
    inv = ROOT / "results/v0.4/E/invasion.json"
    if inv.exists():
        J = json.loads(inv.read_text())
        ok = [r for r in J["runs"] if r.get("arms")]
        d = _dz(describe([r["arms"]["cheater"]["final_frac"] - r["arms"]["marker"]["final_frac"] for r in ok]))
        V["E1"] = {"diff": d, "result": direction(d, "pos"), "predicted": "pos", "n_runs": len(ok),
                   "share_per_s": {arm: describe([r["arms"][arm]["share_per_s"] for r in ok]) for arm in ("marker", "cheater")},
                   "share_per_s_diff": _dz(describe([r["arms"]["cheater"]["share_per_s"] - r["arms"]["marker"]["share_per_s"] for r in ok])),
                   "pop_end_diff": _dz(describe([r["arms"]["cheater"]["pop_end"] - r["arms"]["marker"]["pop_end"] for r in ok])),
                   "final_frac": {arm: describe([r["arms"][arm]["final_frac"] for r in ok]) for arm in ("marker", "cheater")}}
        P.invasion_figure(ok, figs / "E_invasion.png")
    inv2 = ROOT / "results/v0.4/E_clean/invasion.json"
    if inv2.exists():  # SONRADAN: temiz ölçüt (5 birey + yalnızca müdahaleden sonra doğan yavruları üzerinden torunlar; bedavacı kolunda = bedavacı türü) ve determinizm kontrolü
        J2 = json.loads(inv2.read_text())
        ok2 = [r for r in J2["runs"] if r.get("arms")]
        same = None
        if inv.exists():
            old = {r["seed"]: r for r in json.loads(inv.read_text())["runs"] if r.get("arms")}
            same = all(abs(r["arms"][a]["final_frac"] - old[r["seed"]]["arms"][a]["final_frac"]) < 1e-12
                       for r in ok2 if r["seed"] in old for a in ("marker", "cheater"))
        init = [r["arms"]["marker"]["traj"][0][3] / r["arms"]["marker"]["traj"][0][1] for r in ok2]
        out["posthoc"]["E_new_metric"] = {
            "diff": _dz(describe([r["arms"]["cheater"]["final_frac_new"] - r["arms"]["marker"]["final_frac_new"] for r in ok2])),
            "final": {a: describe([r["arms"][a]["final_frac_new"] for r in ok2]) for a in ("marker", "cheater")},
            "initial": describe(init), "reproduces_preregistered_metric": same,
            "lost": {a: int(sum(r["arms"][a]["final_frac_new"] == 0 for r in ok2)) for a in ("marker", "cheater")},
            "fixed": {a: int(sum(r["arms"][a]["final_frac_new"] > 0.99 for r in ok2)) for a in ("marker", "cheater")}}
        out["posthoc"]["E_new_metric"]["result"] = direction(out["posthoc"]["E_new_metric"]["diff"], "pos")
        P.invasion_figure(ok2, figs / "E_invasion_new.png", idx=3, ylabel="5 birey + müdahale sonrası soyunun payı")
    if have("F-V04", "AG-Av-acik"):
        V["F1"] = {"diff": paired(R, "F-V04", "AG-Av-acik", "pop_mean_late")}
        V["F1"]["result"] = contains_zero(V["F1"]["diff"])
        V["F1"]["secondary"] = {k: paired(R, "F-V04", "AG-Av-acik", k) for k in
                                ("rmst_600", "waste_late", "births", "diversity_end", "births_per_1000_food", "useful_per_food",
                                 "food_rate_late", "max_gen", "mean_speed_late")}
        V["F1"]["extinction"] = {c: extinction(R, c) for c in ("F-V04", "AG-Av-acik")}
    if have("FULL", "NONE"):
        d = paired(R, "FULL", "NONE", "contact_modularity")
        V["Q"] = {"diff": d, "result": contains_zero(d),
                  "Q_vs_shuffled": {c: _dz(describe(vals(R, c, "contact_modularity") - vals(R, c, "contact_modularity_null")))
                                    for c in ("FULL", "NONE")}}
    # keşif S
    if S:
        out["scenarios_exploratory"] = {c: {k: describe(vals(S, c, k)) for k in
                                            ("pop_mean_late", "rmst_600", "d_spi", "share_rate_late", "I_food_bits",
                                             "signal_mean_late", "contact_modularity", "share_reciprocity_excess",
                                             "food_rate_late", "fork_comm_off_food_per_ind_s_diff",
                                             "fork_share_off_food_per_ind_s_diff")} for c in S}
    ev = ROOT / "results/v0.4/E_validation/result.json"
    if ev.exists():
        E = json.loads(ev.read_text())
        shares = {}
        for name in ("factorial_speed_matched", "factorial_cost_matched"):
            f = E[name]["rmst_s"]
            sp, rs, res = f["speed_effect"]["mean"], f["restraint_effect"]["mean"], f["neural_minus_slow_logic"]["mean"]
            tot = sp + rs + res
            shares[name] = {"speed": sp / tot, "restraint": rs / tot, "residual": res / tot, "total": tot}
        out["E_validation"] = {"k_v": E["k_v"], "k_cost": E["k_cost"], "shares": shares,
                               "restraint_minus_speed": {n: E[n]["rmst_s"]["restraint_minus_speed"] for n in
                                                         ("factorial_speed_matched", "factorial_cost_matched")}}

    (a.out / "analysis.json").write_text(json.dumps(out, indent=1, ensure_ascii=False, default=float))

    # ------------------------------------------------------------ grafikler
    zp = a.main / "series.npz"
    if zp.exists():
        z = np.load(zp)
        P.series_figure(z, ["FULL", "SHARE-OFF", "ETA-50", "RANDOM-BIRTH", "SCRAMBLED", "F-V04"], "spi_mean",
                        "Paylaşma eğilimi SPI (genotip yoklaması)", "SPI", figs / "spi_time.png")
        P.series_figure(z, ["FULL", "ETA-50", "RANDOM-BIRTH", "SCRAMBLED", "COMM-OFF", "F-V04"], "share_sent",
                        "Paylaşım hızı (E / birey·s, 2 dk hareketli ortalama)", "E / birey·s", figs / "share_rate_time.png",
                        rate=True, smooth_k=12)
        P.series_figure(z, ["FULL", "COMM-OFF", "SCRAMBLED", "SHARE-OFF", "NONE", "F-V04", "AG-Av-acik"], "pop",
                        "Popülasyon", "yaşayan canlı", figs / "pop_main.png")
        P.series_figure(z, ["AG-K60-kapali", "AG-K60-acik"], "births", "Bağlayıcı kapasite (60, λ = 5): toplam doğum",
                        "doğum (birikimli)", figs / "aging_births.png")
        P.series_figure(z, ["FULL", "SCRAMBLED", "COMM-OFF", "NONE", "F-V04"], "signal_mean", "Ortalama sinyal genliği",
                        "genlik", figs / "signal_time.png")
        P.series_figure(z, ["B-FF", "B-RNN", "B-FF12"], "eats" if "B-FF__eats" in z.files else "births",
                        "Hafıza (hareketli yamalar): toplam doğum", "doğum (birikimli)", figs / "memory_births.png")
    rows = [(f"{k.split(':')[0]} · {k.split(':')[1]}", d) for k, d in fk.items()]
    if rows:
        P.effects_figure(rows, "Fork müdahaleleri: bozulmamış − müdahaleli beslenme hızı",
                         "besin / birey·s farkı", figs / "forks.png")
    rule_rows = []
    for code in ("AG1", "A1", "A2", "A2p", "AK", "B1", "B2", "C1", "C3", "C4", "D1", "D2", "E1", "F1"):
        d = V.get(code, {}).get("diff")
        if d and d.get("sd") and np.isfinite(d["sd"]) and d["sd"] > 0:  # standartlaştırılmış: fark / ss (d_z)
            rule_rows.append((code, {"mean": d["mean"] / d["sd"], "ci95_lo": d["ci95_lo"] / d["sd"],
                                     "ci95_hi": d["ci95_hi"] / d["sd"]}))
    if rule_rows:
        P.effects_figure(rule_rows, "Ön kayıtlı kurallar: etki büyüklüğü d_z ve %95 GA",
                         "d_z = ortalama fark / ss (yeşil: GA 0'ı dışlıyor)", figs / "rules.png")
    for k, v in V.items():
        print(f"{k:4s}: {v.get('result')}   {v['diff']['mean']:+.4g} [{v['diff']['ci95_lo']:+.4g}, {v['diff']['ci95_hi']:+.4g}] n={v['diff']['n']}")
    print(f"[analiz] → {a.out / 'analysis.json'} ve {figs}")


if __name__ == "__main__":
    main()
