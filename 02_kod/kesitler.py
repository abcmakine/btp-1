"""Monte edilmis parcalardan dis yuzey (OML) kesitleri cikarir.

Her kesitte ilgili parcalarin kesit poligonlari birlestirilir, kucuk bosluklar
(mentese araligi vb.) kapatilir, ic bosluklar atilir; geriye dis kontur kalir.
Govde cercevesi: burun +z, ust +y, sag kanat -x tarafinda.
"""
import os

import numpy as np
import trimesh
from shapely.geometry import Polygon
from shapely.ops import unary_union

from montaj import KOK

MONTAJ = os.path.join(KOK, "03_cikti", "montaj")


def montaj_parcasi(ad):
    return trimesh.load(os.path.join(MONTAJ, ad + ".stl"))


def dis_kontur(meshler, eksen, deger, kapama=0.8):
    """eksen ('x' | 'z') = deger duzleminde dis kontur; 2B (u, v) noktalar dondurur.
    x-kesiti icin (u, v) = (z, y), z-kesiti icin (u, v) = (x, y)."""
    i = "xyz".index(eksen)
    normal = np.zeros(3)
    normal[i] = 1
    poligonlar = []
    for m in meshler:
        if not (m.bounds[0][i] < deger < m.bounds[1][i]):
            continue
        k = m.section(plane_origin=normal * deger, plane_normal=normal)
        if k is None:
            continue
        for halka in k.discrete:
            uv = halka[:, [2, 1]] if eksen == "x" else halka[:, [0, 1]]
            if len(uv) >= 4:
                p = Polygon(uv).buffer(0)
                if p.area > 0.5:
                    poligonlar.append(p)
    if not poligonlar:
        return None
    birlesim = unary_union(poligonlar).buffer(kapama).buffer(-kapama)
    if birlesim.geom_type == "MultiPolygon":
        birlesim = max(birlesim.geoms, key=lambda g: g.area)
    return np.asarray(birlesim.exterior.coords)


if __name__ == "__main__":
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    kanat = [montaj_parcasi(a) for a in ("kanat_ic_sag", "kanat_uc_sag", "elevon_sag")]
    xmin = min(m.bounds[0][0] for m in kanat)
    xkok = max(m.bounds[1][0] for m in kanat)
    print(f"sag kanat x araligi: {xmin:.1f} .. {xkok:.1f}  (yari aciklik {xkok - xmin:.1f} mm)")
    istasyonlar = np.linspace(xkok - 1, xmin + 3, 10)
    fig, eksenler = plt.subplots(len(istasyonlar), 1, figsize=(10, 2.0 * len(istasyonlar)))
    for ax, x in zip(eksenler, istasyonlar):
        uv = dis_kontur(kanat, "x", x)
        if uv is None:
            continue
        ax.plot(uv[:, 0], uv[:, 1], "-", lw=1)
        ax.set_aspect("equal")
        veter = uv[:, 0].max() - uv[:, 0].min()
        kal = uv[:, 1].max() - uv[:, 1].min()
        ax.set_title(f"x={x:.1f}  veter={veter:.1f}  kalinlik={kal:.1f}  t/c=%{100 * kal / veter:.1f}", fontsize=8)
        ax.tick_params(labelsize=6)
    fig.tight_layout()
    yol = os.path.join(KOK, "03_cikti", "figurler", "geometri", "kanat_kesitleri.png")
    fig.savefig(yol, dpi=100)
    print(yol)
