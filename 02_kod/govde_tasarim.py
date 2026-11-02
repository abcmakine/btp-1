"""Referans govdenin dis yuzeyini, orijinal tasarimcinin izledigi varsayilan CAD adimlariyla kurar.

STL incelemesinden cikan ozellik agaci (govde cercevesi: burun +z, ust +y, sag kanat -x, simetri x = 742.4):
  1. govde cekirdegi : super-elips kesitli loft. Kesit |x/a|^n + |(y-yc)/b|^n = 1, ust ve alt yarida ayri
                       b ve n. On govdede n ~ 2.33 / 2.38 (sabit), kuyrukta motor cevresinde daireye (n = 2) iner.
                       Parametre egrileri a(z), b_ust(z), b_alt(z), yc(z) STL kesitlerinden uydurulup yumusatilir.
                       Burun ucunda (kamera yuzu) olculen kesitlerin dis bukey zarfi kullanilir.
  2. kanat kok kaplamasi: kanat kok profili ile govde arasindaki gecis (kokte one kivrilan hucum kenari,
                       kuyruga uzanan ince firar kenari etekleri). x-kesitlerinden loft + simetri duzlemine
                       kadar duz uzatma.
  3. kanat           : kanat_cad.py ciktisi (kanat_sag.step / kanat_sol.step).
  4. dikey dengeleyiciler: plaka kesitleri (y-kesitleri) govde cekirdeginin icine kadar uzatilir.
Cikti: 03_cikti/oml/tasarim/ altinda parca STEP/STL'leri ve ucak_oml.step.
"""
import os
import sys

import cadquery as cq
import numpy as np
from scipy.interpolate import make_smoothing_spline
from scipy.optimize import least_squares

from OCP.BRepAlgoAPI import BRepAlgoAPI_Fuse
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace, BRepBuilderAPI_Sewing
from OCP.BRepFilletAPI import BRepFilletAPI_MakeFillet
from OCP.GeomAPI import GeomAPI_PointsToBSplineSurface
from OCP.TColgp import TColgp_Array2OfPnt
from OCP.gp import gp_Dir, gp_Pln, gp_Pnt
from OCP.ShapeFix import ShapeFix_Shape, ShapeFix_Solid
from OCP.TopoDS import TopoDS

from govde_cad import (GOVDE, X_SIM, en_buyuk, govde_kesiti, kapali_tel_3b, poligon_birlesimi,
                       profil_kesiti)
from kesitler import montaj_parcasi
from montaj import KOK

CIKTI = os.path.join(KOK, "03_cikti", "oml", "tasarim")
N_KESIT = 96


# ---------------------------------------------------------------- 1. govde cekirdegi
def super_elips_r(p, th):
    """Kutupsal yaricap; p = (a, b_ust, b_alt, yc, n_ust, n_alt), th yc etrafinda aci."""
    a, bu, bl, _, nu, nl = p
    ust = np.sin(th) >= 0
    b = np.where(ust, bu, bl)
    n = np.where(ust, nu, nl)
    return (np.abs(np.cos(th)) ** n / a ** n + np.abs(np.sin(th)) ** n / b ** n) ** (-1 / n)


def n_semasi(z):
    """On govdede sabit (2.33 / 2.38), z = 0 -> -100 arasinda daireye (2.0) dogrusal gecis."""
    t = np.clip(-np.asarray(z, float) / 100.0, 0, 1)
    return 2.33 - 0.33 * t, 2.38 - 0.38 * t


def dis_kontur_z(meshler, z, kapama=6.0, n=720):
    """z-kesitinin dis konturu (kapak yariklari, kanat kanali kapatilmis), yay uzunluguna gore esit ornekli."""
    g = poligon_birlesimi(meshler, "z", z, [0, 1])
    g = en_buyuk(g.buffer(kapama, join_style=1).buffer(-kapama, join_style=1))
    P = np.asarray(g.exterior.coords)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    t = np.linspace(0, s[-1], n, endpoint=False)
    return np.c_[np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1])]


