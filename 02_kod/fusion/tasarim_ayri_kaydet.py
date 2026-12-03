"""Bir GA tasarımını yeni bir Fusion belgesinde kurar, renklendirir, etkin projeye kaydeder ve 03_cikti/fusion/ altına
.f3d + .step olarak çıkarır.

Kullanım: py -3.12 fusion/tasarim_ayri_kaydet.py --veri <tasarim.json> --ad "<belge adı>" --dosya <dosya_adi> --renk 42,120,214
Önce: py -3.12 fusion/ga_tasarim_veri.py ... --cikti <tasarim.json>
"""
import argparse
import os
import subprocess
import sys

from fusion_calistir import calistir

BURA = os.path.dirname(os.path.abspath(__file__))
K = os.path.join(os.path.dirname(os.path.dirname(BURA)), "03_cikti", "fusion")

RENK = '''
d = adsk.fusion.Design.cast(app.activeProduct)
k = d.rootComponent
taban = app.materialLibraries.item(1).appearances.itemByName("Boya - Parlak Emaye (Sarı)")   # Fusion Görünüm Kitaplığı
a = d.appearances.itemByName("btp_renk") or d.appearances.addByCopy(taban, "btp_renk")
for i in range(a.appearanceProperties.count):
    p = a.appearanceProperties.item(i)
    if p.objectType == adsk.core.ColorProperty.classType() and p.id in ("opaque_albedo", "generic_diffuse"):
        p.value = adsk.core.Color.create(*RGB, 255)
for b in k.bRepBodies:
    b.appearance = a
print([b.name for b in k.bRepBodies])
'''

KAYDET = '''
belge = app.activeDocument
print(belge.save(ACIKLAMA) if MEVCUT else belge.saveAs(AD, app.data.activeProject.rootFolder, ACIKLAMA, ""))
em = adsk.fusion.Design.cast(app.activeProduct).exportManager
import time as _t
f3d = em.execute(em.createFusionArchiveExportOptions(YOL + ".f3d"))
for _ in range(5):                         # kayıttan hemen sonra STEP bazen False dönüyor (yükleme sürerken): yeniden dene
    step = em.execute(em.createSTEPExportOptions(YOL + ".step"))
    if step:
        break
    _t.sleep(3)
print(f3d, step)
app.activeViewport.fit()
app.activeViewport.saveAsImageFile(YOL + ".png", 1600, 1000)
print(belge.name)
'''


AC = '''
kl = app.data.activeProject.rootFolder
f = next((kl.dataFiles.item(i) for i in range(kl.dataFiles.count) if kl.dataFiles.item(i).name == AD), None)
if f is None:
    raise RuntimeError("projede belge yok: " + AD)
app.documents.open(f, True)
print(app.activeDocument.name)
'''


ETKIN = '''
_b = next((app.documents.item(i) for i in range(app.documents.count) if app.documents.item(i).name == AD), None)
if _b is None:
    raise RuntimeError("açık belge yok: " + AD)
_b.activate()
'''                                          # --mevcut: Fusion etkin belgeyi kendiliğinden değiştirebiliyor; her adımda adla seç


def gonder(kod, zaman=600):
    s = calistir(kod, zaman)
    print(s["ok"], s["cikti"].strip(), s.get("hata", "")[-300:], flush=True)
    if not s["ok"]:
        sys.exit(1)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--veri", required=True)
    ap.add_argument("--ad", required=True)
    ap.add_argument("--dosya", required=True)
    ap.add_argument("--renk", default="42,120,214")
    ap.add_argument("--aciklama", default="")
    ap.add_argument("--son", default="18", help="dış kanadın son kesiti (sonrası uç kapağı)")
    ap.add_argument("--mevcut", action="store_true", help="projedeki aynı adlı belgeyi aç, içini temizleyip yeniden kur, "
                                                         "yeni sürüm olarak kaydet (yeni belge açmaz)")
    ap.add_argument("--kurma", action="store_true", help="--mevcut: kurmadan yalnız renklendir, kaydet ve dışa aktar")
    a = ap.parse_args()
    et = f"AD = {a.ad!r}\n" + ETKIN if a.mevcut else ""
    if a.mevcut:
        gonder(f"AD = {a.ad!r}\n" + AC, 300)
    else:
        gonder("app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)\nprint(app.activeDocument.name)")
    if not a.kurma:
        if a.mevcut:
            gonder(et + "print(app.activeDocument.name)")
        r = subprocess.run([sys.executable, os.path.join(BURA, "ga_tasarim_puruzsuz.py"), "--veri", a.veri, "--parcali", "oto",
                            "--birlestir", "--son", a.son, "--goruntu", os.path.join(K, a.dosya + "_kurulum.png")]
                           + (["--temizle"] if a.mevcut else []))
        if r.returncode:
            sys.exit(r.returncode)
        os.remove(os.path.join(K, a.dosya + "_kurulum.png"))
    gonder(et + f"RGB = ({a.renk})\n" + RENK)
    gonder(et + f"AD, ACIKLAMA, YOL, MEVCUT = {a.ad!r}, {a.aciklama!r}, {os.path.join(K, a.dosya)!r}, {a.mevcut}\n" + KAYDET)
