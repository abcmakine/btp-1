"""Gecis plani v2 ile tam OML (tasarimci kurgusu): gecis_plani.py -> 03_cikti/oml/plan/gecis_plan.json

  1. govde (onden arkaya loft, burun egik kamera duzlemiyle kesik)  U  motor koku (arkadan one silindir)
     -> gecis fillet'i
  2. + kanat (sag)            -> kanat-govde fillet'i (STL: R10)
  3. + alt / ust dengeleyici  -> kok fillet'leri (STL: R16). Dengeleyiciler motor kokunun arka kapagini gecer:
                                 fillet seridi dar dengeleyici ucunda bitemiyor, genis kapak yuzunde bitebiliyor.
                                 Alt dengeleyici keskin plaka olarak eklenir, R3 dis hat yuvarlatmasi kok
                                 fillet'inden sonra (tasarimcinin detay adimi).
  4. arka uc z = Z_SON'da tek duzlemle kesilir, sag yari aynalanip dikilir.
Her asamanin STL'i 03_cikti/oml/gecis/ altina yazilir (ara gorsellestirme icin).
"""
import json
import os
import sys
import time

import cadquery as cq
import numpy as np

from govde_cad import GOVDE, X_SIM
from govde_tasarim import alt_dengeleyici, fillet_ile_birlestir, simetrik_tamamla, super_elips_r
from kesitler import montaj_parcasi
from montaj import KOK
from parametrik_model import Z_SON, govde, govde_kilavuzlari, kanat, ust_dengeleyici_p

PLAN = os.path.join(KOK, "03_cikti", "oml", "plan", "gecis_plan.json")
CIKTI = os.path.join(KOK, "03_cikti", "oml", "gecis")
Z_MOTOR_ARKA = -150.5      # gövde ucu (Z_SON) gerisinde, dengeleyici uclarinin (Z_SON - 6.5) onunde
Z_DENG_UC = Z_SON - 6.5
KONIK = 0.0                # motor koku yaricap artisi (mm / mm, one dogru). 0.025 denendi: koni gövdenin altindan
                           # z ~ -39'a kadar tasiyor, alt dengeleyici kenarlari koniyle sig acida kesisiyor
KANAT_IKI_ADIM = "--kanat-iki-adim" in sys.argv   # once firar kenari-gövde (R26), sonra akis yuzeyleri (R10)
R_GECIS = 0.0              # gövde-motor koku gecis fillet'i (0: yok). R10 sekli <= 0.4 mm degistiriyor ama ust
                           # dengeleyici kok fillet'ini motor koku kapagindaki kosede bozuyor


def motor_koku(plan, kil):
    """z = Z_SON'da R, one dogru KONIK ile buyuyen koni; gövdenin 1.5 mm icinde kaldigi ilk z'nin 8 mm otesinde biter."""
    m = plan["motor_koku"]
    R = lambda z: m["R"] + KONIK * (z - Z_SON)
    t = np.linspace(0, 2 * np.pi, 120)
    for z_on in np.arange(-120.0, 0.0, 1.0):
        p = tuple(float(kil[ad](z_on)) for ad in ("a", "b_ust", "b_alt", "yc", "n_ust", "n_alt"))
        x, y = (R(z_on) + 1.5) * np.cos(t), m["yc"] + (R(z_on) + 1.5) * np.sin(t)
        if np.all(np.hypot(x, y - p[3]) < super_elips_r(p, np.arctan2(y - p[3], x))):
            break
    z_on += 8.0
    taban, eksen = cq.Vector(m["x"], m["yc"], Z_MOTOR_ARKA), cq.Vector(0, 0, 1)
    koni = cq.Solid.makeCone(R(Z_MOTOR_ARKA), R(z_on), z_on - Z_MOTOR_ARKA, taban, eksen) if KONIK else \
        cq.Solid.makeCylinder(m["R"], z_on - Z_MOTOR_ARKA, taban, eksen)
    # dikis cizgisi varsayilan +x'te: ust dengeleyiciye ~87 derece, R16 seridi dikisi asamiyor. Simetride atilan
    # yarinin alt kosegenine (+x, -y; kanat ve dengeleyicilerden uzak) dondurulur.
    koni = koni.rotate(taban, taban + eksen, -45.0)
    return koni, {"R_arka": R(Z_SON), "R_on": R(z_on), "z_on": float(z_on), "konik": KONIK}