def cekirdek_uydur(meshler, zs):
    """Her z'de super-elips uydurur. Eklerin (kanat koku, dengeleyiciler, kizaklar) bulundugu bolgede
    yalnizca kosegen sektorler kullanilir; olculebilen yerlerde merkez ust/alt noktasi ek kisittir.
    Donus: satirlar [z, a, b_ust, b_alt, yc, rms]."""
    sonuc = []
    for z in zs:
        P = dis_kontur_z(meshler, z)
        x, y = P[:, 0] - X_SIM, P[:, 1]
        orta = np.abs(x) < 2.5
        y_ust, y_alt = y[orta].max(), y[orta].min()
        nu, nl = n_semasi(z)
        if z < 140:
            th0 = np.arctan2(y - 123, x)
            eksene = np.degrees(np.abs(((th0 + np.pi / 4) % (np.pi / 2)) - np.pi / 4))
            kizak = (np.abs(np.abs(x) - 32) < 9) & (y < 108)
            m = (eksene > 30) & ~kizak
        else:
            m = np.ones(len(x), bool)
        ust_ok = z > 12 and y_ust > 140      # kapak yarigi degil, dengeleyici yok
        alt_ok = z > -2                      # alt dengeleyici yok

        def artik(p):
            q = (p[0], p[1], p[2], p[3], nu, nl)
            th = np.arctan2(y - p[3], x)
            r = list((np.hypot(x, y - p[3]) - super_elips_r(q, th))[m])
            if ust_ok:
                r += [3 * (p[3] + p[1] - y_ust)] * 5
            if alt_ok:
                r += [3 * (p[3] - p[2] - y_alt)] * 5
            return np.array(r)

        r = least_squares(artik, [30, 30, 30, 123], bounds=([5, 5, 5, 90], [70, 70, 70, 160]))
        q = (*r.x, nu, nl)
        th = np.arctan2(y - r.x[3], x)
        rms = np.sqrt(np.mean(((np.hypot(x, y - r.x[3]) - super_elips_r(q, th))[m]) ** 2))
        sonuc.append([z, *r.x, rms])
    return np.array(sonuc)


def parametre_egrileri(F, rms_sinir=1.0, lam=3e3):
    """Uydurulmus parametreleri z boyunca yumusatma spline'i ile duzgun egrilere cevirir."""
    ok = F[:, 5] < rms_sinir
    w = 1.0 / (F[ok, 5] + 0.1)
    return [make_smoothing_spline(F[ok, 0], F[ok, i], w=w, lam=lam) for i in range(1, 5)]


def super_elips_kesiti(egriler, z, n=N_KESIT):
    """Ustteki simetri noktasindan baslayan, saat yonu tersine, yay uzunluguna gore esit ornekli kesit
    (govde_kesiti ile ayni kural; boylece burun kesitleriyle ayni loft'a girer)."""
    a, bu, bl, yc = (float(e(z)) for e in egriler)
    nu, nl = n_semasi(z)
    th = np.pi / 2 + np.linspace(0, 2 * np.pi, 2000, endpoint=False)
    r = super_elips_r((a, bu, bl, yc, nu, nl), th)
    P = np.c_[X_SIM + r * np.cos(th), yc + r * np.sin(th)]
    kapali = np.vstack([P, P[:1]])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(kapali, axis=0), axis=1))]
    t = np.linspace(0, s[-1], n, endpoint=False)
    return np.c_[np.interp(t, s, kapali[:, 0]), np.interp(t, s, kapali[:, 1]), np.full(n, z)]


def burun_kesiti(meshler, z, n=N_KESIT, harmonik=16):
    """Kamera yuzlu burun ucu: olculen kesitin dis bukey zarfi, Fourier ile yumusatilmis."""
    k = govde_kesiti(meshler, z, kapama=6.0, acma=6.0, n=n, zarf=True)
    F = np.fft.rfft(k[:, :2], axis=0)
    F[harmonik + 1:] = 0
    k[:, :2] = np.fft.irfft(F, n=n, axis=0)
    return k


# kuyruk borusunun yan yuzleri: brep_iz.py ile govde_08'de bulunan B-rep yuzleri (sag / sol)
BORU_YUZLERI = (47, 53)


