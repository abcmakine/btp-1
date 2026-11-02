"""Birlesik govdede kenarlari siniflandirir ve istenirse TEK bir fillet uygular (Fusion'i yormamak icin her cagrida tek
islem). Yuzun hangi parcadan geldigi ozelliklerin 'faces' listesinden bulunur. Girdi: 03_cikti/temiz/fillet_adim.json
{"uygula": null | {"grup": "birlesim:kanat-govde", "r": 6.0}}. Cikti: gruplar ve kenar sayilari."""
import json, math, os
GIRDI = r"C:\Users\celeb\Desktop\btp1\03_cikti\temiz\fillet_adim.json"
A = json.load(open(GIRDI)) if os.path.exists(GIRDI) else {}
d = [app.documents.item(i) for i in range(app.documents.count) if app.documents.item(i).name.startswith("peregrini 2")]
if not d:
    print("DURDU: peregrini 2 acik degil")
else:
    des = adsk.fusion.Design.cast(d[0].products.itemByProductType("DesignProductType")); root = des.rootComponent
    F = root.features
    parca = {"govde_loft": "govde", "burun_kesimi": "govde", "motor_yuvasi": "motor", "kanat_loft": "kanat",
             "kanat_ayna": "kanat", "ust_deng_loft": "ust_deng", "alt_dengeleyici": "alt_deng", "alt_deng_yuvarlama": "alt_deng"}
    sahip = {}
    kol = [F.loftFeatures, F.extrudeFeatures, F.mirrorFeatures, F.filletFeatures]   # gruplarin icindekiler dahil
    for c in kol:
        for k in range(c.count):
            e = c.item(k)
            ad = parca.get(e.name, "fillet" if e.name.startswith("yuvarlama") else None)
            if ad is None:
                continue
            try:
                for f in e.faces:
                    sahip[f.tempId] = ad
            except Exception:
                pass
    b = root.bRepBodies.itemByName("govde")
    esik = 8.0
    ICERDE = adsk.fusion.PointContainment.PointInsidePointContainment
    gruplar = {}
    for e in b.edges:
        if e.faces.count != 2:
            continue
        f1, f2 = e.faces.item(0), e.faces.item(1)
        if "fillet" in (sahip.get(f1.tempId), sahip.get(f2.tempId)):
            continue
        p = e.pointOnEdge
        ok1, n1 = f1.evaluator.getNormalAtPoint(p); ok2, n2 = f2.evaluator.getNormalAtPoint(p)
        if not (ok1 and ok2):
            continue
        if f1.isParamReversed: n1.scaleBy(-1)                # disa bakan normal
        if f2.isParamReversed: n2.scaleBy(-1)
        aci = math.degrees(math.acos(max(-1.0, min(1.0, n1.dotProduct(n2)))))
        if aci < esik:
            continue                                         # teget gecis
        icbukey = False                                      # bir yuzun disa normali yonunde diger parcanin malzemesi varsa icbukey
        for n in (n1, n2):
            v = n.copy(); v.normalize(); v.scaleBy(0.03)     # 0.3 mm
            q = p.copy(); q.translateBy(v)
            if b.pointContainment(q) == ICERDE:
                icbukey = True
        x, y, z = p.x * 10, p.y * 10, p.z * 10
        w = min(f.area / max([x_.length for x_ in f.edges] or [1.0]) for f in (f1, f2)) * 10   # dar yuz genisligi, mm
        if icbukey and (w < 1.5 or aci > 150 or z > 440):
            icbukey = False                                  # ince yuz / burun: icbukeylik testi guvenilmez, dis kenar say
        if icbukey:
            if abs(x) > 15:
                key = "birlesim:kanat-govde"
            elif z < 3 and abs(y) < 25:
                key = "birlesim:motor-govde"
            elif y > 0:
                key = "birlesim:ust_deng-govde"
            else:
                key = "birlesim:alt_deng-govde"
        else:
            yer = ("kanat_ucu" if abs(x) > 380 else "kanat" if abs(x) > 15 else "motor" if z < 0 else
                   "burun" if z > 440 else "ust_deng" if y > 15 else "alt_deng" if y < -20 else "govde")
            key = f"kenar:{yer}:{'ince' if w < 1.5 else 'kalin'}"
        gruplar.setdefault(key, []).append((e, aci))
    U = A.get("uygula")
    if U and U.get("duzlem"):
        # bir duzlem uzerindeki (uc yuzu, tepe yuzu) tum kenarlar: eksen x/y/z, deger mm (|deger| icin 'mutlak')
        D = U["duzlem"]; ix = "xyz".index(D["eksen"])
        def uzerinde(pt):
            v = pt.asArray()[ix] * 10
            return abs((abs(v) if D.get("mutlak") else v) - D["deger"]) < D.get("tol", 0.05)
        gruplar["duzlem"] = [(e, 90.0) for e in b.edges
                             if uzerinde(e.startVertex.geometry) and uzerinde(e.endVertex.geometry) and uzerinde(e.pointOnEdge)]
        if D.get("min_mm"):
            gruplar["duzlem"] = [(e, a_) for e, a_ in gruplar["duzlem"] if e.length * 10 >= D["min_mm"]]
        if D.get("tek") or U.get("tek"):
            gruplar["duzlem"] = gruplar["duzlem"][:1]
        U["grup"] = "duzlem"
    if U:
        def secim(g_, f):
            return [(e, a) for e, a in gruplar.get(g_, [])
                    if f.get("min_mm", 0) <= e.length * 10 <= f.get("max_mm", 1e9)
                    and f.get("min_aci", 0) <= a <= f.get("max_aci", 181)
                    and (f.get("y_max") is None or e.pointOnEdge.y * 10 <= f["y_max"])
                    and (f.get("y_min") is None or e.pointOnEdge.y * 10 >= f["y_min"])
                    and (f.get("z_min") is None or e.pointOnEdge.z * 10 >= f["z_min"])
                    and (f.get("z_max") is None or e.pointOnEdge.z * 10 <= f["z_max"])]
        kenarlar = secim(U["grup"], U) + [k for g_ in U.get("ek_gruplar", []) for k in secim(g_, U)]
        for f in U.get("dahil", []):                         # gruba ozel filtreli ek secimler
            kenarlar += secim(f["grup"], f)
        oc = adsk.core.ObjectCollection.create()
        for e, _ in kenarlar:
            oc.add(e)
        fi = F.filletFeatures.createInput()
        if U.get("zincir"):
            # birbirine bagli kenarlar zincir(ler) halinde (her bagli grup ayri, sirali); degisken yaricap zincir boyunca
            kal = [e for e, _ in kenarlar]
            rmp = U.get("rampa", 0.08)
            ucr = adsk.core.ValueInput.createByReal(U["uc_r"] * 0.1); rr = adsk.core.ValueInput.createByReal(U["r"] * 0.1)
            while kal:
                uc_say = {}
                for e in kal:
                    for v_ in (e.startVertex, e.endVertex):
                        uc_say[v_.tempId] = uc_say.get(v_.tempId, 0) + 1
                acik = [e for e in kal if uc_say[e.startVertex.tempId] == 1 or uc_say[e.endVertex.tempId] == 1]
                if acik:
                    bas = acik[0]
                    v = bas.endVertex if uc_say[bas.startVertex.tempId] == 1 else bas.startVertex
                else:                                        # kapali halka: en kisa kenardan (firar yayi) basla
                    bas = min(kal, key=lambda e: e.length)
                    v = bas.endVertex
                sira = [bas]; kal.remove(bas)
                while True:
                    nx = [e for e in kal if v.tempId in (e.startVertex.tempId, e.endVertex.tempId)]
                    if not nx:
                        break
                    nx = nx[0]; sira.append(nx); kal.remove(nx)
                    v = nx.endVertex if nx.startVertex.tempId == v.tempId else nx.startVertex
                zc = adsk.core.ObjectCollection.create()
                for e in sira:
                    zc.add(e)
                fi.addVariableRadiusEdgeSet(zc, ucr, ucr, [adsk.core.ValueInput.createByReal(rmp),
                                                          adsk.core.ValueInput.createByReal(1 - rmp)], [rr, rr])
        elif U.get("uc_r") is not None:
            # degisken yaricap: kenar uclarinda (ince firar yuzune kavustugu yer) uc_r, rampa sonrasi r
            for e, _ in kenarlar:
                tek = adsk.core.ObjectCollection.create(); tek.add(e)
                rmp = U.get("rampa", 0.08)
                ucr = adsk.core.ValueInput.createByReal(U["uc_r"] * 0.1)
                rr = adsk.core.ValueInput.createByReal(U["r"] * 0.1)
                fi.addVariableRadiusEdgeSet(tek, ucr, ucr, [adsk.core.ValueInput.createByReal(rmp), adsk.core.ValueInput.createByReal(1 - rmp)], [rr, rr])
        else:
            fi.addConstantRadiusEdgeSet(oc, adsk.core.ValueInput.createByReal(U["r"] * 0.1), True)
        try:
            f = F.filletFeatures.add(fi)
            f.name = "yuvarlama_" + U["grup"].replace(":", "_").replace("-", "_") + f"_r{U['r']:g}" + ("_uzun" if U.get("min_mm") else "") + ("_kisa" if U.get("max_mm") else "")
            if f.healthState != adsk.fusion.FeatureHealthStates.HealthyFeatureHealthState:
                msg = f.errorOrWarningMessage[:120]
                f.deleteMe()
                print("OLMADI (hesaplanamadi, geri alindi)", U, msg)
            else:
                print("UYGULANDI", U, len(kenarlar), "kenar")
        except Exception as ex:
            print("OLMADI", U, str(ex)[:120])
    else:
        for k, v in sorted(gruplar.items()):
            print(k, [(round(e.length*10), [round(c*10) for c in e.pointOnEdge.asArray()], round(a)) for e, a in v]) if A.get("ayrinti") else None
            print(k, len(v), "kenar, aci", round(min(a for _, a in v)), "-", round(max(a for _, a in v)),
                  "uzunluk", round(sum(e.length for e, _ in v) * 10), "mm")
