"""Tasarım optimizasyonu: **yapay seçilim** (mühendislik hedeflerine göre seçim).

V0.3–V0.4'teki doğal seçilimden farklıdır. Orada üreme başarısı ekolojiden doğuyordu ve
"fitness" yalnız sonradan ölçülen bir nicelikti. Burada seçimi açıkça yazılmış amaç
fonksiyonları ve kısıtlar yapar.

Kollar (aynı bölüm bütçesi):
    ref           sabit referans gövde + klasik kontrolcü (optimizasyon yok, yalnız değerlendirme)
    brain         sabit referans gövde, sinir ağı kontrolcü evrimleşir
    body          gövde evrimleşir, klasik kontrolcü SABİT ("genel kontrolcü")
    coevo         gövde + sinir ağı birlikte evrimleşir
    coevo_classic gövde + klasik kontrolcünün 8 parametresi birlikte evrimleşir
    random        rastgele gövde + rastgele sinir ağı, bütçe bitene kadar örnekleme

Amaçlar (küçültülür), K eğitim parkuru üzerinden:
    f1 = ortalama hedef açığı (başarıda 0; değilse d_son/d_0)
    f2 = ortalama süre / t_max (başarısızlıkta 1)
    f3 = log10(enerji / ilerleme) [J/m]; başarısız bölümün enerjisi t_max'a uzatılır (sim.py)
Kısıt ihlali CV = 10·statik + ortalama dinamik ihlal. Statik ihlalli aday SİMÜLE EDİLMEZ ve
bütçeden bölüm harcamaz; görev başarısızlığı ile kısıt ihlali ayrı tutulur.

Seçilen tasarım (ön kayıtlı kural): CV = 0 olan, eğitimde değerlendirilmiş adaylar içinde
önce en çok başarılı parkur, sonra en küçük f1, sonra f2, sonra f3.
"""

from __future__ import annotations

import math
import os
import pickle
import time
from dataclasses import dataclass, field

import numpy as np

from aether.learning.es import OpenAIES
from aether.morpho.body import build_robot
from aether.morpho.control import ClassicController, NeuralController
from aether.morpho.genome import N_GENES, REFERENCE_CONVENTIONAL, Lineage, encode, mutate
from aether.morpho.pareto import crowding_distance, hypervolume, nondominated_sort
from aether.morpho.sim import SimSettings, run_episode
from aether.morpho.worlds import ENVIRONMENTS, Course, Perturb

ARMS = ("ref", "brain", "body", "coevo", "coevo_classic", "random")
ARM_INDEX = {a: i for i, a in enumerate(ARMS)}
REF_BODY = encode(REFERENCE_CONVENTIONAL)

# klasik kontrolcü parametre aralıkları (coevo_classic): [0, 1] ↔ fiziksel
CLASSIC_RANGES = {"k_beta": (0.3, 4.0), "k_obs": (0.0, 3.0), "v": (0.2, 1.0), "d_slow": (0.3, 3.0), "k_goal": (0.0, 2.0),
                  "r_safe": (0.2, 0.8), "r_free": (0.3, 2.0), "f_min": (0.0, 0.5)}
CLASSIC_KEYS = tuple(CLASSIC_RANGES)


def classic_decode(z: np.ndarray) -> dict:
    return {k: lo + float(np.clip(v, 0, 1)) * (hi - lo) for (k, (lo, hi)), v in zip(CLASSIC_RANGES.items(), z)}


def classic_encode(p: dict) -> np.ndarray:
    return np.array([(p[k] - lo) / (hi - lo) for k, (lo, hi) in CLASSIC_RANGES.items()])


CLASSIC_DEFAULT = classic_encode(ClassicController.DEFAULTS)


def make_controller(arm: str, robot, brain):
    fov = robot.genes["sensor_fov"]
    if arm in ("ref", "body"):
        return ClassicController(fov)
    if arm == "coevo_classic":
        return ClassicController(fov, **classic_decode(brain))
    return NeuralController(brain)


# ------------------------------------------------------------------ aday
@dataclass
class Cand:
    id: int
    body: np.ndarray
    brain: np.ndarray | None
    parents: tuple = ()
    gen: int = 0
    op: str = "init"
    F: np.ndarray = field(default_factory=lambda: np.full(3, np.inf))
    cv: float = math.inf
    cost: int = 0
    m: dict = field(default_factory=dict)

    def summary(self) -> dict:
        return {"id": self.id, "parents": list(self.parents), "gen": self.gen, "op": self.op, "body": self.body.tolist(),
                "F": self.F.tolist(), "cv": self.cv, "cost": self.cost, **self.m}