def kuyruk_borusu_olcumu(adim=4.0):
    """Kuyruk borusu yan yuzlerinin (STL'den cikarilan B-rep yuzleri) her z'deki daire yayi: tasarimcinin
    kesiti iki yan yayli 'oval yuva' (merkezler simetriden +/- cx, ayni cy ve r). Donus: satirlar
    [z, cx, cy, r, en buyuk artik]."""
    import trimesh
    brep = os.path.join(KOK, "03_cikti", "brep")
    m = trimesh.load(os.path.join(brep, "parca_08_montajda.stl"))
    yuz = np.load(os.path.join(brep, "yuz_08.npy"))
    sag = m.vertices[np.unique(m.faces[yuz == BORU_YUZLERI[0]])]
    sol = m.vertices[np.unique(m.faces[yuz == BORU_YUZLERI[1]])].copy()
    sol[:, 0] = 2 * X_SIM - sol[:, 0]                       # sol yuz sag tarafa aynalanir
    V = np.vstack([sag, sol])
    sonuc = []
    for z in np.arange(np.ceil(V[:, 2].min()) + 4, V[:, 2].max() - 1, adim):
        P = V[np.abs(V[:, 2] - z) < 1.5][:, :2]
        if len(P) < 12:
            continue
        c = np.linalg.lstsq(np.c_[2 * P, np.ones(len(P))], (P ** 2).sum(1), rcond=None)[0]
        r = np.sqrt(c[2] + c[0] ** 2 + c[1] ** 2)
        sonuc.append([z, X_SIM - c[0], c[1], r, np.abs(np.hypot(*(P - c[:2]).T) - r).max()])
    return np.array(sonuc)


def oval_kesit(cx, cy, r, z, n=N_KESIT):
    """Oval yuva kesiti: (X_SIM -/+ cx, cy) merkezli r yarıcapli iki yan yay + ust ve alt duz parca. Usteki
    simetri noktasindan baslar, saat yonu tersine, yay uzunluguna gore esit ornekli (super_elips_kesiti gibi)."""
    t = np.linspace(0, 1, 2000, endpoint=False)
    L = np.array([cx, np.pi * r, 2 * cx, np.pi * r, cx])       # ust yarim, sol yay, alt, sag yay, ust yarim
    s = t * L.sum()
    sinir = np.cumsum(L)
    P = np.empty((len(t), 2))
    for i, si in enumerate(s):
        if si < sinir[0]:
            P[i] = (X_SIM - si, cy + r)
        elif si < sinir[1]:
            a = np.pi / 2 + (si - sinir[0]) / r
            P[i] = (X_SIM - cx + r * np.cos(a), cy + r * np.sin(a))
        elif si < sinir[2]:
            P[i] = (X_SIM - cx + (si - sinir[1]), cy - r)
        elif si < sinir[3]:
            a = -np.pi / 2 + (si - sinir[2]) / r
            P[i] = (X_SIM + cx + r * np.cos(a), cy + r * np.sin(a))
        else:
            P[i] = (X_SIM + cx - (si - sinir[3]), cy + r)
    idx = np.linspace(0, len(t), n, endpoint=False).astype(int)
    return np.c_[P[idx], np.full(n, z)]


def govde_cekirdegi(meshler, z_burun=324.0, z_boru=-2.0, z_on=45.0, n_boru=16, n_govde=28, n_burun=8):
    """Tasarimcinin iki bolgesi tek loft'ta: kuyruk borusu (z <= z_boru, B-rep'ten olculen oval yuva
    kesitleri) ve on govde (z >= z_on, super-elips kesitleri). Aradaki bolgede (kuyruk dengeleyicisinin hucum
    kenari ve kanat koku fillet'leri) kesit uydurmasi kirleniyor (b_ust 34 -> 42 -> 38 mm ziplar); loft bu
    araligi iki temiz uc arasinda kendisi doldurur. z_boru'da boru ile on govde ayni boyutlarda (+/- 1 mm)."""
    zmin = min(m.bounds[0][2] for m in meshler)
    zmax = max(m.bounds[1][2] for m in meshler)
    B = kuyruk_borusu_olcumu()
    B = B[B[:, 4] < 0.6]                                      # dengeleyici/kanat kokuyle kesilen dilimler atilir
    boru = [make_smoothing_spline(B[:, 0], B[:, i], lam=2e3) for i in (1, 2, 3)]
    F = cekirdek_uydur(meshler, np.arange(z_on - 6, z_burun + 1, 3.0))
    egriler = parametre_egrileri(F)
    zk = np.linspace(zmin + 0.4, z_boru, n_boru)
    kesitler = [oval_kesit(max(float(boru[0](z)), 0.0), float(boru[1](z)), float(boru[2](z)), z) for z in zk]
    # gecis bolgesi: uc kesitlerin yumusak (smoothstep) karisimi, digerleriyle ayni ~10 mm aralikla. Bos
    # birakilan 47 mm'lik aralik loft'ta dalgalanma yapip z = 40-90'da kanat koku fillet'ini bozuyordu.
    k0, k1 = kesitler[-1], super_elips_kesiti(egriler, z_on)
    zg = np.linspace(z_boru, z_on, int(np.ceil((z_on - z_boru) / 10.0)) + 1)[1:-1]
    for z in zg:
        t = (z - z_boru) / (z_on - z_boru)
        w = t * t * (3 - 2 * t)
        k = (1 - w) * k0 + w * k1
        k[:, 2] = z
        kesitler.append(k)
    kesitler += [super_elips_kesiti(egriler, z) for z in np.linspace(z_on, z_burun, n_govde)]
    zb = zmax - 0.4 - (zmax - 0.4 - (z_burun + 4)) * (1 - np.cos(np.linspace(0, np.pi / 2, n_burun)))[::-1]
    kesitler += [burun_kesiti(meshler, z) for z in zb]
    # gorsellestirme icin loft kesitleri ve bolge etiketleri (0 boru, 1 gecis, 2 on govde, 3 burun)
    bolge = np.r_[np.zeros(len(zk)), np.ones(len(zg)), np.full(n_govde, 2), np.full(n_burun, 3)]
    np.savez(os.path.join(CIKTI, "cekirdek_kesitleri.npz"), kesitler=np.array(kesitler), bolge=bolge)
    teller = [kapali_tel_3b(k) for k in kesitler]
    return cq.Solid.makeLoft(teller, ruled=False), F, egriler


