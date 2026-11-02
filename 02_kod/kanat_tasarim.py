"""Kanadi CAD cizerinin kuracagi gibi kurar: tek profil + planform eskizi.

Ozellikler (govde cercevesi: burun +z, ust +y, sag kanat -x, simetri x = 742.4):
  profil    : kanat_parametre.json'daki tek (ortalama) CST profili; aciklik boyunca ayni, veterle olceklenir.
  firar k.  : uctan koke tek bir dogru; govde icinde de ayni dogru uzerinde devam eder.
  hucum k.  : olculen planform egrisi (ortada hafif ok acili, uca dogru yuvarlanan, kokte R ~ 52 mm yayla
              one kivrilan) yumusatma spline'i olarak; govde icinde (x > 694) son egimle uzatilir.
  on gorunus: burulma ~0 (0.05 deg); LE yuksekligi x >= 375'te sabit (~117.5), uca dogru son ~50 mm'de
              ~5.5 mm yukari kivrilir -> olculen LE yuksekligi yumusatma spline'i.
  kanat govde cekirdeginin icine (x = 732) kadar uzanir; kanat-govde gecisi govde_tasarim.py'de fillet ile.
Cikti: 03_cikti/oml/tasarim/kanat_sag.step, kanat_sol.step (+ sapma raporu).
"""
import json
import os

import cadquery as cq
import numpy as np
import trimesh
from scipy.interpolate import make_smoothing_spline

from kanat_cad import kesit_teli
from kanat_parametre import kesit_from_param
from kesitler import dis_kontur, montaj_parcasi
from montaj import KOK

OML = os.path.join(KOK, "03_cikti", "oml")
CIKTI = os.path.join(OML, "tasarim")
X_SIM = 742.4
X_IC = 732.0          # kanadin govde icinde bittigi istasyon (cekirdegin icinde)
# kok hucum kenari: kanat paneli bitiminden (683.8) sonra govde parcasinda olculen noktalar
LE_KOK = {684.0: 127.6, 686.0: 130.3, 688.0: 133.6, 690.0: 136.8, 692.0: 141.1, 694.0: 146.0}


def planform(par):
    """(le(x), te(x)) fonksiyonlari."""
    x = np.array(par["istasyon_x"])
    le, te = np.array(par["le_z"]), np.array(par["te_z"])
    m = np.isfinite(te) & (x > 380) & (x < 640)
    te_dogru = np.polyfit(x[m], te[m], 1)
    ok = np.isfinite(le) & (x < 683.0)
    X = np.r_[x[ok], list(LE_KOK)]
    Z = np.r_[le[ok], list(LE_KOK.values())]
    s = np.argsort(X)
    le_spl = make_smoothing_spline(X[s], Z[s], lam=1.0)
    egim = float(le_spl.derivative()(694.0))

    def le_f(xx):
        xx = np.asarray(xx, float)
        return np.where(xx <= 694.0, le_spl(np.minimum(xx, 694.0)), le_spl(694.0) + egim * (xx - 694.0))

    return le_f, (lambda xx: np.polyval(te_dogru, xx)), te_dogru


def on_gorunus_le(meshler, x_uc):
    """On gorunus eskizi: LE yuksekligi y(x). Kesitlerin en on (max z) noktasindan olculur."""
    xs = np.r_[x_uc + 0.8 + 50 * (1 - np.cos(np.linspace(0, np.pi / 2, 18))), np.arange(380, 681, 15.0)]
    Y = []
    for x in xs:
        uv = dis_kontur(meshler, "x", x, kapama=1.2)
        Y.append(uv[np.argmax(uv[:, 0]), 1])
    spl = make_smoothing_spline(xs, np.array(Y), lam=5.0)
    return lambda xx: float(spl(min(float(xx), 680.0)))


def istasyonlar(x_uc):
    uc = x_uc + 0.4 + 60 * (1 - np.cos(np.linspace(0, np.pi / 2, 22)))   # uca dogru sik
    orta = np.arange(uc[-1] + 10, 684.0, 10.0)
    return np.r_[uc, orta, 684.0], np.array([690.0, 696.0, 704.0, 714.0, 724.0, X_IC])


if __name__ == "__main__":
    with open(os.path.join(OML, "kanat_parametre.json"), encoding="utf-8") as f:
        par = json.load(f)
    le_f, te_f, te_dogru = planform(par)
    prof, burulma = par["profil"], par["burulma_deg"]
    kanat_stl = [montaj_parcasi(a) for a in ("kanat_ic_sag", "kanat_uc_sag", "elevon_sag")]
    le_y = on_gorunus_le(kanat_stl, par["x_uc"])
    dis, ic = istasyonlar(par["x_uc"])
    print(f"firar kenari dogrusu: egim {te_dogru[0]:.4f}; kok veteri (x=684) {le_f(684.0) - te_f(684.0):.1f} mm")

    def tel(x, sol=False):
        uv = kesit_from_param(prof, float(le_f(x)), le_y(x), float(le_f(x) - te_f(x)), burulma, n=80)
        return kesit_teli(2 * X_SIM - x if sol else x, uv)

    # tek loft: planform egrileri koke kadar surekli (LE egimi govde icinde ayni egimle devam eder).
    # Sol kanat aynalanmaz, ayni eskizden simetrik konumda yeniden loft edilir: OCC'nin aynalamada
    # urettigi sol elli yuzeylerde kanat-govde fillet'i hic olusmuyor.
    sag = cq.Solid.makeLoft([tel(x) for x in np.r_[dis, ic]], ruled=False)
    sol = cq.Solid.makeLoft([tel(x, sol=True) for x in np.r_[dis, ic]], ruled=False)
    print(f"kanat: {len(dis)} + {len(ic)} kesit, gecerli={sag.isValid()}, hacim={sag.Volume() / 1e3:.1f} cm3")
    os.makedirs(CIKTI, exist_ok=True)
    cq.exporters.export(cq.Workplane().add(sag), os.path.join(CIKTI, "kanat_sag.step"))
    cq.exporters.export(cq.Workplane().add(sol), os.path.join(CIKTI, "kanat_sol.step"))
    cq.exporters.export(cq.Workplane().add(sag), os.path.join(CIKTI, "kanat_sag.stl"), tolerance=0.05)
    geri = cq.importers.importStep(os.path.join(CIKTI, "kanat_sag.step")).val()
    print(f"STEP geri okuma: gecerli={geri.isValid()}")

    # sapma: kanat panelleri STL dis yuzeyi -> CAD (yalnizca kanat paneli bolgesi, x < 683)
    cad = trimesh.load(os.path.join(CIKTI, "kanat_sag.stl"))
    stl = trimesh.util.concatenate(kanat_stl)
    ornek, _ = trimesh.sample.sample_surface(stl, 30000, seed=5)
    _, d, _ = trimesh.proximity.closest_point(cad, ornek)
    for ad, m in (("tum", d < 3.0), ("kok x>640", (d < 3.0) & (ornek[:, 0] > 640)),
                  ("uc x<380", (d < 3.0) & (ornek[:, 0] < 380))):
        print(f"STL -> CAD sapmasi ({ad}, {m.sum()} nokta): medyan {np.median(d[m]):.2f} mm, "
              f"%90 {np.percentile(d[m], 90):.2f} mm, %99 {np.percentile(d[m], 99):.2f} mm")
    print("tamam")
