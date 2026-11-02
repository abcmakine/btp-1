"""Fusion icinde (hafif): fitted spline teget tutamaginin egriye etkisini olcer. Tek bir gecici eskizde 4 noktali spline,
4 tutamak verilen yon ve uzunlukla ayarlanir; fit noktalarinin parametreleri ve oradaki turevler okunur, egri
orneklenir; eskiz silinir. Not: binlerce spline kur/sil (eski Nelder-Mead surumu) Fusion'i cokertti; uydurma artik
Fusion disinda (numpy), burada yalniz birkac olcum yapilir.
Girdi: TEGET (globals, belgede yoksa ornek): {"noktalar": [[z, y] x4], "aci": [rad x4], "uzunluk": [mm x4]}
Cikti: print(json) -> {"t": fit parametreleri, "turev": [[dz, dy]], "egri": [[z, y]]}"""
import json, math, os
GIRDI = r"C:\Users\celeb\Desktop\btp1\03_cikti\temiz\teget_girdi.json"
G = globals().get("TEGET") or (json.load(open(GIRDI)) if os.path.exists(GIRDI) else None) or {"noktalar": [[20.36, -67.0], [41.9, -67.4], [101.4, -54.2], [167.9, -23.6]],
                               "aci": [0.0, 0.003, 0.763, 0.1], "uzunluk": [35.9, 25.1, 21.2, 23.9]}
# gecici eskiz "peregrini 2" belgesinde acilir (etkin belge baska olsa bile; kullanici baska belgede calisabilir)
_b = [app.documents.item(i) for i in range(app.documents.count) if app.documents.item(i).name.startswith("peregrini 2")]
des = adsk.fusion.Design.cast(_b[0].products.itemByProductType("DesignProductType") if _b else app.activeProduct)
root = des.rootComponent
sk = root.sketches.add(root.xYConstructionPlane)
try:
    oc = adsk.core.ObjectCollection.create()
    for z, y in G["noktalar"]:
        oc.add(adsk.core.Point3D.create(z * 0.1, y * 0.1, 0))
    s = sk.sketchCurves.sketchFittedSplines.add(oc)
    if G.get("kapali"):
        s.isClosed = True                                      # kapali spline (govde kesiti)
    for i, (a, L) in enumerate(zip(G["aci"], G["uzunluk"])):
        fp = s.fitPoints.item(i)
        h = s.activateTangentHandle(fp)
        f = fp.geometry
        uc = h.endSketchPoint
        e = uc.geometry
        if (e.x - f.x) * math.cos(a) + (e.y - f.y) * math.sin(a) < 0:
            uc = h.startSketchPoint
            e = uc.geometry
        uc.move(adsk.core.Vector3D.create(f.x + 0.1 * L * math.cos(a) - e.x, f.y + 0.1 * L * math.sin(a) - e.y, 0))
    ev = s.geometry.evaluator
    ok, p0, p1 = ev.getParameterExtents()
    t, turev = [], []
    for i in range(s.fitPoints.count):
        ok, ti = ev.getParameterAtPoint(s.fitPoints.item(i).geometry)
        ok, d = ev.getFirstDerivative(ti)
        t.append(ti)
        turev.append([d.x, d.y])
    ok, pts = ev.getPointsAtParameters([p0 + (p1 - p0) * k / 199 for k in range(200)])
    print(json.dumps({"t": t, "turev": turev, "egri": [[p.x * 10, p.y * 10] for p in pts], "kapsam": [p0, p1]}))
finally:
    sk.deleteMe()