# ---------------------------------------------------------------- 4. dikey dengeleyiciler
def kesit_teli_y(y, uv):
    """y duzleminde (u = z, v = x) profil noktalarindan kapali tel."""
    uv = np.asarray(uv)
    uv = uv[np.r_[True, np.linalg.norm(np.diff(uv, axis=0), axis=1) > 1e-3]]
    p = [cq.Vector(v, y, u) for u, v in uv]
    kenar = [cq.Edge.makeSpline(p, tol=1e-4)]
    if (p[0] - p[-1]).Length > 1e-3:
        kenar.append(cq.Edge.makeLine(p[-1], p[0]))
    return cq.Wire.assembleEdges(kenar)


def simetri_konturu(meshler, uc):
    """Simetri duzlemindeki (x = X_SIM) kesitte, en ust (uc='ust') ya da en alt (uc='alt') noktayi iceren
    parcanin dis konturu (u = z, v = y); parca birlesim yariklari kapali. Dengeleyici planform eskizleri
    buradan okunur."""
    g = poligon_birlesimi(meshler, "x", X_SIM, [2, 1]).buffer(0.5).buffer(-0.5)
    konturlar = [np.asarray(p.exterior.coords) for p in getattr(g, "geoms", [g])]
    return (max(konturlar, key=lambda P: P[:, 1].max()) if uc == "ust"
            else min(konturlar, key=lambda P: P[:, 1].min()))


