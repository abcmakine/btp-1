"""Fusion icinde calisir (fusion_calistir.py ile): aktif parametrik belgede gecis modelini timeline ozellikleriyle
kurar (fillet, birlesim ve arka kesim yok; onlar elle). Veri: 03_cikti/fusion/model_verisi.json (fusion_veri.py).

Yeni belge acmaz. Referans STL'ler belgede varsa yeniden alinmaz; var olan kullanici parametrelerinin degeri
korunur. Ayni adli grup varsa yalnizca o grup silinip timeline'daki yerinde yeniden kurulur; grubun gerisinde
bu betigin gruplari disinda ozellik varsa (elle eklenenler) o asama atlanir, ZORLA = True ile yine kurulur.
Yalnizca bazi asamalar icin betigin basina ASAMALAR = ["3 Kanat"] eklenir.

Timeline gruplari:
  0 Referans STL      : onarilmis 12 STL (mesh, temel ozellik)
  1 Govde             : 12 kesit eskizi (11 anahtar + burun uzatmasi) + 8 kilavuz (C2) -> loft; burun kesimi
  2 Motor koku        : cember eskizi (cap = 2*motor_R) -> ekstruzyon motor_z_arka .. motor_z_on
  3 Kanat             : istasyon eskizleri + 4 kilavuz (hucum, firar, ust/alt kalinlik) -> loft; uc kapagi (ust yari
                        profil -> planform -> alt yari, kilavuzsuz loft) birlestirilir; ayna + hucum/firar kilavuzlari -> loft; YZ duzlemine gore ayna
  4 Ust dengeleyici   : y duzlemi kesitleri + 4 kilavuz (hucum, firar, iki yanda kalinlik) -> loft (govde icine uzanir)
  5 Alt dengeleyici   : simetri duzleminde dis hat eskizi -> simetrik ekstruzyon (alt_kalinlik)
  6 Arka kesim duzlemi: z = Z_SON
Fusion ic birimi cm; veri mm.
"""
import json
import os
import traceback

KAYNAK = r"C:\Users\celeb\Desktop\btp1\03_cikti\fusion"
STLLER = ("govde_03", "govde_04", "govde_07", "govde_08", "kapak_01", "kapak_06",
          "kanat_ic_sag", "kanat_uc_sag", "elevon_sag", "kanat_ic_sol", "kanat_uc_sol", "elevon_sol")
with open(os.path.join(KAYNAK, "model_verisi.json"), encoding="utf-8") as f:
    V = json.load(f)

MM = 0.1
VI = adsk.core.ValueInput
YENI = adsk.fusion.FeatureOperations.NewBodyFeatureOperation

ASAMALAR = globals().get("ASAMALAR")
ZORLA = globals().get("ZORLA", False)
des = adsk.fusion.Design.cast(app.activeProduct)
if des.designType != adsk.fusion.DesignTypes.ParametricDesignType:
    raise RuntimeError(f"{app.activeDocument.name}: tasarim gecmisi kapali (parametrik degil)")
print("belge:", app.activeDocument.name)
root = des.rootComponent
tl = des.timeline
up = des.userParameters
feat = root.features


def P(p):
    return adsk.core.Point3D.create(p[0] * MM, p[1] * MM, p[2] * MM)


def param(ad, mm, aciklama=""):
    if up.itemByName(ad) is None:
        up.add(ad, VI.createByString(f"{mm:.4f} mm"), "mm", aciklama)


def duzlem(taban, eksen, mm, ad, ifade=None):
    """taban duzleminden 'eksen' (0 x, 1 y, 2 z) yonunde mm konumuna offset duzlem; normal yonu ters ise
    offset isareti cevrilir."""
    for isaret in (1, -1):
        pi = root.constructionPlanes.createInput()
        deger = VI.createByString(ifade if isaret == 1 else f"-({ifade})") if ifade else VI.createByReal(isaret * mm * MM)
        pi.setByOffset(taban, deger)
        d = root.constructionPlanes.add(pi)
        o = d.geometry.origin
        if abs((o.x, o.y, o.z)[eksen] - mm * MM) < 1e-6:
            d.name = ad
            return d
        d.deleteMe()
    raise RuntimeError(f"duzlem kurulamadi: {ad}")


def nokta_listesi(sk, noktalar):
    oc = adsk.core.ObjectCollection.create()
    for p in noktalar:
        oc.add(sk.modelToSketchSpace(P(p)))
    return oc


