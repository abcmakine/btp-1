"""Kapak yuzleri (ust kuyruk tepesi y = 132.38, kanat uclari |x| = 395) icin tam yuvarlak fillet; tek tek, basarisizsa
geri alinir. Girdi: 03_cikti/temiz/tam_yuvarlak.json {"eksen": "y", "deger": 132.38, "mutlak": false, "secenek": "a"}"""
import json
A = json.load(open(r"C:\Users\celeb\Desktop\btp1\03_cikti\temiz\tam_yuvarlak.json"))
d = [app.documents.item(i) for i in range(app.documents.count) if app.documents.item(i).name.startswith("peregrini 2")][0]
des = adsk.fusion.Design.cast(d.products.itemByProductType("DesignProductType")); root = des.rootComponent
b = root.bRepBodies.item(0); F = root.features.filletFeatures
ix = "xyz".index(A["eksen"])
def deger(p):
    v = p.asArray()[ix] * 10
    return abs(v) if A.get("mutlak") else v
yuzler = [f for f in b.faces if f.geometry.surfaceType == adsk.core.SurfaceTypes.PlaneSurfaceType
          and abs(deger(f.pointOnFace) - A["deger"]) < 0.05]
print("kapak yuzu", len(yuzler))
for f in yuzler:
    kom = []
    for e in f.edges:
        for g in e.faces:
            if g != f and g not in kom:
                kom.append(g)
    kom.sort(key=lambda g: -g.area)
    print(" komsu yuz alanlari mm2", [round(g.area * 100, 1) for g in kom])
    fi = F.createFullRoundFilletInput()
    s1, s2 = (kom[0], kom[1]) if A.get("secenek", "b") == "b" and len(kom) > 1 else (kom[0], kom[0])
    try:
        fs = fi.faceSets.add(f, [s1], [s2], True)
        ff = F.addFullRoundFillet(fi)
        if ff.healthState != adsk.fusion.FeatureHealthStates.HealthyFeatureHealthState:
            m = ff.errorOrWarningMessage[:100]; ff.deleteMe(); print(" OLMADI (geri alindi)", m)
        else:
            ff.name = f"yuvarlama_tam_{A['eksen']}{A['deger']:g}"; print(" UYGULANDI")
    except Exception as ex:
        print(" OLMADI", str(ex)[:150])