def ust_dengeleyici(meshler, z_te, ic_y=128.0, n_f=41, y_plaka=178.0, y_kok=None):
    """Ust dengeleyici: hucum kenari rayi + dik firar kenari (z_te) + duz tepe; kesit simetrik profil.
    Kalinlik tablosu anahtar yuksekliklerde olculur, aralari yukseklik boyunca PCHIP ile doldurulur.
    Kok fillet'i (R16) kesitlere gomulmez: y < y_plaka'da plaka kalinligi sabittir, fillet birlesimde yapilir."""
    from scipy.interpolate import PchipInterpolator
    from shapely.geometry import LineString
    P = simetri_konturu(meshler, "ust")
    tepe = P[:, 1].max()
    # ray y_plaka - 4'ten yukari: altindaki olculen egri, kok fillet'inin hucum kenarini sardigi kisimdir
    ray = P[(P[:, 1] > y_plaka - 4) & (P[:, 1] < tepe - 0.3) & (P[:, 0] > z_te + 1)]
    ray = ray[np.argsort(ray[:, 1])]
    le_spl = make_smoothing_spline(ray[:, 1], ray[:, 0], lam=2.0)          # z_LE(y)
    f = 0.5 * (1 - np.cos(np.linspace(0, np.pi, n_f)))
    f[-1] = 0.999
    kirp = (z_te - 1, X_SIM - 30, 30, X_SIM + 30)
    # y < y_plaka'daki olculen kesitler kok fillet'inin (R16) genislemesini icerir; o bolgede plaka kalinligi
    # sabit tutulur, kok fillet'i birlesimde OCC ile yapilir (genislemeyi kesite gommek gövde ustunde
    # dik duvarli bir omuz birakiyordu)
    y_anahtar = np.array([y_plaka] + [y for y in (186, 196, 208, 220, 230, 238, tepe - 0.6) if y > y_plaka])
    H = []
    for y in y_anahtar:
        g = en_buyuk(poligon_birlesimi(meshler, "y", y, [2, 0], kirp=kirp).buffer(0.5).buffer(-0.5))
        le = float(le_spl(y))
        c = le - z_te
        H.append([LineString([(le - fi * c, X_SIM - 30), (le - fi * c, X_SIM + 30)]).intersection(g).length / 2
                  for fi in f])
    h_y = PchipInterpolator(y_anahtar, np.array(H), axis=0)
    # kok bolgesi: hucum kenari olculen duz kisminin egimiyle y_kok'a kadar iner (gercekte govdeye z ~ 0-5'te
    # ulasir; R16 onu sararak z ~ 18'e uzanir, bkz. govde_07 yuz 8/9). y_kok'un altinda kesit dik prizma olarak
    # govdenin icine (ic_y) uzatilir. y_kok verilmezse y_plaka (hucum kenari orada dik iner).
    y_kok = y_plaka if y_kok is None else y_kok
    egim = float(le_spl.derivative()(y_plaka))

    def le_f(y):
        return float(le_spl(y)) if y >= y_plaka else float(le_spl(y_plaka)) + egim * (y - y_plaka)

    ys = np.r_[y_kok, np.arange(y_plaka, tepe - 4, 4.0), tepe - 0.6] if y_kok < y_plaka else         np.r_[np.arange(y_plaka, tepe - 4, 4.0), tepe - 0.6]

    def kesit(y):
        le = le_f(y)
        z = le - f * (le - z_te)
        h = np.maximum(h_y(max(y, y_plaka)), 0.0)
        h[0] = 0.0
        ust = np.c_[z, X_SIM + h][::-1]          # TE(ust) -> LE
        alt = np.c_[z, X_SIM - h][1:]            # LE -> TE(alt)
        return kesit_teli_y(y, np.vstack([ust, alt]))

    teller = [kesit(y) for y in ys]
    plaka = cq.Solid.makeLoft(teller, ruled=False)
    uzanti = cq.Solid.extrudeLinear(cq.Face.makeFromWires(teller[0]), cq.Vector(0, ic_y - ys[0], 0))
    return plaka.fuse(uzanti).clean()


