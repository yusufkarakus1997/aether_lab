"""V0.4 deneyleri: koşullar, koşu başına ölçümler, koşu sonu müdahaleleri (fork), toplu koşucu.

    ./run.sh civ --exp pilot --seed-set pilot --seeds 3 --duration 7200 --out results/v0.4/pilot
    ./run.sh civ --exp main --seeds 30 --duration 7200 --out results/v0.4/main

Analiz birimi BAĞIMSIZ KOŞUDUR. Koşu içindeki bireyler tekrar sayılmaz.

Koşu sonu müdahaleleri ("fork")
-------------------------------
Koşu bitince dünyanın TAM KOPYASI (RNG durumları dahil) alınır ve her kol aynı
başlangıç durumundan 600 s koşulur: bozulmamış / kanal kesik / sinyaller
karıştırılmış / hafıza her adım sıfırlanıyor / paylaşım kapalı. Kollar aynı
rastgele sayıları paylaşır (ortak rastgele sayılar). Fark yalnızca müdahaleden
gelir: evrimleşmiş popülasyonda o yeteneğin NEDENSEL katkısı. Kopyalar dışında
kontrollü koşuya hiçbir müdahale yapılmaz.
"""

from __future__ import annotations

import argparse
import copy
import csv
import json
import time
from dataclasses import asdict, dataclass, replace
from pathlib import Path

import numpy as np

from aether.aging import AgingConfig
from aether.brain.social import KIND_NEURAL, SocialLayout, share_propensity, signal_level
from aether.civilization import CivConfig, CivWorld, ScenarioConfig
from aether.comm import CommConfig
from aether.config import SimConfig
from aether.ecosystem import EcoConfig
from aether.evolution_stats import gini, spearman
from aether.experiments.evo_batch import S2, evo_summary
from aether.experiments.stats import describe
from aether.genome import KIND_CHEATER, FounderSpec, GenomeLayout
from aether.learning.train import Evaluator, default_workers
from aether.sharing import ShareConfig
from aether.social_graph import (
    communities,
    density,
    flow_decomposition,
    proximity_null,
    reciprocity_weighted,
    same_group_fraction,
    signal_information,
    undirected,
    weight_shuffled,
)

V04_TEST_SEEDS = tuple(range(32_000, 32_030))
V04_PILOT_SEEDS = tuple(range(33_000, 33_010))
FORK_S = 600.0


@dataclass(frozen=True)
class CivCondition:
    name: str
    civ: CivConfig = CivConfig()
    eco: EcoConfig = EcoConfig()
    founders: tuple[FounderSpec, ...] = (FounderSpec("neural", 30, S2),)
    layout: GenomeLayout = SocialLayout()
    sim: tuple[tuple[str, object], ...] = ()
    forks: tuple[str, ...] = ()

    def sim_config(self, seed: int) -> SimConfig:
        return replace(SimConfig(seed=int(seed)), **dict(self.sim))

    def describe(self) -> dict:
        return {"civ": self.civ.to_dict(), "eco": asdict(self.eco), "founders": [asdict(f) for f in self.founders],
                "layout": self.layout.to_dict(), "sim": dict(self.sim), "forks": list(self.forks)}


AGING_ON = AgingConfig(True)
FULL = CivConfig(aging=AGING_ON, comm=CommConfig(mode="on"), share=ShareConfig(True, efficiency=0.9))


