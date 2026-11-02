"""Fusion icinde calisir (fusion_calistir.py ile): monte edilmis Peregrine STL'lerini (03_cikti/montaj, mm)
aktif tasarimin kok bileseninde mesh govde olarak toplar."""
import os

MONTAJ = r"C:\Users\celeb\Desktop\btp1\03_cikti\montaj"
PARCALAR = ("govde_03", "govde_04", "govde_07", "govde_08", "kapak_01", "kapak_06",
            "kanat_ic_sag", "kanat_uc_sag", "elevon_sag", "kanat_ic_sol", "kanat_uc_sol", "elevon_sol")

doc = app.activeDocument
if doc is None or doc.isModified or doc.isSaved:
    doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
des = adsk.fusion.Design.cast(app.activeProduct)
des.designType = adsk.fusion.DesignTypes.ParametricDesignType
root = des.rootComponent

# parca tasarimi belgesi tek bilesen tasiyabiliyor: mesh'ler kok bilesende, adlari ile
ref = root
bf = ref.features.baseFeatures.add()
bf.name = "STL_ice_aktar"
bf.startEdit()
for ad in PARCALAR:
    m = ref.meshBodies.add(os.path.join(MONTAJ, ad + ".stl"), adsk.fusion.MeshUnits.MillimeterMeshUnit, bf)
    m.item(0).name = ad
bf.finishEdit()

for m in ref.meshBodies:
    b = m.boundingBox
    print(f"{m.name:14s} ucgen={m.displayMesh.triangleCount:7d} "
          f"x {b.minPoint.x * 10:7.1f}..{b.maxPoint.x * 10:7.1f} y {b.minPoint.y * 10:6.1f}..{b.maxPoint.y * 10:6.1f} "
          f"z {b.minPoint.z * 10:7.1f}..{b.maxPoint.z * 10:7.1f}")
app.activeViewport.goHome()
app.activeViewport.fit()