def alt_dengeleyici(meshler, z_te, kalinlik=6.0, ic_y=108.0, n_kesit=60, keskin=False, veri=False):
    """Alt dengeleyici: 6 mm plaka, govdeye yukselen tek egri dis hat, dis hat boyunca tam yarim daire kenar
    (R = kalinlik/2; STL'de R3). Akisa dik (z sabit) kesitlerden loft edilir: her kesit iki dik dogru + altta
    yari elips (yatay yari eksen R, dikey R/cos(phi), phi dis hattin egim acisi; R yaricapli kenarin z-kesiti).
    Plakayi fillet'lemek ortada duz serit birakiyor, boru supurmesi de bu egride guvenilmez: loft temiz
    topoloji veriyor (iki duz yan yuz + kenar yuzu).
    Olculen simetri konturu y > ~84'te gercek R16 kok fillet'ine, sonra govde alt cizgisine gecer; plakanin
    kendi egrisi bunun altindaki kisimdir. Egri oradan son teget yonunde govdenin icine uzatilir: govde
    yuzeyinin hemen altinda bitirmek minik kesisim kenarlari uretip kok fillet'ini bozuyor."""
    P = simetri_konturu(meshler, "alt")
    z_te_olcu = P[np.argmin(P[:, 1]), 0]          # olculen firar kenari; z_te bunun biraz gerisine konabilir
    egri = P[(P[:, 1] < 84.0) & (P[:, 0] > z_te_olcu + 0.3) & (P[:, 0] < 10)]
    egri = egri[np.argsort(egri[:, 0])]
    y_alt = P[:, 1].min()
    spl = make_smoothing_spline(np.r_[z_te, z_te_olcu, egri[:, 0]], np.r_[y_alt, y_alt, egri[:, 1]],
                                lam=5.0)          # y(z)
    z_on = egri[:, 0].max()
    R = kalinlik / 2
    egim_on = float(spl.derivative()(z_on))
    y_on = float(spl(z_on))
    z_uc = z_on + (ic_y - 2 * R - 1.5 - y_on) / egim_on      # uzatma: kesitin ust ucu ic_y'nin altina inmeden

    def dis_hat(z):
        z = np.asarray(z, float)
        return (np.where(z <= z_on, spl(np.minimum(z, z_on)), y_on + egim_on * (z - z_on)),
                np.where(z <= z_on, spl.derivative()(np.minimum(z, z_on)), egim_on))

    zs = z_te + (z_uc - z_te) * 0.5 * (1 - np.cos(np.linspace(0, np.pi, n_kesit)))
    if veri:     # Fusion eskizi icin keskin plakanin simetri duzlemindeki dis hatti (z, y)
        return {"dis_hat": [(float(z), float(dis_hat(z)[0])) for z in zs], "ic_y": ic_y, "kalinlik": kalinlik}
    if keskin:
        # ayni dis hatla keskin kenarli plaka (kok fillet'i bunun uzerinde olusur, bkz. alt_dengeleyici_ekle)
        x0 = X_SIM - R
        noktalar = [cq.Vector(x0, float(dis_hat(z)[0]), z) for z in zs]
        w = cq.Wire.assembleEdges([cq.Edge.makeSpline(noktalar),
                                   cq.Edge.makeLine(noktalar[-1], cq.Vector(x0, ic_y, zs[-1])),
                                   cq.Edge.makeLine(cq.Vector(x0, ic_y, zs[-1]), cq.Vector(x0, ic_y, zs[0])),
                                   cq.Edge.makeLine(cq.Vector(x0, ic_y, zs[0]), noktalar[0])])
        return cq.Solid.extrudeLinear(cq.Face.makeFromWires(w), cq.Vector(kalinlik, 0, 0))
    ts = np.linspace(np.pi / 2, 1.5 * np.pi, 25)
    izgara = TColgp_Array2OfPnt(1, len(zs), 1, len(ts))
    for i, z in enumerate(zs):
        y, e = (float(v) for v in dis_hat(z))
        b = R * np.sqrt(1 + e * e)
        for j, t in enumerate(ts):
            izgara.SetValue(i + 1, j + 1, gp_Pnt(X_SIM - R * np.sin(t), y + b + b * np.cos(t), z))
    # kenar yuzu: yari elips izgarasindan enterpolasyon yuzeyi. Sinir egrileri yalnizca sinir satirina bagli
    # oldugu icin tam olarak x = X_SIM -/+ R ve z = sabit duzlemlerinde kalir (loft'ta 0.5 mm'ye varan sapma
    # dikis toleransini buyutup kok fillet'ini bozuyordu).
    yuzey = GeomAPI_PointsToBSplineSurface()
    yuzey.Interpolate(izgara)
    kenar_yuzu = cq.Face(BRepBuilderAPI_MakeFace(yuzey.Surface(), 1e-6).Face())
    kenarlar = kenar_yuzu.Edges()
    yan = {round(e.Center().x - X_SIM): e for e in kenarlar if e.Length() > 30}       # -3 / +3
    uc = sorted([e for e in kenarlar if e.Length() <= 30], key=lambda e: e.Center().z)  # arka / on yay
    z0, z1 = zs[0], zs[-1]

    def nokta(e, z):
        return min((e.startPoint(), e.endPoint()), key=lambda p: abs(p.z - z))

    def duzlem_yuzu(kenar, normal):
        w = cq.Wire.assembleEdges(kenar)
        return cq.Face(BRepBuilderAPI_MakeFace(gp_Pln(gp_Pnt(*kenar[0].startPoint().toTuple()),
                                                      gp_Dir(*normal)), w.wrapped).Face())

    yuzler = [kenar_yuzu]
    for k, xs in ((-round(R), X_SIM - R), (round(R), X_SIM + R)):
        e = yan[k]
        a0, a1 = nokta(e, z0), nokta(e, z1)
        yuzler.append(duzlem_yuzu([e, cq.Edge.makeLine(a1, cq.Vector(xs, ic_y, z1)),
                                   cq.Edge.makeLine(cq.Vector(xs, ic_y, z1), cq.Vector(xs, ic_y, z0)),
                                   cq.Edge.makeLine(cq.Vector(xs, ic_y, z0), a0)], (1, 0, 0)))
    for e, z in ((uc[0], z0), (uc[1], z1)):
        p_sol, p_sag = sorted((e.startPoint(), e.endPoint()), key=lambda p: p.x)
        yuzler.append(duzlem_yuzu([e, cq.Edge.makeLine(p_sag, cq.Vector(X_SIM + R, ic_y, z)),
                                   cq.Edge.makeLine(cq.Vector(X_SIM + R, ic_y, z), cq.Vector(X_SIM - R, ic_y, z)),
                                   cq.Edge.makeLine(cq.Vector(X_SIM - R, ic_y, z), p_sol)], (0, 0, 1)))
    k = [cq.Vector(X_SIM - R, ic_y, z0), cq.Vector(X_SIM + R, ic_y, z0), cq.Vector(X_SIM + R, ic_y, z1),
         cq.Vector(X_SIM - R, ic_y, z1)]
    yuzler.append(cq.Face.makeFromWires(cq.Wire.makePolygon(k, close=True)))
    dikis = BRepBuilderAPI_Sewing(1e-5)
    for f in yuzler:
        dikis.Add(f.wrapped)
    dikis.Perform()
    kati = ShapeFix_Solid().SolidFromShell(TopoDS.Shell_s(dikis.SewedShape()))
    # duzlem yuzlerin sinirindaki yuzey kenarlarinin duzlem uzerindeki 2B egrileri eksik: onarim tamamlar
    onar = ShapeFix_Shape(kati)
    onar.Perform()
    return cq.Shape.cast(onar.Shape()).Solids()[0]


