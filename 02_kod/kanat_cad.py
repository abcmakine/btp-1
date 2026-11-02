"""Referans kanadin CadQuery kati modelini (sag + ayna sol) kesitlerden loft ile olusturur.

Her istasyonda: yerel CST profil katsayilari (aciklik boyunca medyan+ortalama ile
yumusatilmis), duzeltilmis planform (LE/TE) ve yerel LE yuksekligi. Uca yakin
istasyonlarda (veter < 45 mm) son temiz profil olceklenerek kullanilir.
Cikti: 03_cikti/oml/kanat_sag.step, kanat_sol.step, kanat.stl ve sapma raporu.
"""
import json
import os

import cadquery as cq
import numpy as np
import trimesh
from scipy.ndimage import median_filter, uniform_filter1d

from cst import kesit_uydur
from kanat_parametre import kesit_from_param
from kesitler import dis_kontur, montaj_parcasi
from montaj import KOK

CIKTI = os.path.join(KOK, "03_cikti", "oml")


def kesit_teli(x, uv):
    """2B (z, y) kesit noktalarindan x duzleminde kapali tel: ust+alt spline, TE dogru parcasi."""
    uv = np.asarray(uv)
    adim = np.linalg.norm(np.diff(uv, axis=0), axis=1)
    uv = uv[np.r_[True, adim > 1e-3 * max(1.0, np.ptp(uv[:, 0]) / 100)]]
    p = [cq.Vector(x, v, u) for u, v in uv]
    spline = cq.Edge.makeSpline(p, tol=1e-4)
    if (p[0] - p[-1]).Length > 1e-3:
        return cq.Wire.assembleEdges([spline, cq.Edge.makeLine(p[-1], p[0])])
    return cq.Wire.assembleEdges([spline])


def loft_istasyonlari(par):
    xs = np.array(par["istasyon_x"])
    x_kok, x_uc = par["x_kok"], par["x_uc"]
    ana = np.arange(x_kok - 1.0, x_uc + 45, -10.0)
    uc = x_uc + 1.0 + 44 * (1 - np.cos(np.linspace(0, np.pi / 2, 18)))[::-1]
    return np.unique(np.r_[ana, uc])[::-1], xs


if __name__ == "__main__":
    with open(os.path.join(CIKTI, "kanat_parametre.json"), encoding="utf-8") as f:
        par = json.load(f)
    kanat = [montaj_parcasi(a) for a in ("kanat_ic_sag", "kanat_uc_sag", "elevon_sag")]
    istasyon, xs_p = loft_istasyonlari(par)
    le_p, te_p = np.array(par["le_z"]), np.array(par["te_z"])
    ok = np.isfinite(le_p) & np.isfinite(te_p)
    xs_p, le_p, te_p = xs_p[ok], le_p[ok], te_p[ok]
    istasyon = istasyon[istasyon >= xs_p.min()]
    le_z = np.interp(istasyon, xs_p[::-1], le_p[::-1])
    te_z = np.interp(istasyon, xs_p[::-1], te_p[::-1])
    veter = le_z - te_z

    # yerel profil katsayilari ve LE yuksekligi
    K, LEy = [], []
    for x, c in zip(istasyon, veter):
        uv = dis_kontur(kanat, "x", x, kapama=1.2)
        if c > 45 and uv is not None:
            g = kesit_uydur(uv)
            K.append(np.r_[g["Au"], g["Al"], g["te_u"], g["te_l"]])
            LEy.append(g["le"][1])
        else:
            K.append(None)
            LEy.append(uv[np.argmax(uv[:, 0]), 1] if uv is not None else np.nan)
    son = max(i for i, k in enumerate(K) if k is not None)
    for i in range(len(K)):
        if K[i] is None:
            K[i] = K[son] if i > son else K[min(j for j, k in enumerate(K) if k is not None)]
    K = np.array(K)
    Ks = uniform_filter1d(median_filter(K, size=(5, 1), mode="nearest"), 3, axis=0, mode="nearest")
    LEy = np.array(LEy)
    LEy = np.where(np.isfinite(LEy), LEy, np.polyval([par["le_y_egim"], par["le_y_sabit"]], istasyon))
    LEys = uniform_filter1d(median_filter(LEy, 5, mode="nearest"), 3, mode="nearest")
    n = (K.shape[1] - 2) // 2

    teller = []
    kesitler_kayit = []
    for i, x in enumerate(istasyon):
        prof = dict(Au=Ks[i, :n], Al=Ks[i, n:2 * n], te_u=Ks[i, -2], te_l=Ks[i, -1])
        uv = kesit_from_param(prof, le_z[i], LEys[i], veter[i], par["burulma_deg"], n=70)
        kesitler_kayit.append(uv)
        teller.append(kesit_teli(x, uv))
    loft = cq.Solid.makeLoft(teller, ruled=False)
    # kok kesitini govde icine ~17 mm duz ekstrude et: govde-kanat gecisinin firar kenarina yakin
    # ince bolgesi (govde kesitlerindeki 'acma' isleminin ayikladigi kisim) bu uzantiyla kapanir.
    # Loft'a ek kesit olarak eklemek spline tasmasi yapiyordu; duz ekstruzyon tasmaz.
    uzanti = cq.Solid.extrudeLinear(cq.Face.makeFromWires(teller[0]),
                                    cq.Vector(par["x_kok"] + 16.0 - istasyon[0], 0, 0))
    sag = loft.fuse(uzanti).clean()
    if len(sag.Solids()) == 1:
        sag = sag.Solids()[0]
    print(f"loft: {len(teller)} kesit + kok uzantisi, gecerli={sag.isValid()}, hacim={sag.Volume():.0f} mm3")
    x_sim = 742.4  # govde simetri duzlemi (07 parcasinin ortasi)
    sol = sag.mirror("YZ", (x_sim, 0, 0))
    os.makedirs(CIKTI, exist_ok=True)
    cq.exporters.export(cq.Workplane().add(sag), os.path.join(CIKTI, "kanat_sag.step"))
    cq.exporters.export(cq.Workplane().add(sol), os.path.join(CIKTI, "kanat_sol.step"))
    cq.exporters.export(cq.Workplane().add(sag), os.path.join(CIKTI, "kanat_sag.stl"), tolerance=0.05)

    # sapma: STL dis yuzeyinden alinan noktalarin CAD yuzeyine uzakligi
    cad = trimesh.load(os.path.join(CIKTI, "kanat_sag.stl"))
    stl = trimesh.util.concatenate(kanat)
    ornek, _ = trimesh.sample.sample_surface(stl, 20000, seed=5)
    # yalnizca dis yuzeye yakin noktalar (ic yapilar haric): CAD yuzeyine 3 mm'den yakin olanlar
    _, d, _ = trimesh.proximity.closest_point(cad, ornek)
    dis = d < 3.0
    print(f"STL -> CAD sapmasi (dis yuzey, {dis.sum()} nokta): medyan {np.median(d[dis]):.2f} mm, "
          f"%90 {np.percentile(d[dis], 90):.2f} mm, %99 {np.percentile(d[dis], 99):.2f} mm")
    print("tamam")
