"""Komut satırı girişi:  python -m aether [alt komut] [seçenekler]

    python -m aether                              # görsel simülasyon (Instinct, seed 42)
    python -m aether --brain logic --hunger 0.6   # açlık eşikli kural beyni
    python -m aether --brain neural               # eğitilmiş model (models/neural_v02.npz)
    python -m aether --headless --steps 9000 --csv runs/s42.csv
    python -m aether train --run-seed 0 --out runs/train/s0      # NeuralBrain eğitimi
    python -m aether compare --out results/v0.2                  # beyin karşılaştırması
"""

from __future__ import annotations

import argparse
import math
import sys
from dataclasses import replace
from pathlib import Path

from aether import __version__
from aether.brain import KINDS, BrainSpec
from aether.config import SimConfig
from aether.stats import summarize
from aether.world import World


def run_headless(cfg: SimConfig, steps: int, csv_path: Path | None, spec: BrainSpec | None = None) -> dict:
    """Pencere açmadan çalıştır: hızlı deneyler ve parametre taramaları için."""
    spec = spec or BrainSpec()
    world = World(cfg, brain=spec.factory())
    report_every = max(1, round(30.0 / cfg.dt))  # her 30 simülasyon saniyesinde
    print(f"AETHER v{__version__} | seed={cfg.seed} | beyin={spec.label} | headless | {steps} adım")
    while world.step_count < steps and not world.extinct:
        world.run(min(report_every, steps - world.step_count))
        s = summarize(world)
        print(
            f"  t={s['time']:7.1f}s  canlı={s['alive']:3d}  "
            f"ort.enerji={s['mean_energy']:6.1f}  besin={s['food']:4d}  "
            f"israf={100 * world.ledger.waste_fraction():5.1f}%"
        )
    s = summarize(world)
    med = s["median_survival"]
    led = world.ledger.totals()
    print("--- özet ---")
    print(f"  süre            : {s['time']:.1f} s ({s['steps']} adım)")
    print(f"  hayatta / ölü   : {s['alive']} / {s['dead']}")
    print(f"  yenen besin     : {s['food_eaten']}")
    print(f"  enerji          : brüt {led['gross']:.0f}  faydalı {led['useful']:.0f}  israf {led['waste']:.0f} "
          f"({100 * world.ledger.waste_fraction():.1f}%)  hareket {led['movement']:.0f}")
    if s["dead"]:
        print(f"  ölenlerin ort. yaşam süresi: {s['mean_lifespan_dead']:.1f} s")
    print(f"  medyan hayatta kalma (KM)  : {'—' if math.isnan(med) else f'{med:.1f} s'}")
    if csv_path:
        world.stats.to_csv(csv_path, full=True)
        print(f"  zaman serisi → {csv_path}")
    return s


def main(argv: list[str] | None = None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] == "train":
        from aether.learning.train import main as train_main

        return train_main(argv[1:])
    if argv and argv[0] == "compare":
        from aether.experiments.batch import main as compare_main

        return compare_main(argv[1:])
    if argv and argv[0] == "evolve":
        from aether.experiments.evo_batch import main as evolve_main

        return evolve_main(argv[1:])
    if argv and argv[0] == "evolve-run":
        from aether.experiments.evo_batch import main_single

        return main_single(argv[1:])
    if argv and argv[0] == "civ":
        from aether.experiments.civ_batch import main as civ_main

        return civ_main(argv[1:])
    if argv and argv[0] == "studio":
        from aether.viz.studio import main as studio_main

        return studio_main(argv[1:])
    if argv and argv[0] == "morph":
        from aether.experiments.morph_batch import main as morph_main

        return morph_main(argv[1:])

    p = argparse.ArgumentParser(prog="aether", description=f"AETHER v{__version__} — yapay yaşam")
    p.add_argument("--seed", type=int, default=SimConfig.seed, help="rastgelelik tohumu")
    p.add_argument("--creatures", type=int, help="başlangıç canlı sayısı")
    p.add_argument("--food", type=int, help="başlangıç besin sayısı")
    p.add_argument("--brain", choices=KINDS, default="instinct", help="beyin modeli")
    p.add_argument("--hunger", type=float, help="logic: açlık eşiği θ (E < θ·E_max)")
    p.add_argument("--weights", type=str, help="neural: model dosyası (.npz)")
    p.add_argument("--evo", metavar="KOŞUL", help="V0.3 ekosistem modu (ör. A-v, B, C-dusuk, P-yama)")
    p.add_argument("--civ", metavar="KOŞUL", help="V0.4 medeniyet sandbox'ı (ör. FULL, F-V04, B-RNN, S-cycles)")
    p.add_argument("--headless", action="store_true", help="pencere açmadan çalıştır")
    p.add_argument("--steps", type=int, default=9000, help="headless adım sayısı")
    p.add_argument("--csv", type=Path, help="headless: zaman serisini CSV'ye yaz")
    args = p.parse_args(argv)

    cfg = SimConfig(seed=args.seed)
    if args.creatures is not None:
        cfg = replace(cfg, n_creatures=args.creatures)
    if args.food is not None:
        cfg = replace(cfg, food_init=args.food, food_max=max(cfg.food_max, args.food))
    spec = BrainSpec(kind=args.brain, hunger_threshold=args.hunger, weights=args.weights)

    if args.headless:
        run_headless(cfg, args.steps, args.csv, spec)
    else:
        from aether.app import run_app  # pygame yalnızca görsel modda yüklenir

        evo = None
        if args.evo:
            from aether.experiments.evo_batch import conditions

            evo = conditions()[args.evo]
        if args.civ:
            from aether.experiments.civ_batch import conditions as civ_conditions

            evo = civ_conditions()[args.civ]
        run_app(cfg, spec, evo=evo)


if __name__ == "__main__":
    main()