def kapali_spline(sk, noktalar):
    s = sk.sketchCurves.sketchFittedSplines.add(nokta_listesi(sk, noktalar))
    s.isClosed = True
    return s


def kesik_profil(sk, noktalar, kapama_mm=0.05):
    """Acik spline + uclari birlestiren dogru (kut firar kenari). Uclar cok yakinsa kapali spline."""
    a, b = noktalar[0], noktalar[-1]
    if sum((u - v) ** 2 for u, v in zip(a, b)) ** 0.5 < kapama_mm:
        return kapali_spline(sk, noktalar[:-1])
    s = sk.sketchCurves.sketchFittedSplines.add(nokta_listesi(sk, noktalar))
    sk.sketchCurves.sketchLines.addByTwoPoints(s.endSketchPoint, s.startSketchPoint)
    return s


def acik_spline(sk, noktalar):
    return sk.sketchCurves.sketchFittedSplines.add(nokta_listesi(sk, noktalar))


def en_buyuk_profil(sk):
    return max(sk.profiles, key=lambda p: p.areaProperties().area)


def loft(ad, profiller, raylar=()):
    li = feat.loftFeatures.createInput(YENI)
    for p in profiller:
        li.loftSections.add(p)
    for r in raylar:
        li.centerLineOrRails.addRail(r)
    li.isSolid = True
    lf = feat.loftFeatures.add(li)
    lf.name = ad
    return lf


def gecerli(g):
    """Ozellik silinince dagilan grubun API'de kalan bayat kaydi index veremiyor."""
    try:
        return g.index >= 0
    except RuntimeError:
        return False


def asama(ad, fn, adlar):
    """Grubu varsa silip ayni yerde, yoksa timeline sonunda kurar."""
    for gg in tl.timelineGroups:            # acik grubun ogeleri timeline'da tek tek sayiliyor
        if gecerli(gg) and gg.name in adlar:
            gg.isCollapsed = True
    g = next((g for g in tl.timelineGroups if g.name == ad and gecerli(g)), None)
    if g is not None:
        sonra = [tl.item(i) for i in range(g.index + 1, tl.count)]
        elle = [o.name for o in sonra if not (o.isGroup and o.name in adlar) and o.name not in TEK_OZELLIK
                and not (o.parentGroup and o.parentGroup.name in adlar)]
        if elle and not ZORLA:
            print(f"{ad}: ATLANDI, gerisinde elle eklenmis ozellikler var: {elle}")
            return
        konum = g.index
        g.deleteMe(True)
        tl.markerPosition = konum
    else:
        tl.moveToEnd()
    bas = tl.markerPosition
    try:
        fn()
        print(f"{ad}: tamam")
    except Exception:
        print(f"{ad}: HATA\n{traceback.format_exc()}")
    son = tl.markerPosition - 1
    if son > bas:
        tl.timelineGroups.add(bas, son).name = ad
    tl.moveToEnd()


# ---------------------------------------------------------------- parametreler
m = V["motor_koku"]
param("Z_SON", V["Z_SON"], "arka kesim duzlemi (govde ucu, dengeleyici firar kenarlari)")
param("motor_R", m["R"], "motor koku yaricapi")
param("motor_z_arka", m["z_arka"], "motor koku arka kapagi")
param("motor_z_on", m["z_on"], "motor koku on ucu (govde icinde)")
param("alt_kalinlik", V["alt_dengeleyici"]["kalinlik"], "alt dengeleyici plaka kalinligi")


def referans():
    if root.meshBodies.count:
        print("  referans STL'ler belgede var, yeniden alinmadi")
        return
    bf = feat.baseFeatures.add()
    bf.name = "Referans_STL"
    bf.startEdit()
    for ad in STLLER:
        root.meshBodies.add(os.path.join(KAYNAK, "stl", ad + ".stl"), adsk.fusion.MeshUnits.MillimeterMeshUnit,
                            bf).item(0).name = ad
    bf.finishEdit()


