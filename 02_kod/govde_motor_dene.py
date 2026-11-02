"""Gecis plani v2 testi: gövde (onden arkaya loft) U motor koku (arkadan one silindir) + gecis fillet'i.
Kullanim: py -3.12 govde_motor_dene.py R      (R = 0: filletsiz)
Cikti: 03_cikti/oml/gecis_test/govde_motor_R{R}.step/.stl"""
import json
import os
import sys
import time

import cadquery as cq

from govde_cad import X_SIM
from govde_tasarim import fillet_ile_birlestir
from montaj import KOK
from parametrik_model import Z_UZAT, govde

PLAN = os.path.join(KOK, "03_cikti", "oml", "plan", "gecis_plan.json")
CIKTI = os.path.join(KOK, "03_cikti", "oml", "gecis_test")


def motor_koku(plan):
    m = plan["motor_koku"]
    return cq.Solid.makeCylinder(m["R"], m["z_on"] - Z_UZAT, cq.Vector(m["x"], m["yc"], Z_UZAT), cq.Vector(0, 0, 1))


if __name__ == "__main__":
    R = float(sys.argv[1])
    os.makedirs(CIKTI, exist_ok=True)
    plan = json.load(open(PLAN, encoding="utf-8"))
    t0 = time.time()
    g, _, r_burun = govde(plan)
    g = g.Solids()[0] if hasattr(g, "Solids") else g
    print(f"gövde: gecerli {g.isValid()}  burun R {r_burun}  ({time.time() - t0:.0f} s)", flush=True)
    m = motor_koku(plan)
    t0 = time.time()
    s, r = fillet_ile_birlestir(g, m, [R] if R > 0 else [])
    print(f"birlesim + fillet R{R}: kullanilan {r}  gecerli {s.isValid()}  kati {len(s.Solids())}  "
          f"hacim {s.Volume() / 1e3:.0f} cm3  ({time.time() - t0:.0f} s)", flush=True)
    ad = os.path.join(CIKTI, f"govde_motor_R{R:g}")
    cq.exporters.export(s, ad + ".step")
    cq.exporters.export(s, ad + ".stl", tolerance=0.05, angularTolerance=0.1)
