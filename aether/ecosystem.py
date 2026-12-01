"""Ekosistem: bireysel genomlar, eşeysiz üreme, doğal seçilim (V0.3).

EvoWorld, V0.2 `World`unun alt sınıfıdır. Fizik, algı, beslenme ve
metabolizma AYNI fonksiyonlarla çalışır; World.step'in sonundaki
`_post_step` kancasında şunlar eklenir:

    1. ölenlerin slotlarını boşalt, soy kaydına ölüm zamanını yaz
    2. yok oluş → olay kaydı (hiçbir canlı EKLENMEZ)
    3. üreme: koşulu sağlayan adaylar, üreme akışından rastgele bir
       permütasyonla, boş slot oldukça işlenir
    4. istatistik örnekleme (evo kaydedici)

Seçilim dışarıdan yapılmaz (klasik GA yok): kimin hayatta kalıp üreyeceğini
çevredeki enerji ekonomisi belirler.

Slot ≠ kimlik
-------------
Popülasyon dizileri sabit kapasitelidir (slot). Ölen canlının slotu bir yenidoğana
verilebilir; ama her birey KALICI ve benzersiz bir kimlik (id) alır. Soy bilgisi
(ebeveyn, doğum, ölüm, nesil, kurucu soy) id üzerinden `Registry`de tutulur.

Rastgele akışlar: SeedSequence(seed).spawn(5) = başlangıç / besin / beyin /
üreme / mutasyon. İlk üçü V0.2 World ile aynıdır.

Enerji: üreme enerji yaratmaz. Ebeveynden (yavru enerjisi + üreme maliyeti)
düşülür; yavru enerjisi yavruda belirir, maliyet deftere `repro_cost` olarak
yazılır.  Σ E_son = Σ E_kurucu + U − B − M − C + D.
"""

from __future__ import annotations

import pickle
from collections import Counter
from dataclasses import asdict, dataclass, replace
from datetime import datetime
from pathlib import Path

import numpy as np

from aether.brain import Action
from aether.brain.genome_brain import GenomeBrain
from aether.config import SimConfig
from aether.creatures import Population
from aether.evolution_stats import restraint_index, rms_pairwise_distance, shannon_entropy
from aether.food import FoodField, PatchFoodField
from aether.genome import (
    KIND_LOGIC,
    KIND_NEURAL,
    FounderSpec,
    Genome,
    GenomeLayout,
    clip_genes,
    founder_genomes,
    mutate,
    trait_phenotype,
)
from aether.ledger import EnergyLedger
from aether.stats import StatsRecorder
from aether.world import World

CHECKPOINT_FORMAT = "aether-evo-checkpoint"
CHECKPOINT_VERSION = 1


@dataclass(frozen=True)
class EcoConfig:
    capacity: int = 120  # popülasyon üst sınırı (slot sayısı)
    reproduction: bool = True
    repro_energy: float = 90.0  # üreme için gereken en düşük enerji
    offspring_energy: float = 40.0  # yavruya AKTARILAN enerji
    repro_cost: float = 10.0  # üremede KAYBOLAN enerji
    maturity_age: float = 30.0  # s
    cooldown: float = 30.0  # iki üreme arası en kısa süre (s)
    mutation_prob: float = 0.1  # gen başına Bernoulli p
    mutation_sigma: float = 0.05  # beyin genleri için Gauss σ
    theta_sigma: float = 0.05  # logic eşiği geni için σ
    trait_sigma: float = 0.05  # fiziksel genler için σ
    traits: tuple[str, ...] = ()  # ("vision", "motor", "metabolism") — ana deneylerde kapalı
    food_pattern: str = "uniform"  # "uniform" | "patches"
    n_patches: int = 4
    patch_sigma: float = 80.0
    patch_background: float = 0.2
    sample_every_s: float = 10.0  # evo istatistik örnekleme aralığı
    boom_ratio: float = 1.5  # 60 s'de ×1.5 → "patlama", ×(1/1.5) → "çöküş"

    def __post_init__(self):
        if self.capacity < 1:
            raise ValueError("capacity ≥ 1 olmalı")
        if self.repro_energy <= self.offspring_energy + self.repro_cost:
            raise ValueError("repro_energy > offspring_energy + repro_cost olmalı (ebeveyn üreyince ölmemeli)")
        if min(self.offspring_energy, self.repro_cost, self.maturity_age, self.cooldown) < 0:
            raise ValueError("enerji ve süreler negatif olamaz")
        if not 0.0 <= self.mutation_prob <= 1.0:
            raise ValueError("mutation_prob [0, 1] aralığında olmalı")
        if min(self.mutation_sigma, self.theta_sigma, self.trait_sigma) < 0:
            raise ValueError("σ negatif olamaz")
        if self.food_pattern not in ("uniform", "patches"):
            raise ValueError("food_pattern: uniform | patches")


