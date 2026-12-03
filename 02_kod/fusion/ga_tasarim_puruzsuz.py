"""GA tasarımını Fusion'da pürüzsüz yüzeyle kurar: kanat tüm kesitlerden geçen TEK loft (sol uç -> kök -> sağ uç,
ayna dikişi yok), kuyruk tek loft. Etkin belgede çalışır (yeni belge açmaz).

Kullanım: py -3.12 fusion/ga_tasarim_puruzsuz.py [--yarim] [--temizle] [--sec 0,1,2,...]
  --temizle: etkin belgedeki her şeyi siler (zaman çizelgesi baştan). Kaydedilmemiş GA çizim belgesi için.
  --yarim : yalnız sağ yarım kanat (süre ölçümü).
  --sec   : kullanılacak kanat kesitlerinin sırası (varsayılan hepsi).
Çökmeyi önlemek için: her eskiz ayrı çağrı, loft tek çağrı; arada Fusion'ın yanıt verdiği sınanır.
Önce: py -3.12 fusion/ga_tasarim_veri.py --ad <koşu>
"""
import argparse
import json
import os
import sys
import time

from fusion_calistir import calistir

J = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "03_cikti", "fusion",
                 "ga_tasarim.json")

TEMIZLE = '''
t = adsk.fusion.Design.cast(app.activeProduct).timeline
if t.count:
    t.item(0).rollTo(True)
    t.deleteAllAfterMarker()
k = adsk.fusion.Design.cast(app.activeProduct).rootComponent
print(t.count, k.bRepBodies.count, k.sketches.count)
'''

BASLA = '''
k = adsk.fusion.Design.cast(app.activeProduct).rootComponent
ortak["ga_kok"] = k
ortak["ga_yol"] = {}
print(app.activeDocument.name, k.bRepBodies.count, k.sketches.count)
'''

KESIT = '''
k = ortak["ga_kok"]
sk = k.sketches.add(k.xYConstructionPlane)
sk.name = ANAHTAR
sk.isComputeDeferred = True
P = [adsk.core.Point3D.create(x / 10, (y + DY) / 10, z / 10) for x, y, z in NOKTALAR]      # mm -> cm; DY: y kayması
i_le = min(range(len(P)), key=lambda i: NOKTALAR[i][0])
ust, alt = adsk.core.ObjectCollection.create(), adsk.core.ObjectCollection.create()
for p in P[:i_le + 1]:
    ust.add(p)
for p in P[i_le:-1]:
    alt.add(p)
s1 = sk.sketchCurves.sketchFittedSplines.add(ust)
s2 = sk.sketchCurves.sketchFittedSplines.add(alt)
if NOKTALAR[0] != NOKTALAR[-1]:
    sk.sketchCurves.sketchLines.addByTwoPoints(s2.endSketchPoint, s1.startSketchPoint)
sk.isComputeDeferred = False
sk.isVisible = False
ortak["ga_yol"][ANAHTAR] = k.features.createPath(s1, True)
print(ANAHTAR)
'''

LOFT = '''
import time as _t
k = ortak["ga_kok"]
g = k.features.loftFeatures.createInput(adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
for a in ANAHTARLAR:
    g.loftSections.add(ortak["ga_yol"][a])
if RAYLAR:                                   # hücum ve firar kılavuzları: loft planformu izler, dalgalanmaz
    sk = k.sketches.add(k.xYConstructionPlane)
    sk.name = AD + "_ray"
    for R in RAYLAR:
        oc = adsk.core.ObjectCollection.create()
        for x, y, z in R:
            oc.add(adsk.core.Point3D.create(x / 10, (y + DY) / 10, z / 10))
        g.centerLineOrRails.addRail(k.features.createPath(sk.sketchCurves.sketchFittedSplines.add(oc), False))
    sk.isVisible = False
g.isSolid = KATI
t0 = _t.time()
f = k.features.loftFeatures.add(g)
f.bodies.item(0).name = AD
print(AD, round(_t.time() - t0, 1), "s", "katı" if f.bodies.item(0).isSolid else "yüzey")
'''

