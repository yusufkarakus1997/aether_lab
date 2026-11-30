"""Komut satırı girişi:  python -m aether [seçenekler]

    python -m aether                         # görsel simülasyon, seed 42
    python -m aether --seed 7                # farklı deney
    python -m aether --headless --steps 9000 --csv runs/s42.csv
"""

from __future__ import annotations

import argparse
import math
from dataclasses import replace
from pathlib import Path

from aether import __version__
from aether.config import SimConfig
from aether.stats import summarize
from aether.world import World


def run_headless(cfg: SimConfig, steps: int, csv_path: Path | None) -> dict:
    """Pencere açmadan çalıştır: hızlı deneyler ve parametre taramaları için."""
    world = World(cfg)
    report_every = max(1, round(30.0 / cfg.dt))  # her 30 simülasyon saniyesinde
    print(f"AETHER v{__version__} | seed={cfg.seed} | headless | {steps} adım")
    while world.step_count < steps and not world.extinct:
        world.run(min(report_every, steps - world.step_count))
        s = summarize(world)
        print(
            f"  t={s['time']:7.1f}s  canlı={s['alive']:3d}  "
            f"ort.enerji={s['mean_energy']:6.1f}  besin={s['food']:4d}"
        )
    s = summarize(world)
    med = s["median_survival"]
    print("--- özet ---")
    print(f"  süre            : {s['time']:.1f} s ({s['steps']} adım)")
    print(f"  hayatta / ölü   : {s['alive']} / {s['dead']}")
    print(f"  yenen besin     : {s['food_eaten']}")
    if s["dead"]:
        print(f"  ölenlerin ort. yaşam süresi: {s['mean_lifespan_dead']:.1f} s")
    print(f"  medyan hayatta kalma (KM)  : {'—' if math.isnan(med) else f'{med:.1f} s'}")
    if csv_path:
        world.stats.to_csv(csv_path)
        print(f"  zaman serisi → {csv_path}")
    return s


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="aether", description=f"AETHER v{__version__} — yapay yaşam")
    p.add_argument("--seed", type=int, default=SimConfig.seed, help="rastgelelik tohumu")
    p.add_argument("--creatures", type=int, help="başlangıç canlı sayısı")
    p.add_argument("--food", type=int, help="başlangıç besin sayısı")
    p.add_argument("--headless", action="store_true", help="pencere açmadan çalıştır")
    p.add_argument("--steps", type=int, default=9000, help="headless adım sayısı")
    p.add_argument("--csv", type=Path, help="headless: zaman serisini CSV'ye yaz")
    args = p.parse_args(argv)

    cfg = SimConfig(seed=args.seed)
    if args.creatures is not None:
        cfg = replace(cfg, n_creatures=args.creatures)
    if args.food is not None:
        cfg = replace(cfg, food_init=args.food, food_max=max(cfg.food_max, args.food))

    if args.headless:
        run_headless(cfg, args.steps, args.csv)
    else:
        from aether.app import run_app  # pygame yalnızca görsel modda yüklenir

        run_app(cfg)


if __name__ == "__main__":
    main()
