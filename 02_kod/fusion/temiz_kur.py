"""Fusion icinde calisir (fusion_calistir.py ile): temiz parametrik modeli (TBS Chupito referansli) YENI bir parametrik
belgede kurar. Veri: 03_cikti/temiz/temiz_verisi.json (temiz_veri.py <- temiz_parametre.json).

Timeline gruplari:
  1 Govde           : az_kesit: 4 super-elips profil + 2 referans eskizi (yan: ust/alt cizgi, ust: sag/sol kontur)
                      -> loft (eski kurgu: 12 kesit + 8 kilavuz); burun kamera duzlemi kesimi
  2 Motor yuvasi    : cember (motor_R) -> ekstruzyon
  3 Kanat           : iki_cizgi: 3 profil + hucum (kokte egri) / firar referansi -> loft; uc: firar dogrusu yol,
                      hucum kilavuzu, acili duzlemde biten olcekli supurme; ayna. (eski:) MH 60; uc paneli (2 kesit + 4 kilavuz, hucum kenari uc egrisi), panel (2 kesit + hucum / firar
                      kilavuzu), kok gecisi
                      (kok istasyonu -> merkez profili, 2 kesit + 4 kilavuz), uc kapagi (ust yari -> planform -> alt yari,
                      uc yuzu veterden bolunur, teget), ayna
  4 Ust dengeleyici : S9027; kok ve tepe kesiti + 4 kilavuz -> loft (firar kenari z = 0'da dik)
  5 Alt dengeleyici : simetri duzleminde dis hat -> simetrik ekstruzyon
Cerceve mm: x aciklik (sag kanat -x), y yukari (0 motor ekseni), z burun yonu (0 firar duzlemi). Fusion ic birimi cm.
"""
import json
import os
import traceback

KAYNAK = r"C:\Users\celeb\Desktop\btp1\03_cikti\temiz\temiz_verisi.json"
with open(KAYNAK, encoding="utf-8") as f:
    V = json.load(f)

MM = 0.1
VI = adsk.core.ValueInput
YENI = adsk.fusion.FeatureOperations.NewBodyFeatureOperation

# ASAMA_SEC (belgede_asama.py tanimlar): yeni belge acilmaz, etkin belgede yalniz secilen asamalar yeniden kurulur
ASAMA_SEC = globals().get("ASAMA_SEC")
if not ASAMA_SEC:
    doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
des = adsk.fusion.Design.cast(app.activeProduct)
if not ASAMA_SEC:
    des.designType = adsk.fusion.DesignTypes.ParametricDesignType
root = des.rootComponent
tl = des.timeline
feat = root.features
up = des.userParameters


def P(p):
    return adsk.core.Point3D.create(p[0] * MM, p[1] * MM, p[2] * MM)


def duzlem(taban, eksen, mm, ad):
    if abs(mm) < 1e-9:
        return taban
    for isaret in (1, -1):
        pi = root.constructionPlanes.createInput()
        pi.setByOffset(taban, VI.createByReal(isaret * mm * MM))
        d = root.constructionPlanes.add(pi)
        o = d.geometry.origin
        if abs((o.x, o.y, o.z)[eksen] - mm * MM) < 1e-6:
            d.name = ad
            return d
        d.deleteMe()
    raise RuntimeError("duzlem kurulamadi: " + ad)


def nokta_listesi(sk, noktalar, duz=False):
    """duz: noktalar eskiz duzlemine izdusurulur (acili duzlemde yuvarlama payi spline'i duzlem disina cikarmasin)."""
    oc = adsk.core.ObjectCollection.create()
    for p in noktalar:
        q = sk.modelToSketchSpace(P(p))
        if duz:
            q.z = 0.0
        oc.add(q)
    return oc


def acik_spline(sk, noktalar):
    if len(noktalar) == 2:
        return sk.sketchCurves.sketchLines.addByTwoPoints(sk.modelToSketchSpace(P(noktalar[0])),
                                                          sk.modelToSketchSpace(P(noktalar[1])))
    return sk.sketchCurves.sketchFittedSplines.add(nokta_listesi(sk, noktalar))


