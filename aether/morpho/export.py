"""Seçilen robot tasarımlarının dışa aktarımı.

    genome.json       genom (şema aether.morph/1), kol, kontrolcü türü
    robot_mjcf.xml    MuJoCo modeli (robot + düz zemin sahnesi; motor modeli dahil)
    robot.urdf        URDF TASLAĞI (uyumluluk sınırları dosyanın başında)
    robot.stl         geometrik model (ASCII STL, şasi çerçevesinde, bileşen ilkelleri üçgenlenmiş)
    bom.csv, bom.md   bileşen listesi (varsayımsal katalog değerleri)
    controller.json   kontrolcü ağırlıkları ve giriş/çıkış anlamı
    report.md         boyutlar, kütle dağılımı, motor tork/güç ve batarya enerji gereksinimi, performans

**Hiçbir çıktı üretime hazır değildir.** Üretilebilirlik, yapısal dayanım, ısıl tasarım,
elektrik güvenliği ve gerçek bileşen veri sayfaları ayrı mühendislik doğrulaması gerektirir.
"""

from __future__ import annotations

import csv
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np

from aether.morpho import catalog as C
from aether.morpho.body import WHEELS, Part, Robot, build_robot
from aether.morpho.control import HIDDEN, N_ACT, N_OBS, ClassicController, NeuralController
from aether.morpho.genome import Individual
from aether.morpho.mjcf import robot_xml
from aether.morpho.motor import Drive

DISCLAIMER = ("Bu tasarım bir SİMÜLASYON çıktısıdır ve üretime hazır DEĞİLDİR. Bütün katalog değerleri varsayımsaldır. "
              "Fizik modeli kısmen doğrulanmıştır (docs/V0.5_FIZIK_DOGRULAMA.md): özellikle kızaklı dönüş, bağımsız "
              "Coulomb modeline göre %13–41 sapar. Üretilebilirlik, yapısal dayanım, ısıl tasarım ve güvenlik ayrı "
              "mühendislik doğrulaması gerektirir.")