INTERVENABLE_ECO = (
    "mutation_prob", "mutation_sigma", "theta_sigma", "repro_energy", "offspring_energy", "repro_cost",
    "maturity_age", "cooldown",
)
INTERVENABLE_SIM = ("food_spawn_rate",)


# ------------------------------------------------------------- kayıtlar
class Registry:
    """Her bireyin kalıcı kaydı (id = liste indeksi). Ölüler silinmez: soy ağacı tam kalır."""

    def __init__(self, life_keys: tuple[str, ...] = ("eaten", "gross", "waste", "movement")):
        self.parent: list[int] = []
        self.birth: list[float] = []
        self.death: list[float] = []
        self.generation: list[int] = []
        self.root: list[int] = []
        self.kind: list[int] = []
        self.slot: list[int] = []
        self.n_offspring: list[int] = []
        self.energy_at_birth: list[float] = []
        self.n_mutated: list[int] = []
        self.genome: list[np.ndarray] = []
        self.repro_times: list[list[float]] = []
        self.life: dict[str, list[float]] = {k: [] for k in life_keys}
        self.children: dict[int, list[int]] = {}

    def __len__(self) -> int:
        return len(self.parent)

    def add(self, parent: int, birth: float, kind: int, genome: np.ndarray, slot: int, energy: float, n_mutated: int) -> int:
        i = len(self.parent)
        self.parent.append(parent)
        self.birth.append(birth)
        self.death.append(float("nan"))
        self.generation.append(0 if parent < 0 else self.generation[parent] + 1)
        self.root.append(i if parent < 0 else self.root[parent])
        self.kind.append(kind)
        self.slot.append(slot)
        self.n_offspring.append(0)
        self.energy_at_birth.append(energy)
        self.n_mutated.append(n_mutated)
        self.genome.append(np.array(genome, dtype=np.float64, copy=True))
        self.repro_times.append([])
        for v in self.life.values():
            v.append(float("nan"))
        if parent >= 0:
            self.children.setdefault(parent, []).append(i)
            self.n_offspring[parent] += 1
        return i

    def on_death(self, i: int, t: float, life: dict[str, float]) -> None:
        self.death[i] = t
        self.slot[i] = -1
        for k, v in life.items():
            self.life[k][i] = v

    def ancestry(self, i: int) -> list[int]:
        """[kurucu, …, ebeveyn, i]"""
        chain = [i]
        while self.parent[chain[-1]] >= 0:
            chain.append(self.parent[chain[-1]])
        return chain[::-1]

    def alive_ids(self) -> list[int]:
        return [i for i, s in enumerate(self.slot) if s >= 0]

    def durations(self, now: float) -> tuple[np.ndarray, np.ndarray]:
        """Kaplan–Meier için (süre, ölüm gözlendi mi). Yaşayanlar `now`da sansürlü."""
        b = np.asarray(self.birth)
        d = np.asarray(self.death)
        obs = ~np.isnan(d)
        return np.where(obs, d, now) - b, obs

    def to_arrays(self) -> dict[str, np.ndarray]:
        out = {k: np.asarray(getattr(self, k)) for k in ("parent", "birth", "death", "generation", "root", "kind",
                                                         "n_offspring", "energy_at_birth", "n_mutated")}
        for k, v in self.life.items():
            out[f"life_{k}"] = np.asarray(v)
        out["genome"] = np.stack(self.genome) if self.genome else np.zeros((0, 0))
        return out


class EventLog:
    """Zaman damgalı olay günlüğü: yok oluş, patlama/çöküş, soy sönmesi, kapasite, müdahaleler."""

    def __init__(self):
        self.events: list[dict] = []

    def log(self, world, kind: str, **data) -> dict:
        e = {"step": int(world.step_count), "time": round(float(world.time), 6),
             "wall": datetime.now().isoformat(timespec="seconds"), "type": kind, **data}
        self.events.append(e)
        return e

    def of_type(self, kind: str) -> list[dict]:
        return [e for e in self.events if e["type"] == kind]