def conditions() -> dict[str, CivCondition]:
    ff, rnn, ff12 = SocialLayout(arch="ff"), SocialLayout(arch="rnn"), SocialLayout(hidden=(12,), arch="ff")
    v03 = GenomeLayout()
    no_social = replace(FULL, comm=CommConfig(mode="off"), share=ShareConfig(False))
    moving = replace(no_social, scenario=ScenarioConfig(food="moving"))
    bol60 = (EcoConfig(capacity=60), (("food_spawn_rate", 5.0),))
    sig = (FounderSpec("signaler", 30, theta=0.75),)
    c = [
        # §2 yaşlanma (V0.3 genomu, iletişim/paylaşım yok)
        CivCondition("AG-K60-kapali", CivConfig(), bol60[0], layout=v03, sim=bol60[1]),
        CivCondition("AG-K60-acik", CivConfig(aging=AGING_ON), bol60[0], layout=v03, sim=bol60[1]),
        CivCondition("AG-Av-kapali", CivConfig(), layout=v03),
        CivCondition("AG-Av-acik", CivConfig(aging=AGING_ON), layout=v03),  # = F-V03
        # A, C, D — FF sosyal ağ, homojen besin
        CivCondition("FULL", FULL, layout=ff, forks=("comm_off", "scrambled", "share_off")),
        CivCondition("COMM-OFF", replace(FULL, comm=CommConfig(mode="off")), layout=ff, forks=("share_off",)),
        CivCondition("SCRAMBLED", replace(FULL, comm=CommConfig(mode="scrambled")), layout=ff, forks=("comm_off",)),
        CivCondition("SHARE-OFF", replace(FULL, share=ShareConfig(False)), layout=ff, forks=("comm_off", "scrambled")),
        CivCondition("NONE", no_social, layout=ff),
        CivCondition("ETA-50", replace(FULL, share=ShareConfig(True, efficiency=0.5)), layout=ff, forks=("share_off",)),
        CivCondition("RANDOM-BIRTH", replace(FULL, placement="random"), layout=ff, forks=("share_off",)),
        # A — pozitif kontrol: sabit anlamlı besin çağrısı (kural tabanlı)
        CivCondition("SIGNALER", replace(FULL, share=ShareConfig(False)), founders=sig, layout=ff, forks=("comm_off", "scrambled")),
        CivCondition("SIGNALER-DEAF", no_social, founders=sig, layout=ff),
        # B — hafıza, hareketli yamalar, iletişim/paylaşım yok
        CivCondition("B-FF", moving, layout=ff),
        CivCondition("B-RNN", moving, layout=rnn, forks=("memory_reset", "memory_shuffle")),
        CivCondition("B-FF12", moving, layout=ff12),
        # F — tam V0.4 (RNN + iletişim + paylaşım) — karşılaştırma: AG-Av-acik
        CivCondition("F-V04", FULL, layout=rnn, forks=("comm_off", "scrambled", "share_off", "memory_shuffle")),
    ]
    # keşif: çevre senaryoları (tam V0.4 FF)
    for name, sc in (("S-patches", ScenarioConfig(food="patches")), ("S-moving", ScenarioConfig(food="moving")),
                     ("S-cycles", ScenarioConfig(food="cycles")),
                     ("S-hazard", ScenarioConfig(hazards=((250.0, 350.0, 120.0, 1.0), (750.0, 350.0, 120.0, 1.0))))):
        c.append(CivCondition(name, replace(FULL, scenario=sc), layout=ff, forks=("comm_off", "share_off")))
    return {x.name: x for x in c}


EXPERIMENTS = {
    "pilot": ["FULL", "NONE", "SCRAMBLED", "SIGNALER", "SIGNALER-DEAF", "B-RNN", "AG-K60-acik"],
    "AG": ["AG-K60-kapali", "AG-K60-acik", "AG-Av-kapali", "AG-Av-acik"],
    "A": ["FULL", "COMM-OFF", "SCRAMBLED", "SIGNALER", "SIGNALER-DEAF"],
    "B": ["B-FF", "B-RNN", "B-FF12"],
    "C": ["FULL", "SHARE-OFF", "ETA-50", "COMM-OFF", "NONE"],
    "D": ["FULL", "RANDOM-BIRTH"],
    "F": ["F-V04", "AG-Av-acik"],
    "S": ["S-patches", "S-moving", "S-cycles", "S-hazard"],
}
EXPERIMENTS["main"] = list(dict.fromkeys(EXPERIMENTS["AG"] + EXPERIMENTS["A"] + EXPERIMENTS["B"] + EXPERIMENTS["C"]
                                         + EXPERIMENTS["D"] + EXPERIMENTS["F"]))