def govde():
    G = V["govde"]
    profiller = []
    for i, k in enumerate(G["kesitler"]):
        d = duzlem(root.xYConstructionPlane, 2, k["z"], f"govde_z{k['z']:.0f}")
        sk = root.sketches.add(d)
        sk.name = f"govde_kesit_{i + 1:02d}"
        kapali_spline(sk, k["noktalar"])
        profiller.append(sk.profiles.item(0))
    sk = root.sketches.add(root.xYConstructionPlane)
    sk.name = "govde_kilavuzlar"
    raylar = [acik_spline(sk, v) for v in G["kilavuzlar"].values()]
    try:
        lf = loft("govde_loft", profiller, raylar)
    except RuntimeError as h:
        print(f"  kilavuzlu loft olmadi ({h}); kilavuzsuz deneniyor")
        lf = loft("govde_loft", profiller)
    govde_b = lf.bodies.item(0)
    govde_b.name = "govde"
    # burun: egik kamera duzlemi (y = y0 + egim (z - z0)) altinda kalan kisim kesilir
    b = G["burun"]
    cizgi = lambda z: b["y0"] + b["egim"] * (z - b["z0"])
    sk = root.sketches.add(root.yZConstructionPlane)
    sk.name = "burun_kamera_duzlemi"
    q = [(0, cizgi(300.0), 300.0), (0, cizgi(420.0), 420.0), (0, 0, 420.0), (0, 0, 300.0)]
    L = sk.sketchCurves.sketchLines
    for i in range(4):
        L.addByTwoPoints(sk.modelToSketchSpace(P(q[i])), sk.modelToSketchSpace(P(q[(i + 1) % 4])))
    ei = feat.extrudeFeatures.createInput(en_buyuk_profil(sk), adsk.fusion.FeatureOperations.CutFeatureOperation)
    ei.setSymmetricExtent(VI.createByString("80 mm"), False)
    ei.participantBodies = [govde_b]
    feat.extrudeFeatures.add(ei).name = "burun_kesimi"


def motor():
    d = duzlem(root.xYConstructionPlane, 2, m["z_arka"], "motor_arka", ifade="motor_z_arka")
    sk = root.sketches.add(d)
    sk.name = "motor_koku_cemberi"
    c = sk.sketchCurves.sketchCircles.addByCenterRadius(sk.modelToSketchSpace(P((0, m["yc"], m["z_arka"]))), m["R"] * MM)
    sk.sketchDimensions.addDiameterDimension(c, sk.modelToSketchSpace(P((m["R"] * 1.5, m["yc"], m["z_arka"])))) \
        .parameter.expression = "2 * motor_R"
    ei = feat.extrudeFeatures.createInput(sk.profiles.item(0), YENI)
    ei.setDistanceExtent(False, VI.createByString("motor_z_on - motor_z_arka"))
    e = feat.extrudeFeatures.add(ei)
    e.name = "motor_koku"
    e.bodies.item(0).name = "motor_koku"


def kanat_kilavuzlari(sk, kil):
    """Uctan merkeze (x = 0) tek parca spline'lar: hucum, firar, ust ve alt yuzeyin en kalin noktasi
    (kalinlik dagilimini seyrek istasyonlarda da tasir). Donus: loft raylari."""
    raylar = []
    for ad in ("hucum", "firar", "ust", "alt"):
        if ad in kil:
            s = acik_spline(sk, kil[ad])
            raylar.append(s)
    return raylar


