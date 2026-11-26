"""Her STL parcasinin izometrik onizlemesini tek bir PNG'de toplar."""
import glob
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import trimesh
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

kok = os.path.join(os.path.dirname(__file__), "..")
klasor = os.path.join(kok, "01_referans", "peregrine", "stl_parcalar")
cikti = sys.argv[1] if len(sys.argv) > 1 else os.path.join(kok, "03_cikti", "figurler", "geometri", "stl_parcalar_onizleme.png")

yollar = sorted(glob.glob(os.path.join(klasor, "*.stl")))
fig = plt.figure(figsize=(16, 12))
for i, yol in enumerate(yollar):
    m = trimesh.load(yol, force="mesh", process=False)
    if len(m.faces) > 6000:
        secim = np.random.default_rng(0).choice(len(m.faces), 6000, replace=False)
        yuzler = m.vertices[m.faces[secim]]
    else:
        yuzler = m.vertices[m.faces]
    ax = fig.add_subplot(3, 4, i + 1, projection="3d")
    ax.add_collection3d(Poly3DCollection(yuzler, facecolor="#9fb3c8", edgecolor="none", alpha=0.9))
    b = m.bounds
    merkez, r = b.mean(0), (b[1] - b[0]).max() / 2
    ax.set_xlim(merkez[0] - r, merkez[0] + r)
    ax.set_ylim(merkez[1] - r, merkez[1] + r)
    ax.set_zlim(merkez[2] - r, merkez[2] + r)
    ax.set_box_aspect((1, 1, 1))
    ax.view_init(elev=25, azim=-60)
    ax.set_title(f"{os.path.basename(yol)}  {np.round(b[1] - b[0]).astype(int)} mm", fontsize=9)
    ax.tick_params(labelsize=6)

os.makedirs(os.path.dirname(cikti), exist_ok=True)
fig.tight_layout()
fig.savefig(cikti, dpi=110)
print(cikti)