def kesik_profil(sk, noktalar, kapama_mm=0.05):
    """Acik spline + uclari birlestiren dogru (kut firar); uclar cakisiksa kapali spline (keskin firar)."""
    a, b = noktalar[0], noktalar[-1]
    if sum((u - v) ** 2 for u, v in zip(a, b)) ** 0.5 < kapama_mm:
        s = sk.sketchCurves.sketchFittedSplines.add(nokta_listesi(sk, noktalar[:-1], True))
        s.isClosed = True
        return s
    if V["parametreler"].get("profil_hucumdan_bol"):
        # profil hucum noktasinda (en buyuk z) iki spline: loft'ta ust ve alt ayri yuz olur (uc kapaklarina tam yuvarlak
        # fillet icin iki yan yuz gerekir); hucumda teget kisitli
        i_h = max(range(len(noktalar)), key=lambda i: noktalar[i][2])
        s = sk.sketchCurves.sketchFittedSplines.add(nokta_listesi(sk, noktalar[:i_h + 1], True))
        s2 = sk.sketchCurves.sketchFittedSplines.add(nokta_listesi(sk, noktalar[i_h:], True))
        sk.geometricConstraints.addCoincident(s.endSketchPoint, s2.startSketchPoint)
        sk.geometricConstraints.addTangent(s, s2)
        bit = s2.endSketchPoint
    else:
        s = sk.sketchCurves.sketchFittedSplines.add(nokta_listesi(sk, noktalar, True))
        bit = s.endSketchPoint
    if V["parametreler"].get("firar_yuvarlak"):
        # yuvarlak firar (kullanici: sivri kenar olmasin): kut firar cizgisi yerine yay; tepe noktasi firar ortasindan
        # yarim kalinlik kadar arkada (profil agirlik merkezinden uzak yon) -> loft'ta firar yuzu kenarsiz
        g = [sum(p[i] for p in noktalar) / len(noktalar) for i in range(3)]
        m = [(u + v) / 2 for u, v in zip(a, b)]
        d = [v - u for u, v in zip(a, b)]
        Ld = sum(x * x for x in d) ** 0.5
        t = [x / Ld for x in d]
        w = [mi - gi for mi, gi in zip(m, g)]
        w = [wi - sum(wj * tj for wj, tj in zip(w, t)) * ti for wi, ti in zip(w, t)]
        Lw = sum(x * x for x in w) ** 0.5
        c = [mi + wi / Lw * Ld / 2 for mi, wi in zip(m, w)]
        sp = lambda q: (lambda r: (setattr(r, "z", 0.0), r)[1])(sk.modelToSketchSpace(P(q)))
        yay = sk.sketchCurves.sketchArcs.addByThreePoints(bit, sp(c), s.startSketchPoint)
        return s
    sk.sketchCurves.sketchLines.addByTwoPoints(bit, s.startSketchPoint)
    return s


def en_buyuk_profil(sk):
    return max(sk.profiles, key=lambda p: p.areaProperties().area)


def loft(ad, kesitler, raylar=()):
    li = feat.loftFeatures.createInput(YENI)
    for k in kesitler:
        li.loftSections.add(k)
    for r in raylar:
        li.centerLineOrRails.addRail(r)
    li.isSolid = True
    lf = feat.loftFeatures.add(li)
    lf.name = ad
    return lf


def ayna(govde, ad):
    oc = adsk.core.ObjectCollection.create()
    oc.add(govde)
    m = feat.mirrorFeatures.add(feat.mirrorFeatures.createInput(oc, root.yZConstructionPlane))
    m.name = ad + "_ayna"
    return m


def asama(ad, fn):
    bas = tl.count
    try:
        fn()
        print(f"{ad}: tamam")
    except Exception:
        print(f"{ad}: HATA\n{traceback.format_exc()}")
        if ASAMA_SEC:                     # var olan belgede yarim asama birakma: eklenenleri geri al
            for k in range(tl.count - 1, bas - 1, -1):
                tl.item(k).entity.deleteMe()
            return False
    if tl.count - 1 > bas:
        tl.timelineGroups.add(bas, tl.count - 1).name = ad


# ---------------------------------------------------------------- parametreler (bilgi; geometri temiz_parametre.json'dan)
par = V["parametreler"]
for ad, deger, ac in [] if ASAMA_SEC else (("aciklik", 2 * abs(par["kanat"]["x_uc_nokta"]), "kanat acikligi (Chupito 800)"),
                      ("motor_R", par["motor_yuvasi"]["R"], "motor yuvasi yaricapi"),
                      ("alt_kalinlik", par["alt_dengeleyici"]["kalinlik"], "alt dengeleyici kalinligi")):
    up.add(ad, VI.createByString(f"{deger:.3f} mm"), "mm", ac)


