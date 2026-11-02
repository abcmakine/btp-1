"""Orijinal STL gövde parçaları 07 + 08: her B-rep yüzü ayrı renk (tasarımcının yüzey kurgusunu görmek için).
Çıktı: 03_cikti/render/stl_arka/yuzler_*.png"""
import os

import numpy as np
import trimesh

import oml_render
from montaj import KOK
from oml_render import aktor, ciz

BREP = os.path.join(KOK, "03_cikti", "brep")
oml_render.CIKTI = os.path.join(KOK, "03_cikti", "render", "stl_arka")
rng = np.random.default_rng(3)

if __name__ == "__main__":
    aktorler = []
    for no in (7, 8):
        m = trimesh.load(os.path.join(BREP, f"parca_{no:02d}_montajda.stl"))
        y = np.load(os.path.join(BREP, f"yuz_{no:02d}.npy"))
        for f in np.unique(y):
            renk = tuple(0.25 + 0.7 * rng.random(3))
            aktorler.append(aktor(m.submesh([y == f], append=True), renk=renk))
    gorus = {
        "yuzler_yan": ((-1, 0, 0), (0, 1, 0), (742, 125, 0), 120),
        "yuzler_iso_ust": ((-1, 0.8, -0.6), (0, 1, 0), (742, 125, 0), 120),
        "yuzler_iso_alt": ((-1, -0.7, -0.6), (0, 1, 0), (742, 115, 0), 120),
        "yuzler_ust": ((0, 1, 0), (0, 0, 1), (742, 125, 0), 120),
        "yuzler_alt": ((0, -1, 0), (0, 0, 1), (742, 115, 0), 120),
    }
    for ad, (yon, yuk, odak, olcek) in gorus.items():
        ciz(aktorler, f"{ad}.png", yon, yuk, odak, olcek, boyut=(1300, 950), baslik="STL parca 07 + 08: her B-rep yuzu ayri renk")
    print("tamam")
