"""V0.5: seçilen tasarımları dışa aktar ve en başarılı / başarısız / Pareto-optimal tasarımları listele.

    .venv/bin/python scripts/v05_export_designs.py [--main results/v0.5/main] [--out results/v0.5/designs]

Her ortam (A, B, C20, D) için:
    - kol başına en iyi koşunun seçilen tasarımı (ayrık değerlendirmede geçerli başarı, sonra J/m)
    - Pareto-optimal tasarımlar: geçerli başarısı 1,0 olan seçilmiş tasarımlar içinde
      (süre, J/m, kütle, maliyet) baskınlanmayanlar (en çok 5)
    - en başarısız seçilmiş tasarım (geçerli başarı en düşük, sonra J/m en yüksek): optimize kollar
      (brain, body, coevo, coevo_classic) içinde ve rastgele arama dahil
    - "en iyi" = 8 bağımsız koşunun en iyisi; tipik koşu değildir (tipik değerler: V0.5_RAPOR)
    - referans ve tarım robotu benzeri
Çıktı: <out>/<ortam>/<etiket>/ (export.py dosyaları) ve <out>/index.md
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from aether.morpho.body import build_robot  # noqa: E402
from aether.morpho.export import export_design  # noqa: E402
from aether.morpho.genome import REFERENCES, decode, encode  # noqa: E402
from aether.morpho.pareto import pareto_indices  # noqa: E402

ENVS = ("A", "B", "C20", "D")


def score(r):
    h = r.get("eval", {}).get("home", {})
    vs = h.get("valid_success", 0.0) or 0.0
    jpm = h.get("jpm") or math.inf
    return vs, jpm


def describe_design(body) -> str:
    g = decode(np.asarray(body))
    rb = build_robot(np.asarray(body))
    return (f"{g['chassis_length']:.2f}×{g['chassis_width']:.2f} m, dış genişlik {rb.outer_width:.2f} m, Ø{g['wheel_diameter']:.2f} m, "
            f"dingil/iz {g['wheelbase']:.2f}/{g['track']:.2f}, {rb.motor.name} {g['gear_ratio']:.0f}:1, {g['battery_wh']:.0f} Wh, "
            f"sensör {g['sensor_range']:.1f} m/{g['sensor_fov']:.0f}° h={g['sensor_height']:.2f}, {rb.mass:.1f} kg, {rb.cost:.0f} €")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--main", default="results/v0.5/main")
    ap.add_argument("--out", default="results/v0.5/designs")
    a = ap.parse_args(argv)
    runs = [json.loads(f.read_text()) for f in sorted(Path(a.main, "runs").glob("*.json"))]
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    lines = ["# V0.5 — Dışa aktarılan tasarımlar", "",
             "> Simülasyon çıktısı; üretime hazır DEĞİL. Katalog değerleri varsayımsal. Fizik modeli kısmen doğrulandı "
             "(docs/V0.5_FIZIK_DOGRULAMA.md).", "",
             "Ölçütler ayrık değerlendirme parkurlarında (ev ortamı, 20 parkur): geçerli başarı, başarılı parkur süresi, J/m.", ""]
    summary = {}
    for env in ENVS:
        lines += [f"## {env}", "", "| Etiket | Kol | Koşu | Geçerli başarı | Süre (s) | J/m | Kütle (kg) | Maliyet (€) | Tasarım |",
                  "|---|---|---|---|---|---|---|---|---|"]
        rs = [r for r in runs if r["env"] == env and r.get("best") and r.get("eval")]
        chosen = []
        for arm in ("body", "coevo_classic", "coevo", "brain", "random"):
            ar = [r for r in rs if r["arm"] == arm]
            if ar:
                best = max(ar, key=lambda r: (score(r)[0], -score(r)[1]))
                chosen.append((f"en-iyi-{arm}", best))
        ok = [r for r in rs if score(r)[0] >= 1.0 - 1e-9]
        if ok:
            P = np.array([[r["eval"]["home"]["time_succ"], r["eval"]["home"]["jpm"], build_robot(np.array(r["best"]["body"])).mass,
                           build_robot(np.array(r["best"]["body"])).cost] for r in ok])
            nd = pareto_indices(P)
            nd = sorted(nd, key=lambda i: P[i, 1])[:5]
            chosen += [(f"pareto-{k + 1}", ok[i]) for k, i in enumerate(nd)]
        worst_key = lambda r: (score(r)[0], -score(r)[1] if np.isfinite(score(r)[1]) else -1e18)  # noqa: E731
        opt = [r for r in rs if r["arm"] != "random"]
        if opt:
            chosen.append(("en-başarısız-optimize", min(opt, key=worst_key)))
        if rs:
            chosen.append(("en-başarısız", min(rs, key=worst_key)))
        summary[env] = []
        for lab, r in chosen:
            b = r["best"]
            d = out / env / f"{lab}_{r['arm']}_{r['seed']}"
            meta = {"id": b["id"], "parents": b["parents"], "gen": b["gen"], "op": b["op"], "env": env, "run": f"{r['arm']}/{env}/{r['seed']}",
                    "title": f"{env} — {lab} ({r['arm']}, koşu {r['seed']})"}
            export_design(d, np.array(b["body"]), None if b.get("brain") is None else np.array(b["brain"]), r["arm"], meta, r["eval"])
            h = r["eval"]["home"]
            rb = build_robot(np.array(b["body"]))
            ts = h.get("time_succ")
            lines.append(f"| [{lab}]({env}/{d.name}/report.md) | {r['arm']} | {r['seed']} | {h.get('valid_success', 0):.2f} | "
                         f"{ts:.1f} | {h.get('jpm', float('nan')):.0f} | {rb.mass:.1f} | {rb.cost:.0f} | {describe_design(b['body'])} |"
                         if ts else
                         f"| [{lab}]({env}/{d.name}/report.md) | {r['arm']} | {r['seed']} | {h.get('valid_success', 0):.2f} | — | "
                         f"{h.get('jpm', float('nan')):.0f} | {rb.mass:.1f} | {rb.cost:.0f} | {describe_design(b['body'])} |")
            summary[env].append({"label": lab, "arm": r["arm"], "seed": r["seed"], "valid_success": h.get("valid_success"),
                                 "time_succ": ts, "jpm": h.get("jpm"), "mass": rb.mass, "cost": rb.cost, "dir": str(d)})
        for k, ref in (("referans", "conventional"), ("tarım-benzeri", "farmerbot_like")):
            fixed = next((r for r in runs if r["arm"] == ("ref" if k == "referans" else "farm") and r["env"] == env), None)
            d = out / env / k
            export_design(d, encode(REFERENCES[ref]), None, "ref", {"env": env, "title": f"{env} — {k}"}, fixed["eval"] if fixed else None)
            if fixed:
                h = fixed["eval"]["home"]
                rb = build_robot(encode(REFERENCES[ref]))
                ts = h.get("time_succ")
                lines.append(f"| [{k}]({env}/{k}/report.md) | ref | — | {h.get('valid_success', 0):.2f} | {ts:.1f} | {h.get('jpm', 0):.0f} | "
                             f"{rb.mass:.1f} | {rb.cost:.0f} | {describe_design(encode(REFERENCES[ref]))} |" if ts else
                             f"| [{k}]({env}/{k}/report.md) | ref | — | {h.get('valid_success', 0):.2f} | — | {h.get('jpm', 0):.0f} | "
                             f"{rb.mass:.1f} | {rb.cost:.0f} | {describe_design(encode(REFERENCES[ref]))} |")
        lines.append("")
    (out / "index.md").write_text("\n".join(lines) + "\n")
    (out / "summary.json").write_text(json.dumps(summary, indent=1, default=float))
    print("→", out / "index.md")


if __name__ == "__main__":
    main()