def govde():
    G = V["govde"]
    prf = []
    kesit_egri = []                                   # (eskiz, egri, cember mi) - referans baglari icin
    for i, k in enumerate(G["kesitler"]):
        sk = root.sketches.add(duzlem(root.xYConstructionPlane, 2, k["z"], f"govde_z{k['z']:.0f}"))
        sk.name = f"govde_kesit_{i + 1:02d}"
        T = k.get("teget")
        if T and T.get("cember"):
            # kuyruk: motor yuvasi cemberi (tam cember, nokta yok)
            c = sk.sketchCurves.sketchCircles.addByCenterRadius(sk.modelToSketchSpace(P((0.0, T["yc"], k["z"]))),
                                                                T["R"] * MM)
            kesit_egri.append((c, True))
        elif T:
            # 4 noktali kapali spline (ust, yan, alt, yan) + teget tutamaklari
            z = k["z"]
            c = teget_spline(sk, T["noktalar"], T["aci"], T["uzunluk"], lambda a, b, dy=0.0, z=z: (a, b, z), kapali=True)
            kesit_egri.append((c, False))
        else:
            s = sk.sketchCurves.sketchFittedSplines.add(nokta_listesi(sk, k["noktalar"]))
            s.isClosed = True
        prf.append(sk)
    if G.get("kurgu") == "az_kesit":
        # iki referans eskizi: yan gorunus (ust / alt cizgi, simetri duzlemi) ve ust gorunus (sag / sol kontur)
        sy = root.sketches.add(root.yZConstructionPlane)
        sy.name = "govde_yan_referans"
        su = root.sketches.add(root.xZConstructionPlane)
        su.name = "govde_ust_referans"
        KT = G.get("kilavuz_teget")
        if KT and len(kesit_egri) == len(G["kesitler"]):
            # az nokta + teget tutamakli referanslar; fit noktalari kesit noktalarina bagli (kesit oynayinca referans gelir)
            raylar = []
            sira = {"ust": 0, "sag": 1, "alt": 2, "sol": 3}       # kesit spline fit noktasi sirasi
            for ad in ("alt", "ust", "sag", "sol"):
                T = KT[ad]
                if ad in ("ust", "alt"):
                    r = teget_spline(sy, T["noktalar"], T["aci"], T["uzunluk"], lambda a, b, dy=0.0: (0.0, b, a))
                    ske = sy
                else:
                    r = teget_spline(su, T["noktalar"], T["aci"], T["uzunluk"], lambda a, b, dy=0.0: (b, dy, a),
                                     T["kalkis"], T["kalkis_egim"])
                    ske = su
                for j, (c, cember) in enumerate(kesit_egri):
                    fp = r.fitPoints.item(j)
                    if cember:
                        ske.geometricConstraints.addCoincident(fp, ske.include(c).item(0))
                    else:
                        ske.geometricConstraints.addCoincident(fp, ske.include(c.fitPoints.item(sira[ad])).item(0))
                raylar.append(r)
        else:
            raylar = [acik_spline(sy if ad in ("ust", "alt") else su, v) for ad, v in G["kilavuzlar"].items()]
    else:
        sk = root.sketches.add(root.xYConstructionPlane)
        sk.name = "govde_kilavuzlar"
        raylar = [acik_spline(sk, v) for v in G["kilavuzlar"].values()]
    prf = [en_buyuk_profil(s) for s in prf]       # profiller en son alinir (tutamak/eskiz degisikligi nesneleri yeniler)
    lf = loft("govde_loft", prf, raylar)
    b = lf.bodies.item(0)
    b.name = "govde"
    bu = G["burun"]
    cizgi = lambda z: bu["y0"] + bu["egim"] * (z - bu["z0"])
    z_a, z_b = bu["z0"] - 40, G["kesitler"][-1]["z"] + 40
    sk = root.sketches.add(root.yZConstructionPlane)
    sk.name = "burun_kamera_duzlemi"
    q = [(0, cizgi(z_a), z_a), (0, cizgi(z_b), z_b), (0, -150, z_b), (0, -150, z_a)]
    L = sk.sketchCurves.sketchLines
    for i in range(4):
        L.addByTwoPoints(sk.modelToSketchSpace(P(q[i])), sk.modelToSketchSpace(P(q[(i + 1) % 4])))
    ei = feat.extrudeFeatures.createInput(en_buyuk_profil(sk), adsk.fusion.FeatureOperations.CutFeatureOperation)
    ei.setSymmetricExtent(VI.createByString("80 mm"), False)
    ei.participantBodies = [b]
    feat.extrudeFeatures.add(ei).name = "burun_kesimi"


def motor():
    M = V["motor_yuvasi"]
    if M.get("uctan"):
        # motor yuvasi govdenin z = 0 uc yuzunden geriye uzatilir (birlesik govde): ayri cember ust uste binince
        # birlestirmede sifir kalinlikli serit yuz kaliyor, kuyruk filletlerini bozuyordu
        g = root.bRepBodies.itemByName("govde")
        yuz = [f for f in g.faces if f.geometry.surfaceType == adsk.core.SurfaceTypes.PlaneSurfaceType
               and abs(f.pointOnFace.z) < 1e-4]
        ei = feat.extrudeFeatures.createInput(yuz[0], adsk.fusion.FeatureOperations.JoinFeatureOperation)
        ei.setDistanceExtent(False, VI.createByReal((M["z_on"] - M["z_arka"]) * MM))
        ei.participantBodies = [g]
        e = feat.extrudeFeatures.add(ei)
        e.name = "motor_yuvasi"
        if g.boundingBox.minPoint.z > (M["z_arka"] + 0.1) * MM:     # yon ters cikarsa (govde ice dogru) cevir
            e.deleteMe()
            ei = feat.extrudeFeatures.createInput(yuz[0], adsk.fusion.FeatureOperations.JoinFeatureOperation)
            ei.setDistanceExtent(True, VI.createByReal((M["z_on"] - M["z_arka"]) * MM))
            ei.participantBodies = [g]
            feat.extrudeFeatures.add(ei).name = "motor_yuvasi"
        return
    sk = root.sketches.add(duzlem(root.xYConstructionPlane, 2, M["z_arka"], "motor_arka"))
    sk.name = "motor_yuvasi_cemberi"
    c = sk.sketchCurves.sketchCircles.addByCenterRadius(sk.modelToSketchSpace(P((0, 0, M["z_arka"]))), M["R"] * MM)
    sk.sketchDimensions.addDiameterDimension(c, sk.modelToSketchSpace(P((M["R"] * 1.5, 0, M["z_arka"])))) \
        .parameter.expression = "2 * motor_R"
    ei = feat.extrudeFeatures.createInput(sk.profiles.item(0), YENI)
    ei.setDistanceExtent(False, VI.createByReal((M["z_on"] - M["z_arka"]) * MM))
    e = feat.extrudeFeatures.add(ei)
    e.name = "motor_yuvasi"
    e.bodies.item(0).name = "motor_yuvasi"