# ------------------------------------------------------------- ölçümler
def _win_rate(series: dict, key: str, t0: float, t1: float) -> float:
    """Birikimli serinin [t0, t1] artışı / birey-saniye."""
    t = series["time"]
    i0 = int(np.searchsorted(t, t0, side="left"))
    i1 = int(np.searchsorted(t, t1, side="right")) - 1
    if i1 <= i0:
        return float("nan")
    ind_s = float(np.sum(series["pop"][i0 + 1: i1 + 1] * np.diff(t[i0: i1 + 1])))
    return float((series[key][i1] - series[key][i0]) / ind_s) if ind_s > 0 else float("nan")


def _win_mean(series: dict, key: str, t0: float) -> float:
    m = series["time"] >= t0
    v = series[key][m]
    return float(np.nanmean(v)) if m.any() and np.isfinite(v).any() else float("nan")


def civ_summary(w: CivWorld, duration: float) -> dict:
    m = evo_summary(w, duration)
    s = w.evo.arrays()
    D = duration
    late0, early1 = 2 * D / 3, D / 3
    reg = w.registry
    kinds = np.asarray(reg.kind)
    live = w.living()
    m.update({
        "aging_deaths": int(w.n_aging_deaths),
        "starvation_deaths": int(w.n_starvation_deaths),
        "signal_mean_late": _win_mean(s, "signal_mean", late0),
        "signal_active_late": _win_mean(s, "signal_active", late0),
        "food_rate_early": _win_rate(s, "eats", 0.0, early1),
        "food_rate_late": _win_rate(s, "eats", late0, D),
        "share_rate_early": _win_rate(s, "share_sent", 0.0, early1),
        "share_rate_late": _win_rate(s, "share_sent", late0, D),
        "signal_cost_rate_late": _win_rate(s, "signal_cost", late0, D),
        "hidden_norm_late": _win_mean(s, "hidden_norm", late0),
        "comm_pairs_late": _win_mean(s, "comm_pairs", late0),
        "share_loss_total": float(w.ledger.share_loss.sum()),
        "signal_cost_total": float(w.ledger.signal.sum()),
    })
    # genotip yoklamaları (yalnızca sosyal ağlı neural bireyler)
    if w.social:
        founders = [i for i in range(w.n_founders) if kinds[i] == KIND_NEURAL]
        live_n = live[w.brain.kinds[live] == KIND_NEURAL]
        F = np.stack([reg.genome[i] for i in founders]) if founders else None
        for name, fn in (("spi", share_propensity), ("siglevel", signal_level)):
            m[f"{name}_founder"] = float(fn(F, w.layout, w.cfg).mean()) if F is not None else float("nan")
            m[f"{name}_end"] = float(fn(w.genomes[live_n], w.layout, w.cfg).mean()) if live_n.size else float("nan")
            m[f"d_{name}"] = m[f"{name}_end"] - m[f"{name}_founder"]
        nid = np.flatnonzero(kinds == KIND_NEURAL)
        off = np.asarray(reg.n_offspring, dtype=float)
        if nid.size >= 3:
            z = share_propensity(np.stack([reg.genome[i] for i in nid]), w.layout, w.cfg)
            m["price_spi"] = float(np.mean((off[nid] - off[nid].mean()) * (z - z.mean())) / off[nid].mean()) if off[nid].mean() > 0 else float("nan")
        else:
            m["price_spi"] = float("nan")
    # bireysel yaşam boyu paylaşım ↔ yavru (ölmüş bireyler, koşu içi Spearman). Uzun yaşayan hem daha çok verir
    # hem daha çok ürer: bu yüzden birincil ölçüt ORANLARLA (yaşam süresine bölünmüş), ömür ≥ 60 s
    dead = np.flatnonzero(~np.isnan(np.asarray(reg.death)))
    if dead.size >= 10 and w.social:
        so, si = np.asarray(reg.life["share_out"])[dead], np.asarray(reg.life["share_in"])[dead]
        off = np.asarray(reg.n_offspring, float)[dead]
        life = (np.asarray(reg.death) - np.asarray(reg.birth))[dead]
        m["rho_give_offspring"] = spearman(so, off)
        m["rho_recv_offspring"] = spearman(si, off)
        ok = life >= 60.0
        m["rho_give_rate_offspring_rate"] = spearman(so[ok] / life[ok], off[ok] / life[ok]) if ok.sum() >= 10 else float("nan")
        m["rho_recv_rate_offspring_rate"] = spearman(si[ok] / life[ok], off[ok] / life[ok]) if ok.sum() >= 10 else float("nan")
    # sosyal ağ (son üçte bir)
    R = w.social_rec
    sh = R.window("share", late0, D + 1)
    ct = R.window("contact", late0, D + 1)
    root = np.asarray(reg.root)
    m["share_reciprocity_late"] = reciprocity_weighted(sh)
    null = proximity_null(sh, ct)
    m["share_reciprocity_null"] = reciprocity_weighted(null)
    m["share_reciprocity_excess"] = m["share_reciprocity_late"] - m["share_reciprocity_null"]
    fd = flow_decomposition(sh)
    m["share_reciprocated_frac"] = fd["reciprocated"] / fd["total"] if fd["total"] > 0 else float("nan")
    m["share_kin_frac"] = same_group_fraction(sh, lambda i: root[i])
    m["share_kin_null"] = same_group_fraction(null, lambda i: root[i])
    m["share_kin_excess"] = m["share_kin_frac"] - m["share_kin_null"]
    m["contact_kin_frac"] = same_group_fraction(ct, lambda i: root[i])
    # yakın akrabalık: en yakın ortak ataya ≤ 2 nesil (ebeveyn–yavru, kardeş, büyükebeveyn, yeğen…). Kurucu soyu
    # çoğu koşuda tek soy sabitlendiği için kaba kalır; bu ölçüt soy içindeki yakınlığı ayırır.
    close = _close_kin_fn(reg)
    m["share_closekin_frac"] = same_group_pair_fraction(sh, close)
    m["share_closekin_null"] = same_group_pair_fraction(null, close)
    m["share_closekin_excess"] = m["share_closekin_frac"] - m["share_closekin_null"]
    gd = _gdist_fn(reg, w.layout.n_brain)
    m["share_gdist"] = weighted_pair_mean(sh, gd)
    m["share_gdist_null"] = weighted_pair_mean(null, gd)
    # sömürü: yaşam boyu aldığının %5'inden azını veren "alıcılar"ın payı
    if w.social:
        so_all = np.asarray(reg.life["share_out"], float)
        si_all = np.asarray(reg.life["share_in"], float)
        for s_ in live:  # yaşayanların ömür değerleri henüz kayıtta değil
            i = int(w.slot_id[s_])
            ls = w._life_stats(s_)
            so_all[i], si_all[i] = ls["share_out"], ls["share_in"]
        so_all, si_all = np.nan_to_num(so_all), np.nan_to_num(si_all)
        taker = si_all > 0
        tot_in = si_all.sum()
        m["exploit_frac_received"] = float(si_all[taker & (so_all < 0.05 * si_all)].sum() / tot_in) if tot_in > 0 else float("nan")
        m["giving_gini"] = gini(so_all)
    ctu = undirected(ct)
    nodes = {n for e in ctu for n in e}
    comms, Q = communities(ctu, seed=0)
    rng = np.random.default_rng(0)
    Qn = [communities(weight_shuffled(ctu, rng), seed=0)[1] for _ in range(5)] if ctu else []
    m["contact_modularity"] = Q
    m["contact_modularity_null"] = float(np.nanmean(Qn)) if Qn else float("nan")
    m["contact_density"] = density(ctu, len(nodes))
    m["n_communities"] = len(comms)
    # sinyal bilgisi
    info = signal_information(R.signal_hist(late0, D + 1))
    m["I_food_bits"] = info["I_food"]["mi_bits"]
    m["I_food_p"] = info["I_food"]["p_value"]
    m["I_energy_bits"] = info["I_energy"]["mi_bits"]
    m["I_energy_p"] = info["I_energy"]["p_value"]
    m["H_signal_bits"] = info["H_signal"]
    m["frac_silent_late"] = info["frac_silent"]
    info0 = signal_information(R.signal_hist(0.0, early1))
    m["I_food_bits_early"] = info0["I_food"]["mi_bits"]
    m["I_energy_bits_early"] = info0["I_energy"]["mi_bits"]
    return m