def kanat_uc_kapagi(c, govde_b):
    """Kanat ucu kapagi (kullanicinin 'ucak' tasarimindaki yontem): son istasyon profilinin ust yarisi -> veter
    duzleminde uca uzanan planform -> alt yari; kilavuzsuz loft, kanada birlestirilir."""
    # profil eskizi kanadin uc yuzunde, yuzun kenarlari yansitilir (kapak kanatla birebir ayni kenarlardan baslar);
    # veter cizgisi hucum noktasindan firar ortasina, yuzu ust ve alt yariya boler
    uc_yuz = min([f for f in govde_b.faces if f.geometry.objectType.endswith("Plane")],
                 key=lambda f: abs(f.centroid.x * 10 - c["x"]))
    sk = root.sketches.add(uc_yuz)
    sk.name = "kanat_uc_kapak_profil"
    sk.project(uc_yuz)
    L = sk.sketchCurves.sketchLines
    veter = L.addByTwoPoints(sk.modelToSketchSpace(P(c["ust_yari"][-1])), sk.modelToSketchSpace(P(c["te_orta"])))
    su = type("uc", (), {"endSketchPoint": veter.startSketchPoint})        # planform duzlemi icin hucum noktasi
    yari = sorted(sk.profiles, key=lambda pr: sk.sketchToModelSpace(pr.areaProperties().centroid).y)
    alt_pr, ust_pr = yari[0], yari[-1]
    # planform duzlemi tam veter cizgisinden (hucum - firar ortasi) ve aciklik yonunden gecer: profil hafif burulmali,
    # yatay duzlem veter kenariyla ortusmuyor ve loft yuzeyi kurulamiyordu
    # duzlem veter cizgisinden ve STL'deki uc noktasindan gecer (uc yukari kalkiyor); uc noktasi yoksa aciklik yonunde yatay
    le_p, tm_p = c["ust_yari"][-1], c["te_orta"]
    uc_p = c.get("uc_nokta", [le_p[0] - 10.0, le_p[1], le_p[2]])
    u = [tm_p[i] - le_p[i] for i in range(3)]
    w = [uc_p[i] - le_p[i] for i in range(3)]
    n = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]]
    duzle = lambda q: [q[0], le_p[1] - (n[0] * (q[0] - le_p[0]) + n[2] * (q[2] - le_p[2])) / n[1], q[2]]
    yardim = root.sketches.add(root.xYConstructionPlane)
    yardim.name = "kanat_uc_kapak_yardim"
    ucuncu = yardim.sketchPoints.add(yardim.modelToSketchSpace(P(uc_p)))
    pi = root.constructionPlanes.createInput()
    pi.setByThreePoints(su.endSketchPoint, veter.endSketchPoint, ucuncu)
    d2 = root.constructionPlanes.add(pi)
    d2.name = "kanat_uc_kapak_veter"
    sk2 = root.sketches.add(d2)
    sk2.name = "kanat_uc_kapak_planform"
    # cizim sirasi: hucum(x_t) -> uc spline, veter, firar dogrusu; ters sirada loft alt yariya eslesirken kendini kesiyordu
    hs = acik_spline(sk2, [duzle(q) for q in c["planform_hucum"][::-1]])   # hucum(x_t) -> uc noktasi
    L2 = sk2.sketchCurves.sketchLines
    v = L2.addByTwoPoints(hs.startSketchPoint, sk2.modelToSketchSpace(P(duzle(c["planform_firar"][0]))))
    L2.addByTwoPoints(v.endSketchPoint, hs.endSketchPoint)
    pf = en_buyuk_profil(sk2)
    # teget birlesim: kanadin uc yuzu veter cizgisinden bolunur, yari yuzlerin kenarlari loft kesiti olur (Fusion teget /
    # puruzsuz uc kosulunu yalniz kenar kesitlerine uyguluyor); olmazsa eskiz bolgeleriyle serbest
    try:
        oc = adsk.core.ObjectCollection.create()
        oc.add(uc_yuz)
        feat.splitFaceFeatures.add(feat.splitFaceFeatures.createInput(oc, veter, True)).name = "kanat_uc_yuz_bolme"
        yy = sorted([f for f in govde_b.faces if f.geometry.objectType.endswith("Plane")
                     and abs(f.centroid.x * 10 - c["x"]) < 0.5], key=lambda f: f.centroid.y)

        def yol(f):
            kc = adsk.core.ObjectCollection.create()
            for e in f.edges:
                kc.add(e)
            return feat.createPath(kc, False)

        kesitler = (yol(yy[-1]), pf, yol(yy[0]))
    except RuntimeError as h:
        print(f"  uc yuzu bolunemedi ({str(h)[:70]}); eskiz bolgeleri")
        kesitler = (ust_pr, pf, alt_pr)
    kap = None
    for kosul in (("teget", "puruzsuz", None) if UC_TEGET_AGIRLIK > 0 else (None,)):
        li = feat.loftFeatures.createInput(YENI)
        for k in kesitler:
            li.loftSections.add(k)
        li.isSolid = True
        try:
            for k in (li.loftSections.item(0), li.loftSections.item(2)):
                if kosul == "teget":
                    k.setTangentEndCondition(VI.createByReal(UC_TEGET_AGIRLIK))
                elif kosul == "puruzsuz":
                    k.setSmoothEndCondition(VI.createByReal(1.0))
            kap = feat.loftFeatures.add(li)
            kap.name = "kanat_uc_kapak"
            print(f"  uc kapagi uc kosulu: {kosul or 'serbest'}")
            break
        except RuntimeError as h:
            print(f"  uc kapagi ({kosul or 'serbest'}) olmadi: {str(h)[:90]}")
    kap.bodies.item(0).name = "kanat_ucu"
    return kap


