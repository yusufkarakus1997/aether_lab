"""results/v0.5/physics_validation.json → markdown tablo (V0.5_FIZIK_DOGRULAMA Bölüm B)."""
import json
import sys
from pathlib import Path


def f(x, k=4):
    if isinstance(x, float):
        return f"{x:.{k}g}"
    if isinstance(x, dict):
        return "; ".join(f"{a} {f(b)}" for a, b in x.items() if not isinstance(b, dict))
    return "—" if x is None else str(x)


def main(path="results/v0.5/physics_validation.json"):
    d = json.loads(Path(path).read_text())
    print(f"MuJoCo {d['mujoco']}: **{d['passed']}/{d['n']} kontrol geçti.**\n")
    print("| Sonuç | Kontrol | Ölçülen | Analitik | Tolerans | Hata |")
    print("|---|---|---|---|---|---|")
    for c in d["checks"]:
        err = next((f(c[k], 3) for k in ("rel_err", "err_deg", "max_err_frac", "accel_rel_err") if k in c), "")
        if c["check"].startswith("9"):
            m = "; ".join(f"{lab}: Δt=2 ms → {r['0.002']['pos_err_m'] * 100:.1f} cm, %{r['0.002']['energy_rel_err'] * 100:.2f} enerji"
                          for lab, r in c["measured"].items())
            print(f"| {'✅' if c['pass'] else '❌'} | {c['check']} | {m} | Δt = 0,25 ms | 2 cm; %1 | |")
            continue
        tag = " *(sonradan)*" if c.get("post_hoc") else ""
        print(f"| {'✅' if c['pass'] else '❌'} | {c['check']}{tag} | {f(c.get('measured'))} | {f(c.get('analytic'))} | {f(c.get('tolerance'))} | {err} |")


if __name__ == "__main__":
    main(*sys.argv[1:])
