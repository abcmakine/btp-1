"""Parametrik OML: plan kesitleri ve kilavuz egrilerinden (kesit_plani.py) tasarimci akisiyla.

  1. govde      : 11 anahtar super-elips kesit; kilavuzlar = kesit parametrelerinin z boyunca PCHIP egrileri
                  (kesitlerden gecer, tasmaz). Loft kilavuzlar uzerindeki ara kesitlerle. Burun egik kamera
                  duzlemiyle kesilir, kenara R2.
  2. kanat      : tek CST profili, kilavuzlar hucum kenari / firar kenari / LE yuksekligi; uctan govde merkezine
                  (x = X_SIM) supurme. Govde icinde hucum kenari sabit z (planform eskizi kok kivrimiyla biter).
  3. dengeleyici: ust -> govde merkezinden (y = 120) tepeye 4 NACA 00xx kesit + hucum kenari kilavuzu (alt kismi
                  govdeyi z ~ 8'de delen dogru), firar kenari dik; alt -> R3 yarim daire kenarli 6 mm plaka,
                  dis hat kilavuzu govde merkezine uzanir.
  4. birlesim   : boolean + fillet (STL'den: kanat-govde R10, dengeleyici kokleri R16) yalnizca sag tarafta,
                  sag yari aynalanip dikilir.
Cikti: 03_cikti/oml/parametrik/
"""
import json
import os
import sys

import cadquery as cq
import numpy as np
from scipy.interpolate import PchipInterpolator

from scipy.optimize import least_squares

from govde_cad import GOVDE, X_SIM, en_buyuk, kapali_tel_3b, poligon_birlesimi
from govde_tasarim import alt_dengeleyici, fillet_ile_birlestir, kesit_teli_y, simetrik_tamamla, super_elips_r
from kanat_cad import kesit_teli
from kanat_parametre import kesit_from_param
from kanat_tasarim import on_gorunus_le, planform
from kesit_plani import naca00
from kesitler import montaj_parcasi
from montaj import KOK

PLAN = os.path.join(KOK, "03_cikti", "oml", "plan", "plan.json")
CIKTI = os.path.join(KOK, "03_cikti", "oml", "parametrik")
N_KESIT = 96
Z_SON = -148.53        # STL: govde ucu ve dengeleyici firar kenarlari
Z_UZAT = -152.0        # govdenin kesim icin uzatildigi z (dengeleyiciler -155'e uzanir)


# ---------------------------------------------------------------- 1. govde
def govde_kilavuzlari(plan):
    K = plan["govde"]
    z = np.array([k["z"] for k in K])
    return {ad: PchipInterpolator(z, [k[ad] for k in K]) for ad in ("a", "b_ust", "b_alt", "yc", "n_ust", "n_alt")}


def govde_kesiti(kil, z, n=N_KESIT):
    p = tuple(float(kil[ad](z)) for ad in ("a", "b_ust", "b_alt", "yc", "n_ust", "n_alt"))
    th = np.pi / 2 + np.linspace(0, 2 * np.pi, 3000, endpoint=False)
    r = super_elips_r(p, th)
    P = np.c_[X_SIM + r * np.cos(th), p[3] + r * np.sin(th)]
    kapali = np.vstack([P, P[:1]])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(kapali, axis=0), axis=1))]
    t = np.linspace(0, s[-1], n, endpoint=False)
    return np.c_[np.interp(t, s, kapali[:, 0]), np.interp(t, s, kapali[:, 1]), np.full(n, z)]


