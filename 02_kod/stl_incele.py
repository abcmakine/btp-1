"""Referans STL parcalarinin boyutlarini ve konumlarini listeler."""
import glob
import os
import sys

import numpy as np
import trimesh

klasor = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
    os.path.dirname(__file__), "..", "01_referans", "peregrine", "stl_parcalar")

sinirlar = []
for yol in sorted(glob.glob(os.path.join(klasor, "*.stl"))):
    m = trimesh.load(yol, force="mesh", process=False)
    b = m.bounds
    sinirlar.append(b)
    print(f"{os.path.basename(yol):14s} ucgen={len(m.faces):7d} "
          f"min={np.round(b[0], 1)} max={np.round(b[1], 1)} boyut={np.round(b[1] - b[0], 1)}")

S = np.array(sinirlar)
print("TUMU min", np.round(S[:, 0].min(0), 1), "max", np.round(S[:, 1].max(0), 1),
      "boyut", np.round(S[:, 1].max(0) - S[:, 0].min(0), 1))
