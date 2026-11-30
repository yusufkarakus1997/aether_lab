"""NeuralBrain eğitimi: OpenAI-ES + paralel simülasyon değerlendirmesi.

Bir nesil:
    1. Eğitim seed'leri çek (her nesilde yeni ortam → seed'e aşırı uyum yok).
    2. es.ask() → P aday ağırlık vektörü.
    3. Her adayı AYNI eğitim seed'lerinde değerlendir (ortak rastgele
       sayılar: adaylar arasındaki fark ortam şansından değil, ağırlıklardan
       gelsin). Değerlendirmeler süreçlere paralel dağıtılır.
    4. es.tell(skorlar) → θ güncellenir.
    5. Her `val_every` nesilde merkez θ, sabit DOĞRULAMA seed'lerinde ölçülür;
       en iyi doğrulama skorlu θ "şampiyon" olarak saklanır.

Test seed'leri burada hiç kullanılmaz (bkz. seeds.py).

Paralellik determinizmi bozmaz: Pool.map sonuçları görev sırasıyla döndürür
ve her görev kendi seed'iyle bağımsız çalışır → workers=1 ile workers=14
birebir aynı θ'yu üretir (tests/test_learning.py).
"""

from __future__ import annotations

import csv
import json
import multiprocessing as mp
import os
import time
from dataclasses import asdict, dataclass, field
from functools import partial
from pathlib import Path

import numpy as np

from aether.brain.neural import NeuralBrain, init_params, layer_sizes, load_model, param_count, save_model
from aether.config import SimConfig
from aether.learning.es import OpenAIES
from aether.learning.fitness import episode_summary, run_episode
from aether.learning.seeds import VALIDATION_SEEDS, draw_train_seeds


@dataclass(frozen=True)
class TrainConfig:
    run_seed: int = 0  # ES gürültüsü, başlangıç ağırlıkları ve eğitim seed seçimi
    generations: int = 60
    population: int = 32  # P (çift): 16 zıt çift
    sigma: float = 0.1  # keşif gürültüsü σ
    lr: float = 0.05  # Adam öğrenme hızı
    weight_decay: float = 0.005
    episodes: int = 1  # aday başına eğitim bölümü
    horizon_s: float = 300.0  # bölüm uzunluğu T (s)
    encoding: str = "proximity"
    hidden: tuple[int, ...] = (8,)
    val_every: int = 5
    workers: int = 0  # 0 → çekirdek sayısı − 2
    validation_seeds: tuple[int, ...] = field(default=VALIDATION_SEEDS)
    init_model: str | None = None  # başlangıç ağırlıkları (ince ayar); None → LeCun rastgele


def nanmean(x) -> float:
    """NaN'ları yok sayan ortalama; hepsi NaN ise uyarısız NaN."""
    x = np.asarray(x, dtype=float)
    return float(x[np.isfinite(x)].mean()) if np.isfinite(x).any() else float("nan")


def default_workers() -> int:
    return max(1, (os.cpu_count() or 2) - 2)


def _task(args) -> dict:
    theta, seed, cfg, steps, encoding, hidden = args
    factory = partial(NeuralBrain, params=theta, encoding=encoding, hidden=hidden)
    world = run_episode(factory, cfg, seed, steps)
    return episode_summary(world, steps * cfg.dt)


class Evaluator:
    """Görevleri seri ya da süreç havuzunda çalıştırır (sıra korunur)."""

    def __init__(self, workers: int, task=_task):
        self.task = task
        self.pool = None
        if workers > 1:
            for var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
                os.environ.setdefault(var, "1")  # küçük matrislerde iş parçacığı yarışını önle
            self.pool = mp.get_context("spawn").Pool(workers)

    def map(self, tasks: list) -> list:
        if self.pool is None:
            return [self.task(t) for t in tasks]
        return self.pool.map(self.task, tasks, chunksize=1)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        if self.pool is not None:
            self.pool.close()
            self.pool.join()


