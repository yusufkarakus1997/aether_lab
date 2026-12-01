"""Bölüm (episode) koşucusu: bir robot + kontrolcü + parkur → ölçütler.

Döngü: kontrol 50 Hz (20 ms), fizik 500 Hz (2 ms). Her fizik adımında tekerlek hızı ve
aktüatör torku kaydedilir. Enerji defteri bölüm sonunda tek seferde, vektörel hesaplanır
(motor.EnergyLedger). Bataryanın bitip bitmediği her kontrol periyodunda ucuz bir
toplamla izlenir. Görsel stüdyo da AYNI `Episode.step_control`'ü kullanır; çizim fiziğe
dokunmaz (tests/test_morpho_studio.py: bit düzeyinde eşitlik).

Bitiş koşulları:
- hedef: 3B uzaklık < yarıçap;
- devrilme: gövde ekseni ile zemin normali arası > 70°;
- süre: t_max;
- takılma: son 5 s'de hedefe en yakın uzaklık 0,25 m'den az iyileşti (t ≥ 5 s);
- sayısal anomali: NaN, akıl dışı hız ya da derin girişim. Anomali **başarısızlık + kısıt
  ihlali** sayılır; sayısal fizik hatası istismar edilemez.

Başarısız bölümlerin enerjisi, son 2 s'nin ortalama batarya gücüyle t_max'a kadar uzatılır
(`energy_J_tmax`). Böylece erken biten (takılan, devrilen) tasarım enerji ölçütünde yapay
avantaj kazanmaz (görev tanımı §8).

Görev başarısızlığı (başarı, ilerleme, süre) ile fiziksel kısıt ihlali (batarya akımı,
motor ısıl, batarya kapasitesi, anomali, güvenlik hız sınırı 2,5 m/s) AYRI raporlanır.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import mujoco
import numpy as np

from aether.morpho.body import Robot
from aether.morpho.control import PROX_SCALE, ray_angles
from aether.morpho.mjcf import PHYS_DT, compile_scene
from aether.morpho.motor import Drive, EnergyLedger
from aether.morpho.worlds import Course, Perturb, with_perturb

GEOMGROUP_ENV = np.array([1, 0, 0, 0, 0, 0], dtype=np.uint8)
WHEEL_NAMES = ("fl", "fr", "rl", "rr")


@dataclass(frozen=True)
class SimSettings:
    dt: float = PHYS_DT
    ctrl_dt: float = 0.02
    tip_deg: float = 70.0
    record: bool = False
    penetration_max: float = 0.03  # m; daha derin girişim = sayısal anomali
    stuck_window: float = 5.0  # s
    stuck_progress: float = 0.25  # m
    stuck_stop: bool = True
    v_safe: float = 2.5  # m/s, güvenlik hız sınırı (mühendislik kısıtı; V0.5_TEKNIK_KARAR Ek A)


class Episode:
    """Adım adım ilerletilebilir bölüm. `run()` başsız; stüdyo `step_control()`'ü kare kare çağırır."""

    def __init__(self, robot: Robot, controller, course: Course, perturb: Perturb | None = None,
                 settings: SimSettings = SimSettings(), model: mujoco.MjModel | None = None):
        self.robot, self.controller, self.settings = robot, controller, settings
        self.perturb = perturb or Perturb()
        self.course = with_perturb(course, self.perturb)
        self.m = model if model is not None else compile_scene(robot, course, self.perturb, settings.dt)
        self.d = mujoco.MjData(self.m)
        mujoco.mj_forward(self.m, self.d)
        m = self.m
        self.drive = Drive.from_robot(robot, self.perturb.eta_scale)
        self.p_static = robot.power_static
        self.capacity_J = robot.battery_wh * 3600.0
        self.i_batt_max = robot.battery_max_current
        self.n_sub = max(1, round(settings.ctrl_dt / settings.dt))
        self.dt = settings.dt
        self.chassis = m.body("chassis").id
        self.sensor_site = m.site("sensor").id
        wd = np.array([m.joint(f"j_{n}").dofadr[0] for n in WHEEL_NAMES])
        acts = np.array([m.actuator(f"m_{n}").id for n in WHEEL_NAMES])
        assert np.all(np.diff(wd) == 1) and np.all(acts == np.arange(4))
        self.w0 = int(wd[0])
        self.wheel_body = np.array([m.body(f"w_{n}").id for n in WHEEL_NAMES])
        self.angles = ray_angles(robot.genes["sensor_fov"])
        self.ray_local = np.stack([np.cos(self.angles), np.sin(self.angles), np.zeros_like(self.angles)], axis=1)
        self.sensor_range = robot.genes["sensor_range"]
        self.noise = self.course.sensor_noise
        self.rng = np.random.default_rng([course.seed, 7])  # parkura bağlı: adaylar aynı gürültüyü görür (CRN)
        self.goal = self.course.goal_world()
        # Rota (koridor): planlayıcının yolu üzerinde "pure pursuit" — robotun yol üzerindeki izdüşümünden
        # `lookahead` ileride bir nokta hedeflenir; uzaklık girişi kalan yol uzunluğudur.
        self.lookahead = 1.0
        if self.course.waypoints:
            pts = np.array([self.course.point_world((0.0, 0.0))] + self.course.route())
            seg = np.diff(pts, axis=0)
            self.path_pts, self.path_seg = pts, seg
            self.path_len = np.linalg.norm(seg, axis=1)
            self.path_cum = np.r_[0.0, np.cumsum(self.path_len)]
            self.path_s = 0.0
            self.route_len = float(self.path_cum[-1])
        else:
            self.path_pts = None
            self.route_len = None
        self.normal = self.course.normal() if course.kind != "rough" else np.array([0.0, 0.0, 1.0])
        self.p0 = self.d.xpos[self.chassis].copy()
        self.d0 = float(np.linalg.norm(self.goal - self.p0))
        names = [m.geom(i).name for i in range(m.ngeom)]
        kind = np.zeros(m.ngeom, dtype=np.int8)  # 0 diğer, 1 tekerlek, 2 gövde, 3 zemin, 4 duvar, 5 engel
        for i, n in enumerate(names):
            if n.startswith("tekerlek-"):
                kind[i] = 1
            elif n in ("kabuk", "görev-yükü", "sensör"):
                kind[i] = 2
            elif n in ("zemin", "dış-zemin"):
                kind[i] = 3
            elif n.startswith("wall"):
                kind[i] = 4
            elif n.startswith("obstacle"):
                kind[i] = 5
        self.gkind = kind
        self.ngeom = m.ngeom
        self.v_limit = robot.wheel_omega0 * robot.r * 1.5 + 2.0
        self.latency = [np.zeros(2)] * self.perturb.latency_steps
        # kayıt dizileri (bölüm boyu)
        n_max = int(math.ceil(self.course.t_max / settings.dt)) + self.n_sub
        self._om = np.zeros((n_max, 4))
        self._tau = np.zeros((n_max, 4))
        self._ebat = []  # kontrol periyodu sonunda birikimli batarya enerjisi (J)
        self.E_batt = 0.0
        self.limited_steps = 0
        # ölçüt birikimleri
        self.t = 0.0
        self.k = 0
        self.done = False
        self.success = False
        self.t_goal = math.nan
        self.tipped = False
        self.stuck = False
        self.depleted = False
        self.anomaly = ""
        self.path = 0.0
        self._p_prev = self.p0.copy()
        self.slip_sum = 0.0
        self.slip_over = 0
        self.n_ctrl = 0
        self.collisions = 0
        self.collision_steps = 0
        self.scrape_steps = 0
        self._pairs_prev = np.zeros(0, dtype=np.int64)
        self.min_dist = self.d0
        self.best_prog = 0.0  # rota varsa yol boyunca, yoksa kuş uçuşu ilerleme (m)
        self._best_hist = [(0.0, 0.0)]
        self.max_tilt = 0.0
        self.v_max = 0.0
        self._slip_now = 0.0
        self._tilt_now = 0.0
        self.u = np.zeros(2)
        # Koridora sığma (fizikten önce): dış genişlik koridordan büyükse robot duvarların içinde doğar. Bu GÖREV
        # başarısızlığıdır (kısıt ihlali/anomali değil): bölüm fizik koşmadan biter, hedef açığı 1.
        self.blocked = bool(self.course.kind == "corridor" and robot.outer_width > self.course.corridor_width - 0.02)
        if self.blocked:
            self.done = True
        self.obs = self.observe()
        self.trace: dict[str, list] = {"t": [], "qpos": [], "u": [], "E": [], "slip": [], "tilt": []} if settings.record else {}

    # ------------------------------------------------------------- gözlem
    def rays(self) -> np.ndarray:
        d, m = self.d, self.m
        R = d.xmat[self.chassis].reshape(3, 3)
        vec = (self.ray_local @ R.T).ravel()
        n = len(self.angles)
        dist = np.empty(n)
        gid = np.empty(n, dtype=np.int32)
        mujoco.mj_multiRay(m, d, d.site_xpos[self.sensor_site], vec, GEOMGROUP_ENV, True, -1, gid, dist, None, n,
                           self.sensor_range)
        hit = (gid >= 0) & (dist >= 0) & (dist <= self.sensor_range)
        meas = dist + self.noise * self.rng.standard_normal(n)
        return np.where(hit, np.exp(-np.maximum(meas, 0.0) / PROX_SCALE), 0.0)

    def observe(self) -> np.ndarray:
        d = self.d
        R = d.xmat[self.chassis].reshape(3, 3)
        p = d.xpos[self.chassis]
        if self.path_pts is not None:
            target, dist = self._carrot(p)
            g = target - p
        else:
            g = self.goal - p
            dist = float(np.linalg.norm(g))
        n = self.normal
        gp = g - (g @ n) * n
        gb = R.T @ gp
        beta = math.atan2(gb[1], gb[0])
        v_body = R.T @ d.qvel[0:3]
        o = np.empty(7 + len(self.angles))
        o[0], o[1], o[2] = math.sin(beta), math.cos(beta), math.tanh(dist / 5.0)
        o[3], o[4] = v_body[0] / 2.0, d.qvel[5] / 2.0
        o[5] = math.asin(max(-1.0, min(1.0, R[2, 0]))) / 0.5
        o[6] = math.asin(max(-1.0, min(1.0, R[2, 1]))) / 0.5
        o[7:] = self.rays()
        return o

    def _carrot(self, p: np.ndarray) -> tuple[np.ndarray, float]:
        """Yol üzerindeki en yakın nokta (ilerleme monoton, [s − 0,5, s + 3] penceresinde) + lookahead."""
        pts, seg, ln, cum = self.path_pts, self.path_seg, self.path_len, self.path_cum
        rel = p - pts[:-1]
        tt = np.clip(np.einsum("ij,ij->i", rel, seg) / np.maximum(ln * ln, 1e-12), 0.0, 1.0)
        proj = pts[:-1] + tt[:, None] * seg
        sv = cum[:-1] + tt * ln
        dd = np.linalg.norm(proj - p, axis=1)
        ok = (sv >= self.path_s - 0.5) & (sv <= self.path_s + 3.0)
        dd = np.where(ok, dd, np.inf)
        if np.isfinite(dd).any():
            self.path_s = max(self.path_s, float(sv[int(np.argmin(dd))]))
        sc = min(self.path_s + self.lookahead, float(cum[-1]))
        k = min(int(np.searchsorted(cum, sc, side="right")) - 1, len(seg) - 1)
        target = pts[k] + seg[k] * ((sc - cum[k]) / max(ln[k], 1e-12))
        return target, float(cum[-1] - self.path_s)

    # ------------------------------------------------------------- adım
    def step_control(self, u_override: np.ndarray | None = None) -> bool:
        """Bir kontrol periyodu (20 ms). Bölüm bittiyse True döner."""
        if self.done:
            return True
        d, m = self.d, self.m
        a = np.asarray(self.controller(self.obs) if u_override is None else u_override, dtype=float)
        if not np.all(np.isfinite(a)):
            a = np.zeros(2)
        a = np.clip(a, -1.0, 1.0)
        if self.latency:
            self.latency.append(a)
            a = self.latency.pop(0)
        if self.depleted:
            a = np.zeros(2)
        w0 = self.w0
        u4 = np.array([a[0], a[1], a[0], a[1]])
        u4, sc = self.drive.limit_duty(u4, d.qvel[w0:w0 + 4], self.p_static, self.i_batt_max)
        if sc < 1.0:
            self.limited_steps += 1
        self.u = u4[:2].copy()
        d.ctrl[:4] = u4
        n = self.n_sub
        k0 = self.k
        om, tau = self._om, self._tau
        for j in range(k0, k0 + n):
            om[j] = d.qvel[w0:w0 + 4]
            mujoco.mj_step(m, d)
            tau[j] = d.actuator_force[:4]
        self.k += n
        self.t = self.k * self.dt
        self.n_ctrl += 1
        # batarya enerjisi (bitme kontrolü için ucuz toplam; ayrıntılı defter sonda)
        dr = self.drive
        o, t = om[k0:self.k], tau[k0:self.k]
        i = t / dr.torque_per_amp
        pt = (i * dr.R + dr.k * dr.G * o) * i
        self.E_batt += (float(np.maximum(pt, 0.0).sum()) / dr.eta_driver + self.p_static * n) * self.dt
        self._ebat.append(self.E_batt)
        self._metrics()
        if not self.done:
            self.obs = self.observe()
        if self.settings.record:
            tr = self.trace
            tr["t"].append(self.t)
            tr["qpos"].append(d.qpos.copy())
            tr["u"].append(self.u.copy())
            tr["E"].append(self.E_batt)
            tr["slip"].append(self._slip_now)
            tr["tilt"].append(self._tilt_now)
        return self.done

    def _metrics(self) -> None:
        d, s = self.d, self.settings
        p = d.xpos[self.chassis]
        if not (np.isfinite(d.qpos).all() and np.isfinite(d.qvel).all()):
            self.anomaly = "NaN"
            self.done = True
            return
        vlin = math.sqrt(float(d.qvel[0] ** 2 + d.qvel[1] ** 2 + d.qvel[2] ** 2))
        if vlin > self.v_max:
            self.v_max = vlin
        if vlin > self.v_limit:
            self.anomaly = f"hız {vlin:.1f} m/s > {self.v_limit:.1f}"
            self.done = True
            return
        nc = d.ncon
        if nc:
            pen = float(-d.contact.dist[:nc].min())
            if pen > s.penetration_max:
                self.anomaly = f"girişim {pen * 1000:.0f} mm"
                self.done = True
                return
        R = d.xmat[self.chassis].reshape(3, 3)
        self.path += math.sqrt(float(((p - self._p_prev) ** 2).sum()))
        self._p_prev = p.copy()
        # kayma: tekerlek merkezinin ileri hızı ile çevre hızı (vektörel)
        w = d.qvel[self.w0:self.w0 + 4]
        om_w = R @ d.qvel[3:6]
        rw = d.xpos[self.wheel_body] - p
        vw = d.qvel[0:3] + np.cross(om_w, rw)
        vx = vw @ R[:, 0]
        rim = w * self.robot.r
        slip = np.abs(rim - vx) / np.maximum(np.maximum(np.abs(rim), np.abs(vx)), 0.05)
        sm = float(slip.mean())
        self._slip_now = sm
        self.slip_sum += sm
        self.slip_over += int(sm > 0.2)
        # devrilme
        tilt = math.degrees(math.acos(max(-1.0, min(1.0, float(R[:, 2] @ self.normal)))))
        self._tilt_now = tilt
        self.max_tilt = max(self.max_tilt, tilt)
        # temaslar (vektörel sınıflama)
        if nc:
            g1 = d.contact.geom1[:nc]
            g2 = d.contact.geom2[:nc]
            k1, k2 = self.gkind[g1], self.gkind[g2]
            body1, body2 = k1 == 2, k2 == 2
            other = np.where(body1, k2, k1)
            anybody = body1 | body2
            scrape = bool(np.any(anybody & (other == 3)))
            hit = (anybody & ((other == 4) | (other == 5))) | ((k1 == 1) & (k2 == 4)) | ((k2 == 1) & (k1 == 4))
            pairs = np.unique(np.minimum(g1[hit], g2[hit]).astype(np.int64) * self.ngeom + np.maximum(g1[hit], g2[hit]))
        else:
            scrape = False
            pairs = np.zeros(0, dtype=np.int64)
        if pairs.size:
            self.collisions += int(np.setdiff1d(pairs, self._pairs_prev, assume_unique=True).size)
            self.collision_steps += 1
        self._pairs_prev = pairs
        self.scrape_steps += int(scrape)
        dist = math.sqrt(float(((self.goal - p) ** 2).sum()))
        if dist < self.min_dist:
            self.min_dist = dist
        prog = self.path_s if self.path_pts is not None else self.d0 - dist
        if prog > self.best_prog:
            self.best_prog = prog
        if self.E_batt > self.capacity_J:
            self.depleted = True
        if dist < self.course.goal_radius:
            self.success, self.t_goal, self.done = True, self.t, True
        elif tilt > s.tip_deg:
            self.tipped, self.done = True, True
        elif self.t >= self.course.t_max - 1e-9:
            self.done = True
        elif s.stuck_stop:
            # takılma: son stuck_window s içinde en iyi ilerleme (koridorda yol boyunca) stuck_progress'ten az arttı
            if self.n_ctrl % 25 == 0:
                self._best_hist.append((self.t, self.best_prog))
                old = [b for (tt, b) in self._best_hist if tt <= self.t - s.stuck_window + 1e-9]
                if old and self.best_prog - old[-1] < s.stuck_progress:
                    self.stuck, self.done = True, True

    def run(self) -> dict:
        while not self.step_control():
            pass
        return self.result()

    # ------------------------------------------------------------- sonuç
    def ledger(self) -> EnergyLedger:
        led = EnergyLedger(self.drive, self.p_static)
        led.add(self._om[:self.k], self._tau[:self.k], self.dt, period=self.n_sub)
        led.limited_steps = self.limited_steps
        return led

    def result(self) -> dict:
        p = self.d.xpos[self.chassis]
        d_end = float(np.linalg.norm(self.goal - p))
        # İlerleme ve hedef açığı: koridorda ROTA BOYUNCA (kırık yolda kuş uçuşu uzaklık tekdüze azalmaz), diğerlerinde
        # kuş uçuşu. Başarıda tam.
        if self.route_len is not None:
            L = self.route_len
            progress = L if self.success else min(max(self.path_s, 0.0), L)
            shortfall = 0.0 if self.success else min(1.0, 1.0 - progress / L)
        else:
            progress = max(0.0, self.d0 - d_end) if not self.success else self.d0
            shortfall = 0.0 if self.success else min(1.0, d_end / self.d0)
        led = self.ledger()
        E = led.battery_J
        t_max = self.course.t_max
        if self.success:
            E_tmax = E
        else:  # son 2 s'nin ortalama gücüyle t_max'a uzat (erken bitiş enerji avantajı vermez)
            nb = min(len(self._ebat), max(1, round(2.0 / self.settings.ctrl_dt)))
            e = np.array(self._ebat)
            # hiç adım yoksa (koridora sığmayan): robot t_max boyunca yalnız sabit yükü harcar
            P = (e[-1] - (e[-nb - 1] if len(e) > nb else 0.0)) / (nb * self.settings.ctrl_dt) if len(e) else self.p_static
            E_tmax = E + max(P, self.p_static) * max(0.0, t_max - self.t)
        viol = {
            # Batarya akımı: sürekli sınır (1 s ortalaması ≤ 1,1·3C) ve tepe sınırı (20 ms ortalaması ≤ 2·3C); motor.py.
            "batarya akımı": max(led.batt_current_max_1s() / (1.1 * self.i_batt_max),
                                 led.batt_current_max_avg / (2.0 * self.i_batt_max)) - 1.0,
            "motor ısıl": led.theta_max - 1.0,
            "batarya kapasitesi": E / self.capacity_J - 1.0,
            "sayısal anomali": 1.0 if self.anomaly else -1.0,
            "hız sınırı": self.v_max / self.settings.v_safe - 1.0,
        }
        n = max(self.n_ctrl, 1)
        out = {
            "course": self.course.name(), "kind": self.course.kind, "success": bool(self.success),
            "time": float(self.t_goal) if self.success else float(t_max), "t_max": t_max,
            "t_end": self.t, "d0": self.d0, "d_end": d_end, "route_len": self.route_len, "shortfall": shortfall,
            "progress": progress, "path": self.path, "energy_J": E, "energy_J_tmax": E_tmax,
            "J_per_m": E_tmax / max(progress, 0.05),
            "tipped": bool(self.tipped), "stuck": bool(self.stuck), "blocked": self.blocked, "max_tilt": self.max_tilt,
            "v_max": self.v_max,
            "slip_mean": self.slip_sum / n, "slip_frac": self.slip_over / n,
            "collisions": self.collisions, "collision_frac": self.collision_steps / n, "scrape_frac": self.scrape_steps / n,
            "depleted": bool(self.depleted), "anomaly": self.anomaly, "violations": viol,
            "violation": float(sum(max(0.0, v) for v in viol.values())), "ledger": led.to_dict(),
        }
        if self.settings.record:
            out["trace"] = {k: np.array(v) for k, v in self.trace.items()}
        return out


def run_episode(robot: Robot, controller, course: Course, perturb: Perturb | None = None,
                settings: SimSettings = SimSettings()) -> dict:
    return Episode(robot, controller, course, perturb, settings).run()
