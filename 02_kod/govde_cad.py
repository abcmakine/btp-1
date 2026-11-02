"""Referans govdenin dis yuzeyini (OML) parcalara ayirarak kurar ve kanatla birlestirir.

Parcalar (govde cercevesi: burun +z, ust +y, sag kanat -x, simetri x = 742.4):
  ana govde      : z-kesitleri; delik/kanal kapatma + ince dengeleyicileri 'acma' ile ayiklama.
                   Kalin govde-kanat gecisi govdenin parcasi olarak kalir; ince firar kenari
                   bolgesini kanat kok kesitinin govde icine uzatilmasi (kanat_cad.py) kapatir.
                   Burunda dis bukey zarf: alttaki kamera acikligi kamera yuzeyi hizasinda kapanir.
  ust dengeleyici: y-kesitleri (172 -> uc), kontur dogrudan; govde icine uzatilir
  alt dengeleyici: y-kesitleri (84 -> uc), kontur dogrudan; govde icine uzatilir
Cikti: 03_cikti/oml/ucak_oml.step (+ .stl) ve parca STEP'leri.
"""
import os
import sys

import cadquery as cq
import numpy as np
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

from kanat_cad import kesit_teli
from kesitler import montaj_parcasi
from montaj import KOK

CIKTI = os.path.join(KOK, "03_cikti", "oml")
X_SIM = 742.4
GOVDE = ("govde_03", "govde_04", "govde_07", "govde_08", "kapak_01", "kapak_06")


def poligon_birlesimi(meshler, eksen, deger, uv_idx, kirp=None):
    i = "xyz".index(eksen)
    n = np.zeros(3)
    n[i] = 1
    pol = []
    for m in meshler:
        if not (m.bounds[0][i] < deger < m.bounds[1][i]):
            continue
        k = m.section(plane_origin=n * deger, plane_normal=n)
        if k is None:
            continue
        for h in k.discrete:
            if len(h) > 3:
                p = Polygon(h[:, uv_idx]).buffer(0)
                if p.area > 0.5:
                    pol.append(p)
    if not pol:
        return None
    g = unary_union(pol)
    if kirp is not None:
        g = g.intersection(box(*kirp))
    return g


def en_buyuk(g):
    if g is None or g.is_empty:
        return None
    if g.geom_type != "Polygon":
        g = max(getattr(g, "geoms", [g]), key=lambda p: p.area)
    return Polygon(g.exterior)


def kapali_tel_3b(noktalar3):
    p = [cq.Vector(*q) for q in noktalar3]
    return cq.Wire.assembleEdges([cq.Edge.makeSpline(p, periodic=True, tol=1e-4)])


def govde_kesiti(meshler, z, kapama, acma, n=96, zarf=False):
    """zarf=True: dis bukey zarf (burun: alttaki kamera acikligi kamera yuzeyi hizasinda kapanir)."""
    g = poligon_birlesimi(meshler, "z", z, [0, 1])
    if g is None:
        return None
    if zarf:
        g = g.convex_hull
    else:
        g = en_buyuk(g.buffer(kapama, join_style=1).buffer(-kapama, join_style=1))
        g = en_buyuk(g.buffer(-acma, join_style=1).buffer(acma, join_style=1))
    if g is None or g.area < 20:
        return None
    halka = np.asarray(g.exterior.coords)[:-1]
    if Polygon(halka).exterior.is_ccw is False:
        halka = halka[::-1]
    # baslangic: simetri eksenine en yakin ust nokta (tum kesitlerde ayni yer)
    aday = np.where(np.abs(halka[:, 0] - X_SIM) < max(3.0, 0.1 * np.ptp(halka[:, 0])))[0]
    bas = aday[np.argmax(halka[aday, 1])] if len(aday) else np.argmax(halka[:, 1])
    halka = np.roll(halka, -bas, axis=0)
    kapali = np.vstack([halka, halka[:1]])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(kapali, axis=0), axis=1))]
    t = np.linspace(0, s[-1], n, endpoint=False)
    xy = np.c_[np.interp(t, s, kapali[:, 0]), np.interp(t, s, kapali[:, 1])]
    return np.c_[xy, np.full(n, z)]


def yumusat(K, esit_aralikli, harmonik=24, pencere=5):
    """Govde kesitlerini (S, n, 3) yuzey burusuklugunu gidermek icin yumusatir.
    1) her kesitte x(s), y(s) Fourier serisinin ilk `harmonik` terimi tutulur;
    2) esit aralikli istasyonlarda ayni indisli noktalar eksen boyunca Savitzky-Golay ile suzulur."""
    from scipy.signal import savgol_filter
    K = K.copy()
    F = np.fft.rfft(K[:, :, :2], axis=1)
    F[:, harmonik + 1:, :] = 0
    K[:, :, :2] = np.fft.irfft(F, n=K.shape[1], axis=1)
    i = np.where(esit_aralikli)[0]
    if len(i) >= pencere:
        K[i, :, :2] = savgol_filter(K[i, :, :2], pencere, 2, axis=0)
    return K


