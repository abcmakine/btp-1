"""Uc kapagi (kanat ucu / kuyruk tepesi), adim adim. Girdi 03_cikti/temiz/uc_kapak.json:
 {"adim": "bol" | "kapak", "uc": "kanat_sag" | "kanat_sol" | "ust_deng", "istasyon": 10}
 bol   : uc yuzunun en buyuk komsu yuzunu, hucum ve firar ortasindan gecen (kanatta aciklik yonunde, kuyrukta dusey)
         duzlemle boler -> uc yuzu kenari hucumda ikiye ayrilir.
 kapak : kiris boyunca istasyonlarda (uc duzlemine dik duzlemler) ust ve alt kenar noktalarindan gecen, disa tasan yarim
         daire profiller; ust/alt kenar ray; hucum ucunda nokta; firarda son kucuk yarim daire -> loft (birlestir)."""
import json, math
A = json.load(open(r"C:\Users\celeb\Desktop\btp1\03_cikti\temiz\uc_kapak.json"))
d = [app.documents.item(i) for i in range(app.documents.count) if app.documents.item(i).name.startswith("peregrini 2")][0]
des = adsk.fusion.Design.cast(d.products.itemByProductType("DesignProductType")); root = des.rootComponent; F = root.features
b = root.bRepBodies.item(0)
MM = 0.1
UC = {"kanat_sag": ("x", -39.5, (-1, 0, 0)), "kanat_sol": ("x", 39.5, (1, 0, 0)), "ust_deng": ("y", 13.2382, (0, 1, 0))}
eks, deg, disa = UC[A["uc"]]
ix = "xyz".index(eks)
uc = [f for f in b.faces if f.geometry.surfaceType == adsk.core.SurfaceTypes.PlaneSurfaceType
      and abs(f.pointOnFace.asArray()[ix] - deg) < 0.005][0]
kenarlar = list(uc.edges)
P3 = lambda a: adsk.core.Point3D.create(*a)

def ornek(e, n=60):
    ev = e.geometry.evaluator; ok, p0, p1 = ev.getParameterExtents()
    ok, pts = ev.getPointsAtParameters([p0 + (p1 - p0) * k / (n - 1) for k in range(n)])
    return pts

tum = [p for e in kenarlar for p in ornek(e)]
hucum = max(tum, key=lambda p: p.z)
firar_kenar = min(kenarlar, key=lambda e: e.length)            # firar yayi
fo = firar_kenar.pointOnEdge
if A["adim"] == "bol":
    sk = root.sketches.add(root.xYConstructionPlane); sk.name = f"uc_kapak_bolme_{A['uc']}"
    q1 = sk.sketchPoints.add(sk.modelToSketchSpace(hucum)); q2 = sk.sketchPoints.add(sk.modelToSketchSpace(fo))
    ucuncu = P3([hucum.x + 5 * (1 - abs(disa[0])), hucum.y + 5 * (1 - abs(disa[1])), hucum.z]) if eks == "y" else \
             P3([hucum.x + 5, hucum.y, hucum.z])
    if eks == "y":
        ucuncu = P3([hucum.x, hucum.y - 5, hucum.z])              # kuyruk: dusey duzlem (x = sabit)
    q3 = sk.sketchPoints.add(sk.modelToSketchSpace(ucuncu))
    pi = root.constructionPlanes.createInput(); pi.setByThreePoints(q1, q2, q3)
    pl = root.constructionPlanes.add(pi); pl.name = f"uc_kapak_bolme_duzlemi_{A['uc']}"
    kom = sorted({g.tempId: g for e in kenarlar for g in e.faces if g != uc}.values(), key=lambda g: -g.area)
    oc = adsk.core.ObjectCollection.create(); oc.add(kom[0])
    sf = F.splitFaceFeatures.add(F.splitFaceFeatures.createInput(oc, pl, True))
    sf.name = f"uc_kapak_bol_{A['uc']}"
    print("bol saglik", sf.healthState, "uc kenarlari", sorted(round(e.length * 10, 2) for e in uc.edges) if uc.isValid else "?")
