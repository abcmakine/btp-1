"""Gecis modeli ara asama gorselleri: model (gri), STL'ye sapma (0-2 mm), ayni acidan referans STL ve arka kesitler.
Kullanim: py -3.12 gecis_render.py <asama_adi>   (03_cikti/oml/gecis/<asama_adi>.stl)
Cikti: 03_cikti/render/gecis/<asama_adi>_*.png"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import trimesh

import oml_render
from govde_cad import X_SIM
from kesitler import montaj_parcasi
from montaj import KOK
from oml_render import REFERANS, SAPMA_UST, aktor, ciz

oml_render.CIKTI = os.path.join(KOK, "03_cikti", "render", "gecis")
GORUS = {
    "kuyruk_iso": ((-1, 0.5, -1), (0, 1, 0), (742, 130, -100), 95),
    "kuyruk_yan": ((-1, 0, 0), (0, 1, 0), (742, 135, -80), 110),
    "kuyruk_alt": ((-0.8, -0.6, -0.6), (0, 1, 0), (742, 95, -90), 85),
    "kuyruk_ust_arka": ((-0.4, 1, -0.8), (0, 1, 0), (742, 125, -100), 90),
    "kanat_koku_ust": ((-0.7, 1, 0.9), (0, 1, 0), (705, 130, 20), 110),
    "genel": ((-1, 0.7, 0.8), (0, 1, 0), (742, 125, 90), 270),
    "burun": ((-1, 0.4, 1), (0, 1, 0), (742, 125, 300), 75),
}
ZLER = (-146.0, -138, -130, -122, -114, -106, -98, -90, -80, -60, -30, 0)

if __name__ == "__main__":
    ad = sys.argv[1]
    os.makedirs(oml_render.CIKTI, exist_ok=True)
    cad = trimesh.load(os.path.join(KOK, "03_cikti", "oml", "gecis", ad + ".stl"))
    ref = trimesh.util.concatenate([montaj_parcasi(a) for a in REFERANS])
    sag = cad.vertices[:, 0] <= X_SIM + 1          # yalnizca sag yari olabilir: sapmayi tum koselerde olc
    _, d, _ = trimesh.proximity.closest_point(ref, cad.vertices)
    print(f"{ad}: CAD -> STL sapmasi medyan {np.median(d):.2f}, %90 {np.percentile(d, 90):.2f}, "
          f"%99 {np.percentile(d, 99):.2f} mm")
    gri, renkli = aktor(cad, renk=(0.70, 0.76, 0.84)), aktor(cad, skaler=d)
    stl = aktor(ref, renk=(0.85, 0.78, 0.65))
    for g, (yon, yuk, odak, olcek) in GORUS.items():
        ciz([gri], f"{ad}_{g}.png", yon, yuk, odak, olcek, baslik=f"{ad} - {g}")
        ciz([renkli], f"{ad}_{g}_sapma.png", yon, yuk, odak, olcek, baslik=f"{ad} - {g} - sapma 0-{SAPMA_UST:.0f} mm")
        ref_png = os.path.join(oml_render.CIKTI, f"STL_{g}.png")
        if not os.path.exists(ref_png):
            ciz([stl], f"STL_{g}.png", yon, yuk, odak, olcek, baslik=f"referans STL - {g}")
    fig, ax = plt.subplots(3, 4, figsize=(20, 15))
    for a, z in zip(ax.flat, ZLER):
        for m, renk, lw in ((ref, "k", 0.8), (cad, "r", 1.4)):
            s = m.section([0, 0, 1], [0, 0, z])
            for q in ([] if s is None else s.discrete):
                a.plot(q[:, 0], q[:, 1], color=renk, lw=lw)
        a.set_xlim(X_SIM - 55, X_SIM + 55); a.set_ylim(117 - 45, 117 + 65)
        a.set_aspect("equal"); a.grid(alpha=.3); a.set_title(f"z = {z:.0f}")
    fig.suptitle(f"{ad}: siyah STL, kirmizi model", fontsize=14)
    fig.tight_layout()
    fig.savefig(os.path.join(oml_render.CIKTI, f"{ad}_kesitler.png"), dpi=65)
    print("tamam")
