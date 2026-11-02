"""Orijinal STL'nin kesitleri ve kuyruk yuzleri (referans gorunum; tasarim modeli kullanilmaz).

  yari saydam: referans montaj STL'i (govde + kanatlar)
  kesit cizgileri (z sabit, dis kontur): kirmizi govde_08 (z < 0), mavi govde_07 (0 <= z < 137), yesil on parcalar
  dolu renkli yuzler (brep_iz.py): koyu kirmizi R16 dengeleyici kok fillet'leri, turuncu kuyruk borusu yan yuzleri
Cikti: 03_cikti/render/tasarim/stl_kesitler_*.png
"""
import os

import numpy as np
import trimesh

from govde_cad import GOVDE, en_buyuk, poligon_birlesimi
from kesit_gorsel import cizgi_aktoru
from kesitler import montaj_parcasi
from montaj import KOK
from oml_render import REFERANS, aktor, ciz

BREP = os.path.join(KOK, "03_cikti", "brep")
R16 = {7: (8, 9, 25, 26), 8: (6, 7, 39, 44, 41, 42)}
BORU = {8: (47, 53)}


def yuz_mesh(no, yuzler):
    m = trimesh.load(os.path.join(BREP, f"parca_{no:02d}_montajda.stl"))
    y = np.load(os.path.join(BREP, f"yuz_{no:02d}.npy"))
    return m.submesh([np.isin(y, yuzler)], append=True)


def dis_kontur(meshler, z):
    g = poligon_birlesimi(meshler, "z", z, [0, 1])
    if g is None or g.is_empty:
        return None
    g = en_buyuk(g.buffer(0.8, join_style=1).buffer(-0.8, join_style=1))
    P = np.asarray(g.exterior.coords)
    return np.c_[P, np.full(len(P), z)]


if __name__ == "__main__":
    govde = [montaj_parcasi(a) for a in GOVDE]
    ref = trimesh.util.concatenate([montaj_parcasi(a) for a in REFERANS])
    golge = aktor(ref, renk=(0.85, 0.78, 0.65))
    golge.GetProperty().SetOpacity(0.30)
    gruplar = {"08": [], "07": [], "on": []}
    for z in np.arange(-146, 345, 6.0):
        k = dis_kontur(govde, z)
        if k is not None:
            gruplar["08" if z < 0 else "07" if z < 137 else "on"].append(k)
    cizgiler = [cizgi_aktoru(gruplar["08"], (0.85, 0.15, 0.10), 2.5),
                cizgi_aktoru(gruplar["07"], (0.10, 0.35, 0.85), 2.5),
                cizgi_aktoru(gruplar["on"], (0.10, 0.60, 0.25), 2.5)]
    yuzler = [aktor(trimesh.util.concatenate([yuz_mesh(n, f) for n, f in R16.items()]), renk=(0.70, 0.05, 0.05)),
              aktor(yuz_mesh(8, BORU[8]), renk=(1.0, 0.60, 0.15))]
    baslik = ("ORIJINAL STL - kesitler: kirmizi parca 08, mavi parca 07, yesil on | "
              "yuzler: koyu kirmizi R16 kok fillet, turuncu kuyruk borusu")
    gorus = {
        "kuyruk_iso": ((-1, 0.6, -0.9), (0, 1, 0), (742, 135, -30), 120),
        "kuyruk_yan": ((-1, 0, 0), (0, 1, 0), (742, 140, -20), 125),
        "kuyruk_ust": ((0, 1, 0), (0, 0, 1), (742, 120, -20), 125),
        "kuyruk_on_ust": ((-0.6, 0.9, 0.7), (0, 1, 0), (742, 135, -10), 110),
        "genel": ((-1, 0.7, 0.8), (0, 1, 0), (742, 125, 90), 270),
    }
    for ad, (yon, yuk, odak, olcek) in gorus.items():
        ciz([golge] + yuzler + cizgiler, f"stl_kesitler_{ad}.png", yon, yuk, odak, olcek, boyut=(1300, 950),
            baslik=baslik)
    print("tamam")