# ---------------------------------------------------------------- 5. birlesim ve filletler
def fillet_ile_birlestir(a, b, yaricaplar, z_alt=None):
    """a ile b'yi birlestirir, kesisim kenarlarina sirayla denenen yaricaplardan ilk basarili olanla
    fillet uygular. z_alt: govdenin duz kesik arka yuzunde (z < z_alt) kalan kenarlar zincire katilmaz.
    Donus: (kati, kullanilan yaricap veya None = filletsiz birlesim)."""
    op = BRepAlgoAPI_Fuse(a.wrapped, b.wrapped)
    op.Build()
    birlesik = op.Shape()
    kenarlar = [cq.Edge(TopoDS.Edge_s(e)) for e in op.SectionEdges()]
    if z_alt is not None:
        kenarlar = [e for e in kenarlar if e.Center().z > z_alt]
    for r in yaricaplar:
        f = BRepFilletAPI_MakeFillet(birlesik)
        for e in kenarlar:
            f.Add(r, e.wrapped)
        try:
            f.Build()
            if f.IsDone():
                s = cq.Shape.cast(f.Shape())
                if not s.isValid():
                    # fillet cogu zaman olusur ama kucuk topoloji hatalari kalir: ShapeFix ile onarilir
                    onar = ShapeFix_Shape(f.Shape())
                    onar.Perform()
                    s = cq.Shape.cast(onar.Shape())
                if s.isValid() and len(s.Solids()) == 1:
                    return s.Solids()[0], r
        except Exception:
            pass
    return cq.Shape.cast(birlesik), None


def simetrik_tamamla(ucak, dx=0.02):
    """Sag tarafi fillet'lenmis katinin sag yarisini aynalayip dikerek simetrik tam kati uretir.
    Kesim ve ayna duzlemi simetri duzleminin dx kadar sagindadir (x = X_SIM - dx): tam X_SIM'de kesmek
    cekirdek dikisi ve ust dengeleyici hucum kenari duzlem uzerinde yattigi icin kendini kesen bir kesit
    teli uretiyor. Aciklik 2*dx kisalir (0.04 mm). Iki yariyi boolean ile birlestirmek de gecersiz kati
    veriyor; bunun yerine yarinin dis yuzleri ve aynalari dikilir, ortak kenarlar birebir eslesir."""
    xd = X_SIM - dx
    yari = ucak.cut(cq.Solid.makeBox(1000, 400, 1000, cq.Vector(xd, -100, -500)))
    dis = [f for f in yari.Faces() if not (f.geomType() == "PLANE" and abs(f.Center().x - xd) < 1e-4)]
    dikis = BRepBuilderAPI_Sewing(1e-4)
    for f in dis:
        dikis.Add(f.wrapped)
        dikis.Add(f.mirror("YZ", (xd, 0, 0)).wrapped)
    dikis.Perform()
    if dikis.NbFreeEdges():
        raise RuntimeError(f"simetrik dikiste {dikis.NbFreeEdges()} serbest kenar kaldi")
    return cq.Solid(ShapeFix_Solid().SolidFromShell(TopoDS.Shell_s(dikis.SewedShape())))