class EvoRecorder:
    """Ekosistem zaman serileri (her `sample_every_s` saniyede bir)."""

    KEYS = ("time", "pop", "births", "deaths", "mean_gen", "max_gen", "n_instinct", "n_logic", "n_neural",
            "ri_mean", "theta_mean", "diversity", "lineage_entropy", "n_lineages", "mean_speed", "mean_energy",
            "gross", "waste", "eats", "eats_above75", "food")

    def __init__(self):
        self.series: dict[str, list[float]] = {k: [] for k in self.KEYS}
        self.lineage_counts: list[dict[int, int]] = []

    def record(self, w: "EvoWorld") -> None:
        pop, reg = w.population, w.registry
        a = pop.alive
        slots = np.flatnonzero(a)
        ids = w.slot_id[slots]
        kinds = w.brain.kinds[slots]
        gens = np.asarray(reg.generation)[ids] if ids.size else np.zeros(0)
        neural = slots[kinds == KIND_NEURAL]
        logic = slots[kinds == KIND_LOGIC]
        lay = w.layout
        ri = restraint_index(w.genomes[neural, : lay.n_brain], lay, w.cfg) if neural.size else np.zeros(0)
        roots = Counter(np.asarray(reg.root)[ids].tolist()) if ids.size else Counter()
        s = self.series
        s["time"].append(w.time)
        s["pop"].append(int(a.sum()))
        s["births"].append(len(reg) - w.n_founders)
        s["deaths"].append(int(np.sum(~np.isnan(reg.death))))
        s["mean_gen"].append(float(gens.mean()) if gens.size else float("nan"))
        s["max_gen"].append(float(gens.max()) if gens.size else float("nan"))
        for name, code in (("n_instinct", 0), ("n_logic", 1), ("n_neural", 2)):
            s[name].append(int(np.sum(kinds == code)))
        s["ri_mean"].append(float(ri.mean()) if ri.size else float("nan"))
        s["theta_mean"].append(float(w.genomes[logic, lay.theta_index].mean()) if logic.size else float("nan"))
        s["diversity"].append(rms_pairwise_distance(w.genomes[neural, : lay.n_brain]) if neural.size > 1 else 0.0)
        s["lineage_entropy"].append(shannon_entropy(roots.values()))
        s["n_lineages"].append(len(roots))
        s["mean_speed"].append(float(pop.speed[a].mean()) if a.any() else float("nan"))
        s["mean_energy"].append(float(pop.energy[a].mean()) if a.any() else float("nan"))
        s["gross"].append(float(w.ledger.gross.sum()))
        s["waste"].append(float(w.ledger.waste.sum()))
        s["eats"].append(w.eat_total)
        s["eats_above75"].append(w.eat_above75)
        s["food"].append(w.food.count)
        for t in lay.traits:  # fiziksel genler (isteğe bağlı): yaşayanların ortalama gen değeri
            v = w.genomes[slots, lay.trait_index(t)]
            s.setdefault(f"trait_{t}", []).append(float(v.mean()) if v.size else float("nan"))
        self.lineage_counts.append(dict(roots))

    def arrays(self) -> dict[str, np.ndarray]:
        return {k: np.asarray(v, dtype=float) for k, v in self.series.items()}


# ---------------------------------------------------------------- dünya
def _pad_population(pop: Population, capacity: int) -> Population:
    n = pop.n
    extra = capacity - n

    def pad(a, fill):
        return np.concatenate([a, np.full((extra, *a.shape[1:]), fill, dtype=a.dtype)])

    return Population(
        pos=pad(pop.pos, 0.0), heading=pad(pop.heading, 0.0), speed=pad(pop.speed, 0.0),
        energy=pad(pop.energy, 0.0), alive=pad(pop.alive, False), birth_time=pad(pop.birth_time, 0.0),
        death_time=pad(pop.death_time, -np.inf), radius=pop.radius,
    )