DIS_LOFT = '''
import time as _t
k = ortak["ga_kok"]
if TW is None:                             # teğetsiz: kırılma kesitinin eskizinden ayrı loft, sonra birleştir
    g = k.features.loftFeatures.createInput(adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
    for a in ANAHTARLAR:
        g.loftSections.add(ortak["ga_yol"][a])
    g.isSolid = True
    b = k.features.loftFeatures.add(g).bodies.item(0)
    b.name = AD
    print(AD, "teğetsiz", b.isSolid)
    if BIRLESTIR:
        oc = adsk.core.ObjectCollection.create(); oc.add(b)
        k.features.combineFeatures.add(k.features.combineFeatures.createInput(k.bRepBodies.itemByName(GOVDE), oc))
        print("birleşti")
else:
    govde = k.bRepBodies.itemByName(GOVDE)
    duz = [govde.faces.item(i) for i in range(govde.faces.count)
           if govde.faces.item(i).geometry.surfaceType == adsk.core.SurfaceTypes.PlaneSurfaceType]
    yuz = min(duz, key=lambda f: abs(f.centroid.y * 10 - YUZ_Y - DY))      # merkez gövdenin kırılmadaki uç yüzü
    g = k.features.loftFeatures.createInput(adsk.fusion.FeatureOperations.JoinFeatureOperation)
    kenar = adsk.core.ObjectCollection.create()
    for e in yuz.loops.item(0).edges:
        kenar.add(e)
    s0 = g.loftSections.add(adsk.fusion.Path.create(kenar, adsk.fusion.ChainedCurveOptions.noChainedCurves))
    s0.setTangentEndCondition(adsk.core.ValueInput.createByReal(TW))   # G1: merkez gövdenin yan yüzlerine teğet
    for a in ANAHTARLAR:
        g.loftSections.add(ortak["ga_yol"][a])
    g.isSolid = True
    t0 = _t.time()
    k.features.loftFeatures.add(g)
    print(AD, round(_t.time() - t0, 1), "s", round(yuz.centroid.y * 10, 1))
'''

UC_KAPAK = '''
k = ortak["ga_kok"]; b = k.bRepBodies.itemByName("kanat")
duz = [f for f in b.faces if f.geometry.surfaceType == adsk.core.SurfaceTypes.PlaneSurfaceType]
yuz = min(duz, key=lambda f: abs(f.centroid.y * 10 - YUZ_Y - DY))
g = k.features.loftFeatures.createInput(adsk.fusion.FeatureOperations.JoinFeatureOperation)
g.loftSections.add(yuz); g.loftSections.add(ortak["ga_yol"][ANAHTAR]); g.isSolid = True
try:
    k.features.loftFeatures.add(g); print("uç kapağı", ANAHTAR)
except RuntimeError as e:
    print("uç kapağı olmadı", ANAHTAR, str(e)[:60])
'''

KUYRUK_BIRLESTIR = '''
k = ortak["ga_kok"]
b = k.bRepBodies.itemByName(AD)
oc = adsk.core.ObjectCollection.create(); oc.add(b)
try:
    k.features.combineFeatures.add(k.features.combineFeatures.createInput(k.bRepBodies.itemByName("kanat"), oc))
    print(AD, "kanada birleşti")
except RuntimeError as e:
    print(AD, "birleşmedi, ayrı katı", str(e)[:60])
'''

ADLANDIR = '''
k = ortak["ga_kok"]
for b in k.bRepBodies:                       # bu kurulumun gövdeleri (öneksiz olanlar) önek alır
    if b.name in ("kanat", "dis_sag", "dis_sol") or b.name.startswith("kuyruk"):
        b.name = ON + " " + b.name
print([b.name for b in k.bRepBodies])
'''

GORUNTU = '''
app.activeViewport.fit()
app.activeViewport.saveAsImageFile(YOL, 1600, 1000)
print("görüntü")
'''


DY = 0.0          # --konum: bütün noktaların y kayması (mm); parça belgesi tek bileşen aldığından tasarımlar kökte yan yana


def gonder(kod, zaman=600):
    t = time.time()
    s = calistir(f"DY = {DY}\n" + kod, zaman)
    if not s["ok"]:
        print(s["hata"].strip().splitlines()[-1][:300], file=sys.stderr)
        return None
    time.sleep(0.5)
    calistir("print(1)", 120)                             # Fusion hâlâ yanıt veriyor mu
    print(f"  [{time.time() - t:.1f} s] {s['cikti'].strip()}", flush=True)
    return s["cikti"].strip()


def raylar(satirlar_sirali):
    """Her kesitin hücum (en küçük x) ve üst firar (ilk nokta) noktalarından geçen iki ray."""
    le = [min(s, key=lambda q: q[0]) for s in satirlar_sirali]
    te = [s[0] for s in satirlar_sirali]
    return [le, te]