def govde(plan, adim=8.0, uzat=True, burun_fillet=True):
    kil = govde_kilavuzlari(plan)
    anahtar = np.array([k["z"] for k in plan["govde"]])
    ara = np.arange(anahtar[0], anahtar[-1], adim)
    ara = ara[np.min(np.abs(ara[:, None] - anahtar[None]), axis=1) > 3.0]    # anahtar kesite cok yakin ara kesit
    zs = np.sort(np.r_[ara, anahtar])                                        # loft'u bozar (burun kesimi gecersiz)
    loft = cq.Solid.makeLoft([kapali_tel_3b(govde_kesiti(kil, z)) for z in zs], ruled=False)
    # kuyruk ucu: STL'de govde ve dengeleyici firar kenarlari z = Z_SON'da ayni duzlemde biter. Govde Z_SON'un
    # gerisine uzatilir, butun ucak filletlerden sonra Z_SON'da tek duzlemle kesilir (cakisan duzlemler
    # fillet / boolean'i bozuyor).
    if uzat:
        arka = [f for f in loft.Faces() if f.geomType() == "PLANE" and f.Center().z < anahtar[0] + 0.01][0]
        loft = loft.fuse(cq.Solid.extrudeLinear(arka, cq.Vector(0, 0, Z_UZAT - anahtar[0]))).clean().Solids()[0]
    # burun: egik kamera duzlemiyle kesim + kenarda R2
    d = plan["burun_duzlemi"]
    cizgi = lambda z: d["y0"] + d["egim"] * (z - d["z0"])
    pts = [cq.Vector(X_SIM - 80, cizgi(z), z) for z in (300.0, 420.0)] + \
          [cq.Vector(X_SIM - 80, 0.0, 420.0), cq.Vector(X_SIM - 80, 0.0, 300.0)]
    kesici = cq.Solid.extrudeLinear(cq.Face.makeFromWires(cq.Wire.makePolygon(pts, close=True)), cq.Vector(160, 0, 0))
    g = loft.cut(kesici)
    g = g.Solids()[0] if len(g.Solids()) == 1 else g
    n = np.array([0.0, 1.0, -d["egim"]]) / np.hypot(1.0, d["egim"])
    yuz = [f for f in g.Faces() if f.geomType() == "PLANE" and abs(abs(f.normalAt(f.Center()).dot(cq.Vector(*n))) - 1) < 1e-3]
    r_burun = None
    if yuz and burun_fillet:
        for r in (d["kenar_R"], 1.5, 1.0):
            try:
                h = g.fillet(r, yuz[0].Edges())
                if h.isValid():
                    g, r_burun = h, r
                    break
            except Exception:
                pass
    return g, kil, r_burun


# ---------------------------------------------------------------- 2. kanat
def kanat(plan):
    with open(os.path.join(KOK, "03_cikti", "oml", "kanat_parametre.json"), encoding="utf-8") as f:
        par = json.load(f)
    le_f, te_f, _ = planform(par)
    le_y = on_gorunus_le([montaj_parcasi(a) for a in ("kanat_ic_sag", "kanat_uc_sag", "elevon_sag")], par["x_uc"])
    x_b = 694.0                                   # kok kivrimi biter; govde icinde hucum kenari sabit z

    def le(x):
        return float(le_f(min(x, x_b)))

    uc = par["x_uc"] + 0.4 + 60 * (1 - np.cos(np.linspace(0, np.pi / 2, 22)))
    xs = np.r_[uc, np.arange(uc[-1] + 10, 684.0, 10.0), 684.0, 690.0, 696.0, 704.0, 714.0, 724.0, 734.0, X_SIM, X_SIM + 4]
    teller = [kesit_teli(x, kesit_from_param(par["profil"], le(x), le_y(x), le(x) - float(te_f(x)), par["burulma_deg"], n=80))
              for x in xs]
    return cq.Solid.makeLoft(teller, ruled=False)