def train(tc: TrainConfig, cfg: SimConfig | None = None, out_dir: str | Path | None = None, log=print) -> dict:
    cfg = cfg or SimConfig()
    es_seq, pick_seq, init_seq = np.random.SeedSequence(tc.run_seed).spawn(3)
    sizes = layer_sizes(tc.encoding, tc.hidden)
    theta0 = init_params(sizes, np.random.default_rng(init_seq))
    if tc.init_model:
        m = load_model(tc.init_model)
        if (m["encoding"], tuple(m["hidden"])) != (tc.encoding, tuple(tc.hidden)):
            raise ValueError("init modelinin kodlaması/mimarisi TrainConfig ile aynı olmalı")
        theta0 = m["params"]
    es = OpenAIES(theta0, tc.sigma, tc.lr, tc.population, tc.weight_decay, seed=es_seq)
    pick = np.random.default_rng(pick_seq)
    steps = round(tc.horizon_s / cfg.dt)
    workers = tc.workers or default_workers()

    def validate(theta: np.ndarray) -> tuple[float, float]:
        res = ev.map([(theta, s, cfg, steps, tc.encoding, tc.hidden) for s in tc.validation_seeds])
        return float(np.mean([r["fitness"] for r in res])), nanmean([r["waste_pct"] for r in res])

    history: list[dict] = []
    used_seeds: list[int] = []
    log(
        f"[train] kodlama={tc.encoding} mimari={'-'.join(map(str, sizes))} ({param_count(sizes)} parametre) "
        f"P={tc.population} σ={tc.sigma} lr={tc.lr} T={tc.horizon_s:g}s işçi={workers}"
    )
    t0 = time.perf_counter()
    with Evaluator(workers) as ev:
        vfit, vwaste = validate(es.theta)
        best = {"val_fitness": vfit, "val_waste": vwaste, "generation": 0, "params": es.theta.copy()}
        history.append({"generation": 0, "val_fitness": vfit, "val_waste": vwaste})
        log(f"[train] nesil   0  doğrulama F={vfit:.3f} israf={vwaste:5.1f}%")

        for g in range(1, tc.generations + 1):
            seeds = draw_train_seeds(pick, tc.episodes)
            used_seeds += seeds
            cands = es.ask()
            res = ev.map([(c, s, cfg, steps, tc.encoding, tc.hidden) for c in cands for s in seeds])
            fit = np.array([r["fitness"] for r in res]).reshape(tc.population, tc.episodes).mean(axis=1)
            waste = np.array([r["waste_pct"] for r in res], dtype=float)
            es.tell(fit)
            row = {
                "generation": g,
                "fit_mean": float(fit.mean()),
                "fit_max": float(fit.max()),
                "fit_min": float(fit.min()),
                "waste_mean": nanmean(waste),
                "theta_norm": float(np.linalg.norm(es.theta)),
                "elapsed_s": time.perf_counter() - t0,
            }
            msg = f"[train] nesil {g:3d}  eğitim F̄={row['fit_mean']:.3f} (max {row['fit_max']:.3f})  israf̄={row['waste_mean']:5.1f}%"
            if g % tc.val_every == 0 or g == tc.generations:
                vfit, vwaste = validate(es.theta)
                row.update(val_fitness=vfit, val_waste=vwaste)
                msg += f"  | doğrulama F={vfit:.3f} israf={vwaste:5.1f}%"
                if vfit > best["val_fitness"]:
                    best = {"val_fitness": vfit, "val_waste": vwaste, "generation": g, "params": es.theta.copy()}
            history.append(row)
            log(f"{msg}  [{row['elapsed_s']:.0f}s]")

    result = {
        "history": history,
        "best": best,
        "final_params": es.theta.copy(),
        "train_seeds": used_seeds,
        "sizes": sizes,
    }
    if out_dir is not None:
        _save(Path(out_dir), tc, cfg, result)
    return result


def _save(out: Path, tc: TrainConfig, cfg: SimConfig, result: dict) -> None:
    out.mkdir(parents=True, exist_ok=True)
    best = result["best"]
    meta = {
        "source": f"OpenAI-ES eğitimi ({out.name})",
        "run_seed": tc.run_seed,
        "generation": best["generation"],
        "val_fitness": best["val_fitness"],
        "val_waste_pct": best["val_waste"],
        "train_config": asdict(tc),
    }
    save_model(out / "champion.npz", best["params"], tc.encoding, tc.hidden, meta)
    save_model(out / "final.npz", result["final_params"], tc.encoding, tc.hidden, {**meta, "generation": tc.generations, "note": "son nesil θ"})
    keys = ["generation", "fit_mean", "fit_max", "fit_min", "waste_mean", "val_fitness", "val_waste", "theta_norm", "elapsed_s"]
    with (out / "history.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for row in result["history"]:
            w.writerow({k: row.get(k, "") for k in keys})
    (out / "train_config.json").write_text(json.dumps({"train": asdict(tc), "sim": asdict(cfg)}, indent=2))
    (out / "train_seeds.json").write_text(json.dumps(result["train_seeds"]))


def main(argv: list[str] | None = None) -> None:
    import argparse

    p = argparse.ArgumentParser(prog="aether train", description="NeuralBrain'i OpenAI-ES ile eğit")
    d = TrainConfig()
    p.add_argument("--run-seed", type=int, default=d.run_seed)
    p.add_argument("--generations", type=int, default=d.generations)
    p.add_argument("--population", type=int, default=d.population)
    p.add_argument("--sigma", type=float, default=d.sigma)
    p.add_argument("--lr", type=float, default=d.lr)
    p.add_argument("--episodes", type=int, default=d.episodes)
    p.add_argument("--horizon", type=float, default=d.horizon_s, help="bölüm uzunluğu (s)")
    p.add_argument("--encoding", default=d.encoding, choices=["proximity", "distance", "masked", "degrees"])
    p.add_argument("--hidden", type=int, nargs="+", default=list(d.hidden))
    p.add_argument("--workers", type=int, default=0)
    p.add_argument("--init", type=str, default=None, help="başlangıç modeli (.npz) — ince ayar için")
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args(argv)
    tc = TrainConfig(
        run_seed=a.run_seed,
        generations=a.generations,
        population=a.population,
        sigma=a.sigma,
        lr=a.lr,
        episodes=a.episodes,
        horizon_s=a.horizon,
        encoding=a.encoding,
        hidden=tuple(a.hidden),
        workers=a.workers,
        init_model=a.init,
    )
    r = train(tc, out_dir=a.out, log=lambda *m: print(*m, flush=True))
    b = r["best"]
    print(f"[train] şampiyon: nesil {b['generation']}, doğrulama F={b['val_fitness']:.3f}, israf={b['val_waste']:.1f}% → {a.out}/champion.npz")


if __name__ == "__main__":
    main()
