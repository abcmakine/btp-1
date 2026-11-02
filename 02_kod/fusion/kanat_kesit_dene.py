"""Gecici: kanat loft'unu verilen kesit listesiyle aktif belgede kurup (sonra siler) aciklik boyunca ince adimla
t/c ve ust yuzey yuksekliginin ikinci farkini (dalga gostergesi) olcer. KESIT_X ortam degiskeni yerine dosyadan."""
import json
V = json.load(open(r"C:\Users\celeb\Desktop\btp1\03_cikti\temiz\temiz_verisi.json", encoding="utf-8"))
ASAMA_SEC = ["yok"]
src = open(r"C:\Users\celeb\Desktop\btp1\02_kod\fusion\temiz_kur.py", encoding="utf-8").read()
src = src[:src.index("ASAMALAR = (")]
exec(src)
K = V["kanat"]
n0 = tl.count
try:
    prf = []
    for x, nok in zip(K["x"], K["kesitler"]):
        sk = root.sketches.add(duzlem(root.yZConstructionPlane, 0, x, "dene"))
        kesik_profil(sk, nok); prf.append(en_buyuk_profil(sk))
    Hc = K["hucum"]; y0 = Hc["y"]
    sk = root.sketches.add(duzlem(root.xZConstructionPlane, 1, y0, "dene"))
    model = lambda a, b, dy=0.0: (a, y0 + dy, b)
    kok = teget_spline(sk, Hc["kok"]["noktalar"], Hc["kok"]["aci"], Hc["kok"]["uzunluk"], model)
    uc = teget_spline(sk, Hc["uc"]["noktalar"], Hc["uc"]["aci"], Hc["uc"]["uzunluk"], model,
                      Hc["uc"].get("kalkis"), Hc["uc"].get("kalkis_egim"))
    sk.sketchCurves.sketchLines.addByTwoPoints(kok.endSketchPoint, uc.startSketchPoint)
    hucum = feat.createPath(kok, True)
    sk = root.sketches.add(root.xYConstructionPlane)
    lf = kanat_loft_kur(K, prf, hucum, acik_spline(sk, K["firar"]), "dene")
    b = lf.bodies.item(0); tb = adsk.fusion.TemporaryBRepManager.get()
    sonuc = []
    x = -280.0
    while x > -394.5:
        pl = adsk.core.Plane.create(adsk.core.Point3D.create(x * MM, 0, 0), adsk.core.Vector3D.create(1, 0, 0))
        q = tb.planeIntersection(tb.copy(b), pl).boundingBox
        sonuc.append([x, 10 * (q.maxPoint.z - q.minPoint.z), 10 * (q.maxPoint.y - q.minPoint.y), 10 * q.maxPoint.y])
        x -= 2.0
    print(json.dumps(sonuc))
finally:
    for k in range(tl.count - 1, n0 - 1, -1):
        tl.item(k).entity.deleteMe()