def dis_hat_kenarlari(s, x_yanlar, y_ust):
    """Alt dengeleyici dis hat yuzu ile yan duzlemlerinin ortak kenarlari (gövde disinda, y < y_ust)."""
    from OCP.TopExp import TopExp
    from OCP.TopTools import TopTools_IndexedDataMapOfShapeListOfShape
    from OCP.TopAbs import TopAbs_EDGE, TopAbs_FACE
    harita = TopTools_IndexedDataMapOfShapeListOfShape()
    TopExp.MapShapesAndAncestors_s(s.wrapped, TopAbs_EDGE, TopAbs_FACE, harita)
    kenarlar = []
    for i in range(1, harita.Extent() + 1):
        e = cq.Edge(harita.FindKey(i))
        yuzler = [cq.Face(f) for f in harita.FindFromIndex(i)]
        tipler = sorted(f.geomType() for f in yuzler)
        yan = [f for f in yuzler if f.geomType() == "PLANE" and any(abs(f.Center().x - x) < 1e-3 for x in x_yanlar)]
        b = e.BoundingBox()
        if len(yuzler) == 2 and yan and "PLANE" in tipler and tipler != ["PLANE", "PLANE"] and b.ymax < y_ust                 and b.zmax > Z_MOTOR_ARKA + 0.5:
            kenarlar.append(e)
    return kenarlar


def kenar_fillet(s, kenarlar, yaricaplar):
    from OCP.BRepFilletAPI import BRepFilletAPI_MakeFillet
    for r in yaricaplar:
        f = BRepFilletAPI_MakeFillet(s.wrapped)
        for e in kenarlar:
            f.Add(r, e.wrapped)
        try:
            f.Build()
            if f.IsDone():
                h = cq.Shape.cast(f.Shape())
                if h.isValid() and len(h.Solids()) == 1:
                    return h.Solids()[0], r
        except Exception:
            pass
    return s, None


def kanat_birlestir(govd, k, r_firar=(26.0, 20.0, 15.0, 10.0), r_yuzey=(10.0, 8.0, 6.0, 4.0)):
    """Kanat iki adimda: once kisa kut firar kenari yuzu ile gövde arasina ustten gorulen planform fillet'i
    (STL: R26), sonra kanadin akis yuzeyleri ile gövde arasina R10. Ikinci adimin kenarlari ilk fillet'in
    gecmisinden (Modified) izlenir. Donus: (kati, r_firar, r_yuzey)."""
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Fuse
    from OCP.BRepFilletAPI import BRepFilletAPI_MakeFillet
    from OCP.TopoDS import TopoDS
    from OCP.ShapeFix import ShapeFix_Shape
    op = BRepAlgoAPI_Fuse(govd.wrapped, k.wrapped)
    op.Build()
    s = op.Shape()
    E = [TopoDS.Edge_s(e) for e in op.SectionEdges()]
    firar_yuzu = min([f for f in k.Faces() if f.geomType() != "PLANE"], key=lambda f: f.Area())   # kut firar yuzu
    fb = firar_yuzu.BoundingBox()
    def firarda(e):
        m = cq.Edge(e).Center()
        return fb.xmin - 0.5 < m.x < fb.xmax + 0.5 and fb.ymin - 0.5 < m.y < fb.ymax + 0.5 and             fb.zmin - 0.5 < m.z < fb.zmax + 0.5 and cq.Edge(e).Length() < 10
    Ef = [e for e in E if firarda(e)]
    Ey = [e for e in E if not firarda(e)]
    rf = None
    for r in r_firar:
        f = BRepFilletAPI_MakeFillet(s)
        for e in Ef:
            f.Add(r, e)
        try:
            f.Build()
        except Exception:
            continue
        if f.IsDone():
            yeni = []
            for e in Ey:
                m = f.Modified(e)
                yeni += [TopoDS.Edge_s(x) for x in m] if m.Size() else [e]
            s, Ey, rf = f.Shape(), yeni, r
            break
    ry = None
    for r in r_yuzey:
        f = BRepFilletAPI_MakeFillet(s)
        for e in Ey:
            f.Add(r, e)
        try:
            f.Build()
        except Exception:
            continue
        if f.IsDone():
            h = cq.Shape.cast(f.Shape())
            if not h.isValid():
                fx = ShapeFix_Shape(f.Shape())
                fx.Perform()
                h = cq.Shape.cast(fx.Shape())
            if h.isValid() and len(h.Solids()) == 1:
                return h.Solids()[0], rf, r
    h = cq.Shape.cast(s)
    return (h.Solids()[0] if len(h.Solids()) == 1 else h), rf, ry


def kaydet(s, ad):
    cq.exporters.export(cq.Workplane().add(s), os.path.join(CIKTI, ad + ".stl"), tolerance=0.05, angularTolerance=0.1)