def profil_kesiti(g, n_yari=60, te_tol=0.3):
    """Profil benzeri kesit (u: veter, burun +u) -> TE(ust) -> LE -> TE(alt) noktalari.

    Kontur dogrudan kullanilir (CST yok): kare kesik firar kenarli plakalar icin de calisir.
    Her yari, LE ve TE yakininda sik (kosinus) olacak sekilde yay uzunluguna gore orneklenir;
    boylece tum kesitlerde nokta eslesmesi tutarli olur.
    """
    halka = np.asarray(en_buyuk(g).exterior.coords)[:-1]
    i_le = int(np.argmax(halka[:, 0]))
    arka = np.where(halka[:, 0] < halka[:, 0].min() + te_tol)[0]
    i_ust = int(arka[np.argmax(halka[arka, 1])])
    i_alt = int(arka[np.argmin(halka[arka, 1])])

    def yol(a, b):
        """Halka uzerinde a'dan b'ye, LE'den gecen yon."""
        n = len(halka)
        ileri = [(a + k) % n for k in range((b - a) % n + 1)]
        geri = [(a - k) % n for k in range((a - b) % n + 1)]
        return ileri if i_le in ileri else geri

    def ornekle(idx):
        p = halka[idx]
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        t = s[-1] * 0.5 * (1 - np.cos(np.linspace(0, np.pi, n_yari)))
        return np.c_[np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])]

    ust = ornekle(yol(i_ust, i_le))
    alt = ornekle(yol(i_le, i_alt))
    return np.vstack([ust, alt[1:]])


if __name__ == "__main__":
    os.makedirs(CIKTI, exist_ok=True)
    meshler = [montaj_parcasi(a) for a in GOVDE]
    zmin = min(m.bounds[0][2] for m in meshler)
    zmax = max(m.bounds[1][2] for m in meshler)

    # --- ana govde
    zs = np.r_[np.linspace(zmin + 0.4, 280, 34),
               zmax - 0.4 - (zmax - 0.4 - 285) * (1 - np.cos(np.linspace(0, np.pi / 2, 16)))[::-1]]
    kesitler, duzgun = [], []
    for z in zs:
        burun = z > 283
        # kapama 6: kanat cubugu kanalini (~8 mm) kapatir; acma 6: ince dengeleyicileri ayiklar,
        # kalin govde-kanat gecisini (kok gecisi) govdenin parcasi olarak birakir
        kesit = govde_kesiti(meshler, z, kapama=6.0, acma=6.0, zarf=burun)
        if kesit is not None:
            kesitler.append(kesit)
            duzgun.append(not burun)
    kesitler = yumusat(np.array(kesitler), np.array(duzgun))
    teller = [kapali_tel_3b(k) for k in kesitler]
    ana = cq.Solid.makeLoft(teller, ruled=False)
    print(f"ana govde: {len(teller)} kesit, gecerli={ana.isValid()}, hacim={ana.Volume() / 1e3:.0f} cm3")

    # --- dikey dengeleyiciler (y-kesitleri, u=z, v=x); govde parcasi disinda kalan bolge
    def dengeleyici(ys, ic_y):
        kirp = (-200, X_SIM - 30, 5, X_SIM + 30)   # (zmin, xmin, zmax, xmax) - u,v sirasi
        uvs = []
        for y in ys:
            g = poligon_birlesimi(meshler, "y", y, [2, 0], kirp=kirp)
            uvs.append(profil_kesiti(g))
        tel = [kesit_teli_y(ic_y, uvs[0])] + [kesit_teli_y(y, uv) for y, uv in zip(ys, uvs)]
        return cq.Solid.makeLoft(tel, ruled=False)

    def kesit_teli_y(y, uv):
        uv = np.asarray(uv)
        adim = np.linalg.norm(np.diff(uv, axis=0), axis=1)
        uv = uv[np.r_[True, adim > 1e-3]]
        p = [cq.Vector(v, y, u) for u, v in uv]
        kenar = [cq.Edge.makeSpline(p, tol=1e-4)]
        if (p[0] - p[-1]).Length > 1e-3:
            kenar.append(cq.Edge.makeLine(p[-1], p[0]))
        return cq.Wire.assembleEdges(kenar)

    ust_y = max(m.bounds[1][1] for m in meshler)
    alt_y = min(m.bounds[0][1] for m in meshler)
    ust = dengeleyici(np.linspace(172, ust_y - 0.6, 10), 148.0)
    alt = dengeleyici(np.linspace(84, alt_y + 0.6, 7), 100.0)
    print(f"ust dengeleyici: gecerli={ust.isValid()}, alt dengeleyici: gecerli={alt.isValid()}")

    # --- kanatlar ve birlesim
    kanat_sag = cq.importers.importStep(os.path.join(CIKTI, "kanat_sag.step")).val()
    kanat_sol = cq.importers.importStep(os.path.join(CIKTI, "kanat_sol.step")).val()
    parcalar = {"ana_govde": ana, "ust_dengeleyici": ust, "alt_dengeleyici": alt}
    for ad, s in parcalar.items():
        bb = s.BoundingBox()
        print(f"  {ad:16s} gecerli={s.isValid()} hacim={s.Volume() / 1e3:7.1f} cm3  "
              f"x[{bb.xmin:.0f},{bb.xmax:.0f}] y[{bb.ymin:.0f},{bb.ymax:.0f}] z[{bb.zmin:.0f},{bb.zmax:.0f}]")
        cq.exporters.export(cq.Workplane().add(s), os.path.join(CIKTI, f"{ad}.step"))
        cq.exporters.export(cq.Workplane().add(s), os.path.join(CIKTI, f"{ad}.stl"),
                            tolerance=0.2, angularTolerance=0.2)
    if "--sadece-parcalar" in sys.argv:
        sys.exit(0)
    ucak = ana.fuse(ust, alt, kanat_sag, kanat_sol, glue=False).clean()
    print(f"birlesik ucak: gecerli={ucak.isValid()}, kati sayisi={len(ucak.Solids())}, "
          f"hacim={ucak.Volume() / 1e3:.0f} cm3")
    cq.exporters.export(cq.Workplane().add(ucak), os.path.join(CIKTI, "ucak_oml.step"))
    cq.exporters.export(cq.Workplane().add(ucak), os.path.join(CIKTI, "ucak_oml.stl"),
                        tolerance=0.15, angularTolerance=0.15)
    print("tamam")
