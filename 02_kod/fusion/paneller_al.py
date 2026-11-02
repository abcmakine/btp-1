"""Fusion icinde calisir (fusion_calistir.py ile): panel_step_cikar.py'nin fillet'siz parcalarini
(03_cikti/oml/paneller/*.step) aktif tasarimin kok bilesenine ayri katı govdeler olarak ekler.
TemporaryBRepManager STEP okumuyor ve parca tasarimi belgesi yeni bilesen kabul etmiyor: her STEP gecici
bir belgeye acilir, govdeleri kopyalanir, belge kapatilir. Parametrik tasarimda govdeler bir temel
ozellikle ('Paneller'), dogrudan modellemede dogrudan eklenir. Ayni adli eski govdeler once silinir."""
import os

PANELLER = r"C:\Users\celeb\Desktop\btp1\03_cikti\oml\paneller"
PARCALAR = ("govde", "motor_koku", "kanat_sag", "kanat_sol", "ust_dengeleyici", "alt_dengeleyici")

hedef_doc = app.activeDocument
des = adsk.fusion.Design.cast(app.activeProduct)
root = des.rootComponent
tbm = adsk.fusion.TemporaryBRepManager.get()
im = app.importManager

gecici = {}
for ad in PARCALAR:
    d = im.importToNewDocument(im.createSTEPImportOptions(os.path.join(PANELLER, ad + ".step")))
    ds = adsk.fusion.Design.cast(d.products.itemByProductType("DesignProductType"))
    gecici[ad] = [tbm.copy(b) for c in ds.allComponents for b in c.bRepBodies]
    d.close(False)
hedef_doc.activate()

for ad in PARCALAR:
    eski = root.bRepBodies.itemByName(ad)
    if eski:
        eski.deleteMe()

parametrik = des.designType == adsk.fusion.DesignTypes.ParametricDesignType
bf = None
if parametrik:
    bf = root.features.baseFeatures.add()
    bf.name = "Paneller"
    bf.startEdit()
for ad in PARCALAR:
    for i, t in enumerate(gecici[ad]):
        b = root.bRepBodies.add(t, bf) if bf else root.bRepBodies.add(t)
        b.name = ad if len(gecici[ad]) == 1 else f"{ad}_{i}"
if bf:
    bf.finishEdit()

for ad in PARCALAR:
    b = root.bRepBodies.itemByName(ad)
    print(f"{ad:16s} katı={b.isSolid} hacim={b.volume:7.1f} cm3 yuz={b.faces.count}")
app.activeViewport.fit()
