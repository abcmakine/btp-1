"""GA tasarımını Fusion'da küçük adımlarla kurar (tek çağrıda çok loft Fusion'ı çökertti; bkz. SUREC_GUNLUGU 2026-10-31).

Kullanım: py -3.12 fusion/ga_tasarim_adim.py   (önce: py -3.12 fusion/ga_tasarim_veri.py --ad <koşu>)
Adımlar, her biri ayrı köprü çağrısı: yeni (kaydedilmeyen) belge -> her kesit için bir eskiz -> her ardışık kesit
çifti için bir loft -> ayna -> kuyruk. Gövdeler birleştirilmez (görsel model). Kesit yolları köprünün `ortak`
sözlüğünde tutulur.
"""
import json
import os
import sys

from fusion_calistir import calistir

J = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "03_cikti", "fusion",
                 "ga_tasarim.json")

BELGE = '''
belge = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
ortak["ga_kok"] = adsk.fusion.Design.cast(app.activeProduct).rootComponent
ortak["ga_yol"] = {}
print(belge.name)
'''

KESIT = '''
k = ortak["ga_kok"]
for anahtar, noktalar in IS:
    sk = k.sketches.add(k.xYConstructionPlane)
    sk.isComputeDeferred = True
    P = [adsk.core.Point3D.create(x / 10, y / 10, z / 10) for x, y, z in noktalar]      # mm -> cm
    i_le = min(range(len(P)), key=lambda i: noktalar[i][0])
    ust, alt = adsk.core.ObjectCollection.create(), adsk.core.ObjectCollection.create()
    for p in P[:i_le + 1]:
        ust.add(p)
    for p in P[i_le:-1]:
        alt.add(p)
    s1 = sk.sketchCurves.sketchFittedSplines.add(ust)        # üst ve alt ayrı spline + firar çizgisi
    s2 = sk.sketchCurves.sketchFittedSplines.add(alt)
    sk.sketchCurves.sketchLines.addByTwoPoints(s2.endSketchPoint, s1.startSketchPoint)
    sk.isComputeDeferred = False
    sk.isVisible = False
    ortak["ga_yol"][anahtar] = k.features.createPath(s1, True)
print(len(IS))
'''

LOFT = '''
k = ortak["ga_kok"]
g = k.features.loftFeatures.createInput(adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
g.loftSections.add(ortak["ga_yol"][A])
g.loftSections.add(ortak["ga_yol"][B])
g.isSolid = True
k.features.loftFeatures.add(g).bodies.item(0).name = AD
'''

AYNA = '''
k = ortak["ga_kok"]
oc = adsk.core.ObjectCollection.create()
for i in range(k.bRepBodies.count):
    if k.bRepBodies.item(i).name.startswith("kanat"):
        oc.add(k.bRepBodies.item(i))
k.features.mirrorFeatures.add(k.features.mirrorFeatures.createInput(oc, k.xZConstructionPlane))
print(oc.count)
'''


def gonder(kod, zaman=180):
    s = calistir(kod, zaman)
    if not s["ok"]:
        print(s["hata"], file=sys.stderr)
        sys.exit(1)
    return s["cikti"].strip()


if __name__ == "__main__":
    d = json.load(open(J, encoding="utf-8"))
    print("belge:", gonder(BELGE))
    gruplar = {"kanat": d["kanat"], **{f"kuyruk{i + 1}": s for i, s in enumerate(d["kuyruk"])}}
    for ad, satirlar in gruplar.items():
        anahtarlar = [f"{ad}_{i}" for i in range(len(satirlar))]
        for j in range(0, len(satirlar), 4):
            gonder(f"IS = {json.dumps(list(zip(anahtarlar[j:j + 4], satirlar[j:j + 4])))}\n" + KESIT)
        for i, (a, b) in enumerate(zip(anahtarlar[:-1], anahtarlar[1:])):
            gonder(f"A, B, AD = {a!r}, {b!r}, {ad + ' ' + str(i)!r}\n" + LOFT)
            print(f"{ad}: loft {i + 1}/{len(anahtarlar) - 1}", flush=True)
        if ad == "kanat":
            print("ayna:", gonder(AYNA, 300))
    print("tamam:", d["ozet"])
