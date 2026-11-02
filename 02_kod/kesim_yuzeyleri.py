"""Her parcadaki buyuk duzlemsel yuzeyleri (olasi kesim/oturma yuzeyleri) bulur.

Cikti: her parca icin alan sirasina gore duzlemsel yuzey gruplari; normal vektoru,
duzlem uzerindeki 2B boyutlari, alan ve cevre. Eslesen yuzeyler birbirine oturur.
"""
import glob
import json
import os

import numpy as np
import trimesh

kok = os.path.join(os.path.dirname(__file__), "..")
klasor = os.path.join(kok, "01_referans", "peregrine", "stl_parcalar")
MIN_ALAN = 150.0  # mm^2, bundan kucuk duzlemleri yok say


def duzlem_2b(m, yuz_idx, normal):
    """Yuz grubunun sinir noktalarini duzlem koordinatlarina indirger."""
    noktalar = m.vertices[np.unique(m.faces[yuz_idx])]
    z = normal / np.linalg.norm(normal)
    x = np.cross(z, [0, 0, 1.0]) if abs(z[2]) < 0.9 else np.cross(z, [1.0, 0, 0])
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    merkez = noktalar.mean(0)
    p = (noktalar - merkez) @ np.c_[x, y]
    return p, merkez


def sinir_cevresi(m, yuz_idx):
    alt = m.submesh([yuz_idx], append=True)
    kenarlar = alt.edges_sorted
    tekil, sayi = np.unique(kenarlar, axis=0, return_counts=True)
    sinir = tekil[sayi == 1]
    return float(np.linalg.norm(alt.vertices[sinir[:, 0]] - alt.vertices[sinir[:, 1]], axis=1).sum())


sonuc = {}
for yol in sorted(glob.glob(os.path.join(klasor, "*.stl"))):
    ad = os.path.basename(yol)
    m = trimesh.load(yol, force="mesh")
    m.merge_vertices()
    gruplar = []
    for yuzler, alan, normal in zip(m.facets, m.facets_area, m.facets_normal):
        if alan < MIN_ALAN:
            continue
        p, merkez = duzlem_2b(m, yuzler, normal)
        boyut = p.max(0) - p.min(0)
        gruplar.append({
            "alan": round(float(alan), 1),
            "normal": np.round(normal, 3).tolist(),
            "merkez": np.round(merkez, 1).tolist(),
            "boyut2b": np.round(np.sort(boyut)[::-1], 1).tolist(),
            "cevre": round(sinir_cevresi(m, yuzler), 1),
        })
    gruplar.sort(key=lambda g: -g["alan"])
    sonuc[ad] = gruplar[:6]
    print(f"\n{ad}  toplam alan={m.area:.0f} mm2  hacim={m.volume:.0f} mm3  kapali={m.is_watertight}")
    for g in gruplar[:6]:
        print(f"  alan={g['alan']:8.1f}  cevre={g['cevre']:7.1f}  boyut={g['boyut2b']}  "
              f"normal={g['normal']}  merkez={g['merkez']}")

with open(os.path.join(kok, "03_cikti", "kesim_yuzeyleri.json"), "w", encoding="utf-8") as f:
    json.dump(sonuc, f, indent=1, ensure_ascii=False)
