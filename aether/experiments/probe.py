"""Öğrenilmiş davranışı yoklama: kısıtlama enerjiye bağlı mı, hangi çıkış üzerinden?

Başarı ölçütü 3 (docs/V0.2_TEKNIK_KARAR.md §6) için kanıtlar:

1. "Ye" yoklaması (in silico, önceden tanımlı): diğer girdiler sabit
   ("besine temas halinde, tam önde"), yalnızca enerji 0 → 1 taranır; "ye"
   çıkışının ham değeri y₂ çizilir. y₂ > 0 ⇔ ye.

2. Dönüş yoklaması (in silico, SONRADAN eklendi): besin görüş alanında ve
   solda iken dönüş komutu enerjiye göre taranır (+ sola = besine doğru,
   − sağa). Kısıtlama "ye" nöronu yerine hareketle öğrenildiyse burada
   görünür. Dikkat: tek bir açı yeterli değil; "hedef açı" α* (dönüşün
   sıfır olduğu açı) için birden çok açı taranmalı (rapor §3.4).

3. Davranışsal profil (in vivo): test seed'lerinde besine temas edilen her
   adımda, adım başındaki enerji ile yeme niyeti kaydedilir.
   Not: reddedilen bir temas birkaç adım sürer, yeme ise tek adımda biter;
   oran "temas-adımı" düzeyinde betimseldir, olasılık değil.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from aether.brain import BrainSpec
from aether.brain.neural import ENCODINGS, encode_inputs, forward, load_model, sigmoid, unpack
from aether.config import SimConfig
from aether.learning.seeds import TEST_SEEDS
from aether.sensors import Perception
from aether.world import World

EAT_SCENARIOS = {  # ad: (besin mesafesi, besin açısı°, hız oranı)
    "temas, yavaş (v=0.2)": (5.0, 0.0, 0.2),
    "temas, orta (v=0.5)": (5.0, 0.0, 0.5),
    "temas, hızlı (v=0.9)": (5.0, 0.0, 0.9),
}
TURN_SCENARIOS = {
    "besin 30 birim, 15° solda": (30.0, 15.0, 0.3),
    "besin 60 birim, 30° solda": (60.0, 30.0, 0.3),
    "besin 100 birim, 45° solda": (100.0, 45.0, 0.3),
}
SCENARIOS = {k: (v[0], v[2]) for k, v in EAT_SCENARIOS.items()}  # geriye uyumluluk


def network_outputs(model_path, energies, food_dist: float, food_angle_deg: float, speed_frac: float,
                    cfg: SimConfig | None = None) -> dict[str, np.ndarray]:
    """Komşu yok, besin sabit; yalnızca enerji değişirken ağın üç çıkışı."""
    cfg = cfg or SimConfig()
    m = load_model(model_path)
    sizes = (len(ENCODINGS[m["encoding"]]), *m["hidden"], 3)
    n = len(energies)
    per = Perception(
        food_seen=np.ones(n, bool), food_dist=np.full(n, food_dist), food_angle=np.full(n, np.radians(food_angle_deg)),
        food_index=np.zeros(n, int), neighbor_seen=np.zeros(n, bool), neighbor_dist=np.full(n, np.inf),
        neighbor_angle=np.zeros(n), neighbor_index=np.full(n, -1),
    )
    pop = SimpleNamespace(energy=np.asarray(energies) * cfg.energy_max, speed=np.full(n, speed_frac * cfg.max_speed))
    y = forward(encode_inputs(per, pop, cfg, m["encoding"]), unpack(m["params"], sizes))[-1]
    return {
        "thrust": cfg.max_accel * sigmoid(y[:, 0]),
        "turn": cfg.max_turn_rate * np.tanh(y[:, 1]),
        "eat_logit": y[:, 2],
    }


def network_eat_curve(model_path, energies, food_dist: float, speed_frac: float, cfg=None) -> np.ndarray:
    return network_outputs(model_path, energies, food_dist, 0.0, speed_frac, cfg)["eat_logit"]


def contact_eat_profile(spec: BrainSpec, seeds, steps: int, bins: np.ndarray, cfg: SimConfig | None = None) -> dict:
    """Temas adımlarında enerji kutusu başına yeme niyeti oranı."""
    cfg = cfg or SimConfig()
    eat_hist = np.zeros(len(bins) - 1)
    all_hist = np.zeros(len(bins) - 1)
    for seed in seeds:
        w = World(replace(cfg, seed=int(seed)), brain=spec.factory())
        for _ in range(steps):
            # Adım BAŞINDAKİ enerji: yeme kararı bu enerjiyle verilir. (Adım sonu enerjisi
            # kullanılsaydı yiyenler +25 kaymış görünür, profil yanlı olurdu.)
            e_start = w.population.energy.copy()
            w.step()
            c = w.last_contact  # aynı adımın temas ve kararı
            if c.any():
                all_hist += np.histogram(e_start[c], bins)[0]
                eat_hist += np.histogram(e_start[c & w.last_action.eat], bins)[0]
    with np.errstate(invalid="ignore", divide="ignore"):
        frac = eat_hist / all_hist
    return {"bins": bins.tolist(), "eat": eat_hist.tolist(), "contact": all_hist.tolist(), "fraction": frac.tolist()}


def probe_figure(model_path: Path, profiles: dict[str, dict], out: Path, title: str, threshold: float = 0.75) -> Path:
    from aether.experiments.plots import SLOTS, TEXT, TEXT2, colors_for, plt

    E = np.linspace(0, 1, 201)
    sc = (SLOTS[2], SLOTS[0], SLOTS[6])
    fig, axes = plt.subplots(1, 3, figsize=(16, 4.3))
    a1, a2, a3 = axes
    for (name, (d, ang, v)), c in zip(EAT_SCENARIOS.items(), sc):
        a1.plot(100 * E, network_outputs(model_path, E, d, ang, v)["eat_logit"], color=c, label=name)
    for (name, (d, ang, v)), c in zip(TURN_SCENARIOS.items(), sc):
        a2.plot(100 * E, network_outputs(model_path, E, d, ang, v)["turn"], color=c, label=name)
    for ax, txt in ((a1, "y₂ > 0 ⇒ YE"), (a2, "+ sola (besine doğru) / − sağa")):
        ax.axhline(0, color=TEXT2, lw=1)
        ax.axvline(100 * threshold, color=TEXT2, lw=1, ls="--")
        ax.annotate(txt, (1, 0), xycoords=("axes fraction", "data"), xytext=(-4, 4), textcoords="offset points",
                    ha="right", fontsize=8.5, color=TEXT2)
        ax.set_xlabel("enerji E")
        ax.legend(loc="lower left", fontsize=8)
    a1.set_title("(a) 'ye' çıkışı y₂ — besine temas", loc="left", fontsize=10)
    a2.set_title("(b) dönüş komutu (rad/s) — besin solda", loc="left", fontsize=10)

    col = colors_for(list(profiles))
    for lab, p in profiles.items():
        b = np.asarray(p["bins"])
        mid = (b[:-1] + b[1:]) / 2
        f = np.asarray(p["fraction"], float)
        ok = np.asarray(p["contact"]) >= 20  # az örnekli kutuları gösterme
        a3.plot(mid[ok], 100 * f[ok], color=col[lab], marker="o", ms=4, label=lab)
    a3.axvline(100 * threshold, color=TEXT2, lw=1, ls="--")
    a3.set_ylim(-3, 103)
    a3.set_title("(c) temas adımlarında yeme niyeti (%) — test seed'leri", loc="left", fontsize=10)
    a3.set_xlabel("enerji E (adım başı)")
    a3.legend(loc="lower left", fontsize=8)
    fig.suptitle(title, x=0.01, ha="left", fontweight="bold", color=TEXT)
    fig.tight_layout()
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def main(argv=None):
    p = argparse.ArgumentParser(prog="python -m aether.experiments.probe")
    p.add_argument("--model", action="append", required=True, metavar="AD=YOL", help="NeuralBrain modeli (birden çok)")
    p.add_argument("--seeds", type=int, default=10)
    p.add_argument("--steps", type=int, default=9000)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args(argv)
    models = [m.split("=", 1) if "=" in m else ["neural", m] for m in a.model]
    bins = np.arange(0, 105, 5.0)
    seeds = TEST_SEEDS[: a.seeds]
    base = {
        "instinct": contact_eat_profile(BrainSpec("instinct"), seeds, a.steps, bins),
        "logic(θ=0.75)": contact_eat_profile(BrainSpec("logic", hunger_threshold=0.75), seeds, a.steps, bins),
    }
    a.out.mkdir(parents=True, exist_ok=True)
    report = {"seeds": list(seeds), "steps": a.steps, "baselines": base, "models": {}}
    E21 = np.linspace(0, 1, 21)
    for name, path in models:
        prof = contact_eat_profile(BrainSpec("neural", weights=path), seeds, a.steps, bins)
        curves = {
            "eat_logit": {k: network_outputs(path, E21, d, g, v)["eat_logit"].tolist() for k, (d, g, v) in EAT_SCENARIOS.items()},
            "turn": {k: network_outputs(path, E21, d, g, v)["turn"].tolist() for k, (d, g, v) in TURN_SCENARIOS.items()},
            "thrust": {k: network_outputs(path, E21, d, g, v)["thrust"].tolist() for k, (d, g, v) in TURN_SCENARIOS.items()},
        }
        report["models"][name] = {"path": path, "profile": prof, "curves_E_0_to_1_step_0.05": curves}
        fig = probe_figure(Path(path), {**base, name: prof}, a.out / "figures" / f"probe_{name}.png",
                           title=f"Yoklama: {name} — kısıtlama enerjiye bağlı mı, hangi çıkışta?")
        print("[probe] grafik →", fig)
    (a.out / "probe.json").write_text(json.dumps(report, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
