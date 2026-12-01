"""V0.5 SONRADAN (keşif amaçlı) analizler — ön kayıtlı DEĞİL, karar kuralı DEĞİL.

Ana sonuçlar görüldükten sonra yazıldı (V0.5_TEKNIK_KARAR Ek B). Amaç, ön kayıtlı birincil ölçütteki
(geçerli başarı) farkların ne kadarının **güvenlik hız sınırından** (2,5 m/s) geldiğini ayırmak:

    P1  F1 ve A3'ün ham başarıyla karşılıkları
    P2  "hız sınırı hariç geçerli başarı": başarı ∧ hız sınırı dışında ihlal yok
    P3  C1 (uzmanlaşma) ham başarıyla
    P4  aktarımda hız sınırı ihlali: klasik (açık çevrim hız) ↔ sinir ağı kontrolcü
    P5  J/m'nin ortam başına göreli farkı (body − ref) / ref
    P6  arşiv hiperhacmi: değerlendirilen BÜTÜN uygulanabilir adayların baskınlanmayan kümesi. Ön kayıtlı
        ikincil ölçüt "son popülasyonun hiperhacmi" rastgele kolda tanımsız (popülasyon yok → 0); arşiv
        bütün kollarda aynı tanımla hesaplanır

    .venv/bin/python scripts/v05_posthoc.py [--main results/v0.5/main]
Çıktı: results/v0.5/posthoc.json
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from aether.experiments.stats import describe, paired_difference  # noqa: E402
from aether.morpho.optim import HV_REF  # noqa: E402
from aether.morpho.pareto import hypervolume, pareto_indices  # noqa: E402

MAIN_ENVS = ("A", "B", "C20", "D")
SPEED = "hız sınırı"


def load(main: Path):
    by = {}
    for f in sorted((main / "runs").glob("*.json")):
        r = json.loads(f.read_text())
        by.setdefault((r["arm"], r["env"]), {})[r["seed"]] = r
    return by


def home(r, kind: str) -> float:
    """Ev ortamı değerlendirme parkurlarında oran. kind: valid | raw | nospeed."""
    eps = (r.get("eval") or {}).get("home_episodes") or []
    if not eps:
        return 0.0  # seçilen tasarım yok = başarısız (ön kayıtla aynı)
    if kind == "valid":
        ok = [e["valid_success"] for e in eps]
    elif kind == "raw":
        ok = [e["success"] for e in eps]
    else:
        ok = [e["success"] and not [k for k in e["viol_kinds"] if k != SPEED] for e in eps]
    return float(np.mean(ok))


def vs_ref(by, arm, kind, envs=MAIN_ENVS):
    d = []
    for e in envs:
        ref = by[("ref", e)][0]
        d += [home(r, kind) - home(ref, kind) for r in by.get((arm, e), {}).values()]
    return describe(d)


def paired(by, a, b, kind, envs=MAIN_ENVS):
    xa, xb = [], []
    for e in envs:
        for s, r in by.get((a, e), {}).items():
            if s in by.get((b, e), {}):
                xa.append(home(r, kind))
                xb.append(home(by[(b, e)][s], kind))
    return paired_difference(xa, xb)


def transfer(r, tgt, key):
    t = ((r.get("eval") or {}).get("transfer") or {}).get(tgt)
    return math.nan if t is None else float(t[key])


def fmt(d):
    return f"{d['mean']:+.3f} [{d['ci95_lo']:+.3f}, {d['ci95_hi']:+.3f}] n={d['n']}"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--main", default="results/v0.5/main")
    ap.add_argument("--out", default="results/v0.5/posthoc.json")
    a = ap.parse_args(argv)
    by = load(Path(a.main))
    out = {"note": "SONRADAN, keşif amaçlı; ön kayıtlı karar kuralı değil (V0.5_TEKNIK_KARAR Ek B)"}

    # P1/P2: F1 ve A3 üç ölçütle
    p = {}
    for kind in ("valid", "nospeed", "raw"):
        p[f"F1 body − ref [{kind}]"] = vs_ref(by, "body", kind)
        p[f"F1 coevo_classic − ref [{kind}]"] = vs_ref(by, "coevo_classic", kind)
        p[f"A3 body − coevo [{kind}]"] = paired(by, "body", "coevo", kind)
        p[f"A1 coevo − brain [{kind}]"] = paired(by, "coevo", "brain", kind)
        for e in MAIN_ENVS:
            p[f"F1-{e} body − ref [{kind}]"] = vs_ref(by, "body", kind, (e,))
    out["P1_P2"] = p

    # ortam × kol tablosu, üç ölçüt
    tab = {}
    for arm in ("ref", "farm", "brain", "body", "coevo", "coevo_classic", "random"):
        for e in MAIN_ENVS:
            rs = list(by.get((arm, e), {}).values())
            if rs:
                tab[f"{arm}|{e}"] = {k: float(np.mean([home(r, k) for r in rs])) for k in ("valid", "nospeed", "raw")}
    out["table_valid_nospeed_raw"] = tab

    # P3: C1 ham başarıyla (aktarım bloklarından, ön kayıtlı C1 ile aynı yapı)
    c1 = {}
    for key in ("valid_success", "success"):
        S = []
        for h in MAIN_ENVS:
            for r in by.get(("body", h), {}).values():
                hv = transfer(r, h, key)
                oth = [transfer(r, t, key) for t in MAIN_ENVS if t != h]
                S.append(hv - float(np.mean(oth)))
        c1[key] = describe(S)
    out["P3_C1"] = c1

    # P4: aktarımda hız sınırı ihlali olan (koşu, hedef) payı ve ham − geçerli farkı
    p4 = {}
    for arm in ("body", "coevo_classic", "coevo", "brain"):
        n = n_speed = 0
        gap = []
        for h in MAIN_ENVS:
            for r in by.get((arm, h), {}).values():
                for t, blk in ((r.get("eval") or {}).get("transfer") or {}).items():
                    n += 1
                    n_speed += SPEED in (blk.get("viol_kinds") or [])
                    gap.append(blk["success"] - blk["valid_success"])
        p4[arm] = {"pairs": n, "speed_violation_frac": n_speed / max(n, 1), "raw_minus_valid": describe(gap)}
    out["P4_speed_in_transfer"] = p4

    # P5: J/m göreli fark, ortam başına
    p5 = {}
    for arm in ("body", "coevo_classic", "coevo"):
        for e in MAIN_ENVS:
            rj = by[("ref", e)][0]["eval"]["home"]["jpm"]
            p5[f"{arm}|{e}"] = describe([(r["eval"]["home"]["jpm"] - rj) / rj for r in by.get((arm, e), {}).values()
                                         if r.get("eval") and r["eval"]["home"].get("jpm") is not None])
    out["P5_jpm_rel"] = p5

    # P6: arşiv hiperhacmi (bütün kollar aynı tanım), kol başına ve eşleştirilmiş farklar
    def arch_hv(r):
        F = np.array([a["F"] for a in r.get("archive", []) if a["cv"] <= 0 and a["cost"] > 0])
        return hypervolume(F[pareto_indices(F)], HV_REF) if len(F) else 0.0
    hv = {}
    for arm in ("brain", "body", "coevo", "coevo_classic", "random"):
        for e in MAIN_ENVS:
            for s, r in by.get((arm, e), {}).items():
                hv[(arm, e, s)] = arch_hv(r)
    p6 = {arm: describe([v for (a, _, _), v in hv.items() if a == arm]) for arm in ("brain", "body", "coevo", "coevo_classic", "random")}
    for x1, x2 in (("coevo", "brain"), ("body", "coevo"), ("coevo_classic", "body"), ("body", "random"), ("coevo", "random")):
        keys = [(e, s) for (x, e, s) in hv if x == x1 and (x2, e, s) in hv]
        p6[f"{x1} − {x2}"] = paired_difference([hv[(x1, e, s)] for e, s in keys], [hv[(x2, e, s)] for e, s in keys])
    out["P6_archive_hv"] = p6

    print("SONRADAN analiz — karar kuralı değil")
    for k, d in p.items():
        print(f"  {k:40s} {fmt(d)}")
    for k, d in c1.items():
        print(f"  C1 [{k}] {fmt(d)}")
    for k, d in p4.items():
        print(f"  P4 {k:14s} hız ihlali payı {d['speed_violation_frac']:.2f}  ham − geçerli {d['raw_minus_valid']['mean']:+.3f}")
    for k, d in p5.items():
        print(f"  P5 {k:18s} {fmt(d)}")
    for k, d in p6.items():
        print(f"  P6 arşiv HV {k:22s} {fmt(d)}")
    Path(a.out).write_text(json.dumps(out, indent=1, default=float))
    print("→", a.out)


if __name__ == "__main__":
    main()