def _close_kin_fn(reg, k: int = 2):
    cache: dict[int, dict[int, int]] = {}

    def anc(i):  # {ata: nesil uzaklığı}, k'ya kadar
        if i not in cache:
            d, j, g = {i: 0}, i, 0
            while g < k and reg.parent[j] >= 0:
                j, g = reg.parent[j], g + 1
                d[j] = g
            cache[i] = d
        return cache[i]

    def close(a, b):
        A, B = anc(a), anc(b)
        common = set(A) & set(B)
        return bool(common) and min(max(A[c], B[c]) for c in common) <= k

    return close


def _gdist_fn(reg, n_brain: int):
    def gd(a, b):
        return float(np.linalg.norm(reg.genome[a][:n_brain] - reg.genome[b][:n_brain]))

    return gd


def same_group_pair_fraction(edges: dict, pair_pred) -> float:
    tot = sum(edges.values())
    if tot <= 0:
        return float("nan")
    return sum(v for (a, b), v in edges.items() if pair_pred(a, b)) / tot


def weighted_pair_mean(edges: dict, pair_fn) -> float:
    tot = sum(edges.values())
    if tot <= 0:
        return float("nan")
    return sum(v * pair_fn(a, b) for (a, b), v in edges.items()) / tot


# ---------------------------------------------------------- fork kolları
def _apply_arm(f: CivWorld, arm: str) -> None:
    civ = f.civ
    if arm == "comm_off":
        civ = replace(civ, comm=replace(civ.comm, mode="off"))
    elif arm == "scrambled":
        civ = replace(civ, comm=replace(civ.comm, mode="scrambled"))
    elif arm == "share_off":
        civ = replace(civ, share=replace(civ.share, enabled=False))
    elif arm == "memory_reset":
        f.brain.memory_ablation = True
    elif arm == "memory_shuffle":
        f.brain.memory_shuffle_rng = np.random.default_rng(f.cfg.seed + 99)
    elif arm != "intact":
        raise ValueError(arm)
    f.civ = civ
    f.comm.set_config(civ.comm)