def uc_kapagi(c, govde_b):
    """Kullanicinin 'ucak' tasarimindaki uc kapagi: ust yari profil -> veter duzleminde planform -> alt yari."""
    uc_yuz = min([f for f in govde_b.faces if f.geometry.objectType.endswith("Plane")],
                 key=lambda f: abs(f.centroid.x * 10 - c["x"]))
    sk = root.sketches.add(uc_yuz)
    sk.name = "kanat_uc_kapak_profil"
    sk.project(uc_yuz)
    veter = sk.sketchCurves.sketchLines.addByTwoPoints(sk.modelToSketchSpace(P(c["ust_yari"][-1])),
                                                       sk.modelToSketchSpace(P(c["te_orta"])))
    yari = sorted(sk.profiles, key=lambda pr: sk.sketchToModelSpace(pr.areaProperties().centroid).y)
    alt_pr, ust_pr = yari[0], yari[-1]
    le_p, tm_p = c["ust_yari"][-1], c["te_orta"]
    yardim = root.sketches.add(root.xYConstructionPlane)
    yardim.name = "kanat_uc_kapak_yardim"
    ucuncu = yardim.sketchPoints.add(yardim.modelToSketchSpace(P((le_p[0] - 10.0, le_p[1], le_p[2]))))
    pi = root.constructionPlanes.createInput()
    pi.setByThreePoints(veter.startSketchPoint, veter.endSketchPoint, ucuncu)
    d2 = root.constructionPlanes.add(pi)
    d2.name = "kanat_uc_kapak_veter"
    yz = lambda z: le_p[1] + (tm_p[1] - le_p[1]) * (z - le_p[2]) / (tm_p[2] - le_p[2])
    duzle = lambda q: [q[0], yz(q[2]), q[2]]
    sk2 = root.sketches.add(d2)
    sk2.name = "kanat_uc_kapak_planform"
    hs = sk2.sketchCurves.sketchFittedSplines.add(nokta_listesi(sk2, [duzle(q) for q in c["planform_hucum"][::-1]]))
    L2 = sk2.sketchCurves.sketchLines
    v = L2.addByTwoPoints(hs.startSketchPoint, sk2.modelToSketchSpace(P(duzle(c["planform_firar"][0]))))
    L2.addByTwoPoints(v.endSketchPoint, hs.endSketchPoint)
    pf = en_buyuk_profil(sk2)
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

        denemeler = [((yol(yy[-1]), pf, yol(yy[0])), "teget"), ((yol(yy[0]), pf, yol(yy[-1])), "teget"),
                     ((yol(yy[0]), pf, yol(yy[-1])), None), ((ust_pr, pf, alt_pr), None)]
    except RuntimeError as h:
        print(f"  uc yuzu bolunemedi ({str(h)[:70]})")
        denemeler = [((ust_pr, pf, alt_pr), None)]
    # kesit sirasi ve teget kosul geometriye gore tutuyor ya da tutmuyor: sirayla denenir
    for kesitler, kosul in denemeler:
        li = feat.loftFeatures.createInput(YENI)
        for k in kesitler:
            li.loftSections.add(k)
        li.isSolid = True
        try:
            if kosul:
                for k in (li.loftSections.item(0), li.loftSections.item(2)):
                    k.setTangentEndCondition(VI.createByReal(1.0))
            kap = feat.loftFeatures.add(li)
            kap.name = "kanat_uc_kapak"
            print(f"  uc kapagi: {kosul or 'serbest'}")
            kap.bodies.item(0).name = "kanat_ucu"
            return kap
        except RuntimeError as h:
            print(f"  uc kapagi ({kosul or 'serbest'}) olmadi: {str(h)[:60]}")


def kanat_iki_cizgi(K):
    """Profil eskizleri (uc, kok gecisi, merkez; firar kenari eskizde kesik) + iki referans (hucum ve firar) -> loft.
    Uc supurmesi varsa uc profili supurme yoluna dik acili duzlemde (kanat_uc_kok_acili_duzlem): loft orada biter,
    supurme ayni kesitten devam eder. Sonra ayna."""
    U = K.get("uc")
    if U:
        sk_y = root.sketches.add(root.xYConstructionPlane)
        sk_y.name = "kanat_uc_yol_kilavuz"
        yol = sk_y.sketchCurves.sketchFittedSplines.add(nokta_listesi(sk_y, U["yol"]))
        ray = sk_y.sketchCurves.sketchFittedSplines.add(nokta_listesi(sk_y, U["ray"]))
    prf = []
    adlar = ("kanat_uc_profili", "kanat_merkez_profili") if len(K["x"]) == 2 else         ("kanat_uc_profili", "kanat_kok_gecis_profili", "kanat_merkez_profili")
    for i, (x, nok, ad) in enumerate(zip(K["x"], K["kesitler"], adlar)):
        if i == 0 and U and K.get("uc_egik"):
            pi = root.constructionPlanes.createInput()
            pi.setByDistanceOnPath(yol, VI.createByReal(0.0))
            d = root.constructionPlanes.add(pi)
            d.name = "kanat_uc_kok_acili_duzlem"
        else:
            d = duzlem(root.yZConstructionPlane, 0, x, ad + "_duzlemi")
        sk = root.sketches.add(d)
        sk.name = ad
        kesik_profil(sk, nok)
        prf.append(en_buyuk_profil(sk))
    sk = root.sketches.add(root.xYConstructionPlane)
    sk.name = "kanat_referanslar"
    lf = loft("kanat_loft", prf, [acik_spline(sk, K["referans"][a]) for a in ("hucum", "firar")])
    b = lf.bodies.item(0)
    b.name = "kanat_sag"
    if U:
        kanat_uc_supurme(prf[0], b, yol, ray)
    ayna(b, "kanat").bodies.item(0).name = "kanat_sol"


