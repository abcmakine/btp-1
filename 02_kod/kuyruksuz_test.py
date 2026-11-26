"""Kuyruksuz test: bir GA koşusunun en iyi geçerli tasarımlarından dikey kuyrukları kaldırıp (u_h = a_h = 0) yeniden
değerlendirir. Hangi kısıtın bozulduğunu (C_nβ, hacim, ...) ve PI değişimini gösterir.

Kullanım: py -3.12 kuyruksuz_test.py --ad temel_tarama_11 [--n 40] [--isci 8]
Çıktı: 03_cikti/ga/kuyruksuz_<ad>.csv ve ekrana özet.
"""
import argparse
import csv
import os
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import ga
import yollar
import ga_izle as gi

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--ad", required=True)
    ap.add_argument("--n", type=int, default=40)
    ap.add_argument("--isci", type=int, default=8)
    ap.add_argument("--senaryo", default="genel")
    a = ap.parse_args()
    R = gi.oku(a.ad)
    ref, w = gi.ref_degerler(R), gi.senaryolar()[a.senaryo]
    V = [r for r in R if r["gecerli"] and isinstance(r.get("t_dk"), float)]
    for r in V:
        r["PI"] = gi.pi_hesap(r, ref, w)
    V.sort(key=lambda r: -r["PI"])
    sec, gorulen = [], set()
    for r in V:                                            # aynı tasarımın kopyalarını atla
        k = round(r["PI"], 5)
        if k not in gorulen:
            gorulen.add(k); sec.append(r)
        if len(sec) == a.n:
            break
    iu, ia = ga._AD.index("u_h"), ga._AD.index("a_h")
    XS, ZS = [], []
    for r in sec:
        x = np.array([r[k] for k in ga._AD], float)
        z = np.array([ga.KESIKLI[i][1].index(r[ga.KESIKLI[i][0]]) for i in range(len(ga.KESIKLI))])
        x[iu] = x[ia] = 0.0
        XS.append(x); ZS.append(z)
    with ProcessPoolExecutor(a.isci) as ex:
        D = list(ex.map(ga._degerlendir, zip(XS, ZS)))
    satir, nedenler = [], Counter()
    for r, d in zip(sec, D):
        pi_y = gi.pi_hesap(d, ref, w) if d.get("gecerli") and isinstance(d.get("t_dk"), float) else None
        for n_ in d.get("neden", []):
            nedenler[n_.split(":")[0].split("(")[0].strip()[:40]] += 1
        satir.append({"PI_kuyruklu": round(r["PI"], 4), "PI_kuyruksuz": round(pi_y, 4) if pi_y else "",
                      "Cnb_kuyruklu": r.get("Cnb"), "Cnb_kuyruksuz": d.get("Cnb"), "u_h": r["u_h"], "a_h": r["a_h"],
                      "Lo": r["Lo"], "dihedral3": r["dihedral3"], "kutle_kuyruklu": r["kutle_g"],
                      "kutle_kuyruksuz": d.get("kutle_g"), "t_kuyruksuz": d.get("t_dk"), "t_kuyruklu": r["t_dk"],
                      "neden": "; ".join(d.get("neden", []))})
    yol = os.path.join(yollar.kosu_klasoru(a.ad) or ga.KLASOR, f"kuyruksuz_{a.ad}.csv")
    with open(yol, "w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, satir[0].keys()); wr.writeheader(); wr.writerows(satir)
    gec = [s for s in satir if s["PI_kuyruksuz"] != ""]
    print(f"{len(sec)} tasarım: kuyruksuz geçerli {len(gec)}")
    if gec:
        dp = [s["PI_kuyruksuz"] - s["PI_kuyruklu"] for s in gec]
        print(f"  PI değişimi (geçerlilerde): medyan {np.median(dp):+.4f}, en iyi {max(dp):+.4f}")
    cn = [(s["Cnb_kuyruklu"], s["Cnb_kuyruksuz"]) for s in satir if s["Cnb_kuyruksuz"] is not None]
    if cn:
        print(f"  C_nβ medyanı: kuyruklu {np.median([c[0] for c in cn]):.4f} → kuyruksuz {np.median([c[1] for c in cn]):.4f}"
              f" (sınır {ga.pu.CNB_MIN})")
    print("  bozulan kısıtlar:", dict(nedenler.most_common(8)))
    print(yol)