class EvoWorld(World):
    # Bireyin ömrü boyunca biriktirilen defter alanları (V0.4 CivWorld genişletir)
    LIFE_KEYS: tuple[str, ...] = ("eaten", "gross", "waste", "movement")

    def __init__(self, cfg: SimConfig, eco: EcoConfig | None = None, founders=(FounderSpec(),),
                 layout: GenomeLayout | None = None):
        eco = eco or EcoConfig()
        founders = tuple(founders)
        n0 = sum(f.count for f in founders)
        if n0 > eco.capacity:
            raise ValueError("kurucu sayısı kapasiteyi aşamaz")
        cfg = replace(cfg, n_creatures=n0)
        self.cfg, self.eco, self.founders = cfg, eco, founders
        self.layout = layout or GenomeLayout(traits=eco.traits)
        if tuple(self.layout.traits) != tuple(eco.traits):
            raise ValueError("layout.traits ile eco.traits aynı olmalı")
        init_seq, food_seq, brain_seq, repro_seq, mut_seq = np.random.SeedSequence(cfg.seed).spawn(5)

        C = eco.capacity
        self.population = _pad_population(Population.spawn(cfg, np.random.default_rng(init_seq)), C)
        self.food = self._make_food(cfg, np.random.default_rng(food_seq))
        self.brain = self._make_brain(C, cfg, np.random.default_rng(brain_seq))
        self.rng_repro = np.random.default_rng(repro_seq)
        self.rng_mut = np.random.default_rng(mut_seq)

        if self.layout.traits:
            p = self.population
            p.vision_range = np.full(C, cfg.vision_range)
            p.accel_limit = np.full(C, cfg.max_accel)
            p.speed_limit = np.full(C, cfg.max_speed)
            p.basal_rate = np.full(C, cfg.basal_cost)

        self.genomes = np.zeros((C, self.layout.size))
        self.slot_id = np.full(C, -1, dtype=np.int64)
        self.last_repro = np.full(C, -np.inf)
        self.registry = Registry(self.LIFE_KEYS)
        self.events = EventLog()
        self.ledger = EnergyLedger(self.population.energy)
        self.life_start = {k: np.zeros(C) for k in self.LIFE_KEYS}
        self.living_per_root: Counter = Counter()

        for i, g in enumerate(self._founder_genomes(founders)):
            self._occupy(i, g, parent_id=-1, t=0.0, energy=float(self.population.energy[i]), n_mutated=0)
        self.n_founders = n0

        self.step_count = 0
        self.food_eaten = 0
        self.food_spawned = 0
        self.food_initial = self.food.count
        self.last_action = Action(np.zeros(C), np.zeros(C), np.zeros(C, dtype=bool))
        self.last_contact = np.zeros(C, dtype=bool)
        self.eat_total = 0
        self.eat_above75 = 0
        self._eat_scan = 0
        self.cap_blocked = 0
        self._cap_full = False
        self.extinct_logged = False
        self._sample_steps = max(1, round(eco.sample_every_s / cfg.dt))
        self.stats = StatsRecorder()
        self.stats.record(self)
        self.evo = EvoRecorder()
        self.evo.record(self)

    # ----------------------------------------------------- kancalar (V0.4)
    def _make_food(self, cfg: SimConfig, rng: np.random.Generator):
        eco = self.eco
        if eco.food_pattern == "patches":
            return PatchFoodField(cfg, rng, eco.n_patches, eco.patch_sigma, eco.patch_background)
        return FoodField(cfg, rng)

    def _make_brain(self, C: int, cfg: SimConfig, rng: np.random.Generator):
        return GenomeBrain(C, cfg, rng, self.layout)

    def _founder_genomes(self, founders) -> list[Genome]:
        return founder_genomes(founders, self.layout, self.rng_mut)

    def _place_offspring(self, ps: int) -> tuple[float, float, float]:
        """Yavru konumu ve yönü: ebeveynden 2r uzakta rastgele yön (V0.3)."""
        pop, r = self.population, self.population.radius
        ang = self.rng_repro.uniform(-np.pi, np.pi)
        head = self.rng_repro.uniform(-np.pi, np.pi)
        x = np.clip(pop.pos[ps, 0] + 2 * r * np.cos(ang), r, self.cfg.world_width - r)
        y = np.clip(pop.pos[ps, 1] + 2 * r * np.sin(ang), r, self.cfg.world_height - r)
        return float(x), float(y), float(head)

    def _ledger_array(self, key: str) -> np.ndarray:
        return getattr(self.ledger, key)

    # ------------------------------------------------------------ slotlar
    def _occupy(self, slot: int, genome: Genome, parent_id: int, t: float, energy: float, n_mutated: int) -> int:
        self.genomes[slot] = genome.values
        self.brain.set_slot(slot, genome)
        i = self.registry.add(parent_id, t, genome.kind, genome.values, slot, energy, n_mutated)
        self.slot_id[slot] = i
        self.living_per_root[self.registry.root[i]] += 1
        for k in self.LIFE_KEYS:
            self.life_start[k][slot] = self._ledger_array(k)[slot]
        if self.layout.traits:
            ph = trait_phenotype(genome.values, self.layout, self.cfg)
            p = self.population
            p.vision_range[slot], p.accel_limit[slot] = ph["vision_range"], ph["accel_limit"]
            p.speed_limit[slot], p.basal_rate[slot] = ph["speed_limit"], ph["basal_rate"]
        return i

    def _life_stats(self, slot: int) -> dict[str, float]:
        return {k: float(self._ledger_array(k)[slot] - self.life_start[k][slot]) for k in self.LIFE_KEYS}

    def _vacate(self, slot: int, t: float) -> None:
        i = int(self.slot_id[slot])
        self.registry.on_death(i, t, self._life_stats(slot))
        self.brain.clear_slot(slot)
        self.slot_id[slot] = -1
        root = self.registry.root[i]
        self.living_per_root[root] -= 1
        if self.living_per_root[root] == 0:
            del self.living_per_root[root]
            self.events.log(self, "lineage_extinct", root=root)

    # ------------------------------------------------------------ adım sonu
    def _post_step(self, died: np.ndarray) -> None:
        t = self.time
        for s in died:
            self._vacate(int(s), t)
        if not self.population.alive.any():
            if not self.extinct_logged:
                self.events.log(self, "extinction", births=len(self.registry) - self.n_founders)
                self.extinct_logged = True
        elif self.eco.reproduction:
            self._reproduce(t)
        self._scan_eats()
        if self.step_count % self._sample_steps == 0:
            self.evo.record(self)
            self._detect_boom()

    def _reproduce(self, t: float) -> None:
        eco, pop = self.eco, self.population
        cand = (
            pop.alive
            & (pop.energy >= eco.repro_energy)
            & (t - pop.birth_time >= eco.maturity_age)
            & (t - self.last_repro >= eco.cooldown)
        )
        idx = np.flatnonzero(cand)
        if idx.size == 0:
            return  # aday yoksa hiçbir rastgele sayı tüketilmez
        order = idx[self.rng_repro.permutation(idx.size)]
        free = list(np.flatnonzero(~pop.alive & (self.slot_id < 0)))
        sigma = self.layout.sigma_vector(eco.mutation_sigma, eco.theta_sigma, eco.trait_sigma)
        for k, ps in enumerate(order):
            if not free:
                self.cap_blocked += idx.size - k
                if not self._cap_full:
                    self.events.log(self, "capacity_reached", capacity=eco.capacity)
                    self._cap_full = True
                return
            cs = free.pop(0)
            # enerji: aktarım + kayıp (yaratım yok)
            pop.energy[ps] -= eco.offspring_energy + eco.repro_cost
            self.ledger.repro_cost[ps] += eco.repro_cost
            # genom: kopya + Bernoulli/Gauss mutasyon (ebeveyn değişmez)
            parent_id = int(self.slot_id[ps])
            child_vals, mask = mutate(self.genomes[ps], eco.mutation_prob, sigma, self.rng_mut)
            clip_genes(child_vals, self.layout)
            # yerleşim (V0.3: ebeveynden 2r uzakta rastgele yön; V0.4 Deney D: rastgele konum)
            x, y, head = self._place_offspring(ps)
            pop.pos[cs] = (x, y)
            pop.heading[cs] = head
            pop.speed[cs] = 0.0
            pop.energy[cs] = eco.offspring_energy
            pop.alive[cs] = True
            pop.birth_time[cs] = t
            pop.death_time[cs] = np.nan
            self.last_repro[ps] = t
            self.last_repro[cs] = -np.inf
            kind = int(self.registry.kind[parent_id])
            self._occupy(cs, Genome(kind, child_vals), parent_id, t, eco.offspring_energy, int(mask.sum()))
            self.registry.repro_times[parent_id].append(t)
        if free:
            self._cap_full = False

    def _scan_eats(self) -> None:
        ev = self.ledger._eat_energy
        while self._eat_scan < len(ev):
            e = ev[self._eat_scan]
            self.eat_total += int(e.size)
            self.eat_above75 += int(np.sum(e > 75.0))
            self._eat_scan += 1

    def _detect_boom(self) -> None:
        s = self.evo.series["pop"]
        k = max(1, round(60.0 / self.eco.sample_every_s))
        if len(s) <= k or s[-1 - k] == 0:
            return
        ratio = s[-1] / s[-1 - k]
        prev = s[-2] / s[-2 - k] if len(s) > k + 1 and s[-2 - k] > 0 else 1.0
        if ratio >= self.eco.boom_ratio and prev < self.eco.boom_ratio:
            self.events.log(self, "boom", pop=s[-1], pop_60s_ago=s[-1 - k])
        if ratio <= 1 / self.eco.boom_ratio and prev > 1 / self.eco.boom_ratio:
            self.events.log(self, "crash", pop=s[-1], pop_60s_ago=s[-1 - k])

    # --------------------------------------------------------- müdahale
    def intervene(self, source: str = "kod", **changes) -> None:
        """Deney sırasında parametre değişikliği. Her değişiklik olay günlüğüne yazılır."""
        for key, value in changes.items():
            if key in INTERVENABLE_SIM:
                old = getattr(self.cfg, key)
                self.cfg = replace(self.cfg, **{key: value})
                self.food.cfg = self.cfg
            elif key in INTERVENABLE_ECO:
                old = getattr(self.eco, key)
                self.eco = replace(self.eco, **{key: value})
            else:
                raise ValueError(f"müdahale edilemez parametre: {key}")
            self.events.log(self, "intervention", param=key, old=old, new=value, source=source)

    # ------------------------------------------------------------ yardımcı
    def living(self) -> np.ndarray:
        return np.flatnonzero(self.population.alive)

    def genome_of(self, individual_id: int) -> Genome:
        return Genome(self.registry.kind[individual_id], self.registry.genome[individual_id])

    def snapshot(self) -> dict[str, np.ndarray]:
        snap = super().snapshot()
        snap.update({"genomes": self.genomes.copy(), "slot_id": self.slot_id.copy(),
                     "n_individuals": np.array(len(self.registry)), "wander": self.brain.rule.wander.copy()})
        return snap

    def describe(self) -> dict:
        return {"sim": asdict(self.cfg), "eco": asdict(self.eco), "founders": [asdict(f) for f in self.founders],
                "layout": self.layout.to_dict()}


