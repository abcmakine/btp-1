"""Farkli parcalardaki duzlemsel yuzeyleri imzalarina gore eslestirir.

Imza = (alan, sinir cevresi, ana eksenler boyunca uzunluklar). Iki yuzeyin imzasi
toleranslar icinde ayniysa bu yuzeyler buyuk olasilikla birbirine oturan kesim yuzeyleridir.
"""
import glob
import itertools
import os

import numpy as np
import trimesh

kok = os.path.join(os.path.dirname(__file__), "..")
klasor = os.path.join(kok, "01_referans", "peregrine", "stl_parcalar")
MIN_ALAN = 250.0


def yuzey_imzasi(m, yuzler, normal):
    alt = m.submesh([yuzler], append=True)
    tekil, sayi = np.unique(alt.edges_sorted, axis=0, return_counts=True)
    sinir = tekil[sayi == 1]
    cevre = np.linalg.norm(alt.vertices[sinir[:, 0]] - alt.vertices[sinir[:, 1]], axis=1).sum()
    p = alt.vertices
    n = normal / np.linalg.norm(normal)
    c = p - p.mean(0)
    c = c - np.outer(c @ n, n)
    _, _, v = np.linalg.svd(c, full_matrices=False)
    q = c @ v[:2].T
    eksen = q.max(0) - q.min(0)
    return float(cevre), np.sort(eksen)[::-1], p.mean(0)


kayitlar = []
for yol in sorted(glob.glob(os.path.join(klasor, "*.stl"))):
    ad = os.path.basename(yol)[:-4]
    m = trimesh.load(yol, force="mesh")
    m.merge_vertices()
    for yuzler, alan, normal in zip(m.facets, m.facets_area, m.facets_normal):
        if alan < MIN_ALAN:
            continue
        cevre, eksen, merkez = yuzey_imzasi(m, yuzler, normal)
        kayitlar.append((ad, float(alan), cevre, eksen, normal, merkez))

print(f"{len(kayitlar)} duzlemsel yuzey bulundu\n")
eslesmeler = []
for a, b in itertools.combinations(kayitlar, 2):
    if a[0] == b[0]:
        continue
    da = abs(a[1] - b[1]) / max(a[1], b[1])
    dc = abs(a[2] - b[2]) / max(a[2], b[2])
    de = np.abs(a[3] - b[3]).max()
    if da < 0.06 and dc < 0.06 and de < 3.0:
        eslesmeler.append((da + dc + de / 100, a, b))

eslesmeler.sort(key=lambda t: t[0])
for skor, a, b in eslesmeler:
    print(f"{a[0]} <-> {b[0]}  alan {a[1]:.0f}/{b[1]:.0f}  cevre {a[2]:.0f}/{b[2]:.0f}  "
          f"eksen {np.round(a[3], 1)}/{np.round(b[3], 1)}  "
          f"n {np.round(a[4], 2)} / {np.round(b[4], 2)}")