def kanat_bitir(K, govde_b):
    """Uc kapagi ve ayna (her iki kanat kurgusu icin)."""
    uc_b = kanat_uc_kapagi(K["uc_kapak"], govde_b) if "uc_kapak" in K else None
    oc = adsk.core.ObjectCollection.create()
    oc.add(govde_b)
    mf = feat.mirrorFeatures.add(feat.mirrorFeatures.createInput(oc, root.yZConstructionPlane))
    mf.name = "kanat_ayna"
    mf.bodies.item(0).name = "kanat_sol"
    if uc_b:
        # kapak govde olarak aynalaninca bozuluyor (veter boyunca sifir genislikli serit): loft ozelligi aynalanir
        oc = adsk.core.ObjectCollection.create()
        oc.add(uc_b)
        mi = feat.mirrorFeatures.createInput(oc, root.yZConstructionPlane)
        mf2 = feat.mirrorFeatures.add(mi)
        mf2.name = "kanat_ucu_ayna"
        for b in mf2.bodies:
            if b.boundingBox.minPoint.x > 0:
                b.name = "kanat_ucu_sol"


def kanat_iki_eskiz(K):
    """Kullanicinin 'ucak' tasarimindaki gibi: panel (uc kapagi istasyonu -> govde kenari) ve kok (govde kenari ->
    merkez profili) ayri iki kesitli loft'lar; referans olarak hucum / firar kilavuzlari (KANAT_RAYLAR)."""
    I = K["iki_eskiz"]
    adlar = ("kanat_uc_profili", "kanat_kok_profili", "kanat_merkez_profili")
    profiller = []
    for x, nok, ad in zip(I["x"], I["kesitler"], adlar):
        d = duzlem(root.yZConstructionPlane, 0, x, ad + "_duzlemi")
        sk = root.sketches.add(d)
        sk.name = ad
        kesik_profil(sk, nok)
        profiller.append(en_buyuk_profil(sk))
    sk = root.sketches.add(root.xYConstructionPlane)
    sk.name = "kanat_referanslar"
    panel = loft("kanat_panel", profiller[:2], [acik_spline(sk, I["panel"][a]) for a in KANAT_RAYLAR])
    kok = loft("kanat_kok", profiller[1:], [acik_spline(sk, I["kok"][a]) for a in KANAT_RAYLAR])
    b = panel.bodies.item(0)
    b.name = "kanat_sag"
    k = kok.bodies.item(0)
    try:
        oc = adsk.core.ObjectCollection.create()
        oc.add(k)
        ci = feat.combineFeatures.createInput(b, oc)
        ci.operation = adsk.fusion.FeatureOperations.JoinFeatureOperation
        feat.combineFeatures.add(ci).name = "kanat_panel_kok"
    except RuntimeError as h:
        # dort kilavuzla yuzler kilavuz hatlarinda bolunuyor, ortak kesitte birlestirme kurulmayabiliyor
        print(f"  panel ve kok birlestirilemedi ({str(h)[:70]}); ayri govde: kanat_kok")
        k.name = "kanat_kok"
        oc = adsk.core.ObjectCollection.create()
        oc.add(k)
        kmf = feat.mirrorFeatures.add(feat.mirrorFeatures.createInput(oc, root.yZConstructionPlane))
        kmf.name = "kanat_kok_ayna"
        kmf.bodies.item(0).name = "kanat_kok_sol"
    return b


def kanat():
    K = V["kanat"]
    if IKI_ESKIZ and "iki_eskiz" in K:
        govde_b = kanat_iki_eskiz(K)
        kanat_bitir(K, govde_b)
        return
    profiller = []
    for i, k in enumerate(K["kesitler"]):
        d = duzlem(root.yZConstructionPlane, 0, k["x"], f"kanat_x{k['x']:.0f}")
        sk = root.sketches.add(d)
        sk.name = f"kanat_kesit_{i + 1:02d}"
        kesik_profil(sk, k["noktalar"])
        profiller.append(en_buyuk_profil(sk))
    sk = root.sketches.add(root.xYConstructionPlane)
    sk.name = "kanat_kilavuzlar"
    raylar = kanat_kilavuzlari(sk, K["kilavuzlar"])
    # kanat ucu: dort kilavuzun birlestigi noktada kapanir (en dis istasyonun duz kapagi yerine)
    uc = sk.sketchPoints.add(sk.modelToSketchSpace(P(K["uc_nokta"]))) if "uc_nokta" in K else None
    try:
        lf = loft("kanat_loft", ([uc] if uc else []) + profiller, raylar)
    except RuntimeError as h:
        print(f"  uc noktali kilavuzlu loft olmadi ({str(h)[:80]}); noktasiz deneniyor")
        try:
            lf = loft("kanat_loft", profiller, raylar)
        except RuntimeError as h:
            print(f"  kilavuzlu loft olmadi ({h}); kilavuzsuz deneniyor")
            lf = loft("kanat_loft", profiller)
    lf.bodies.item(0).name = "kanat_sag"
    kanat_bitir(K, lf.bodies.item(0))