def evaluate(arm: str, body: np.ndarray, brain, courses: list[Course], perturb: Perturb | None = None,
             settings: SimSettings = SimSettings(), keep_episodes: bool = False) -> dict:
    """Bir tasarımı parkurlarda değerlendir. Statik ihlalde simülasyon yok (maliyet 0)."""
    rb = build_robot(body)
    static = rb.violation_total
    out = {"static_viol": static, "mass": rb.mass, "cost_eur": rb.cost, "feasible_static": rb.feasible}
    if not rb.feasible:
        out.update(F=np.array([1.0, 1.0, 4.0]), cv=10.0 * static + 1.0, cost=0, n_success=0, episodes=[])
        return out
    ctl = make_controller(arm, rb, brain)
    eps = [run_episode(rb, ctl, c, perturb, settings) for c in courses]
    E = sum(e["energy_J_tmax"] for e in eps)
    prog = sum(e["progress"] for e in eps)
    F = np.array([np.mean([e["shortfall"] for e in eps]), np.mean([e["time"] / e["t_max"] for e in eps]),
                  math.log10(max(E / max(prog, 0.05 * len(eps)), 1e-3))])
    dyn = float(np.mean([e["violation"] for e in eps]))
    out.update(F=F, cv=dyn, cost=len(eps), n_success=int(sum(e["success"] for e in eps)),
               success_rate=float(np.mean([e["success"] for e in eps])),
               time_succ=float(np.mean([e["time"] for e in eps if e["success"]])) if any(e["success"] for e in eps) else math.nan,
               jpm=E / max(prog, 0.05 * len(eps)), tipped=int(sum(e["tipped"] for e in eps)),
               stuck=int(sum(e["stuck"] for e in eps)), collisions=int(sum(e["collisions"] for e in eps)),
               slip=float(np.mean([e["slip_mean"] for e in eps])), dyn_viol=dyn,
               viol_kinds=[k for e in eps for k, v in e["violations"].items() if v > 0],
               anomaly=int(sum(bool(e["anomaly"]) for e in eps)))
    out["episodes"] = [_slim(e) for e in eps] if keep_episodes else []
    return out


def _slim(e: dict) -> dict:
    return {k: e[k] for k in ("course", "success", "time", "t_max", "shortfall", "progress", "energy_J", "energy_J_tmax", "J_per_m",
                              "tipped", "stuck", "slip_mean", "collisions", "max_tilt", "violation", "anomaly", "v_max")} | {
        "valid_success": bool(e["success"] and e["violation"] <= 0),
        "viol_kinds": [k for k, v in e["violations"].items() if v > 0],
        "peak_wheel_torque": max(e["ledger"]["peak_wheel_torque"]), "rms_wheel_torque": max(e["ledger"]["rms_wheel_torque"]),
        "peak_motor_power": e["ledger"]["peak_motor_power"], "thermal_max": e["ledger"]["thermal_max"],
        "peak_batt_current": e["ledger"]["peak_batt_current"]}


def selection_key(c: Cand):
    """Ön kayıtlı seçim kuralı: (−başarı sayısı, f1 hedef açığı, f2 süre, f3 enerji). Küçük olan iyi.
    (f1, hiçbir adayın başarılı olmadığı koşularda hedefe en yakın tasarımı seçer.)"""
    return (-c.m.get("n_success", 0), float(c.F[0]), float(c.F[1]), float(c.F[2]))


def select_best(archive: list[Cand]) -> Cand | None:
    ok = [c for c in archive if c.cv <= 0 and c.cost > 0]
    return min(ok, key=selection_key) if ok else None


# --------------------------------------------------------------- varyasyon
def sbx(a: np.ndarray, b: np.ndarray, rng, eta: float = 15.0, p_var: float = 0.5):
    """Benzetimli ikili çaprazlama ([0, 1] sınırlı)."""
    c1, c2 = a.copy(), b.copy()
    for i in range(len(a)):
        if rng.random() > p_var or abs(a[i] - b[i]) < 1e-14:
            continue
        u = rng.random()
        beta = (2 * u) ** (1 / (eta + 1)) if u <= 0.5 else (1 / (2 * (1 - u))) ** (1 / (eta + 1))
        x1, x2 = 0.5 * ((1 + beta) * a[i] + (1 - beta) * b[i]), 0.5 * ((1 - beta) * a[i] + (1 + beta) * b[i])
        c1[i], c2[i] = np.clip(x1, 0, 1), np.clip(x2, 0, 1)
    return c1, c2


