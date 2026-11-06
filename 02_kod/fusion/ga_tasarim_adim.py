"""GA tasarımını Fusion'da küçük adımlarla kurar (tek çağrıda çok loft Fusion'ı çökertti; bkz. SUREC_GUNLUGU 2026-10-31).

Kullanım: py -3.12 fusion/ga_tasarim_adim.py [--yeni]   (önce: py -3.12 fusion/ga_tasarim_veri.py --ad <koşu>)
Varsayılan: etkin belgede kurar (yeni belge açmaz; belge boş olmalı). --yeni: yeni (kaydedilmeyen) belge açar.
Her işlem ayrı köprü çağrısıdır ve arada Fusion'ın yanıt verdiği sınanır: her kesit için bir eskiz -> her ardışık
kesit çifti için bir loft -> her kanat gövdesi için ayrı ayna -> kuyruk. Gövdeler birleştirilmez (görsel model).
Kesit yolları köprünün `ortak` sözlüğünde tutulur. Yavaşlarsa (bir çağrı > YAVAS s) durur; Fusion'ı zorlamaz.
"""
import argparse
import json
import os
import sys
import time

from fusion_calistir import calistir

J = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "03_cikti", "fusion",
                 "ga_tasarim.json")
YAVAS = 60.0            # s: bir çağrı bundan uzun sürerse dur (Fusion zorlanıyor)
BEKLE = 0.5             # s: çağrılar arası nefes

BELGE_YENI = '''
belge = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
ortak["ga_kok"] = adsk.fusion.Design.cast(app.activeProduct).rootComponent
ortak["ga_yol"] = {}
print(belge.name)
'''

BELGE_ETKIN = '''
k = adsk.fusion.Design.cast(app.activeProduct).rootComponent
if k.bRepBodies.count or k.sketches.count:
    raise RuntimeError(f"etkin belge boş değil ({app.activeDocument.name}): {k.bRepBodies.count} gövde, {k.sketches.count} eskiz")
ortak["ga_kok"] = k
ortak["ga_yol"] = {}
print(app.activeDocument.name)
'''

NABIZ = 'print(app.activeDocument.name)'

KESIT = '''
k = ortak["ga_kok"]
sk = k.sketches.add(k.xYConstructionPlane)
sk.name = ANAHTAR
sk.isComputeDeferred = True
P = [adsk.core.Point3D.create(x / 10, y / 10, z / 10) for x, y, z in NOKTALAR]      # mm -> cm
i_le = min(range(len(P)), key=lambda i: NOKTALAR[i][0])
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
ortak["ga_yol"][ANAHTAR] = k.features.createPath(s1, True)
print(ANAHTAR)
'''

LOFT = '''
k = ortak["ga_kok"]
g = k.features.loftFeatures.createInput(adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
g.loftSections.add(ortak["ga_yol"][A])
g.loftSections.add(ortak["ga_yol"][B])
g.isSolid = True
try:
    k.features.loftFeatures.add(g).bodies.item(0).name = AD
    print(AD)
except RuntimeError:                  # kendisiyle kesişen katı loft: yüzey loft dene, olmazsa atla
    g.isSolid = False
    try:
        k.features.loftFeatures.add(g).bodies.item(0).name = AD
        print(AD + " (yüzey)")
    except RuntimeError:
        print("ATLA " + AD)
'''

AYNA = '''
k = ortak["ga_kok"]
b = k.bRepBodies.itemByName(AD)
oc = adsk.core.ObjectCollection.create()
oc.add(b)
k.features.mirrorFeatures.add(k.features.mirrorFeatures.createInput(oc, k.xZConstructionPlane))
print(AD)
'''


def gonder(kod, zaman=180):
    t = time.time()
    s = calistir(kod, zaman)
    sure = time.time() - t
    if not s["ok"]:
        print(s["hata"], file=sys.stderr)
        sys.exit(1)
    if sure > YAVAS:
        print(f"Fusion yavaşladı ({sure:.0f} s); güvenlik için duruldu", file=sys.stderr)
        sys.exit(2)
    time.sleep(BEKLE)
    calistir(NABIZ, 60)                                   # Fusion hâlâ yanıt veriyor mu
    return s["cikti"].strip()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--yeni", action="store_true", help="yeni (kaydedilmeyen) belge aç")
    ap.add_argument("--loft_bas", nargs=2, help="devam: kesitler kurulu; bu gruptaki bu sıradan loft'a başla (ör. kanat 5)")
    a = ap.parse_args()
    if a.loft_bas:
        a.loft_bas = (a.loft_bas[0], int(a.loft_bas[1]))
    d = json.load(open(J, encoding="utf-8"))
    if not a.loft_bas:
        print("belge:", gonder(BELGE_YENI if a.yeni else BELGE_ETKIN), flush=True)
    gruplar = {"kanat": d["kanat"], **{f"kuyruk{i + 1}": s for i, s in enumerate(d["kuyruk"])}}
    for ad, satirlar in gruplar.items():
        anahtarlar = [f"{ad}_{i}" for i in range(len(satirlar))]
        if not (a.loft_bas and ad == a.loft_bas[0]):     # devamda başlangıç grubunun kesitleri zaten kurulu
            for an, nk in zip(anahtarlar, satirlar):
                gonder(f"ANAHTAR, NOKTALAR = {an!r}, {json.dumps(nk)}\n" + KESIT)
        print(f"{ad}: {len(anahtarlar)} kesit", flush=True)
        govdeler = []
        for i, (a_, b_) in enumerate(zip(anahtarlar[:-1], anahtarlar[1:])):
            if a.loft_bas and (ad, i) < (a.loft_bas[0], a.loft_bas[1]):
                govdeler.append(f"{ad} {i}")              # devam: önceki çalıştırmada kuruldu
                continue
            sonuc = gonder(f"A, B, AD = {a_!r}, {b_!r}, {ad + ' ' + str(i)!r}\n" + LOFT)
            if not sonuc.startswith("ATLA"):
                govdeler.append(sonuc.split(" (")[0])
            print(f"{ad}: loft {i + 1}/{len(anahtarlar) - 1}: {sonuc}", flush=True)
        if ad == "kanat":
            for i, g in enumerate(govdeler):
                gonder(f"AD = {g!r}\n" + AYNA)
            print(f"ayna: {len(govdeler)} gövde", flush=True)
    print("tamam:", d["ozet"])
