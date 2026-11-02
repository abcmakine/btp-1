"""Fusion icinde calisir (fusion_calistir.py ile): yeni parametrik belge kurar, fusion_referans_hazirla.py'nin
ciktilarini (simetri duzlemi x = 0) ekler:
  - 'Referans_STL' temel ozelligi: onarilmis 12 STL, mesh govde
  - 'Paneller' temel ozelligi: fillet'siz 6 parca, katı govde
Parca tasarimi belgesi yeni bilesen kabul etmiyor ve TemporaryBRepManager STEP okumuyor: her STEP gecici
bir belgeye acilip govdeleri kopyalanir."""
import os

KAYNAK = r"C:\Users\celeb\Desktop\btp1\03_cikti\fusion"
STLLER = ("govde_03", "govde_04", "govde_07", "govde_08", "kapak_01", "kapak_06",
          "kanat_ic_sag", "kanat_uc_sag", "elevon_sag", "kanat_ic_sol", "kanat_uc_sol", "elevon_sol")
PANELLER = ("govde", "motor_koku", "kanat_sag", "kanat_sol", "ust_dengeleyici", "alt_dengeleyici")

tbm = adsk.fusion.TemporaryBRepManager.get()
im = app.importManager
gecici = {}
for ad in PANELLER:
    d = im.importToNewDocument(im.createSTEPImportOptions(os.path.join(KAYNAK, "paneller", ad + ".step")))
    ds = adsk.fusion.Design.cast(d.products.itemByProductType("DesignProductType"))
    gecici[ad] = [tbm.copy(b) for c in ds.allComponents for b in c.bRepBodies]
    d.close(False)

doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
des = adsk.fusion.Design.cast(app.activeProduct)
des.designType = adsk.fusion.DesignTypes.ParametricDesignType
root = des.rootComponent
print("tasarim tipi:", "parametrik" if des.designType == adsk.fusion.DesignTypes.ParametricDesignType else "dogrudan")

bf = root.features.baseFeatures.add()
bf.name = "Referans_STL"
bf.startEdit()
for ad in STLLER:
    m = root.meshBodies.add(os.path.join(KAYNAK, "stl", ad + ".stl"), adsk.fusion.MeshUnits.MillimeterMeshUnit, bf)
    m.item(0).name = ad
bf.finishEdit()

bf = root.features.baseFeatures.add()
bf.name = "Paneller"
bf.startEdit()
for ad in PANELLER:
    for i, t in enumerate(gecici[ad]):
        b = root.bRepBodies.add(t, bf)
        b.name = ad if len(gecici[ad]) == 1 else f"{ad}_{i}"
bf.finishEdit()

for m in root.meshBodies:
    b = m.boundingBox
    print(f"mesh {m.name:14s} x {b.minPoint.x * 10:7.1f}..{b.maxPoint.x * 10:7.1f}")
for b in root.bRepBodies:
    print(f"kati {b.name:16s} hacim={b.volume:7.1f} cm3 kati={b.isSolid}")
print("timeline:", des.timeline.count)
app.activeViewport.goHome()
app.activeViewport.fit()
