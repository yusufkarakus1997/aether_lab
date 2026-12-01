"""V0.5 fizik doğrulaması (docs/V0.5_FIZIK_DOGRULAMA.md, Bölüm A protokolü).

    .venv/bin/python scripts/v05_physics_validation.py [--workers 14] [--out results/v0.5/physics_validation.json]
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from multiprocessing import get_context
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from aether.morpho.validation import _run, all_checks  # noqa: E402


def _clean(o):
    if isinstance(o, dict):
        return {str(k): _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    if hasattr(o, "item"):
        return o.item()
    return o


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    ap.add_argument("--out", default="results/v0.5/physics_validation.json")
    a = ap.parse_args(argv)
    jobs = all_checks()
    t0 = time.perf_counter()
    with get_context("spawn").Pool(a.workers) as pool:
        res = pool.map(_run, jobs, chunksize=1)
    el = time.perf_counter() - t0
    import mujoco
    out = {"mujoco": mujoco.__version__, "elapsed_s": el, "n": len(res), "passed": sum(r["pass"] for r in res), "checks": _clean(res)}
    p = Path(a.out)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(out, indent=1, ensure_ascii=False))
    for r in res:
        m = r.get("measured")
        an = r.get("analytic")
        extra = {k: r[k] for k in ("rel_err", "err_deg", "max_err_frac", "accel_rel_err", "err_sum", "err_split", "icr_expansion", "error") if k in r}
        print(f"{'GEÇTİ' if r['pass'] else 'KALDI':5s} {r['check']:55s} ölçülen={_fmt(m)} analitik={_fmt(an)} {_fmt(extra)}")
    print(f"{out['passed']}/{out['n']} geçti, {el:.0f} s → {p}")


def _fmt(x):
    if isinstance(x, float):
        return f"{x:.4g}"
    if isinstance(x, dict):
        return "{" + ", ".join(f"{k}: {_fmt(v)}" for k, v in x.items() if not isinstance(v, dict)) + "}"
    return str(x)


if __name__ == "__main__":
    main()
