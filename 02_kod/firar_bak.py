"""Dengeleyici firar kenarı: STL'de firar kenarına yakın y-kesitleri (x-z düzlemi) ve B-rep yüz renkleri.
Çıktı: 03_cikti/render/stl_arka/firar_kesitleri.png"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import trimesh

from govde_cad import X_SIM
from montaj import KOK

BREP = os.path.join(KOK, "03_cikti", "brep")
YLER = (240.0, 220, 200, 180, 160, 145, 80, 60, 40)

if __name__ == "__main__":
    m = trimesh.load(os.path.join(BREP, "parca_08_montajda.stl"))
    yz = np.load(os.path.join(BREP, "yuz_08.npy"))
    fig, ax = plt.subplots(1, len(YLER), figsize=(4 * len(YLER), 6))
    for a, y in zip(ax, YLER):
        lines, fi = trimesh.intersections.mesh_plane(m, [0, 1, 0], [0, y, 0], return_faces=True)
        for f in np.unique(yz[fi]):
            L = lines[yz[fi] == f]
            sec = L[(L[:, :, 2].max(1) < -125)]
            if len(sec):
                a.plot(sec[:, :, 2].T, sec[:, :, 0].T, "-", lw=1.5, color=f"C{f % 10}")
                c = sec.reshape(-1, 3).mean(0)
                a.text(c[2], c[0], str(f), fontsize=8)
        a.set_xlim(-150, -128); a.set_ylim(X_SIM - 8, X_SIM + 8)
        a.set_aspect("equal"); a.grid(alpha=.3); a.set_title(f"y = {y:.0f}")
        a.set_xlabel("z")
    fig.suptitle("STL parca 08 - dengeleyici firar kenari kesitleri (renk/numara: B-rep yuzu)")
    fig.tight_layout()
    fig.savefig(os.path.join(KOK, "03_cikti", "render", "stl_arka", "firar_kesitleri.png"), dpi=65)
    print("tamam")