if A["adim"] == "kapak":
    # ust ve alt kenar zincirleri (firar yayi haric): kenar ortasinin hucum-firar kiris cizgisine gore yani
    yan_ekseni = [0, 1, 0] if eks == "x" else [1, 0, 0]
    def yan(e):
        p = e.pointOnEdge
        t = (p.z - fo.z) / (hucum.z - fo.z) if abs(hucum.z - fo.z) > 1e-9 else 0
        ref = [fo.asArray()[i] + t * (hucum.asArray()[i] - fo.asArray()[i]) for i in range(3)]
        return sum((p.asArray()[i] - ref[i]) * yan_ekseni[i] for i in range(3))
    govde_k = [e for e in kenarlar if e != firar_kenar]
    ust_k = [e for e in govde_k if yan(e) > 0]
    alt_k = [e for e in govde_k if yan(e) <= 0]
    uzun = govde_k
    def zincir(es):
        oc = adsk.core.ObjectCollection.create()
        for e in es:
            oc.add(e)
        return F.createPath(oc, False)
    raylar = [zincir(ust_k), zincir(alt_k)]
    print("kenar gruplari ust", [round(e.length * 10, 2) for e in ust_k], "alt", [round(e.length * 10, 2) for e in alt_k])
    zle, zte = hucum.z, fo.z
    n = A.get("istasyon", 10)
    pay = A.get("firar_pay", 0.015)                               # cm: firarda son istasyon payi
    zs = [zle - (zle - zte - pay) * (1 - math.cos(math.pi * (k / n))) / 2 for k in range(1, n + 1)]
    if A.get("hucum_sik"):                                        # hucum ucuna ek istasyonlar
        fr = A.get("hucum_oranlar", [0.15, 0.35, 0.6])
        zs = sorted(set([round(zle - (zle - zs[0]) * f, 6) for f in fr] + zs), reverse=True)
    yeni = []
    prf = []
    try:
        # hucum ucu: nokta
        pi = root.constructionPlanes.createInput(); pi.setByOffset(root.xYConstructionPlane, adsk.core.ValueInput.createByReal(zle))
        pl = root.constructionPlanes.add(pi); yeni.append(pl)
        sk = root.sketches.add(pl); yeni.append(sk)
        prf.append(sk.sketchPoints.add(sk.modelToSketchSpace(hucum)))
        for z in zs:
            pi = root.constructionPlanes.createInput(); pi.setByOffset(root.xYConstructionPlane, adsk.core.ValueInput.createByReal(z))
            pl = root.constructionPlanes.add(pi); yeni.append(pl)
            sk = root.sketches.add(pl); yeni.append(sk)
            kes = sk.intersectWithSketchPlane(uzun)
            nk = [e for e in kes if e.objectType.endswith("SketchPoint")]
            if len(nk) < 2:
                raise RuntimeError(f"z {z*10:.2f}: kesisim noktasi {len(nk)}")
            pu, pa = nk[0], nk[1]
            gu, ga = pu.worldGeometry, pa.worldGeometry
            r = gu.distanceTo(ga) / 2
            m = [(u + v) / 2 for u, v in zip(gu.asArray(), ga.asArray())]
            if A.get("yon") == "yuzey":
                # tasma yonu: kanat yuzeyinin uc kenarina dik, yuzeye teget, disa bakan yonu (iki noktanin ortalamasi)
                def dis_yon(g):
                    def uzak(k):
                        ok, prm = k.evaluator.getParameterAtPoint(g)
                        ok2, pp = k.evaluator.getPointAtParameter(prm)
                        return g.distanceTo(pp) if ok and ok2 else 1e9
                    e = min(uzun, key=uzak)
                    f = [x for x in e.faces if x != uc][0]
                    ok, n_ = f.evaluator.getNormalAtPoint(g)
                    if f.isParamReversed: n_.scaleBy(-1)
                    ok, prm = e.evaluator.getParameterAtPoint(g); ok, t_ = e.evaluator.getFirstDerivative(prm)
                    o = t_.crossProduct(n_); o.normalize()
                    if o.x * disa[0] + o.y * disa[1] + o.z * disa[2] < 0: o.scaleBy(-1)
                    return o
                o1, o2 = dis_yon(gu), dis_yon(ga)
                o = adsk.core.Vector3D.create(o1.x + o2.x, o1.y + o2.y, o1.z + o2.z)
                ch = gu.vectorTo(ga); ch.normalize()
                o = adsk.core.Vector3D.create(o.x - o.dotProduct(ch) * ch.x, o.y - o.dotProduct(ch) * ch.y, o.z - o.dotProduct(ch) * ch.z)
                o.normalize()
                tepe = P3([m[0] + o.x * r, m[1] + o.y * r, m[2] + o.z * r])
                yard = root.sketches.add(root.xYConstructionPlane); yeni.append(yard)
                q1 = yard.sketchPoints.add(yard.modelToSketchSpace(gu)); q2 = yard.sketchPoints.add(yard.modelToSketchSpace(ga))
                q3 = yard.sketchPoints.add(yard.modelToSketchSpace(tepe))
                pi = root.constructionPlanes.createInput(); pi.setByThreePoints(q1, q2, q3)
                pl2 = root.constructionPlanes.add(pi); yeni.append(pl2)
                sk2 = root.sketches.add(pl2); yeni.append(sk2)
                a1 = sk2.sketchPoints.add(sk2.modelToSketchSpace(gu)); a2 = sk2.sketchPoints.add(sk2.modelToSketchSpace(ga))
                if A.get("kesit") == "teget":
                    # ust noktada ust yuzeye, alt noktada alt yuzeye teget egri (tutamakli fitted spline, kesit duzleminde)
                    nrm = pl2.geometry.normal
                    def izdus(v):
                        w = adsk.core.Vector3D.create(v.x - v.dotProduct(nrm) * nrm.x, v.y - v.dotProduct(nrm) * nrm.y,
                                                      v.z - v.dotProduct(nrm) * nrm.z)
                        w.normalize(); return w
                    oc = adsk.core.ObjectCollection.create()
                    for q in (gu, tepe, ga):
                        pq = sk2.modelToSketchSpace(q); pq.z = 0.0; oc.add(pq)
                    sp_ = sk2.sketchCurves.sketchFittedSplines.add(oc)
                    for idx, (g_, o_) in enumerate(((gu, izdus(o1)), (ga, izdus(o2)))):
                        fp = sp_.fitPoints.item(0 if idx == 0 else 2)
                        h = sp_.activateTangentHandle(fp)
                        Lh = r * A.get("tutamak", 0.55)
                        hedef = sk2.modelToSketchSpace(P3([g_.x + o_.x * Lh, g_.y + o_.y * Lh, g_.z + o_.z * Lh]))
                        f0 = fp.geometry; uc_ = h.endSketchPoint
                        if (uc_.geometry.x - f0.x) * (hedef.x - f0.x) + (uc_.geometry.y - f0.y) * (hedef.y - f0.y) < 0:
                            uc_ = h.startSketchPoint
                        e0 = uc_.geometry
                        uc_.move(adsk.core.Vector3D.create(hedef.x - e0.x, hedef.y - e0.y, 0))
                    sk2.sketchCurves.sketchLines.addByTwoPoints(sp_.endSketchPoint, sp_.startSketchPoint)
                else:
                    sk2.sketchCurves.sketchArcs.addByThreePoints(a1, sk2.modelToSketchSpace(tepe), a2)
                    sk2.sketchCurves.sketchLines.addByTwoPoints(a2, a1)
                prf.append(max(sk2.profiles, key=lambda p: p.areaProperties().area))
                continue
            tepe = P3([m[i] + disa[i] * r for i in range(3)])
            arc = sk.sketchCurves.sketchArcs.addByThreePoints(pu, sk.modelToSketchSpace(tepe), pa)
            sk.sketchCurves.sketchLines.addByTwoPoints(pa, pu)
            prf.append(max(sk.profiles, key=lambda p: p.areaProperties().area))
        li = F.loftFeatures.createInput(adsk.fusion.FeatureOperations.JoinFeatureOperation)
        for p in prf:
            li.loftSections.add(p)
        for r_ in raylar:
            li.centerLineOrRails.addRail(r_)
        li.isSolid = True
        if A.get("nokta_teget", True):
            li.loftSections.item(0).setPointTangentEndCondition(adsk.core.ValueInput.createByReal(A.get("nokta_agirlik", 1.0)))
        li.participantBodies = [b]
        lf = F.loftFeatures.add(li)
        if lf.healthState != adsk.fusion.FeatureHealthStates.HealthyFeatureHealthState:
            raise RuntimeError("loft sagliksiz: " + lf.errorOrWarningMessage[:100])
        lf.name = f"uc_kapak_{A['uc']}"
        for o in yeni:
            if o.objectType.endswith("ConstructionPlane"):
                o.isLightBulbOn = False
        print("KAPAK TAMAM", A["uc"], "istasyon", n, "govde hacim", round(b.volume, 2))
    except Exception as ex:
        print("KAPAK OLMADI", str(ex)[:160])
        for o in reversed(yeni):
            try:
                o.deleteMe()
            except Exception:
                pass
