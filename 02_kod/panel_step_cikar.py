"""Gecis modelinin parcalarini fillet'siz ve ayri ayri STEP olarak yazar (Fusion'da elle birlestirme/fillet icin).

gecis_model.py ile ayni kurgu ve olculer; birlesim, fillet, arka kesim ve aynalama yapilmaz:
  govde (burun kesik, kenar fillet'i yok), motor_koku, kanat_sag, kanat_sol (x = X_SIM'de aynasi),
  ust_dengeleyici, alt_dengeleyici (keskin plaka).
Dengeleyiciler ve motor koku, fillet seritleri genis kapak yuzunde bitsin diye Z_SON'un gerisine uzanir;
son adimda z = Z_SON'da duzlemle kesilmeleri gerekir.
Cikti: 03_cikti/oml/paneller/*.step
"""
import json
import os

import cadquery as cq

from gecis_model import PLAN, Z_DENG_UC, Z_MOTOR_ARKA, motor_koku
from govde_cad import GOVDE, X_SIM
from govde_tasarim import alt_dengeleyici
from kesitler import montaj_parcasi
from montaj import KOK
from parametrik_model import Z_SON, govde, govde_kilavuzlari, kanat, ust_dengeleyici_p

CIKTI = os.path.join(KOK, "03_cikti", "oml", "paneller")

if __name__ == "__main__":
    os.makedirs(CIKTI, exist_ok=True)
    with open(PLAN, encoding="utf-8") as f:
        plan = json.load(f)
    meshler = [montaj_parcasi(a) for a in GOVDE]

    g, _, _ = govde(plan, uzat=False, burun_fillet=False)
    mk, _ = motor_koku(plan, govde_kilavuzlari(plan))
    ks = kanat(plan)
    kl = ks.mirror("YZ", (X_SIM, 0, 0))
    u, _ = ust_dengeleyici_p(meshler, z_te=Z_SON, uzatma=12.0, kok_y=160.0, y_merkez=114.0)
    a = alt_dengeleyici(meshler, z_te=Z_DENG_UC, ic_y=120.0, keskin=True)

    for ad, s in (("govde", g), ("motor_koku", mk), ("kanat_sag", ks), ("kanat_sol", kl),
                  ("ust_dengeleyici", u), ("alt_dengeleyici", a)):
        bb = s.BoundingBox()
        print(f"{ad:16s} gecerli={s.isValid()} hacim={s.Volume() / 1e3:7.1f} cm3 "
              f"x {bb.xmin:6.1f}..{bb.xmax:6.1f} y {bb.ymin:6.1f}..{bb.ymax:6.1f} z {bb.zmin:7.1f}..{bb.zmax:6.1f}",
              flush=True)
        cq.exporters.export(cq.Workplane().add(s), os.path.join(CIKTI, ad + ".step"))
    print(f"arka kesim duzlemi z = {Z_SON}, motor koku arka kapagi z = {Z_MOTOR_ARKA}")