def fork_metrics(w: CivWorld, arm: str, seconds: float = FORK_S) -> dict:
    f = copy.deepcopy(w)
    _apply_arm(f, arm)
    led = f.ledger
    e0, b0 = int(led.eaten.sum()), len(f.registry)
    d0 = f.n_aging_deaths + f.n_starvation_deaths
    s0 = float(led.share_out.sum())
    ind_s = 0.0
    for _ in range(round(seconds / f.cfg.dt)):
        if f.extinct:
            break
        f.step()
        ind_s += f.population.alive.sum() * f.cfg.dt
    return {"food_per_ind_s": (int(led.eaten.sum()) - e0) / ind_s if ind_s else float("nan"),
            "births": len(f.registry) - b0, "deaths": f.n_aging_deaths + f.n_starvation_deaths - d0,
            "pop_end": int(f.population.alive.sum()), "ind_s": ind_s,
            "share_per_ind_s": (float(led.share_out.sum()) - s0) / ind_s if ind_s else float("nan"),
            "mean_energy_end": float(f.population.energy[f.population.alive].mean()) if f.population.alive.any() else float("nan")}


SERIES_KEYS = ("pop", "births", "deaths", "ri_mean", "diversity", "lineage_entropy", "mean_speed", "mean_gen",
               "mean_energy", "food", "n_cheater", "n_signaler", "signal_mean", "signal_active", "share_sent",
               "signal_cost", "comm_pairs", "hidden_norm", "aging_deaths", "food_scale", "spi_mean", "siglevel_mean")