def ust_dengeleyici():
    U = V["ust_dengeleyici"]
    kes = U["kesitler"]
    profiller = []
    for i, k in enumerate(kes):
        d = duzlem(root.xZConstructionPlane, 1, k["y"], f"ust_deng_y{k['y']:.0f}")
        sk = root.sketches.add(d)
        sk.name = f"ust_deng_kesit_{i + 1:02d}"
        kesik_profil(sk, k["noktalar"])
        profiller.append(en_buyuk_profil(sk))
    sk = root.sketches.add(root.xYConstructionPlane)
    sk.name = "ust_deng_kilavuzlar"
    raylar = kanat_kilavuzlari(sk, U["kilavuzlar"])
    try:
        lf = loft("ust_deng_loft", profiller, raylar)
    except RuntimeError as h:
        print(f"  kilavuzlu loft olmadi ({h}); kilavuzsuz deneniyor")
        lf = loft("ust_deng_loft", profiller)
    lf.bodies.item(0).name = "ust_dengeleyici"


def alt_dengeleyici():
    A = V["alt_dengeleyici"]
    sk = root.sketches.add(root.yZConstructionPlane)
    sk.name = "alt_deng_dis_hat"
    dh = [(0, y, z) for z, y in A["dis_hat"]]
    s = acik_spline(sk, dh)
    L = sk.sketchCurves.sketchLines
    p1 = L.addByTwoPoints(s.endSketchPoint, sk.modelToSketchSpace(P((0, A["ic_y"], dh[-1][2]))))
    p2 = L.addByTwoPoints(p1.endSketchPoint, sk.modelToSketchSpace(P((0, A["ic_y"], dh[0][2]))))
    L.addByTwoPoints(p2.endSketchPoint, s.startSketchPoint)
    ei = feat.extrudeFeatures.createInput(en_buyuk_profil(sk), YENI)
    ei.setSymmetricExtent(VI.createByString("alt_kalinlik"), True)
    e = feat.extrudeFeatures.add(ei)
    e.name = "alt_dengeleyici"
    e.bodies.item(0).name = "alt_dengeleyici"


IKI_ESKIZ = globals().get("IKI_ESKIZ", True)          # kanat: iki eskizli panel + kok (False: istasyonlu loft)
# iki kesitle Fusion kalinligi veterle orantili olceklemiyor (hucum/firar ile 2.6 mm'ye kadar sapma): kalinlik kilavuzlari da
KANAT_RAYLAR = globals().get("KANAT_RAYLAR", ("hucum", "firar", "ust", "alt"))
UC_TEGET_AGIRLIK = globals().get("UC_TEGET_AGIRLIK", 1.0)   # uc kapagi teget uc kosulu agirligi (0: serbest)
TEK_OZELLIK = ("arka_kesim_Z_SON",)     # grupsuz (tek ozellikli) asama ciktilari


def arka_kesim():
    eski = root.constructionPlanes.itemByName("arka_kesim_Z_SON")
    if eski:
        eski.deleteMe()
    duzlem(root.xYConstructionPlane, 2, V["Z_SON"], "arka_kesim_Z_SON", ifade="Z_SON")


# STEP'ten alinmis eski paneller (referans_kur.py) timeline parcalariyla ayni: bastirilir, silinmez
for i in range(tl.count):
    o = tl.item(i)
    if o.name == "Paneller" and not o.isSuppressed:
        o.isSuppressed = True
        print("'Paneller' temel ozelligi bastirildi")

ASAMA = (("0 Referans STL", referans), ("1 Govde", govde), ("2 Motor koku", motor), ("3 Kanat", kanat),
         ("4 Ust dengeleyici", ust_dengeleyici), ("5 Alt dengeleyici", alt_dengeleyici),
         ("6 Arka kesim duzlemi", arka_kesim))
for ad, fn in ASAMA:
    if ASAMALAR is None or ad in ASAMALAR:
        asama(ad, fn, [a for a, _ in ASAMA])

root.isConstructionFolderLightBulbOn = False
root.isSketchFolderLightBulbOn = False
for b in root.bRepBodies:
    print(f"kati {b.name:16s} hacim={b.volume:7.1f} cm3 kati={b.isSolid}")
print("timeline:", tl.count, "grup:", tl.timelineGroups.count)
app.activeViewport.goHome()
app.activeViewport.fit()