if __name__ == "__main__":
    os.makedirs(CIKTI, exist_ok=True)
    meshler = [montaj_parcasi(a) for a in GOVDE]
    cekirdek, F, egriler = govde_cekirdegi(meshler)
    np.save(os.path.join(CIKTI, "cekirdek_uydurma.npy"), F)
    bb = cekirdek.BoundingBox()
    print(f"govde cekirdegi: gecerli={cekirdek.isValid()} hacim={cekirdek.Volume() / 1e3:.0f} cm3 "
          f"x[{bb.xmin:.0f},{bb.xmax:.0f}] y[{bb.ymin:.0f},{bb.ymax:.0f}] z[{bb.zmin:.0f},{bb.zmax:.0f}]")
    cq.exporters.export(cq.Workplane().add(cekirdek), os.path.join(CIKTI, "govde_cekirdegi.step"))
    cq.exporters.export(cq.Workplane().add(cekirdek), os.path.join(CIKTI, "govde_cekirdegi.stl"),
                        tolerance=0.1, angularTolerance=0.1)
    if "--sadece-cekirdek" in sys.argv:
        sys.exit(0)

    # dengeleyiciler (olculen firar kenarlari: ust z = -148.5, alt z = -147.3). Alt dengeleyicinin firar kenari
    # cekirdek ucunun gerisine (-148.6) uzatilir: kok fillet'i cekirdegin duz arka yuzune carpmasin.
    ust = ust_dengeleyici(meshler, z_te=-148.53)
    alt = alt_dengeleyici(meshler, z_te=-148.6)
    for ad, s in (("ust_dengeleyici", ust), ("alt_dengeleyici", alt)):
        print(f"{ad}: gecerli={s.isValid()} hacim={s.Volume() / 1e3:.1f} cm3")
        cq.exporters.export(cq.Workplane().add(s), os.path.join(CIKTI, f"{ad}.step"))
    if "--sadece-parcalar" in sys.argv:
        sys.exit(0)

    # STL'den olculen tasarim degerleri: kanat-govde R10, dengeleyici kokleri R16 (bkz. brep_iz.py).
    # Filletler yalnizca sag tarafta yapilir; sol taraf aynalanip dikilir (OCC aynalanmis yuzeylerde
    # fillet olusturamiyor, ikinci kanadi ayni govdeye fillet'lemek de basarisiz).
    # Alt dengeleyicinin tam yuvarlak (R3) kenari ile kok fillet'i OCC'de en fazla R6'da olusuyor; ust
    # dengeleyici y < 178'de plaka kalinliginda govdeye iner, kok fillet'i R16 ile olusur.
    z_alt = cekirdek.BoundingBox().zmin + 0.5
    kanat = cq.importers.importStep(os.path.join(CIKTI, "kanat_sag.step")).val()
    ucak, r = fillet_ile_birlestir(cekirdek, kanat, (10.0, 9.5, 9.0, 8.5, 8.0, 6.0))
    print(f"+ sag kanat: fillet R={r}")
    ucak, r = fillet_ile_birlestir(ucak, alt, (16.0, 12.0, 8.0, 6.0, 5.0), z_alt=z_alt)
    print(f"+ alt dengeleyici: fillet R={r}")
    ucak, r = fillet_ile_birlestir(ucak, ust, (16.0, 12.0, 8.0, 6.0, 4.0), z_alt=z_alt)
    print(f"+ ust dengeleyici: fillet R={r}")
    # dengeleyici firar kenarlari cekirdegin duz arka yuzunun 0.4-0.5 mm gerisinde kalir (STL'deki gercek uc
    # z = -148.53; cekirdek loft'u 0.4 mm onde baslar). Arka duzlemde kesmek ya da firar kenarlarini ayni
    # duzleme getirmek fillet / boolean'i bozuyor.
    ucak = simetrik_tamamla(ucak)
    bb = ucak.BoundingBox()
    print(f"ucak: gecerli={ucak.isValid()} kati={len(ucak.Solids())} hacim={ucak.Volume() / 1e3:.0f} cm3 "
          f"alan={ucak.Area() / 100:.0f} cm2 aciklik={bb.xlen:.1f} uzunluk={bb.zlen:.1f}")
    cq.exporters.export(cq.Workplane().add(ucak), os.path.join(CIKTI, "ucak_oml.step"))
    cq.exporters.export(cq.Workplane().add(ucak), os.path.join(CIKTI, "ucak_oml.stl"),
                        tolerance=0.05, angularTolerance=0.1)
    geri = cq.importers.importStep(os.path.join(CIKTI, "ucak_oml.step")).val()
    print(f"STEP geri okuma: gecerli={geri.isValid()} hacim={geri.Volume() / 1e3:.0f} cm3")
    print("tamam")