def kanat_uc_supurme(profil, govde, yol, ray):
    """Uc profili firar dogrusu (yol) boyunca, hucum kenari kilavuzuyla olcekli supurme; kesitler yola dik (acili)
    duzlemlerde, son acili duzlem (kanat_uc_acili_duzlem) hucum kilavuzunun ucundan gecer. Kanada birlesir."""
    pi = root.constructionPlanes.createInput()
    pi.setByDistanceOnPath(yol, VI.createByReal(1.0))
    d = root.constructionPlanes.add(pi)
    d.name = "kanat_uc_acili_duzlem"
    si = feat.sweepFeatures.createInput(profil, feat.createPath(yol, False), adsk.fusion.FeatureOperations.JoinFeatureOperation)
    si.guideRail = feat.createPath(ray, False)
    si.profileScaling = adsk.fusion.SweepProfileScalingOptions.SweepProfileScaleOption
    si.participantBodies = [govde]
    feat.sweepFeatures.add(si).name = "kanat_uc_supurme"

def teget_spline(sk, noktalar, acilar, uzunluklar, model, kalkis=None, kalkis_egim=None, kapali=False):
    """Fitted spline (az nokta) + her noktada teget tutamagi. model(a, b, dy) -> 3B model noktasi (mm); acilar eskiz
    duzlemindeki (a, b) egrisinin yonu, uzunluklar tutamak yari boyu (mm). kalkis / kalkis_egim: fit noktalarinin
    eskiz duzleminden yuksekligi ve dy/da (winglet kivrimi: 3B spline, tutamak da egimli)."""
    import math
    n = len(noktalar)
    kalkis, kalkis_egim = kalkis or [0.0] * n, kalkis_egim or [0.0] * n
    s = sk.sketchCurves.sketchFittedSplines.add(
        nokta_listesi(sk, [model(a, b, dy) for (a, b), dy in zip(noktalar, kalkis)]))
    if kapali:
        s.isClosed = True
    for i, ((a, b), t, Lh) in enumerate(zip(noktalar, acilar, uzunluklar)):
        fp = s.fitPoints.item(i)
        h = s.activateTangentHandle(fp)
        da = Lh * math.cos(t)
        hedef = sk.modelToSketchSpace(P(model(a + da, b + Lh * math.sin(t), kalkis[i] + kalkis_egim[i] * da)))
        f = fp.geometry
        uc = h.endSketchPoint
        if (uc.geometry.x - f.x) * (hedef.x - f.x) + (uc.geometry.y - f.y) * (hedef.y - f.y) < 0:
            uc = h.startSketchPoint
        e = uc.geometry
        uc.move(adsk.core.Vector3D.create(hedef.x - e.x, hedef.y - e.y, hedef.z - e.z))
    return s