def poly_mutation(x: np.ndarray, rng, eta: float = 20.0, p: float | None = None) -> np.ndarray:
    x = x.copy()
    p = 1.0 / len(x) if p is None else p
    for i in range(len(x)):
        if rng.random() >= p:
            continue
        u = rng.random()
        if u < 0.5:
            d = (2 * u + (1 - 2 * u) * (1 - x[i]) ** (eta + 1)) ** (1 / (eta + 1)) - 1
        else:
            d = 1 - (2 * (1 - u) + 2 * (u - 0.5) * x[i] ** (eta + 1)) ** (1 / (eta + 1))
        x[i] = float(np.clip(x[i] + d, 0, 1))
    return x


@dataclass(frozen=True)
class OptConfig:
    pop: int = 32
    k_train: int = 3
    budget: int = 3000  # bölüm (episode)
    p_cross: float = 0.9
    sbx_eta: float = 15.0
    pm_eta: float = 20.0
    brain_sigma: float = 0.04  # sinir ağı Gauss mutasyonu (bütün ağırlıklar)
    motor_resample: float = 0.05
    nn_init_scale: float = 0.5
    optimizer: str = "nsga2"  # nsga2 | es (yalnız brain kolu) | random
    es_sigma: float = 0.05
    es_lr: float = 0.03


