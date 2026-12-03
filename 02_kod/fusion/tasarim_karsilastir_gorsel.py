"""Fusion'da yan yana kurulan GA ve ANN vekil tasarımlarının üstten / arkadan görüntülerini etiketli tek görselde birleştirir.

Önce (Fusion'da, boş bir belgede):
  py -3.12 fusion/ga_tasarim_veri.py --ad temel_tarama_15 --cikti tasarim_ga_tt15.json
  py -3.12 fusion/ga_tasarim_veri.py --ad temel_tarama_15 --dogrulama <vekil_tt15_i3_avl_dogrulama.csv> --cikti tasarim_vekil_i3.json
  py -3.12 fusion/ga_tasarim_puruzsuz.py --veri .../tasarim_ga_tt15.json --on GA --konum -550 --parcali oto --birlestir --son 18
  py -3.12 fusion/ga_tasarim_puruzsuz.py --veri .../tasarim_vekil_i3.json --on Vekil --konum 550 --parcali oto --birlestir --son 18
  görünüşler: tasarim_ga_vekil_ust.png (göz +z), tasarim_ga_vekil_arka.png (göz +x); GA solda (y < 0).
Çıktı: 03_cikti/fusion/tasarim_ga_vekil.png
"""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

K = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "03_cikti", "fusion")
MAVI, TURUNCU, MUREKKEP, IKINCIL = "#2a78d6", "#eb6834", "#0b0b0b", "#52514e"


def kirp(yol, pay=30):
    im = plt.imread(yol)[..., :3]
    arka = np.median(np.r_[im[0], im[-1]], 0)
    m = np.abs(im - arka).max(2) > 0.08
    r, c = np.flatnonzero(m.any(1)), np.flatnonzero(m.any(0))
    return im[max(r[0] - pay, 0):r[-1] + pay, max(c[0] - pay, 0):c[-1] + pay]


def satir(d):
    o = d["ozet"]
    return (f"genel PI {o['PI']:.3f}  ·  {o['t_dk']:.0f} dk  ·  {o['menzil_km']:.0f} km  ·  V_s {o['Vs']:.1f} m/s\n"
            f"S {o['S_m2']:.3f} m²  ·  AR {o['AR']:.2f}  ·  {o['kutle_g']:.0f} g  ·  kök/kırılma {d['profiller'][0]} / {d['profiller'][1]}")


ga = json.load(open(os.path.join(K, "tasarim_ga_tt15.json"), encoding="utf-8"))
vk = json.load(open(os.path.join(K, "tasarim_vekil_i3.json"), encoding="utf-8"))
ust, arka = kirp(os.path.join(K, "tasarim_ga_vekil_ust.png")), kirp(os.path.join(K, "tasarim_ga_vekil_arka.png"))
fig = plt.figure(figsize=(16, 10.5))
a1 = fig.add_axes([0.02, 0.30, 0.96, 0.56]); a1.imshow(ust); a1.axis("off")
a2 = fig.add_axes([0.02, 0.02, 0.96, 0.25]); a2.imshow(arka); a2.axis("off")
a1.text(0.0, 1.0, "üstten", transform=a1.transAxes, fontsize=12, color=IKINCIL, va="bottom")
a2.text(0.0, 1.0, "arkadan", transform=a2.transAxes, fontsize=12, color=IKINCIL, va="bottom")
for x, (renk, ad, d) in zip((0.02, 0.52), ((MAVI, "Genetik algoritma (AVL + XFOIL), tt15", ga),
                                            (TURUNCU, "Sinir ağı vekili + GA, tur 3 (AVL'de doğrulandı)", vk))):
    fig.text(x, 0.955, ad, fontsize=17, weight="bold", color=renk, va="top")
    fig.text(x, 0.92, satir(d), fontsize=12.5, color=MUREKKEP, va="top", linespacing=1.5)
fig.savefig(os.path.join(K, "tasarim_ga_vekil.png"), dpi=130, facecolor="white")
print("yazıldı: tasarim_ga_vekil.png")