def kanat_teget(K):
    """Paralel profiller (kok .. winglet) + hucum referansi (kok egrisi + dogru + uc egrisi, az nokta + teget
    tutamaklari) + firar referansi -> tek loft; ayna. Hucum noktalari bagli: referansin fit noktasi olan istasyonlarda
    profilin hucum noktasi referans eskizine izdusurulup referans noktasi ona cakistirilir (profil oynatilinca referans
    da gelir); diger istasyonlarda referansin profil duzlemini deldigi nokta profil eskizine alinip profilin hucum
    noktasi ona cakistirilir (referans oynatilinca profil hucumu da gelir)."""
    Hc = K["hucum"]
    y0 = Hc["y"]
    i_le = K.get("i_le")
    ref_x = [n[0] for n in Hc["kok"]["noktalar"] + Hc["uc"]["noktalar"]]
    bagli = lambda x: any(abs(x - r) < 0.01 for r in ref_x)
    prf, spl, sks = {}, {}, {}

    def profil(x, nok):
        sk = root.sketches.add(duzlem(root.yZConstructionPlane, 0, x, f"kanat_x{abs(x):.0f}"))
        sk.name = f"kanat_profil_x{abs(x):.0f}"
        spl[x] = kesik_profil(sk, nok)
        prf[x] = en_buyuk_profil(sk)
        sks[x] = sk

    for x, nok in zip(K["x"], K["kesitler"]):            # once referans noktasi olan istasyonlar
        if i_le is None or bagli(x):
            profil(x, nok)
    sk = root.sketches.add(duzlem(root.xZConstructionPlane, 1, y0, "kanat_hucum_duzlemi"))
    sk.name = "kanat_hucum_referansi"
    model = lambda a, b, dy=0.0: (a, y0 + dy, b)
    kok = teget_spline(sk, Hc["kok"]["noktalar"], Hc["kok"]["aci"], Hc["kok"]["uzunluk"], model)
    uc = teget_spline(sk, Hc["uc"]["noktalar"], Hc["uc"]["aci"], Hc["uc"]["uzunluk"], model,
                      Hc["uc"].get("kalkis"), Hc["uc"].get("kalkis_egim"))
    hat = sk.sketchCurves.sketchLines.addByTwoPoints(kok.endSketchPoint, uc.startSketchPoint)
    if K.get("g2"):
        for c in (kok, uc):
            try:
                sk.geometricConstraints.addSmooth(c, hat)
            except Exception as e:
                print("G2 kisiti olmadi:", str(e)[:80])
    if i_le is not None:
        fps = [kok.fitPoints.item(k) for k in range(kok.fitPoints.count)] +               [uc.fitPoints.item(k) for k in range(uc.fitPoints.count)]
        for fp in fps:
            x = fp.worldGeometry.x / MM
            hedef = [v for v in spl if abs(v - x) < 0.01]
            if hedef:
                q = sk.include(spl[hedef[0]].fitPoints.item(i_le)).item(0)   # 3B dahil et (winglet kalkisi korunur)
                sk.geometricConstraints.addCoincident(fp, q)
        ref_egriler = [kok, hat, uc]
        for x, nok in zip(K["x"], K["kesitler"]):        # referansla kesisen ara istasyonlar
            if not bagli(x):
                profil(x, nok)
                ps = sks[x]
                oc = adsk.core.ObjectCollection.create()
                for c in ref_egriler:
                    oc.add(c)
                kes = ps.intersectWithSketchPlane([c for c in ref_egriler])
                le = spl[x].fitPoints.item(i_le).geometry
                nok_ = min([e for e in kes if e.objectType.endswith("SketchPoint")],
                           key=lambda e: e.geometry.distanceTo(le))
                ps.geometricConstraints.addCoincident(spl[x].fitPoints.item(i_le), nok_)
    prf = [en_buyuk_profil(sks[x]) for x in K["x"]]    # baglar kurulduktan sonra (profil nesneleri yenilenir)
    hucum = feat.createPath(kok, True)
    sk = root.sketches.add(root.xYConstructionPlane)
    sk.name = "kanat_firar_referansi"
    firar = acik_spline(sk, K["firar"])
    lf = kanat_loft_kur(K, prf, hucum, firar)
    b = lf.bodies.item(0)
    b.name = "kanat_sag"
    ayna(b, "kanat").bodies.item(0).name = "kanat_sol"


def kanat_loft_kur(K, prf, hucum, firar, ad="kanat_loft"):
    """Loft; uc profilinde (son kesit) istege bagli yon uc kosulu: yuzey uc profiline aciklik yonunde (dik) ve
    'uc_egim_agirlik' agirligiyla gelir (ara profil olmadan kalinligi uca dogru tutar)."""
    li = feat.loftFeatures.createInput(YENI)
    for k in prf:
        li.loftSections.add(k)
    li.centerLineOrRails.addRail(hucum)
    li.centerLineOrRails.addRail(firar)
    li.isSolid = True
    w = K.get("uc_egim_agirlik")
    if w:
        li.loftSections.item(li.loftSections.count - 1).setDirectionEndCondition(VI.createByString("0 deg"),
                                                                                 VI.createByReal(w))
    lf = feat.loftFeatures.add(li)
    lf.name = ad
    return lf


def kanat():
    K = V["kanat"]
    if K.get("kurgu") == "teget":
        return kanat_teget(K)
    if K.get("kurgu") == "iki_cizgi":
        return kanat_iki_cizgi(K)
    adlar = ("kanat_kapak_profili", "kanat_uc_profili", "kanat_kok_profili", "kanat_merkez_profili")
    prf = []
    for x, nok, ad in zip(K["x"], K["kesitler"], adlar):
        sk = root.sketches.add(duzlem(root.yZConstructionPlane, 0, x, ad + "_duzlemi"))
        sk.name = ad
        kesik_profil(sk, nok)
        prf.append(en_buyuk_profil(sk))
    sk = root.sketches.add(root.xYConstructionPlane)
    sk.name = "kanat_referanslar"
    upn = loft("kanat_uc_panel", prf[:2], [acik_spline(sk, K["uc_panel"][a]) for a in ("hucum", "firar", "ust", "alt")])
    panel = loft("kanat_panel", prf[1:3], [acik_spline(sk, K["panel"][a]) for a in ("hucum", "firar")])
    kok = loft("kanat_kok", prf[2:], [acik_spline(sk, K["kok"][a]) for a in ("hucum", "firar", "ust", "alt")])
    b = panel.bodies.item(0)
    b.name = "kanat_sag"
    ayri = []
    for ad, lf in (("kanat_kok", kok), ("kanat_uc_panel", upn)):
        kb = lf.bodies.item(0)
        try:
            oc = adsk.core.ObjectCollection.create()
            oc.add(kb)
            ci = feat.combineFeatures.createInput(b, oc)
            ci.operation = adsk.fusion.FeatureOperations.JoinFeatureOperation
            feat.combineFeatures.add(ci).name = ad + "_birlesim"
        except RuntimeError as h:
            print(f"  {ad} kanatla birlestirilemedi ({str(h)[:60]}); ayri govde")
            kb.name = ad
            ayri.append(kb)
    kap = uc_kapagi(K["uc_kapak"], ayri[-1] if ayri and ayri[-1].name == "kanat_uc_panel" else b)
    ayna(b, "kanat").bodies.item(0).name = "kanat_sol"
    for kb in ayri:
        ayna(kb, kb.name).bodies.item(0).name = kb.name + "_sol"
    if kap:
        oc = adsk.core.ObjectCollection.create()
        oc.add(kap)
        m = feat.mirrorFeatures.add(feat.mirrorFeatures.createInput(oc, root.yZConstructionPlane))
        m.name = "kanat_ucu_ayna"
        for bb in m.bodies:
            if bb.boundingBox.minPoint.x > 0:
                bb.name = "kanat_ucu_sol"