class Run:
    """Tek bir bağımsız optimizasyon tekrarı (istatistik birimi). Checkpoint'ten devam edebilir."""

    def __init__(self, arm: str, env: str, run_seed: int, cfg: OptConfig = OptConfig(), ckpt: str | None = None):
        if arm not in ARMS or arm == "ref":
            raise ValueError(f"kol: {ARMS[1:]}")
        self.arm, self.env, self.seed, self.cfg, self.ckpt = arm, env, run_seed, cfg, ckpt
        self.courses = ENVIRONMENTS[env].train(run_seed, cfg.k_train)
        # Ortak rastgele sayılar: aynı koşu seed'inde bütün kollar aynı ilk sinir ağlarını ve gövdeleri çeker
        self.rng_brain = np.random.default_rng([run_seed, 1])
        self.rng_body = np.random.default_rng([run_seed, 2])
        self.rng = np.random.default_rng([run_seed, 3, ARM_INDEX[arm]])
        self.lineage = Lineage()
        self.archive: list[Cand] = []
        self.pop: list[Cand] = []
        self.used = 0
        self.gen = 0
        self.curve: list[dict] = []
        self.t_eval = 0.0
        self.es = None

    # ------------------------------------------------------------ yardımcı
    @property
    def body_free(self) -> bool:
        return self.arm in ("body", "coevo", "coevo_classic", "random")

    @property
    def brain_kind(self) -> str | None:
        return {"brain": "nn", "coevo": "nn", "random": "nn", "coevo_classic": "classic"}.get(self.arm)

    def _random_body(self) -> np.ndarray:
        for _ in range(10_000):
            x = self.rng_body.random(N_GENES)
            if build_robot(x).feasible:
                return x
        raise RuntimeError("uygulanabilir gövde bulunamadı")

    def _random_brain(self):
        if self.brain_kind == "nn":
            return NeuralController.init_params(self.rng_brain, self.cfg.nn_init_scale)
        if self.brain_kind == "classic":
            return np.clip(CLASSIC_DEFAULT + 0.15 * self.rng_brain.standard_normal(len(CLASSIC_KEYS)), 0, 1)
        return None

    def _new(self, body, brain, parents=(), op="init") -> Cand:
        c = Cand(self.lineage.new_id(), np.asarray(body, float), None if brain is None else np.asarray(brain, float),
                 tuple(parents), self.gen, op)
        return c

    def _eval(self, cands: list[Cand]) -> list[Cand]:
        """Bütçeyi aşmadan değerlendir; sığmayanlar atılır."""
        done = []
        for c in cands:
            if self.used >= self.cfg.budget:
                break
            rb_ok = build_robot(c.body).feasible
            if rb_ok and self.used + self.cfg.k_train > self.cfg.budget:
                break
            t0 = time.perf_counter()
            r = evaluate(self.arm, c.body, c.brain, self.courses)
            self.t_eval += time.perf_counter() - t0
            c.F, c.cv, c.cost = r["F"], r["cv"], r["cost"]
            c.m = {k: v for k, v in r.items() if k not in ("F", "cv", "cost", "episodes")}
            self.used += c.cost
            self.lineage.add(_ind(c))
            self.archive.append(c)
            done.append(c)
        return done

    # ------------------------------------------------------------ NSGA-II
    def _ranks(self, P: list[Cand]):
        F = np.array([c.F for c in P])
        CV = np.array([max(c.cv, 0.0) for c in P])
        fronts = nondominated_sort(F, CV)
        rank = np.empty(len(P), dtype=int)
        crowd = np.empty(len(P))
        for r, fr in enumerate(fronts):
            rank[fr] = r
            crowd[fr] = crowding_distance(F[fr]) if len(fr) else []
        return rank, crowd, fronts

    def _tournament(self, P, rank, crowd) -> int:
        i, j = self.rng.integers(len(P), size=2)
        if rank[i] != rank[j]:
            return int(i if rank[i] < rank[j] else j)
        return int(i if crowd[i] >= crowd[j] else j)

    def _offspring(self, n: int) -> list[Cand]:
        P = self.pop
        rank, crowd, _ = self._ranks(P)
        out = []
        while len(out) < n:
            a, b = P[self._tournament(P, rank, crowd)], P[self._tournament(P, rank, crowd)]
            ba, bb = a.body.copy(), b.body.copy()
            op = "mut"
            if self.body_free:
                if self.rng.random() < self.cfg.p_cross:
                    ba, bb = sbx(ba, bb, self.rng, self.cfg.sbx_eta)
                    op = "sbx+mut"
                ba = poly_mutation(ba, self.rng, self.cfg.pm_eta)
                bb = poly_mutation(bb, self.rng, self.cfg.pm_eta)
                mi = 6  # motor geni
                for x in (ba, bb):
                    if self.rng.random() < self.cfg.motor_resample:
                        x[mi] = self.rng.random()
            na, nb = a.brain, b.brain
            if self.brain_kind == "nn":
                na = a.brain + self.cfg.brain_sigma * self.rng.standard_normal(a.brain.size)
                nb = b.brain + self.cfg.brain_sigma * self.rng.standard_normal(b.brain.size)
            elif self.brain_kind == "classic":
                if self.rng.random() < self.cfg.p_cross:
                    na, nb = sbx(a.brain, b.brain, self.rng, self.cfg.sbx_eta)
                na = poly_mutation(na, self.rng, self.cfg.pm_eta, 1 / len(na))
                nb = poly_mutation(nb, self.rng, self.cfg.pm_eta, 1 / len(nb))
            parents_a = (a.id, b.id) if op.startswith("sbx") else (a.id,)
            parents_b = (b.id, a.id) if op.startswith("sbx") else (b.id,)
            out.append(self._new(ba if self.body_free else REF_BODY, na, parents_a, op))
            if len(out) < n:
                out.append(self._new(bb if self.body_free else REF_BODY, nb, parents_b, op))
        return out

    def _survive(self, P: list[Cand]) -> list[Cand]:
        rank, crowd, fronts = self._ranks(P)
        keep = []
        for fr in fronts:
            if len(keep) + len(fr) <= self.cfg.pop:
                keep += fr
            else:
                rest = sorted(fr, key=lambda i: -crowd[i])
                keep += rest[: self.cfg.pop - len(keep)]
                break
        return [P[i] for i in keep]

    # ------------------------------------------------------------ döngü
    def step(self) -> bool:
        """Bir nesil. Bütçe bittiyse False."""
        if self.used >= self.cfg.budget:
            return False
        if self.cfg.optimizer == "es":
            return self._es_step()
        if self.arm == "random":
            cands = [self._new(self.rng_body.random(N_GENES), self._random_brain(), (), "random") for _ in range(self.cfg.pop)]
            self._eval(cands)
        elif not self.pop:
            init = [self._new(self._random_body() if self.body_free else REF_BODY, self._random_brain()) for _ in range(self.cfg.pop)]
            if self.arm == "body":
                for c in init:
                    c.brain = None
            self.pop = self._eval(init)
        else:
            self.gen += 1
            kids = self._offspring(self.cfg.pop)
            if self.arm == "body":
                for c in kids:
                    c.brain = None
            kids = self._eval(kids)
            self.pop = self._survive(self.pop + kids)
        self._log()
        self._save()
        return self.used < self.cfg.budget

    def _es_step(self) -> bool:
        """Mevcut OpenAI-ES (V0.2) — yalnız sinir ağı parametreleri (brain kolu), skaler amaç."""
        if self.arm != "brain":
            raise ValueError("ES yalnız brain kolunda (sürekli, sınırsız parametreler)")
        if self.es is None:
            self.es = OpenAIES(self._random_brain(), sigma=self.cfg.es_sigma, lr=self.cfg.es_lr, population=self.cfg.pop,
                               seed=np.random.SeedSequence([self.seed, 4]))
        thetas = self.es.ask()
        cands = [self._new(REF_BODY, th, (), "es") for th in thetas]
        done = self._eval(cands)
        if len(done) < len(cands):
            return False
        fit = np.array([-(c.F[0] + 0.5 * c.F[1] + 0.05 * c.F[2]) - 10 * max(c.cv, 0) for c in done])
        self.es.tell(fit)
        self.gen += 1
        self.pop = done
        self._log()
        self._save()
        return self.used < self.cfg.budget

    def run(self) -> "Run":
        while self.step():
            pass
        return self

    def _log(self):
        best = select_best(self.archive)
        feas = [c for c in self.pop if c.cv <= 0 and c.cost > 0]
        hv = hypervolume(np.array([c.F for c in feas]), HV_REF) if feas else 0.0
        self.curve.append({"gen": self.gen, "used": self.used, "best_success": best.m["n_success"] if best else 0,
                           "best_f2": float(best.F[1]) if best else 1.0, "best_f3": float(best.F[2]) if best else 4.0,
                           "hv": hv, "feasible_frac": float(np.mean([c.cv <= 0 for c in self.pop])) if self.pop else 0.0,
                           "t_eval": self.t_eval})

    # ------------------------------------------------------------ checkpoint
    def _save(self):
        if not self.ckpt:
            return
        tmp = self.ckpt + ".tmp"
        with open(tmp, "wb") as f:
            pickle.dump(self, f, protocol=pickle.HIGHEST_PROTOCOL)
        os.replace(tmp, self.ckpt)

    @staticmethod
    def load(path: str) -> "Run":
        with open(path, "rb") as f:
            return pickle.load(f)

    # ------------------------------------------------------------ özet
    def result(self) -> dict:
        best = select_best(self.archive)
        feas = [c for c in self.pop if c.cv <= 0 and c.cost > 0]
        return {"arm": self.arm, "env": self.env, "seed": self.seed, "cfg": self.cfg.__dict__, "used": self.used,
                "n_candidates": len(self.archive), "n_static_infeasible": sum(1 for c in self.archive if c.cost == 0),
                "generations": self.gen, "t_eval": self.t_eval, "curve": self.curve,
                "best": None if best is None else {**best.summary(), "brain": None if best.brain is None else best.brain.tolist()},
                "final_pop": [{**c.summary(), "brain": None if c.brain is None else c.brain.tolist()} for c in self.pop],
                "archive": [_archive_row(c) for c in self.archive], "lineage": self.lineage.to_dict(),
                "hv_final": hypervolume(np.array([c.F for c in feas]), HV_REF) if feas else 0.0,
                "train_courses": [c.name() for c in self.courses]}


HV_REF = np.array([1.0, 1.0, 3.5])  # (açık, süre/t_max, log10 J/m = 3162 J/m)


def _archive_row(c: Cand) -> dict:
    return {"id": c.id, "p": list(c.parents), "g": c.gen, "op": c.op, "b": [round(float(v), 5) for v in c.body],
            "F": [round(float(v), 5) for v in c.F], "cv": round(float(c.cv), 5), "cost": c.cost,
            "ns": c.m.get("n_success", 0), "mass": round(c.m.get("mass", 0.0), 3), "eur": round(c.m.get("cost_eur", 0.0), 1)}


def _ind(c: Cand):
    from aether.morpho.genome import Individual
    return Individual(c.id, c.body, c.brain, c.parents, c.gen, c.op)
