"""Az kesitli govde denemesi: GOVDE_KESIT duzenleri icin temiz_veri.py -> Fusion'da yalnizca govde loft'u gecici kurulur
(aktif belgede, sonra silinir), STL alinir; genislik / ust / alt cizgi hedef puruzsuz govdeden (12 kesit kontrol egrileri)
sapmasi olculur (burun kesimi ve kuyruk ucu disi, z 5 ... 465).
Kullanim: py -3.12 temiz_govde_dene.py
"""
import json
import os
import subprocess
import sys

import numpy as np
import trimesh

from kanat_istasyon_dene import GECICI, kopru
from montaj import KOK

VERI = os.path.join(KOK, "03_cikti", "temiz", "temiz_verisi.json")
DUZENLER = ["0,200", "0,250", "0,150,350"]
BETIK = r'''
import json
V = json.load(open(r"{veri}", encoding="utf-8"))["govde"]
des = adsk.fusion.Design.cast(app.activeProduct); root = des.rootComponent; feat = root.features; tl = des.timeline
tl.moveToEnd(); n0 = tl.count
P = lambda p: adsk.core.Point3D.create(p[0] * 0.1, p[1] * 0.1, p[2] * 0.1)
def nl(sk, pts):
    oc = adsk.core.ObjectCollection.create()
    for p in pts: oc.add(sk.modelToSketchSpace(P(p)))
    return oc
eklenen = []
prf = []
for k in V["kesitler"]:
    pi = root.constructionPlanes.createInput(); pi.setByOffset(root.xYConstructionPlane, adsk.core.ValueInput.createByReal(k["z"] * 0.1))
    d = root.constructionPlanes.add(pi); eklenen.append(d)
    sk = root.sketches.add(d); eklenen.append(sk)
    s = sk.sketchCurves.sketchFittedSplines.add(nl(sk, k["noktalar"])); s.isClosed = True
    prf.append(sk.profiles.item(0))
sk = root.sketches.add(root.xYConstructionPlane); eklenen.append(sk)
li = feat.loftFeatures.createInput(adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
for p in prf: li.loftSections.add(p)
for v in V["kilavuzlar"].values(): li.centerLineOrRails.addRail(sk.sketchCurves.sketchFittedSplines.add(nl(sk, v)))
li.isSolid = True
try:
    lf = feat.loftFeatures.add(li)
    o = des.exportManager.createSTLExportOptions(lf.bodies.item(0), r"{stl}"); o.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementMedium
    des.exportManager.execute(o); lf.deleteMe(); print("OK")
except Exception as e:
    print("HATA", str(e)[:120])
for e in reversed(eklenen): e.deleteMe()
'''


def olc(stl, K):
    m = trimesh.load(stl)
    zs = np.arange(5.0, 465.0, 5.0)
    ha, hu, hl = [], [], []
    for z in zs:
        s = m.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
        v = s.vertices
        r = K[np.argmin(np.abs(K[:, 0] - z))]
        ha.append(v[:, 0].max() - r[1])
        hu.append(v[:, 1].max() - (r[4] + r[2]))
        hl.append(v[:, 1].min() - (r[4] - r[3]))
    return [float(np.abs(h).max()) for h in (ha, hu, hl)], [float(np.sqrt(np.mean(np.square(h)))) for h in (ha, hu, hl)]


if __name__ == "__main__":
    os.makedirs(GECICI, exist_ok=True)
    for dz in DUZENLER:
        subprocess.run([sys.executable, os.path.join(KOK, "02_kod", "temiz_veri.py")], capture_output=True,
                       env={**os.environ, "GOVDE_KESIT": dz})
        K = np.array(json.load(open(VERI, encoding="utf-8"))["govde"]["kontrol"])
        stl = os.path.join(GECICI, "govde_az.stl")
        b = os.path.join(GECICI, "govde_az.py")
        open(b, "w", encoding="utf-8").write(BETIK.format(veri=VERI, stl=stl))
        kod, cikti = kopru(b)
        if "OK" not in cikti:
            print(dz, "loft olmadi", cikti.strip()[-150:])
            continue
        mx, rms = olc(stl, K)
        print(f"kesit z {dz:18s} + burun | maks sapma genislik {mx[0]:.2f} ust {mx[1]:.2f} alt {mx[2]:.2f} | "
              f"rms {rms[0]:.2f} / {rms[1]:.2f} / {rms[2]:.2f} mm", flush=True)
    subprocess.run([sys.executable, os.path.join(KOK, "02_kod", "temiz_veri.py")], capture_output=True)