if __name__ == "__main__":
    os.makedirs(CIKTI, exist_ok=True)
    with open(PLAN, encoding="utf-8") as f:
        plan = json.load(f)
    meshler = [montaj_parcasi(a) for a in GOVDE]
    t0 = time.time()
    sure = lambda: f"({time.time() - t0:.0f} s)"

    g, _, r_burun = govde(plan, uzat=False)
    mk, md = motor_koku(plan, govde_kilavuzlari(plan))
    print(f"1. govde: gecerli={g.isValid()} burun kenari R={r_burun}; motor koku R {md['R_arka']:.1f} -> "
          f"{md['R_on']:.1f}, z {Z_MOTOR_ARKA:.0f} .. {md['z_on']:.0f} {sure()}", flush=True)
    if R_GECIS:
        ucak, r0 = fillet_ile_birlestir(g, mk, (R_GECIS, 6.0, 3.0))
    else:
        ucak, r0 = g.fuse(mk).clean().Solids()[0], None
    print(f"   gövde U motor koku: gecis fillet R={r0}, gecerli={ucak.isValid()} {sure()}", flush=True)
    kaydet(ucak, "1_govde_motor")

    k = kanat(plan)
    if KANAT_IKI_ADIM:
        ucak, r1f, r1 = kanat_birlestir(ucak, k)
    else:
        (ucak, r1), r1f = fillet_ile_birlestir(ucak, k, (10.0, 9.0, 8.0, 6.0, 4.0)), None
    print(f"2. kanat: firar kenari-gövde R={r1f}, akis yuzeyi-gövde R={r1}, gecerli={ucak.isValid()} {sure()}",
          flush=True)
    kaydet(ucak, "2_kanat")

    # y_merkez 114: alt dengeleyiciyle (ic_y 120) hacimce ortusur; ayni duzlemde degerlerse kapak gerisinde yarik kaliyor
    u, ud = ust_dengeleyici_p(meshler, z_te=Z_SON, uzatma=12.0, kok_y=160.0, y_merkez=114.0)
    a = alt_dengeleyici(meshler, z_te=Z_DENG_UC, ic_y=120.0, keskin=True)
    ab = a.BoundingBox()
    ucak, r2 = fillet_ile_birlestir(ucak, a, (16.0, 12.0, 8.0, 6.0, 4.0), z_alt=Z_MOTOR_ARKA + 0.5)
    print(f"3a. alt dengeleyici: kok fillet R={r2}, gecerli={ucak.isValid()} {sure()}", flush=True)
    ke = dis_hat_kenarlari(ucak, (ab.xmin, ab.xmax), 97.0)
    ucak, r2k = kenar_fillet(ucak, ke, (3.0, 2.95, 2.9, 2.5))
    print(f"    dis hat yuvarlatmasi ({len(ke)} kenar): R={r2k}, gecerli={ucak.isValid()} {sure()}", flush=True)
    ucak, r3 = fillet_ile_birlestir(ucak, u, (16.0, 12.0, 8.0, 6.0, 4.0), z_alt=Z_MOTOR_ARKA + 0.5)
    print(f"3b. ust dengeleyici: fillet R={r3}, gecerli={ucak.isValid()} {sure()}", flush=True)
    kaydet(ucak, "3_dengeleyiciler")

    ucak = ucak.cut(cq.Solid.makeBox(400, 400, 50, cq.Vector(X_SIM - 200, -100, Z_SON - 50)))
    ucak = ucak.Solids()[0] if len(ucak.Solids()) == 1 else ucak
    print(f"4. arka kesim z={Z_SON}: gecerli={ucak.isValid()} kati={len(ucak.Solids())} {sure()}", flush=True)
    yari_step = os.path.join(CIKTI, "4_kesik_yari.step")
    cq.exporters.export(cq.Workplane().add(ucak), yari_step)
    try:
        ucak = simetrik_tamamla(ucak)
    except RuntimeError as h:
        # bellekteki katida fillet sonrasi kenar toleranslari dikisi bozuyor (4 serbest kenar); STEP'ten geri
        # okunan ayni yari temiz dikiliyor
        print(f"   {h}; STEP'ten geri okunup tekrar dikiliyor", flush=True)
        ucak = simetrik_tamamla(cq.importers.importStep(yari_step).val())
    bb = ucak.BoundingBox()
    print(f"ucak: gecerli={ucak.isValid()} hacim={ucak.Volume() / 1e3:.0f} cm3 aciklik={bb.xlen:.1f} "
          f"uzunluk={bb.zlen:.1f} {sure()}", flush=True)
    cq.exporters.export(cq.Workplane().add(ucak), os.path.join(CIKTI, "ucak_oml.step"))
    kaydet(ucak, "ucak_oml")
    json.dump({"fillet": {"govde_motor": r0, "kanat_firar_govde": r1f, "kanat_govde": r1, "alt_dengeleyici": r2, "alt_dis_hat": r2k, "ust_dengeleyici": r3,
                          "burun": r_burun}, "motor_koku": md, "ust_dengeleyici": ud},
              open(os.path.join(CIKTI, "sonuc.json"), "w"), indent=1)
    print("tamam")