def ust_dengeleyici():
    U = V["ust_dengeleyici"]
    prf = []
    for y, nok, ad in zip(U["y"], U["kesitler"], ("ust_deng_kok", "ust_deng_tepe")):
        sk = root.sketches.add(duzlem(root.xZConstructionPlane, 1, y, ad + "_duzlemi"))
        sk.name = ad
        kesik_profil(sk, nok)
        prf.append(en_buyuk_profil(sk))
    sk = root.sketches.add(root.xYConstructionPlane)
    sk.name = "ust_deng_kilavuzlar"
    lf = loft("ust_deng_loft", prf, [acik_spline(sk, U["kilavuzlar"][a]) for a in ("hucum", "firar", "ust", "alt")])
    lf.bodies.item(0).name = "ust_dengeleyici"


def alt_omurga(A):
    """Omurga: kesit profilleri (alt yuvarlak, yukari genisleyen) + burun noktasi; kilavuz yan gorunus alt cizgisi."""
    prf = []
    for i, k in enumerate(A["kesitler"]):
        sk = root.sketches.add(duzlem(root.xYConstructionPlane, 2, k["z"], f"alt_deng_z{k['z']:.0f}"))
        sk.name = f"alt_deng_kesit_{i + 1}"
        kesik_profil(sk, k["noktalar"])
        prf.append(en_buyuk_profil(sk))
    b = A["burun"]
    sk = root.sketches.add(duzlem(root.xYConstructionPlane, 2, b[2], "alt_deng_burun_duzlemi"))
    sk.name = "alt_deng_burun"
    prf.append(sk.sketchPoints.add(sk.modelToSketchSpace(P(b))))
    sk = root.sketches.add(root.yZConstructionPlane)
    sk.name = "alt_deng_yan_referans"
    raylar = [acik_spline(sk, A["ray"])]
    if A.get("omuz"):
        su = root.sketches.add(root.xZConstructionPlane)
        su.name = "alt_deng_alt_referans"
        raylar += [acik_spline(su, A["omuz"][a]) for a in ("sag", "sol")]
    lf = loft("alt_deng_loft", prf, raylar)
    lf.bodies.item(0).name = "alt_dengeleyici"
    return lf


