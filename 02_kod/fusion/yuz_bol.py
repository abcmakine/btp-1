"""Birlesik govdede bir kapak yuzunun en buyuk komsu yuzunu verilen duzlemle boler (tam yuvarlak fillet icin iki yan
yuz olsun). Girdi: 03_cikti/temiz/yuz_bol.json {"eksen": "y", "deger": 132.38, "mutlak": false, "arac": "yz" | "xz:0.4"}"""
import json
A = json.load(open(r"C:\Users\celeb\Desktop\btp1\03_cikti\temiz\yuz_bol.json"))
d = [app.documents.item(i) for i in range(app.documents.count) if app.documents.item(i).name.startswith("peregrini 2")][0]
des = adsk.fusion.Design.cast(d.products.itemByProductType("DesignProductType")); root = des.rootComponent
b = root.bRepBodies.item(0)
ix = "xyz".index(A["eksen"])
deger = lambda p: abs(p.asArray()[ix] * 10) if A.get("mutlak") else p.asArray()[ix] * 10
kapak = [f for f in b.faces if f.geometry.surfaceType == adsk.core.SurfaceTypes.PlaneSurfaceType and abs(deger(f.pointOnFace) - A["deger"]) < 0.05]
bol = adsk.core.ObjectCollection.create()
for f in kapak:
    kom = sorted({g.tempId: g for e in f.edges for g in e.faces if g != f}.values(), key=lambda g: -g.area)
    bol.add(kom[0])
if A["arac"] == "yz":
    arac = root.yZConstructionPlane
else:
    ax, v = A["arac"].split(":")
    pi = root.constructionPlanes.createInput()
    pi.setByOffset(root.xZConstructionPlane, adsk.core.ValueInput.createByReal(float(v) * 0.1))
    arac = root.constructionPlanes.add(pi); arac.name = "yuz_bolme_duzlemi"
si = root.features.splitFaceFeatures.createInput(bol, arac, True)
try:
    sf = root.features.splitFaceFeatures.add(si)
    if sf.healthState != adsk.fusion.FeatureHealthStates.HealthyFeatureHealthState:
        print("OLMADI (geri alindi)", sf.errorOrWarningMessage[:100]); sf.deleteMe()
    else:
        sf.name = f"yuz_bol_{A['eksen']}{A['deger']:g}"; print("BOLUNDU", bol.count, "yuz; govde yuz sayisi", b.faces.count)
except Exception as ex:
    print("OLMADI", str(ex)[:150])