def _series(w: CivWorld, duration: float, every: float = 10.0) -> dict:
    s = w.evo.arrays()
    n_full = int(round(duration / every)) + 1
    out = {}
    for k in SERIES_KEYS:
        v = s[k]
        fill = 0.0 if k in ("pop", "n_cheater", "n_signaler") else (v[-1] if k in ("births", "deaths", "share_sent", "signal_cost", "aging_deaths") else np.nan)
        out[k] = np.concatenate([v, np.full(max(n_full - len(v), 0), fill)])[:n_full]
    return out


def _run_task(args) -> dict:
    cond, seed, duration = args
    w = CivWorld(cond.sim_config(seed), cond.eco, cond.founders, cond.layout, cond.civ)
    steps = round(duration / w.cfg.dt)
    t0 = time.perf_counter()
    w.run(steps, stop_on_extinction=True)
    wall = time.perf_counter() - t0
    m = civ_summary(w, duration)
    m["wall_s"] = wall
    forks = {}
    if cond.forks and not w.extinct:
        base = fork_metrics(w, "intact")
        forks["intact"] = base
        for arm in cond.forks:
            forks[arm] = fork_metrics(w, arm)
            for k in ("food_per_ind_s", "births", "deaths", "pop_end", "share_per_ind_s", "mean_energy_end"):
                m[f"fork_{arm}_{k}_diff"] = forks[arm][k] - base[k]
        for k in ("food_per_ind_s", "births", "deaths", "pop_end"):
            m[f"fork_intact_{k}"] = base[k]
    return {"condition": cond.name, "seed": int(seed), "metrics": m, "series": _series(w, duration), "forks": forks,
            "events": [e for e in w.events.events if e["type"] != "lineage_extinct"]}


# ------------------------------------------------- Deney E: bedavacı istilası
def _new_lineage(chain: list[int], marked: set, birth, t_pick: float) -> bool:
    """Zincirdeki HERHANGİ bir işaretli birey için: zincir orada bitiyorsa ya da ondan sonraki ilk yavru
    müdahaleden SONRA (> t_pick; müdahale adımında doğanlar dönüşümden önce doğdu) doğmuşsa → yeni soy."""
    for k, i in enumerate(chain):
        if i in marked and (k == len(chain) - 1 or birth[chain[k + 1]] > t_pick):
            return True
    return False