# ---------------------------------------------------------------- 3. dengeleyiciler
def ust_dengeleyici_p(meshler, z_te=-148.53, y_ler=(178.0, 212.0, 243.0), y_merkez=120.0, uzatma=6.5, adim=6.0,
                      kok_y=None, veri=False, f_ek=None, le_yeni=None, tepe_yeni=None):
    """STL'deki gibi: hucum kenari olculen egri (simetri duzlemi konturu, govdeye y ~ 158'de iner; altinda son
    egimle merkeze uzar), firar kenari dik ve KUT (STL'de 2.2-3.0 mm). Kesit: NACA 00xx kalinlik dagilimi + firar
    kenarina dogru dogrusal artan kut kalinlik; t ve kut kalinlik anahtar yuksekliklerde STL kesitine uydurulur.
    Kesitler firar kenarinin gerisine 'uzatma' kadar sabit kalinlikta uzar (sonda z_te duzleminde kesilir)."""
    from shapely.geometry import LineString
    import kesit_plani
    P = kesit_plani.simetri_konturu(meshler, "ust")
    tepe = P[:, 1].max()
    ray = P[(P[:, 1] > 175) & (P[:, 1] < tepe - 0.3) & (P[:, 0] > z_te + 1)]   # altinda kontur R16 kok fillet'i
    ray = ray[np.argsort(ray[:, 1])]
    le_spl = kesit_plani.make_smoothing_spline(ray[:, 1], ray[:, 0], lam=2.0)
    y0 = 178.0
    e0 = float(le_spl.derivative()(y0))

    def le(y):
        return float(le_spl(y)) if y >= y0 else float(le_spl(y0)) + e0 * (y - y0)

    kirp = (z_te - 1, X_SIM - 30, 30, X_SIM + 30)
    f = 0.5 * (1 - np.cos(np.linspace(0, np.pi, 41)))
    if f_ek is not None:     # kilavuz icin her kesitte ayni veter oraninda nokta (Fusion kalinlik raylari)
        f = np.sort(np.r_[f[np.abs(f - f_ek) > 0.02], f_ek])

    def kalinlik(fi, t, kut, c):
        return naca00(fi, t) * c + fi * kut / 2

    anahtar = []
    for y in y_ler:
        y = min(y, tepe - 0.6)
        g = en_buyuk(poligon_birlesimi(meshler, "y", y, [2, 0], kirp=kirp).buffer(0.3).buffer(-0.3))
        c = le(y) - z_te
        h = np.array([LineString([(le(y) - fi * c, X_SIM - 30), (le(y) - fi * c, X_SIM + 30)]).intersection(g).length / 2
                      for fi in f[1:-1]])
        t, kut = least_squares(lambda p: kalinlik(f[1:-1], p[0], p[1], c) - h, [0.08, 2.0]).x
        anahtar.append((y, t * c, kut))
    if le_yeni is not None:
        # baska bir dis hat (or. Chupito siluetinden hucum kenari ve tepe): kalinlik STL'den olculen t/c ile yeni
        # vetere olceklenir, kut firar kalinligi aynen; tepede son anahtar degerleri
        oran = [(y, tc / (le(y) - z_te), k) for y, tc, k in anahtar]
        le, tepe = le_yeni, tepe_yeni
        oran.append((tepe - 0.6, oran[-1][1], oran[-1][2]))
        anahtar = [(y, r * (le(y) - z_te), k) for y, r, k in oran]
    anahtar = [(y_merkez, anahtar[0][1], anahtar[0][2])] + anahtar      # govde icinde: y_ler[0] kalinliklari
    yk, tk, kk = np.array(anahtar).T
    ys = np.unique(np.r_[np.arange(y_merkez, yk[-1], adim), yk])

    def kesit_uv(y, dz=0.0, olcek=1.0, uz=None):
        """dz: firar kenarinin one kaymasi (uc kose yayi), olcek: kalinlik carpani (uc kenar yuvarlatmasi; t/c ve
        kut kalinlik birlikte), uz: firar gerisi uzatma (None: uzatma; 0: uzatmasiz, kesit firar kenarinda biter)."""
        c0 = le(y) - z_te
        c = c0 - dz
        kut = float(np.interp(y, yk, kk))
        z = le(y) - f * c
        h = olcek * kalinlik(f, float(np.interp(y, yk, tk)) / c0, kut, c)
        h[0] = 0.0
        kut *= olcek
        u = uzatma if uz is None else uz
        ze = (z_te + dz) - np.array([u * 0.5, u])
        ust = np.c_[z, X_SIM + h][::-1]
        alt = np.c_[z, X_SIM - h][1:]
        if u > 0:
            ust = np.r_[np.c_[ze[::-1], X_SIM + kut / 2 * np.ones(2)], ust]
            alt = np.r_[alt, np.c_[ze, X_SIM - kut / 2 * np.ones(2)]]
        return np.vstack([ust, alt])

    def kesit(y):
        return kesit_teli_y(y, kesit_uv(y))

    deger = [{"y": float(y), "kalinlik_maks": float(t), "kut_firar": float(k), "le_z": le(y)} for y, t, k in anahtar]
    if veri:     # Fusion eskizleri icin kesit noktalari (u = z, v = x); kok_y altinda prizma
        ust_y = ys if kok_y is None else np.r_[kok_y, ys[ys > kok_y + 3.0]]
        return {"y_merkez": y_merkez, "kok_y": kok_y, "kesitler": [(float(y), kesit_uv(y)) for y in ust_y],
                "kesit_uv": kesit_uv, "y_ust": float(yk[-1]), "f": f}, deger
    if kok_y is None:
        return cq.Solid.makeLoft([kesit(y) for y in ys], ruled=False), deger
    # gövde kesisimi kok bolgesinde: kok_y kesitinin asagi dogru prizmasi (OCC fillet'i loft / ruled yuzeylerde
    # TwistedSurface ya da uc kosesinde cokuyor, ekstruzyon yuzeyinde tutuyor), ustu yumusak loft
    kok = cq.Solid.extrudeLinear(cq.Face.makeFromWires(kesit(kok_y)), cq.Vector(0, y_merkez - kok_y, 0))
    ust = cq.Solid.makeLoft([kesit(y) for y in np.r_[kok_y, ys[ys > kok_y + 3.0]]], ruled=False)
    return kok.fuse(ust).clean().Solids()[0], deger


