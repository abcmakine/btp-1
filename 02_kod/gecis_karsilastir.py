"""Gecis testi: STL gövdesi (siyah) ile gövde U motor koku + fillet modelleri (renkli) arka kesitleri.
Kullanim: py -3.12 gecis_karsilastir.py 0 10 20 ...   Cikti: 03_cikti/render/plan_v2/gecis_test_kesitler.png"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import trimesh

from govde_cad import GOVDE, X_SIM
from kesitler import montaj_parcasi
from montaj import KOK

ZLER = (-146.0, -140, -134, -128, -122, -116, -110, -104, -98, -90, -80, -60)

if __name__ == "__main__":
    Rler = sys.argv[1:]
    stl = trimesh.util.concatenate([montaj_parcasi(a) for a in GOVDE])
    mdl = {R: trimesh.load(os.path.join(KOK, "03_cikti", "oml", "gecis_test", f"govde_motor_R{R}.stl")) for R in Rler}
    fig, ax = plt.subplots(3, 4, figsize=(20, 15))
    for a, z in zip(ax.flat, ZLER):
        for m, renk, lw, et in [(stl, "k", 0.8, "STL")] + [(mdl[R], f"C{i}", 1.4, f"R{R}") for i, R in enumerate(Rler)]:
            s = m.section([0, 0, 1], [0, 0, z])
            for j, d in enumerate([] if s is None else s.discrete):
                a.plot(d[:, 0], d[:, 1], color=renk, lw=lw, label=et if j == 0 else None)
        a.set_xlim(X_SIM - 40, X_SIM + 40); a.set_ylim(117 - 35, 117 + 45)
        a.set_aspect("equal"); a.grid(alpha=.3); a.set_title(f"z = {z:.0f}")
    ax.flat[0].legend(loc="lower left")
    fig.suptitle("Gövde U motor koku + gecis fillet'i: siyah STL, renkli model (yaricapa gore)", fontsize=14)
    fig.tight_layout()
    fig.savefig(os.path.join(KOK, "03_cikti", "render", "plan_v2", "gecis_test_kesitler.png"), dpi=65)
    print("tamam")