def export_design(outdir: str | Path, body: np.ndarray, brain, arm: str, meta: dict | None = None,
                  evaluation: dict | None = None) -> Path:
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    rb = build_robot(body)
    meta = dict(meta or {})
    ind = Individual(int(meta.get("id", 0)), np.asarray(body, float), None if brain is None else np.asarray(brain, float),
                     tuple(meta.get("parents", ())), int(meta.get("gen", 0)), meta.get("op", "export"),
                     {"arm": arm, **{k: v for k, v in meta.items() if k not in ("id", "parents", "gen", "op")}})
    g = ind.to_dict()
    g["controller_type"] = _ctl_type(arm)
    (out / "genome.json").write_text(json.dumps(g, ensure_ascii=False, indent=1))
    (out / "robot_mjcf.xml").write_text(mjcf_scene(rb))
    (out / "robot.urdf").write_text(urdf(rb))
    (out / "robot.stl").write_text(stl(rb))
    bom_rows = bom(rb)
    with open(out / "bom.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(bom_rows[0]))
        w.writeheader()
        w.writerows(bom_rows)
    (out / "bom.md").write_text(bom_md(bom_rows))
    (out / "controller.json").write_text(json.dumps(controller_doc(arm, rb, brain), ensure_ascii=False, indent=1))
    (out / "report.md").write_text(report(rb, arm, meta, evaluation))
    return out


def _ctl_type(arm: str) -> str:
    return {"ref": "klasik (sabit)", "body": "klasik (sabit)", "coevo_classic": "klasik (evrimleşmiş parametreler)"}.get(arm, "sinir ağı 14-12-2")


# ------------------------------------------------------------------- MJCF
def mjcf_scene(rb: Robot) -> str:
    body, acts, _ = robot_xml(rb, "", (0, 0, rb.r + 0.002))
    return ('<mujoco model="aether-morph-robot">\n<!-- ' + DISCLAIMER + ' -->\n'
            '<compiler angle="radian" autolimits="true"/>\n'
            '<option timestep="0.002" integrator="implicitfast" cone="elliptic" impratio="10"/>\n'
            '<worldbody><light pos="0 0 5" dir="0 0 -1" directional="true"/>'
            '<geom name="zemin" type="plane" size="20 20 0.1" friction="0.8 0 0"/>\n'
            f'{body}\n</worldbody>\n<actuator>{acts}</actuator>\n</mujoco>\n')


# ------------------------------------------------------------------- URDF
def urdf(rb: Robot) -> str:
    mc, cc, Ic = rb.mass_props(include_wheels=False)
    g = rb.genes
    L, W, H = g["chassis_length"], g["chassis_width"], C.CHASSIS_HEIGHT
    dr = Drive.from_robot(rb)
    lines = [
        '<?xml version="1.0"?>',
        "<!-- AETHER V0.5 URDF TASLAĞI",
        f"     {DISCLAIMER}",
        "     Uyumluluk sınırları:",
        "     - URDF motor modeli taşımaz: DC motor eğrisi, dişli verimi, akım sınırı, batarya sınırlayıcı YOK.",
        "       effort/velocity sınırları tekerlekteki en büyük tork ve boşta hızdır (bilgi amaçlı).",
        "     - İç bileşenler (motor, batarya, elektronik, yük, sensör) base_link ataletine toplandı.",
        "     - Sürtünme, yuvarlanma direnci ve temas parametreleri yok (simülatöre özgü etiketler eklenmedi).",
        "     - Çarpışma geometrisi: şasi kutusu + silindir tekerlekler; görsel = çarpışma.",
        "     - Tekerlek ekseni y; URDF silindiri z ekseninde olduğundan rpy = (−π/2, 0, 0) döndürülür.",
        "-->",
        '<robot name="aether_morph">',
        '  <!-- MuJoCo içe aktarıcısı için: kök bağlantı dünyaya kaynaştırılmasın (ROS araçları bu etiketi yok sayar) -->',
        '  <mujoco><compiler fusestatic="false" discardvisual="true" balanceinertia="false"/></mujoco>',
        '  <link name="base_link">',
        f'    <inertial><origin xyz="{_v(cc)}" rpy="0 0 0"/><mass value="{mc:.6g}"/>',
        f'      <inertia ixx="{Ic[0, 0]:.6g}" ixy="{Ic[0, 1]:.6g}" ixz="{Ic[0, 2]:.6g}" iyy="{Ic[1, 1]:.6g}" iyz="{Ic[1, 2]:.6g}" izz="{Ic[2, 2]:.6g}"/></inertial>',
        f'    <visual><geometry><box size="{L:.6g} {W:.6g} {H:.6g}"/></geometry></visual>',
        f'    <collision><geometry><box size="{L:.6g} {W:.6g} {H:.6g}"/></geometry></collision>',
        "  </link>",
    ]
    for nm, sx, sy in WHEELS:
        w = next(p for p in rb.parts if p.body == f"w_{nm}")
        I = w.inertia()
        # URDF silindiri z ekseninde; yerel çerçeve rpy ile döndürüldüğü için atalet yerel z = tekerlek ekseni
        izz, ixx = I[1, 1], I[0, 0]
        lines += [
            f'  <link name="wheel_{nm}">',
            f'    <inertial><origin xyz="0 0 0" rpy="0 0 0"/><mass value="{w.mass:.6g}"/>'
            f'<inertia ixx="{ixx:.6g}" ixy="0" ixz="0" iyy="{ixx:.6g}" iyz="0" izz="{izz:.6g}"/></inertial>',
            f'    <visual><geometry><cylinder radius="{w.size[0]:.6g}" length="{w.size[1]:.6g}"/></geometry></visual>',
            f'    <collision><geometry><cylinder radius="{w.size[0]:.6g}" length="{w.size[1]:.6g}"/></geometry></collision>',
            "  </link>",
            f'  <joint name="wheel_{nm}_joint" type="continuous"><parent link="base_link"/><child link="wheel_{nm}"/>',
            f'    <origin xyz="{_v(w.pos)}" rpy="-1.5707963267948966 0 0"/><axis xyz="0 0 1"/>',
            f'    <limit effort="{dr.tau_max:.6g}" velocity="{rb.wheel_omega0:.6g}"/>',
            f'    <dynamics damping="{C.BEARING_DAMPING:.6g}" friction="{rb.friction_torque * rb.gear_eff:.6g}"/></joint>',
        ]
    lines.append("</robot>")
    return "\n".join(lines) + "\n"


def _v(x) -> str:
    return " ".join(f"{float(v):.6g}" for v in x)


# -------------------------------------------------------------------- STL
def stl(rb: Robot, n_seg: int = 24) -> str:
    tris = []
    for p in rb.parts:
        tris += _prim_tris(p, n_seg)
    out = ["solid aether_morph"]
    for a, b, c in tris:
        nrm = np.cross(b - a, c - a)
        nn = np.linalg.norm(nrm)
        nrm = nrm / nn if nn > 0 else nrm
        out.append(f"  facet normal {_v(nrm)}\n    outer loop\n      vertex {_v(a)}\n      vertex {_v(b)}\n      vertex {_v(c)}\n    endloop\n  endfacet")
    out.append("endsolid aether_morph")
    return "\n".join(out) + "\n"


def _prim_tris(p: Part, n: int):
    if p.shape == "box":
        hx, hy, hz = np.array(p.size) / 2
        v = np.array([[sx * hx, sy * hy, sz * hz] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]) + p.pos
        faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        tris = []
        for a, b, c, d in faces:
            tris += [(v[a], v[b], v[c]), (v[a], v[c], v[d])]
        return tris
    r, h = p.size
    ang = np.linspace(0, 2 * math.pi, n + 1)[:-1]
    ax = {"x": 0, "y": 1, "z": 2}[p.axis]
    o = [i for i in range(3) if i != ax]

    def pt(a, s):
        q = np.zeros(3)
        q[o[0]], q[o[1]], q[ax] = r * math.cos(a), r * math.sin(a), s * h / 2
        return q + p.pos

    c0, c1 = p.pos.copy(), p.pos.copy()
    c0[ax] -= h / 2
    c1[ax] += h / 2
    tris = []
    for i in range(n):
        a, b = ang[i], ang[(i + 1) % n]
        tris += [(pt(a, -1), pt(b, -1), pt(b, 1)), (pt(a, -1), pt(b, 1), pt(a, 1)), (c0, pt(b, -1), pt(a, -1)), (c1, pt(a, 1), pt(b, 1))]
    return tris


# -------------------------------------------------------------------- BOM
def bom(rb: Robot) -> list[dict]:
    groups = defaultdict(list)
    for p in rb.parts:
        key = p.name.split("-")[0] if p.name.startswith(("motor", "tekerlek")) else ("şasi" if p.name.startswith("şasi") else p.name)
        groups[key].append(p)
    desc = {
        "şasi": f"Al sac kutu {rb.genes['chassis_length']:.3f}×{rb.genes['chassis_width']:.3f}×{C.CHASSIS_HEIGHT:.3f} m, t = {C.SHEET_T * 1000:.0f} mm",
        "motor": f"{rb.motor.name} + {rb.gear_stages} kademe dişli, G = {rb.gear_ratio:.1f}, η = {rb.gear_eff:.2f}",
        "tekerlek": f"Ø {rb.genes['wheel_diameter'] * 1000:.0f} mm × {rb.genes['wheel_width'] * 1000:.0f} mm",
        "batarya": f"Li-ion {rb.battery_wh:.0f} Wh, {C.V_BUS:.0f} V, {C.BATT_C_RATE:.0f}C",
        "elektronik": "denetleyici + 4 sürücü + IMU",
        "sensör": f"mesafe tarayıcı R = {rb.genes['sensor_range']:.1f} m, FOV = {rb.genes['sensor_fov']:.0f}°",
        "sensör-direği": f"Al boru h = {rb.genes['sensor_height'] * 1000:.0f} mm",
        "görev-yükü": "ortak görev yükü (bütün tasarımlarda aynı)",
    }
    rows = []
    for k, ps in groups.items():
        rows.append({"bileşen": k, "açıklama": desc.get(k, ""), "adet": len(ps) if k in ("motor", "tekerlek") else 1,
                     "birim_kütle_kg": round(ps[0].mass if k in ("motor", "tekerlek") else sum(p.mass for p in ps), 4),
                     "toplam_kütle_kg": round(sum(p.mass for p in ps), 4),
                     "birim_maliyet_eur": round(ps[0].cost if k in ("motor", "tekerlek") else sum(p.cost for p in ps), 2),
                     "toplam_maliyet_eur": round(sum(p.cost for p in ps), 2), "kaynak": "varsayımsal katalog"})
    return rows


def bom_md(rows) -> str:
    out = ["# Bileşen listesi (BOM)", "", f"> {DISCLAIMER}", "", "| Bileşen | Açıklama | Adet | Toplam kütle (kg) | Toplam maliyet (€) | Kaynak |",
           "|---|---|---|---|---|---|"]
    for r in rows:
        out.append(f"| {r['bileşen']} | {r['açıklama']} | {r['adet']} | {r['toplam_kütle_kg']:.3f} | {r['toplam_maliyet_eur']:.0f} | {r['kaynak']} |")
    out.append(f"| **Toplam** | | | **{sum(r['toplam_kütle_kg'] for r in rows):.3f}** | **{sum(r['toplam_maliyet_eur'] for r in rows):.0f}** | |")
    return "\n".join(out) + "\n"


# --------------------------------------------------------------- kontrolcü
def controller_doc(arm: str, rb: Robot, brain) -> dict:
    io = {"inputs": ["sin β", "cos β", "tanh(d/5)", "v_x/2", "ω_z/2", "yunuslama/0,5", "yatış/0,5"] +
          [f"ışın {i}: exp(−d/2 m)" for i in range(N_OBS - 7)],
          "outputs": ["u_sol (PWM görev oranı, −1…1)", "u_sağ"], "rate_hz": 50}
    if _ctl_type(arm).startswith("sinir"):
        nn = NeuralController(np.asarray(brain))
        return {"type": "mlp", "layers": [N_OBS, HIDDEN, N_ACT], "activation": "tanh", "W1": nn.W1.tolist(), "b1": nn.b1.tolist(),
                "W2": nn.W2.tolist(), "b2": nn.b2.tolist(), **io}
    from aether.morpho.optim import classic_decode
    params = ClassicController.DEFAULTS if arm in ("ref", "body") else {**ClassicController.DEFAULTS, **classic_decode(np.asarray(brain))}
    return {"type": "classic", "params": params, "fov_deg": rb.genes["sensor_fov"], **io}


# ----------------------------------------------------------------- rapor
def report(rb: Robot, arm: str, meta: dict, ev: dict | None) -> str:
    s = rb.summary()
    m, c, I = rb.mass_props()
    dr = Drive.from_robot(rb)
    tip = s["tip_angles_deg"]
    L = [f"# Tasarım raporu — {meta.get('title', 'AETHER V0.5 robotu')}", "", f"> {DISCLAIMER}", "",
         f"Kol: `{arm}` · kontrolcü: {_ctl_type(arm)} · koşu: {meta.get('run', '—')}", "",
         "## Boyutlar", "", "| Nicelik | Değer |", "|---|---|"]
    for k in ("chassis_length", "chassis_width", "wheelbase", "track", "wheel_diameter", "wheel_width", "sensor_height",
              "sensor_range", "sensor_fov", "battery_wh", "gear_ratio"):
        L.append(f"| {k} | {rb.genes[k]:.4g} |")
    L += [f"| motor | {rb.motor.name} |", f"| dış uzunluk × genişlik | {s['outer_length']:.3f} × {s['outer_width']:.3f} m |",
          f"| yerden yükseklik | {s['ground_clearance'] * 1000:.0f} mm |", "",
          "## Kütle dağılımı", "",
          f"- Toplam kütle **{m:.2f} kg**, ağırlık merkezi (şasi çerçevesi, aks yüksekliği orijin) "
          f"x = {c[0] * 1000:.1f}, y = {c[1] * 1000:.1f}, z = {c[2] * 1000:.1f} mm; yerden {tip['com_height'] * 1000:.0f} mm.",
          f"- Atalet tensörü (KM'de, kg·m²): Ixx = {I[0, 0]:.4f}, Iyy = {I[1, 1]:.4f}, Izz = {I[2, 2]:.4f}, "
          f"Ixy = {I[0, 1]:.2e}, Ixz = {I[0, 2]:.2e}, Iyz = {I[1, 2]:.2e}.",
          f"- Statik aks yükleri: ön {s['axle_loads_N'][0]:.1f} N, arka {s['axle_loads_N'][1]:.1f} N.",
          f"- Statik devrilme açıları (tekerlek desteği; şasi burnu değiyorsa alt sınır): ileri {tip['forward']:.1f}°, "
          f"geri {tip['backward']:.1f}°, yanal {tip['left']:.1f}°/{tip['right']:.1f}°.", "",
          "## Motor ve güç gereksinimi", "",
          f"- Kapasite (tekerlek başına): en büyük tork {dr.tau_max:.2f} N·m (sürücü akım sınırı {rb.motor.I_peak:.0f} A), "
          f"boşta hız {rb.wheel_omega0:.1f} rad/s, motor en büyük mekanik güç {rb.motor.p_max_reachable:.0f} W "
          f"(akım sınırıyla; teorik V²/4R = {rb.motor.p_max:.0f} W), sürekli akım {rb.motor.I_cont:.1f} A.",
          f"- Düz zemin en büyük hız (analitik) {s['top_speed_flat']:.2f} m/s; tork sınırlı en büyük eğim {s['max_slope_torque_deg']:.1f}°."]
    if ev and ev.get("home"):
        h = ev["home"]
        if h.get("n"):
            L += [f"- Değerlendirme parkurlarında gözlenen: tepe tekerlek torku {h['peak_torque']:.2f} N·m "
                  f"(kapasitenin %{100 * h['peak_torque'] / dr.tau_max:.0f}'i), en büyük RMS tork {h['rms_torque']:.2f} N·m, "
                  f"tepe motor elektrik gücü {h['peak_power']:.0f} W, ısıl durum en çok {h['thermal_max']:.2f} (1 = sürekli sınır), "
                  f"tepe batarya akımı {h['peak_batt_current']:.1f} A (sınır {rb.battery_max_current:.1f} A)."]
    L += ["", "## Batarya enerji gereksinimi", "",
          f"- Kapasite {rb.battery_wh:.0f} Wh = {rb.battery_wh * 3.6:.0f} kJ; sabit yük {rb.power_static:.1f} W (elektronik + sensör)."]
    if ev and ev.get("home", {}).get("n"):
        h = ev["home"]
        L += [f"- Değerlendirme parkurlarında en çok {h['energy_max'] / 3600:.3f} Wh "
              f"(kapasitenin %{100 * h['energy_max'] / 3600 / rb.battery_wh:.2f}'i); başarılı parkur ortalaması "
              f"{_f(None if h.get('energy_succ') is None else h['energy_succ'] / 3600, '.3f')} Wh; ilerleme başına {_f(h.get('jpm'), '.0f')} J/m.",
              f"- Kaba menzil tahmini (aynı J/m ile, %80 kullanılabilir kapasite): "
              f"{_f(None if not h.get('jpm') else 0.8 * rb.battery_wh * 3600 / h['jpm'] / 1000, '.1f')} km."]
    L += ["", "## Performans", ""]
    if ev:
        L += ["Geçerli başarı = hedefe ulaşma ∧ hiçbir kısıt ihlali yok (ön kayıtlı birincil ölçüt). Ham başarı yalnız hedefe ulaşma.", "",
              "| Ortam | Geçerli başarı | Ham başarı | Ortalama süre (başarılı, s) | J/m | Devrilme | Takılma | Çarpışma/parkur | İhlaller |",
              "|---|---|---|---|---|---|---|---|---|"]
        rows = [("ev (" + meta.get("env", "?") + ")", ev.get("home", {}))] + [(k, v) for k, v in (ev.get("transfer") or {}).items()]
        for name, h in rows:
            if not h.get("n"):
                continue
            L.append(f"| {name} | {_f(h.get('valid_success'), '.2f')} | {_f(h.get('success'), '.2f')} | {_f(h.get('time_succ'), '.1f')} | "
                     f"{_f(h.get('jpm'), '.0f')} | {_f(h.get('tipped'), '.2f')} | {_f(h.get('stuck'), '.2f')} | {_f(h.get('collisions'), '.1f')} | "
                     f"{', '.join(sorted(set(h.get('viol_kinds') or []))) or '—'} |")
        if ev.get("robust"):
            L += ["", "Model belirsizliği altında (ev ortamı):", "", "| Bozulma | Geçerli başarı | Ham başarı | J/m |", "|---|---|---|---|"]
            for k, h in ev["robust"].items():
                if h.get("n"):
                    L.append(f"| {k} | {_f(h.get('valid_success'), '.2f')} | {_f(h.get('success'), '.2f')} | {_f(h.get('jpm'), '.0f')} |")
    L += ["", "## Kısıtlar", "", "Statik: " + ("hepsi sağlanıyor" if rb.feasible else ", ".join(k for k, v in rb.violations.items() if v > 0)), "",
          "## Üretilebilirlik notları", "",
          "- Şasi tek parça sac kutu olarak modellendi; bağlantı elemanları, bükme yarıçapları ve dayanım hesaplanmadı.",
          "- Motor ve dişli kataloğu varsayımsal; gerçek ürün seçilince tork, hız, verim ve ısıl değerler veri sayfasıyla doğrulanmalı.",
          "- Batarya paketi düz kutu; hücre düzeni, BMS, soğutma ve sertifikasyon modellenmedi.",
          "- Sensör kütle/güç/maliyet modeli doğrusal ve varsayımsal.", ""]
    return "\n".join(L)



def _f(x, spec: str) -> str:
    """Sayı biçimle; None/NaN (ör. hiç başarılı parkur yok) → "—"."""
    try:
        v = float(x)
    except (TypeError, ValueError):
        return "—"
    return "—" if not np.isfinite(v) else format(v, spec)


__all__ = ["export_design", "urdf", "mjcf_scene", "stl", "bom", "report", "DISCLAIMER"]
