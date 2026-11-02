"""Gövde arka bölgesi: orijinal STL (siyah) ve parametrik model (kırmızı) z kesitleri üst üste.
Çıktı: 03_cikti/render/stl_arka/kesit_karsilastirma.png"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import trimesh

from govde_cad import GOVDE
from kesitler import montaj_parcasi
from montaj import KOK

ZLER = (-148.0, -146, -143, -140, -136, -130, -124, -118, -110, -100, -90, -80)

def kesit(m, z):
    s = m.section([0, 0, 1], [0, 0, z])
    return [] if s is None else [d for d in s.discrete]

if __name__ == "__main__":
    stl = trimesh.util.concatenate([montaj_parcasi(a) for a in GOVDE])
    mdl = trimesh.load(os.path.join(KOK, "03_cikti", "oml", "parametrik", "ucak_oml.stl"))
    fig, ax = plt.subplots(3, 4, figsize=(18, 13))
    for a, z in zip(ax.flat, ZLER):
        for m, r, lw in ((stl, "k", 0.8), (mdl, "r", 1.2)):
            for d in kesit(m, z):
                a.plot(d[:, 0], d[:, 1], r, lw=lw)
        a.set_xlim(742.4 - 45, 742.4 + 45); a.set_ylim(117 - 40, 117 + 50)
        a.set_aspect("equal"); a.grid(alpha=.3); a.set_title(f"z = {z}")
    fig.suptitle("Gövde arka kesitleri: siyah STL, kırmızı parametrik model")
    out = os.path.join(KOK, "03_cikti", "render", "stl_arka", "kesit_karsilastirma.png")
    fig.tight_layout(); fig.savefig(out, dpi=80)
    print(out)