def kesitler(ad, satirlar, ayna=False):
    """Kesit eskizleri; ayna=True: y -> -y kopyalar da (sol yarı) kurulur. Anahtarlar sol uçtan sağ uca sıralı döner."""
    sag = []
    for i, nk in enumerate(satirlar):
        an = f"{ad}_{i}"
        gonder(f"ANAHTAR, NOKTALAR = {an!r}, {json.dumps(nk)}\n" + KESIT)
        sag.append(an)
    sol = []
    if ayna:
        for i, nk in enumerate(satirlar[1:], 1):          # kök kesiti ortak
            an = f"{ad}_s{i}"
            gonder(f"ANAHTAR, NOKTALAR = {an!r}, {json.dumps([[x, -y, z] for x, y, z in nk])}\n" + KESIT)
            sol.append(an)
    return sol[::-1] + sag


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--yarim", action="store_true")
    ap.add_argument("--temizle", action="store_true")
    ap.add_argument("--sec", help="kanat kesit sıraları, virgülle")
    ap.add_argument("--ray", action="store_true", help="hücum ve firar kılavuz rayları")
    ap.add_argument("--parcali", help="merkez gövde 0..N kesit tek loft, dış kanat uç yüzünden loft; "
                                      "'oto': kırılma geçişinin sonu (veride 'parca')")
    ap.add_argument("--teget", type=float, default=None, help="--parcali: kırılmada G1 ağırlığı (yok: teğetsiz)")
    ap.add_argument("--birlestir", action="store_true", help="--parcali: dış kanatları merkez gövdeye birleştir")
    ap.add_argument("--son", type=int, help="--parcali: dış kanadın son kesiti (varsayılan en son)")
    ap.add_argument("--goruntu", default=os.path.join(os.path.dirname(J), "ga_tasarim_puruzsuz.png"))
    ap.add_argument("--veri", default=J, help="kesit verisi (ga_tasarim_veri.py --cikti)")
    ap.add_argument("--on", help="kurulan gövdelerin ad öneki (aynı belgede birden çok tasarım)")
    ap.add_argument("--konum", type=float, default=0.0, help="tasarımın y kayması (mm)")
    a = ap.parse_args()
    d = json.load(open(a.veri, encoding="utf-8"))
    if a.temizle:
        gonder(TEMIZLE)
    DY = a.konum
    gonder(BASLA)
    # kesitler y = sabit düzlemine yassılanır: dihedral yüzünden 5–7 mm eğik kesitler, kökte 10–15 mm aralıkla
    # birbirini kesiyor ve tek loft kurulamıyordu (tek parçalı loft'ta). Biçim farkı < 0.5 mm (dikey kesim).
    kanat = [[[x, sum(q[1] for q in s) / len(s), z] for x, y, z in s] for s in d["kanat"]]
    for k_ in kanat:                     # sıfır kalınlıklı firar (kök ve uç) loft'u bozuyor: 0.6 mm'ye aç
        if abs(k_[0][2] - k_[-1][2]) < 0.1 and abs(k_[0][0] - k_[-1][0]) < 0.3:
            k_[0] = [k_[0][0], k_[0][1], k_[0][2] + 0.3]
            k_[-1] = [k_[-1][0], k_[-1][1], k_[-1][2] - 0.3]
    for j, k_ in enumerate(kanat):       # firara komşu noktalarda kalınlık < 0.25 mm (refleksli ince uç): spline kendini
        if min(abs(k_[i][2] - k_[-1 - i][2]) for i in (1, 2)) < 0.25:         # kesiyor -> komşu iki noktayı at
            kanat[j] = k_[:1] + k_[2:-2] + k_[-1:]
    if a.parcali is not None:
        # merkez gövde: sol kırılma -> kök -> sağ kırılma tek loft; dış kanatlar uç yüzünden G1 teğet loft (Join)
        m = d["parca"] if a.parcali == "oto" else int(a.parcali)
        print("merkez/dış ayrımı: kesit", m, "y", round(kanat[m][0][1], 1), flush=True)
        son = a.son if a.son is not None else len(kanat) - 1
        merkez = kesitler("merkez", kanat[:m + 1], ayna=True)
        if gonder(f"RAYLAR = None\nANAHTARLAR, AD, KATI = {merkez!r}, 'kanat', True\n" + LOFT) is None:
            sys.exit(1)
        y_m = kanat[m][0][1]
        for taraf, isaret in (("sag", 1), ("sol", -1)):
            dis = []
            for i in range(m if a.teget is None else m + 1, son + 1):   # teğetsiz: kırılma kesitinden (eskiz) başla
                an_ = f"dis_{taraf}_{i}"
                gonder(f"ANAHTAR, NOKTALAR = {an_!r}, {json.dumps([[x, isaret * y, z] for x, y, z in kanat[i]])}\n" + KESIT)
                dis.append(an_)
            if gonder(f"TW, BIRLESTIR = {a.teget}, {a.birlestir}\nGOVDE, YUZ_Y, AD, ANAHTARLAR = 'kanat', {isaret * y_m}, 'dis_{taraf}', {dis!r}\n"
                      + DIS_LOFT) is None:
                sys.exit(1)
        if son < len(kanat) - 1:
            # uç kapağı: veri uç kesiti (çok küçük veter) eskizde kendini kesiyor; son kesitin biçimi uç veterine
            # ölçeklenip uç konumuna taşınır, son kesitin düz uç yüzünden Join loft
            s0, s1 = kanat[son], d["kanat"][-1]
            x0 = min(p[0] for p in s0); c0_ = max(p[0] for p in s0) - x0; z0 = sum(p[2] for p in s0) / len(s0)
            x1 = min(p[0] for p in s1); c1_ = max(p[0] for p in s1) - x1; z1 = sum(p[2] for p in s1) / len(s1)
            y1 = sum(p[1] for p in s1) / len(s1); k_ = c1_ / c0_
            uc = [[x1 + (x - x0) * k_, y1, z1 + (z - z0) * max(k_, 0.5)] for x, _, z in s0]
            for taraf, isaret in (("sag", 1), ("sol", -1)):
                gonder(f"ANAHTAR, NOKTALAR = 'uc_{taraf}', {json.dumps([[x, isaret * y, z] for x, y, z in uc])}\n" + KESIT)
                gonder(UC_KAPAK.replace("YUZ_Y", str(isaret * s0[0][1])).replace("ANAHTAR", repr(f"uc_{taraf}")))
        for i, s in enumerate(d["kuyruk"]):
            ak = kesitler(f"kuyruk{i + 1}", s)
            if gonder(f"RAYLAR = None\nANAHTARLAR, AD, KATI = {ak!r}, 'kuyruk{i + 1}', True\n" + LOFT) is None:
                gonder(f"RAYLAR = None\nANAHTARLAR, AD, KATI = {ak!r}, 'kuyruk{i + 1}', False\n" + LOFT)
            elif a.birlestir:
                gonder(f"AD = 'kuyruk{i + 1}'\n" + KUYRUK_BIRLESTIR)
        if a.on:
            gonder(f"ON = {a.on!r}\n" + ADLANDIR)
        gonder(f"YOL = {a.goruntu!r}\n" + GORUNTU)
        print("tamam:", d["ozet"])
        sys.exit(0)
    if a.sec:
        kanat = [kanat[int(i)] for i in a.sec.split(",")]
    an = kesitler("kanat", kanat, ayna=not a.yarim)
    sirali = kanat if a.yarim else [[[x, -y, z] for x, y, z in s] for s in kanat[:0:-1]] + kanat
    R = json.dumps(raylar(sirali)) if a.ray else "None"
    print(f"kanat: {len(an)} kesit, tek loft{' + 2 ray' if a.ray else ''}", flush=True)
    if gonder(f"RAYLAR = {R}\nANAHTARLAR, AD, KATI = {an!r}, 'kanat', True\n" + LOFT) is None:
        print("katı loft olmadı; yüzey loft deneniyor", flush=True)
        if gonder(f"RAYLAR = {R}\nANAHTARLAR, AD, KATI = {an!r}, 'kanat', False\n" + LOFT) is None:
            sys.exit(1)
    for i, s in enumerate(d["kuyruk"]):
        ak = kesitler(f"kuyruk{i + 1}", s)
        if gonder(f"RAYLAR = None\nANAHTARLAR, AD, KATI = {ak!r}, 'kuyruk{i + 1}', True\n" + LOFT) is None:
            gonder(f"RAYLAR = None\nANAHTARLAR, AD, KATI = {ak!r}, 'kuyruk{i + 1}', False\n" + LOFT)
    gonder(f"YOL = {a.goruntu!r}\n" + GORUNTU)
    print("tamam:", d["ozet"])