# ------------------------------------------------------- kalıcılık
def save_checkpoint(world: EvoWorld, path: str | Path) -> Path:
    """Tüm dünya durumu (RNG akışları dahil). Yalnızca KENDİ checkpoint'lerini yükle (pickle güvenli değildir)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as f:
        pickle.dump({"format": CHECKPOINT_FORMAT, "version": CHECKPOINT_VERSION, "world": world}, f,
                    protocol=pickle.HIGHEST_PROTOCOL)
    return path


def load_checkpoint(path: str | Path) -> EvoWorld:
    with Path(path).open("rb") as f:
        data = pickle.load(f)
    if not isinstance(data, dict) or data.get("format") != CHECKPOINT_FORMAT:
        raise ValueError("AETHER evo checkpoint'i değil")
    if data.get("version") != CHECKPOINT_VERSION:
        raise ValueError(f"desteklenmeyen checkpoint sürümü: {data.get('version')}")
    return data["world"]


def replay(cfg: SimConfig, eco: EcoConfig, founders, events: list[dict], n_steps: int,
           layout: GenomeLayout | None = None) -> EvoWorld:
    """Olay günlüğündeki müdahaleleri aynı adımlarda uygulayarak koşuyu yeniden üretir."""
    w = EvoWorld(cfg, eco, founders, layout)
    pending = sorted((e for e in events if e["type"] == "intervention"), key=lambda e: e["step"])
    j = 0
    for _ in range(n_steps):
        while j < len(pending) and pending[j]["step"] == w.step_count:
            w.intervene(source="replay", **{pending[j]["param"]: pending[j]["new"]})
            j += 1
        w.step()
    return w