def alt_dengeleyici():
    A = V["alt_dengeleyici"]
    if A.get("kurgu") == "omurga":
        return alt_omurga(A)
    sk = root.sketches.add(root.yZConstructionPlane)
    sk.name = "alt_deng_dis_hat"
    d = A["dis_hat"]
    L = sk.sketchCurves.sketchLines
    if A.get("dort_nokta"):
        # duz alt kenar (dogru) + 2 kose 2 ara noktali spline, kose 1'de alt kenara teget
        D = A["dort_nokta"]
        d = [D["alt_kose"]] + D["noktalar"]
        s = sk.sketchCurves.sketchFittedSplines.add(nokta_listesi(sk, D["noktalar"]))
        l0 = L.addByTwoPoints(sk.modelToSketchSpace(P(D["alt_kose"])), s.startSketchPoint)
        if D.get("aci"):
            # her fit noktasinda teget tutamagi: yon (yan gorunuste z-y acisi) ve uzunluk (agirlik)
            import math
            for i, (a, Lh) in enumerate(zip(D["aci"], D["uzunluk"])):
                fp = s.fitPoints.item(i)
                h = s.activateTangentHandle(fp)
                n = D["noktalar"][i]
                hedef = sk.modelToSketchSpace(P((0.0, n[1] + Lh * math.sin(a), n[2] + Lh * math.cos(a))))
                f = fp.geometry
                uc = h.endSketchPoint
                if (uc.geometry.x - f.x) * (hedef.x - f.x) + (uc.geometry.y - f.y) * (hedef.y - f.y) < 0:
                    uc = h.startSketchPoint
                e = uc.geometry
                uc.move(adsk.core.Vector3D.create(hedef.x - e.x, hedef.y - e.y, 0))
        else:
            sk.geometricConstraints.addTangent(l0, s)
    else:
        s = sk.sketchCurves.sketchFittedSplines.add(nokta_listesi(sk, d[1:]))
        l0 = L.addByTwoPoints(sk.modelToSketchSpace(P(d[0])), s.startSketchPoint)
    l1 = L.addByTwoPoints(s.endSketchPoint, sk.modelToSketchSpace(P((0, A["y_ic"], d[-1][2]))))
    z_f = A.get("z_firar", 0.0)                       # firar z (kuyruk_kaydir)
    l2 = L.addByTwoPoints(l1.endSketchPoint, sk.modelToSketchSpace(P((0, A["y_ic"], z_f))))
    L.addByTwoPoints(l2.endSketchPoint, l0.startSketchPoint)
    ei = feat.extrudeFeatures.createInput(en_buyuk_profil(sk), YENI)
    ei.setSymmetricExtent(VI.createByString("alt_kalinlik"), True)
    e = feat.extrudeFeatures.add(ei)
    e.name = "alt_dengeleyici"
    b = e.bodies.item(0)
    b.name = "alt_dengeleyici"
    if A.get("yuvarlama"):
        # dis hat kenarlari (alt kenar + hucum egrisi, iki yan yuzde) yuvarlanir; firar, ust ve on (govde ici) kenarlar kalir
        y_ic, z_on = A["y_ic"] * MM, d[-1][2] * MM
        kenarlar = adsk.core.ObjectCollection.create()
        for k in b.edges:
            p, q = k.startVertex.geometry, k.endVertex.geometry
            if abs(abs(p.x) - abs(q.x)) > 1e-6 or abs(p.x) < 1e-6:
                continue                                              # yan duzlemde degil (kalinlik yonunde)
            if (abs(p.z - z_f * MM) < 1e-4 and abs(q.z - z_f * MM) < 1e-4) or (abs(p.y - y_ic) < 1e-4 and abs(q.y - y_ic) < 1e-4) or \
                    (abs(p.z - z_on) < 1e-4 and abs(q.z - z_on) < 1e-4):
                continue                                              # firar, ust, on cizgisi
            kenarlar.add(k)
        fi = feat.filletFeatures.createInput()
        fi.addConstantRadiusEdgeSet(kenarlar, VI.createByString("alt_yuvarlama"), True)
        feat.filletFeatures.add(fi).name = "alt_deng_yuvarlama"


def birlesim():
    """Tum gorunur govdeler tek katiya birlestirilir (yalniz birlestirme; filletler fillet_adim.py ile tek tek, Fusion'i
    yormadan)."""
    govdeler = [b for b in root.bRepBodies if b.isVisible]
    hedef = root.bRepBodies.itemByName("govde")
    araclar = adsk.core.ObjectCollection.create()
    for b in govdeler:
        if b != hedef:
            araclar.add(b)
    ci = feat.combineFeatures.createInput(hedef, araclar)
    ci.operation = adsk.fusion.FeatureOperations.JoinFeatureOperation
    ci.isKeepToolBodies = False
    feat.combineFeatures.add(ci).name = "parcalari_birlestir"


ASAMALAR = (("1 Govde", govde), ("2 Motor yuvasi", motor), ("3 Kanat", kanat),
            ("4 Ust dengeleyici", ust_dengeleyici), ("5 Alt dengeleyici", alt_dengeleyici),
            ("6 Birlesim", birlesim))
for ad, fn in ASAMALAR:
    if not ASAMA_SEC:
        asama(ad, fn)
    elif ad in ASAMA_SEC:
        # eski grup silinmez: bastirilir, adi "... (eski)" olur; yenisi zaman cizelgesi sonuna kurulur (basarisizsa
        # eklenenler geri alinir, eski grup geri acilir)
        tl.moveToEnd()
        eski = None
        for k in range(tl.timelineGroups.count):
            g = tl.timelineGroups.item(k)
            if g.name == ad:
                eski = g
                for j in range(g.count):
                    g.item(j).isSuppressed = True
                g.name = ad + " (eski)"
                break
        if asama(ad, fn) is False and eski:
            for j in range(eski.count):
                eski.item(j).isSuppressed = False
            eski.name = ad
        elif eski:
            # basarili: bastirilmis eski grup timeline'da pasif kalmasin (kullanici istegi); ozellik adlarindaki " (1)" eki
            # ve acik kalan gruplar toparlanir
            ogeler = [eski.item(j) for j in range(eski.count)]
            try:
                eski.deleteMe(False)
            except Exception:
                pass
            for o in reversed(ogeler):
                o.entity.deleteMe()
            for k in range(tl.count):
                e = tl.item(k).entity
                if e and hasattr(e, "name") and e.name.endswith(" (1)"):
                    e.name = e.name[:-4]
            for k in range(tl.timelineGroups.count):
                tl.timelineGroups.item(k).isCollapsed = True
            tl.moveToEnd()
if not ASAMA_SEC:
    root.isSketchFolderLightBulbOn = False
    root.isConstructionFolderLightBulbOn = False
for b in root.bRepBodies:
    bb = b.boundingBox
    print(f"kati {b.name:16s} hacim={b.volume:7.1f} cm3 x {bb.minPoint.x * 10:6.1f}..{bb.maxPoint.x * 10:6.1f} "
          f"z {bb.minPoint.z * 10:6.1f}..{bb.maxPoint.z * 10:6.1f}")
if not ASAMA_SEC:
    app.activeViewport.goHome()
    app.activeViewport.fit()