# ---------------------------------------------------------------- 4. birlesim
if __name__ == "__main__":
    os.makedirs(CIKTI, exist_ok=True)
    with open(PLAN, encoding="utf-8") as f:
        plan = json.load(f)
    meshler = [montaj_parcasi(a) for a in GOVDE]

    g, kil, r_burun = govde(plan)
    print(f"1. govde: gecerli={g.isValid()} hacim={g.Volume() / 1e3:.0f} cm3, burun kenari R={r_burun}")
    k = kanat(plan)
    print(f"2. kanat: gecerli={k.isValid()} hacim={k.Volume() / 1e3:.0f} cm3")
    u, ud = ust_dengeleyici_p(meshler, z_te=Z_SON)
    a = alt_dengeleyici(meshler, z_te=Z_SON - 6.5, ic_y=120.0)
    print(f"3. ust dengeleyici: gecerli={u.isValid()}; anahtar kesitler: "
          + ", ".join(f"y={d['y']:.0f} t={d['kalinlik_maks']:.1f} kut={d['kut_firar']:.2f}" for d in ud)
          + f"; alt dengeleyici: gecerli={a.isValid()}")
    for ad, s in (("govde", g), ("kanat_sag", k), ("ust_dengeleyici", u), ("alt_dengeleyici", a)):
        cq.exporters.export(cq.Workplane().add(s), os.path.join(CIKTI, f"{ad}.step"))
    if "--sadece-parcalar" in sys.argv:
        sys.exit(0)

    z_alt = g.BoundingBox().zmin + 0.5
    ucak, r1 = fillet_ile_birlestir(g, k, (10.0, 9.0, 8.0, 6.0, 4.0))
    ucak, r2 = fillet_ile_birlestir(ucak, a, (16.0, 12.0, 8.0, 6.0, 4.0), z_alt=z_alt)
    ucak, r3 = fillet_ile_birlestir(ucak, u, (16.0, 12.0, 8.0, 6.0, 4.0), z_alt=z_alt)
    print(f"4. fillet: kanat-govde R={r1}, alt dengeleyici R={r2}, ust dengeleyici R={r3}")
    ucak = ucak.cut(cq.Solid.makeBox(400, 400, 50, cq.Vector(X_SIM - 200, -100, Z_SON - 50)))
    ucak = ucak.Solids()[0] if len(ucak.Solids()) == 1 else ucak
    print(f"5. arka kesim z={Z_SON}: gecerli={ucak.isValid()} kati={len(ucak.Solids())}")
    ucak = simetrik_tamamla(ucak)
    bb = ucak.BoundingBox()
    print(f"ucak: gecerli={ucak.isValid()} hacim={ucak.Volume() / 1e3:.0f} cm3 aciklik={bb.xlen:.1f} uzunluk={bb.zlen:.1f}")
    cq.exporters.export(cq.Workplane().add(ucak), os.path.join(CIKTI, "ucak_oml.step"))
    cq.exporters.export(cq.Workplane().add(ucak), os.path.join(CIKTI, "ucak_oml.stl"), tolerance=0.05,
                        angularTolerance=0.1)
    json.dump({"fillet": {"kanat_govde": r1, "alt_dengeleyici": r2, "ust_dengeleyici": r3, "burun": r_burun},
               "ust_dengeleyici": ud}, open(os.path.join(CIKTI, "sonuc.json"), "w"), indent=1)
    print("tamam")
