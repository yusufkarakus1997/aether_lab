"""Medeniyet katmanı (V0.4): iletişim, hafıza, enerji paylaşımı, yaşlanma, çevre senaryoları.

CivWorld, V0.3 `EvoWorld`un alt sınıfıdır. Bütün V0.4 özellikleri kapalıyken ve
V0.3 genom düzeniyle CivWorld, EvoWorld ile BİT DÜZEYİNDE aynıdır
(tests/test_civilization.py).

Adım sırası (deterministik):

     0. iletişim alımı      önceki adımın sinyalleri (gecikme, gürültü, kayıp)
     1. algı                sense()
     2. karar               act_social()  → itki, dönüş, ye, sinyal ×2, paylaş
     3. hareket, çarpışma, duvar
     4. beslenme
     5. paylaşım            artan slot sırasıyla bağışçılar
     6. metabolizma         + sinyal maliyeti + tehlikeli bölge maliyeti
     7. açlık ölümleri
     8. yaşlılık ölümleri   (yaşlanma açıksa)
     9. çevre güncelleme    hareketli yamalar / bolluk–kıtlık döngüsü
    10. besin doğumu
    11. sinyal yayını       (adım t+1'de alınır)
    12. ölülerin slotları, yok oluş kaydı, üreme (V0.3 _post_step)
    13. kayıt               evo (10 s) ve sosyal (1 s) örnekleme

Rastgele akışlar: SeedSequence(seed).spawn(7) = V0.3'ün 5 akışı + iletişim +
yaşlanma. spawn(n)'in ilk k çocuğu spawn(k) ile aynıdır: V0.3 akışları korunur.

Kontrollü koşu ve sandbox
-------------------------
`mode="controlled"` (toplu deneyler): `intervene()` hata verir. Deneysel
manipülasyonlar yalnızca koşu sonunda dünyanın KOPYASI üzerinde, kayıtlı
"fork" kollarıyla yapılır (civ_batch). `mode="sandbox"` (arayüz): her müdahale
zaman damgalı olay günlüğüne yazılır ve `replay_civ` ile yeniden oynatılabilir.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field, replace

import numpy as np

from aether.aging import AgingConfig, aging_deaths, step_ages
from aether.brain.social import KIND_NEURAL, NET_KINDS, SocialGenomeBrain, SocialInit, SocialLayout, share_propensity, signal_level, social_founder_genomes
from aether.comm import COMM_MODES, CommChannel, CommConfig
from aether.config import SimConfig
from aether.ecosystem import INTERVENABLE_ECO, INTERVENABLE_SIM, EcoConfig, EvoRecorder, EvoWorld
from aether.energy import apply_deaths, apply_metabolism, consume_food, food_contact
from aether.food import FoodField, PatchFoodField
from aether.genome import KIND_CHEATER, KIND_SIGNALER, FounderSpec, GenomeLayout
from aether.physics import integrate_motion, resolve_creature_collisions, resolve_walls
from aether.sensors import sense
from aether.sharing import ShareConfig, transfer
from aether.social_graph import SocialRecorder

FOOD_SCENARIOS = ("uniform", "patches", "moving", "cycles")


@dataclass(frozen=True)
class ScenarioConfig:
    food: str = "uniform"
    n_patches: int = 4
    patch_sigma: float = 80.0
    patch_background: float = 0.2
    move_radius: float = 150.0  # hareketli yamalar: çember yarıçapı
    move_period: float = 600.0  # s, bir tur
    cycle_period: float = 600.0  # bolluk + kıtlık süresi (s)
    cycle_amplitude: float = 0.6  # λ(t) = λ·(1 ± A), kare dalga; ortalama λ değişmez
    hazards: tuple[tuple[float, float, float, float], ...] = ()  # (cx, cy, yarıçap, ek E/s)

    def __post_init__(self):
        if self.food not in FOOD_SCENARIOS:
            raise ValueError(f"food: {FOOD_SCENARIOS}")
        if not 0 <= self.cycle_amplitude <= 1:
            raise ValueError("cycle_amplitude [0, 1]")


@dataclass(frozen=True)
class CivConfig:
    aging: AgingConfig = AgingConfig()
    comm: CommConfig = CommConfig()
    share: ShareConfig = ShareConfig()
    scenario: ScenarioConfig = ScenarioConfig()
    placement: str = "near"  # "near": ebeveynin 2r yanı (V0.3) | "random": dünyada rastgele
    init: SocialInit = field(default_factory=SocialInit)
    social_sample_s: float = 1.0
    graph_bin_s: float = 300.0
    mode: str = "controlled"  # "controlled" | "sandbox"

    def __post_init__(self):
        if self.placement not in ("near", "random"):
            raise ValueError("placement: near | random")
        if self.mode not in ("controlled", "sandbox"):
            raise ValueError("mode: controlled | sandbox")

    def to_dict(self) -> dict:
        return asdict(self)


# ------------------------------------------------------------- çevre
class MovingPatchFood(PatchFoodField):
    """Yama merkezleri başlangıç konumları etrafında çember çizer: c_k(t) = c_k⁰ + R·(cos, sin)(2πt/P + φ_k)."""

    def __init__(self, cfg, rng, n_patches, sigma, background, radius, period):
        super().__init__(cfg, rng, n_patches, sigma, background)
        self.base = self.centers.copy()
        self.phase = rng.uniform(0.0, 2 * np.pi, n_patches)
        self.radius, self.period = radius, period
        self.update(0.0)

    def update(self, t: float) -> None:
        a = 2 * np.pi * t / self.period + self.phase
        m = self.sigma
        c = self.base + self.radius * np.column_stack((np.cos(a), np.sin(a)))
        c[:, 0] = np.clip(c[:, 0], m, self.cfg.world_width - m)
        c[:, 1] = np.clip(c[:, 1], m, self.cfg.world_height - m)
        self.centers = c


def cycle_scale(t: float, sc: ScenarioConfig, start: float = 0.0) -> float:
    """Kare dalga: ilk yarı periyot bolluk (1 + A), ikinci yarı kıtlık (1 − A)."""
    if t < start:
        return 1.0
    ph = ((t - start) % sc.cycle_period) / sc.cycle_period
    return 1.0 + sc.cycle_amplitude if ph < 0.5 else 1.0 - sc.cycle_amplitude


def in_hazard(pos: np.ndarray, hazards) -> np.ndarray:
    """(C,) her canlının bulunduğu tehlikeli bölgelerin ek maliyet toplamı (E/s)."""
    extra = np.zeros(len(pos))
    for cx, cy, r, c in hazards:
        extra += np.where(np.hypot(pos[:, 0] - cx, pos[:, 1] - cy) <= r, c, 0.0)
    return extra


# ----------------------------------------------------------- kaydedici
class CivRecorder(EvoRecorder):
    """V0.3 serilerine ek: sinyal, paylaşım, hafıza, ölüm nedenleri, çevre."""

    CIV_KEYS = ("n_signaler", "n_cheater", "signal_mean", "signal_active", "share_sent", "share_loss", "signal_cost",
                "comm_pairs", "hidden_norm", "aging_deaths", "food_scale", "spi_mean", "siglevel_mean")

    def __init__(self):
        super().__init__()
        for k in self.CIV_KEYS:
            self.series[k] = []

    def record(self, w: "CivWorld") -> None:
        super().record(w)
        s, pop = self.series, w.population
        a = pop.alive
        kinds = w.brain.kinds
        s["n_signaler"].append(int(np.sum(a & (kinds == KIND_SIGNALER))))
        s["n_cheater"].append(int(np.sum(a & (kinds == KIND_CHEATER))))
        net = a & np.isin(kinds, NET_KINDS)
        sig = w.last_signals
        s["signal_mean"].append(float(sig[net].mean()) if net.any() else float("nan"))
        s["signal_active"].append(float((sig[net].max(axis=1) > 0.05).mean()) if net.any() else float("nan"))
        led = w.ledger
        s["share_sent"].append(float(led.share_out.sum()))
        s["share_loss"].append(float(led.share_loss.sum()))
        s["signal_cost"].append(float(led.signal.sum()))
        s["comm_pairs"].append(int(w.comm.last.recv.size))
        h = getattr(w.brain, "h", None)
        s["hidden_norm"].append(float(np.linalg.norm(h[net], axis=1).mean()) if (h is not None and net.any()) else float("nan"))
        s["aging_deaths"].append(int(w.n_aging_deaths))
        s["food_scale"].append(float(w.food.rate_scale))
        if w.social and (a & (kinds == KIND_NEURAL)).any():
            g = w.genomes[a & (kinds == KIND_NEURAL)]
            s["spi_mean"].append(float(share_propensity(g, w.layout, w.cfg).mean()))
            s["siglevel_mean"].append(float(signal_level(g, w.layout, w.cfg).mean()))
        else:
            s["spi_mean"].append(float("nan"))
            s["siglevel_mean"].append(float("nan"))


INTERVENABLE_CIV = ("comm_mode", "comm_noise", "comm_loss", "share_efficiency", "share_rate_max", "cycles", "memory_reset")


# --------------------------------------------------------------- dünya
class CivWorld(EvoWorld):
    LIFE_KEYS = ("eaten", "gross", "waste", "movement", "share_out", "share_in", "signal")

    def __init__(self, cfg: SimConfig, eco: EcoConfig | None = None, founders=(FounderSpec(),),
                 layout: GenomeLayout | None = None, civ: CivConfig | None = None):
        self.civ = civ or CivConfig()
        self._cycle_start = 0.0 if self.civ.scenario.food == "cycles" else None
        super().__init__(cfg, eco, founders, layout)
        C = self.eco.capacity
        comm_seq, aging_seq = np.random.SeedSequence(self.cfg.seed).spawn(7)[5:]
        self.comm = CommChannel(C, self.civ.comm, np.random.default_rng(comm_seq))
        self.rng_aging = np.random.default_rng(aging_seq)
        self.social_rec = SocialRecorder(self.civ.graph_bin_s, contact_radius=3 * self.population.radius)
        self.last_signals = np.zeros((C, 2))
        self.last_share = np.zeros(C)
        self.last_share_events: list = []
        self.n_aging_deaths = 0
        self.n_starvation_deaths = 0
        self.death_cause: dict[int, str] = {}
        self._social_steps = max(1, round(self.civ.social_sample_s / self.cfg.dt))
        self._aging_now = np.zeros(C, dtype=bool)
        self.evo = CivRecorder()  # V0.3 kaydedicinin yerine (aynı seriler + V0.4 serileri)
        self.evo.record(self)

    # ------------------------------------------------------- kancalar
    @property
    def social(self) -> bool:
        return isinstance(self.layout, SocialLayout)

    def _make_food(self, cfg, rng):
        sc = self.civ.scenario
        if sc.food == "patches":
            return PatchFoodField(cfg, rng, sc.n_patches, sc.patch_sigma, sc.patch_background)
        if sc.food == "moving":
            return MovingPatchFood(cfg, rng, sc.n_patches, sc.patch_sigma, sc.patch_background, sc.move_radius,
                                   sc.move_period)
        if sc.food == "cycles":
            f = FoodField(cfg, rng)
            f.rate_scale = cycle_scale(0.0, sc)
            return f
        return super()._make_food(cfg, rng)

    def _make_brain(self, C, cfg, rng):
        if isinstance(self.layout, SocialLayout):
            return SocialGenomeBrain(C, cfg, rng, self.layout)
        return super()._make_brain(C, cfg, rng)

    def _founder_genomes(self, founders):
        if isinstance(self.layout, SocialLayout):
            return social_founder_genomes(founders, self.layout, self.rng_mut, self.civ.init)
        return super()._founder_genomes(founders)

    def _place_offspring(self, ps: int):
        if self.civ.placement == "near":
            return super()._place_offspring(ps)
        r, cfg = self.population.radius, self.cfg  # Deney D: akrabalık yapısını bozan kontrol
        x = self.rng_repro.uniform(r, cfg.world_width - r)
        y = self.rng_repro.uniform(r, cfg.world_height - r)
        head = self.rng_repro.uniform(-np.pi, np.pi)
        return float(x), float(y), float(head)

    def _vacate(self, slot: int, t: float) -> None:
        self.death_cause[int(self.slot_id[slot])] = "aging" if self._aging_now[slot] else "starvation"
        super()._vacate(slot, t)

    # ------------------------------------------------------------ adım
    def step(self) -> None:
        cfg, pop, led, civ = self.cfg, self.population, self.ledger, self.civ
        method = cfg.neighbor_search
        social = self.social
        if social:
            rec = self.comm.receive(pop.pos, pop.heading, pop.alive, self.slot_id, method)
        perception = sense(pop, self.food.pos, cfg)
        if social:
            action = self.brain.act_social(perception, pop, rec.received, rec.direction, rec.heard)
        else:
            action = self.brain.act(perception, pop)
        integrate_motion(pop, action.thrust, action.turn, cfg)
        resolve_creature_collisions(pop, cfg.collision_iterations, method)
        resolve_walls(pop, cfg)

        contact = food_contact(pop, self.food, cfg)
        led.declined += contact & ~action.eat
        self.food_eaten += consume_food(pop, self.food, cfg, eat_mask=action.eat, ledger=led)
        events = []
        if social and civ.share.enabled:
            events = transfer(pop.energy, pop.alive, pop.pos, action.share, self.brain.kinds == KIND_NEURAL,
                              civ.share, cfg.energy_max, cfg.dt, led, method)
            self.social_rec.on_share(events, self.slot_id, self.time)
        self.last_share_events = events
        apply_metabolism(pop, cfg, ledger=led)
        if social and civ.comm.active:
            c = self.comm.cost_rate(action.signals, pop.alive) * cfg.dt
            pop.energy -= c
            led.signal += c
        if civ.scenario.hazards:
            z = np.where(pop.alive, in_hazard(pop.pos, civ.scenario.hazards), 0.0) * cfg.dt
            pop.energy -= z
            led.hazard += z

        self.step_count += 1
        t = self.time
        died = apply_deaths(pop, t, ledger=led)
        self._aging_now = np.zeros(pop.n, dtype=bool)
        if civ.aging.enabled:
            ages = step_ages(self.step_count, cfg.dt, pop.birth_time, civ.aging)
            old = aging_deaths(ages, pop.alive, cfg.dt, civ.aging, self.rng_aging)
            if old.any():
                led.aging_loss[old] += pop.energy[old]
                pop.alive[old] = False
                pop.energy[old] = 0.0
                pop.speed[old] = 0.0
                pop.death_time[old] = t
                self._aging_now = old
                self.n_aging_deaths += int(old.sum())
                died = np.union1d(died, np.flatnonzero(old))
        self.n_starvation_deaths += int(died.size - self._aging_now.sum())
        if isinstance(self.food, MovingPatchFood):
            self.food.update(t)
        if self._cycle_start is not None:
            self.food.rate_scale = cycle_scale(t, civ.scenario, self._cycle_start)
        self.food_spawned += self.food.spawn(cfg.dt)
        if social:
            self.comm.emit(pop.pos, action.signals, pop.alive, self.slot_id)
            self.last_signals = np.where(pop.alive[:, None], action.signals, 0.0)
            self.last_share = action.share
        self._post_step(died)
        if social and self.step_count % self._social_steps == 0:
            self.social_rec.sample(t, self._social_steps * cfg.dt, pop.pos, pop.alive, self.slot_id,
                                   self.comm.last if civ.comm.active else None, self.last_signals,
                                   np.isin(self.brain.kinds, (*NET_KINDS, KIND_SIGNALER)), perception.food_seen,
                                   pop.energy / cfg.energy_max)

        self.last_action = action
        self.last_contact = contact
        if self.step_count % cfg.stats_interval == 0:
            self.stats.record(self)

    # --------------------------------------------------------- müdahale
    def intervene(self, source: str = "kod", **changes) -> None:
        """Sandbox müdahalesi. Kontrollü koşuda yalnızca yeniden oynatma (source='replay') kabul edilir."""
        if self.civ.mode == "controlled" and source != "replay":
            raise RuntimeError("kontrollü bilimsel koşuda müdahale yapılamaz (sandbox modunu kullan)")
        for key, value in changes.items():
            if key in INTERVENABLE_SIM or key in INTERVENABLE_ECO:
                super().intervene(source=source, **{key: value})
                continue
            if key not in INTERVENABLE_CIV:
                raise ValueError(f"müdahale edilemez parametre: {key}")
            old = None
            civ = self.civ
            if key == "comm_mode":
                if value not in COMM_MODES:
                    raise ValueError(f"comm_mode: {COMM_MODES}")
                old, civ = civ.comm.mode, replace(civ, comm=replace(civ.comm, mode=value))
            elif key == "comm_noise":
                old, civ = civ.comm.noise, replace(civ, comm=replace(civ.comm, noise=float(value)))
            elif key == "comm_loss":
                old, civ = civ.comm.loss, replace(civ, comm=replace(civ.comm, loss=float(value)))
            elif key == "share_efficiency":
                old, civ = civ.share.efficiency, replace(civ, share=replace(civ.share, efficiency=float(value)))
            elif key == "share_rate_max":
                old, civ = civ.share.rate_max, replace(civ, share=replace(civ.share, rate_max=float(value)))
            elif key == "cycles":
                old = self._cycle_start is not None
                self._cycle_start = self.time if value else None
                if not value:
                    self.food.rate_scale = 1.0
            elif key == "memory_reset":
                if hasattr(self.brain, "reset_memory"):
                    self.brain.reset_memory()
                old, value = None, True
            self.civ = civ
            self.comm.set_config(civ.comm)
            self.events.log(self, "intervention", param=key, old=old, new=value, source=source)

    def describe(self) -> dict:
        d = super().describe()
        d["civ"] = self.civ.to_dict()
        return d


def replay_civ(cfg: SimConfig, eco: EcoConfig, founders, layout, civ: CivConfig, events: list[dict], n_steps: int) -> CivWorld:
    """Olay günlüğündeki müdahaleleri aynı adımlarda uygulayarak sandbox koşusunu yeniden üretir."""
    w = CivWorld(cfg, eco, founders, layout, civ)
    pending = sorted((e for e in events if e["type"] == "intervention"), key=lambda e: e["step"])
    j = 0
    for _ in range(n_steps):
        while j < len(pending) and pending[j]["step"] == w.step_count:
            w.intervene(source="replay", **{pending[j]["param"]: pending[j]["new"]})
            j += 1
        w.step()
    return w