def invasion_task(args) -> dict:
    """Evrimleşmiş popülasyona k bedavacı sok (kopya üzerinde) ve frekansını izle; kontrol kolu aynı k bireyi
    yalnızca İŞARETLER (davranış değişmez). İki kol aynı RNG durumundan başlar."""
    cond, seed, duration, k, follow_s = args
    w = CivWorld(cond.sim_config(seed), cond.eco, cond.founders, cond.layout, cond.civ)
    w.run(round(duration / w.cfg.dt), stop_on_extinction=True)
    out = {"condition": cond.name, "seed": int(seed), "arms": {}}
    if w.extinct:
        return out
    live = w.living()
    neural = live[w.brain.kinds[live] == KIND_NEURAL]
    if neural.size < k:
        return out
    pick = np.random.default_rng(int(seed) + 7).choice(neural, size=k, replace=False)
    t_pick = w.time
    for arm in ("marker", "cheater"):
        f = copy.deepcopy(w)
        ids = [int(f.slot_id[s]) for s in pick]
        if arm == "cheater":
            for s in pick:
                f.brain.kinds[s] = KIND_CHEATER
                f.registry.kind[int(f.slot_id[s])] = KIND_CHEATER
        marked = set(ids)
        traj = []
        steps = round(follow_s / f.cfg.dt)
        every = round(60.0 / f.cfg.dt)
        led = f.ledger
        s0 = float(led.share_out.sum())
        for st in range(steps + 1):
            if st % every == 0:
                lv = f.living()
                if lv.size == 0:
                    traj.append((st * f.cfg.dt, 0, 0, 0, 0))
                    break
                ids_lv = [int(f.slot_id[s]) for s in lv]
                anc = [f.registry.ancestry(i) for i in ids_lv]
                n_m = sum(1 for a in anc if marked.intersection(a))
                # sonradan eklenen ölçüt: 5 birey + yalnızca müdahaleden SONRA doğan yavruları üzerinden inen torunlar.
                # Zincirde işaretli bireyin ardından gelen ilk yavru t_pick'ten sonra doğmuş olmalı. Önceden doğmuş
                # yavrular VE onların torunları hariç. Bedavacı kolunda bu tam olarak bedavacı türündeki canlılardır.
                n_new = sum(1 for a in anc if _new_lineage(a, marked, f.registry.birth, t_pick))
                n_kind = int(np.sum(f.brain.kinds[lv] == KIND_CHEATER))
                traj.append((st * f.cfg.dt, int(lv.size), n_m, n_new, n_kind))
            if st < steps:
                f.step()
        out["arms"][arm] = {"traj": traj, "share_per_s": (float(led.share_out.sum()) - s0) / follow_s,
                            "final_frac": traj[-1][2] / traj[-1][1] if traj[-1][1] else float("nan"),
                            "final_frac_new": traj[-1][3] / traj[-1][1] if traj[-1][1] else float("nan"),
                            "pop_end": traj[-1][1]}
    return out


# ---------------------------------------------------------- toplu koşucu
def run_conditions(conds, seeds, duration, workers=0, log=print):
    tasks = [(c, s, duration) for c in conds for s in seeds]
    log(f"[civ] {len(conds)} koşul × {len(seeds)} seed = {len(tasks)} koşu, {duration:g} s/koşu")
    t0 = time.perf_counter()
    with Evaluator(workers or default_workers(), task=_run_task) as ev:
        res = ev.map(tasks)
    log(f"[civ] bitti: {time.perf_counter() - t0:.0f} s")
    return res


def summarize(results: list[dict]) -> dict:
    conds = list(dict.fromkeys(r["condition"] for r in results))
    keys = list(dict.fromkeys(k for r in results for k in r["metrics"]))
    nan = float("nan")
    by = {c: sorted((r for r in results if r["condition"] == c), key=lambda r: r["seed"]) for c in conds}
    return {"conditions": {c: {k: describe([r["metrics"].get(k, nan) for r in by[c]]) for k in keys} for c in conds}}


def write_outputs(out: Path, results: list[dict], duration: float, seeds) -> None:
    out.mkdir(parents=True, exist_ok=True)
    keys = list(dict.fromkeys(k for r in results for k in r["metrics"]))
    with (out / "runs.csv").open("w", newline="") as f:
        wr = csv.writer(f)
        wr.writerow(["condition", "seed", *keys])
        for r in results:
            wr.writerow([r["condition"], r["seed"], *(r["metrics"].get(k, float("nan")) for k in keys)])
    allc = conditions()
    conds = list(dict.fromkeys(r["condition"] for r in results))
    meta = {"duration_s": duration, "seeds": list(seeds), "conditions": {c: allc[c].describe() for c in conds if c in allc}}
    (out / "summary.json").write_text(json.dumps({"meta": meta, **summarize(results)}, indent=1, ensure_ascii=False, default=float))
    arrays = {}
    for c in conds:
        rs = [r for r in results if r["condition"] == c]
        for k in SERIES_KEYS:
            arrays[f"{c}__{k}"] = np.stack([r["series"][k] for r in rs])
        arrays[f"{c}__seeds"] = np.array([r["seed"] for r in rs])
    np.savez_compressed(out / "series.npz", **arrays)
    (out / "forks.json").write_text(json.dumps([{"condition": r["condition"], "seed": r["seed"], "forks": r["forks"]}
                                                for r in results if r["forks"]], ensure_ascii=False, default=float))
    with (out / "events.jsonl").open("w") as f:
        for r in results:
            for e in r["events"]:
                f.write(json.dumps({"condition": r["condition"], "seed": r["seed"], **e}, ensure_ascii=False, default=float) + "\n")


def main(argv=None) -> None:
    p = argparse.ArgumentParser(prog="aether civ", description="V0.4 medeniyet deneyleri (headless, paralel)")
    p.add_argument("--exp", choices=list(EXPERIMENTS))
    p.add_argument("--conditions", nargs="+")
    p.add_argument("--seeds", type=int, default=30)
    p.add_argument("--seed-set", choices=["test", "pilot"], default="test")
    p.add_argument("--duration", type=float, default=3600.0)
    p.add_argument("--workers", type=int, default=0)
    p.add_argument("--invasion", action="store_true", help="Deney E: bedavacı istilası (FULL koşulu)")
    p.add_argument("--invaders", type=int, default=5)
    p.add_argument("--follow", type=float, default=1800.0)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args(argv)
    pool = V04_TEST_SEEDS if a.seed_set == "test" else V04_PILOT_SEEDS
    seeds = pool[: a.seeds]
    allc = conditions()
    if a.invasion:
        names = a.conditions or ["FULL"]
        tasks = [(allc[n], s, a.duration, a.invaders, a.follow) for n in names for s in seeds]
        print(f"[civ-E] {len(tasks)} istila koşusu ({a.duration:g} s evrim + {a.follow:g} s izleme)")
        t0 = time.perf_counter()
        with Evaluator(a.workers or default_workers(), task=invasion_task) as ev:
            res = ev.map(tasks)
        print(f"[civ-E] bitti: {time.perf_counter() - t0:.0f} s")
        a.out.mkdir(parents=True, exist_ok=True)
        (a.out / "invasion.json").write_text(json.dumps({"duration_s": a.duration, "follow_s": a.follow, "k": a.invaders,
                                                         "seeds": list(seeds), "runs": res}, ensure_ascii=False, default=float))
        ok = [r for r in res if r["arms"]]
        d = [r["arms"]["cheater"]["final_frac"] - r["arms"]["marker"]["final_frac"] for r in ok]
        print(f"[civ-E] bedavacı − işaretli son pay: {describe(d)}")
        return
    names = a.conditions or EXPERIMENTS[a.exp or "main"]
    res = run_conditions([allc[n] for n in names], seeds, a.duration, a.workers)
    write_outputs(a.out, res, a.duration, seeds)
    S = summarize(res)["conditions"]
    for c, m in S.items():
        print(f"{c:14s} yok oluş {m['extinct']['mean']:.2f}  pop {m['pop_mean_late']['mean']:6.1f}  RMST {m['rmst_600']['mean']:5.0f}  "
              f"nesil {m['max_gen']['mean']:4.1f}  paylaşım/s {m.get('share_rate_late', {}).get('mean', float('nan')):.4f}  "
              f"sinyal {m.get('signal_mean_late', {}).get('mean', float('nan')):.3f}  I_besin {m.get('I_food_bits', {}).get('mean', float('nan')):.4f}")
    print(f"[civ] çıktılar → {a.out}")


if __name__ == "__main__":
    main()
