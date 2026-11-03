"""İP-1: GA sonucunun yüksek çözünürlükle doğrulanması.

Veri setindeki geçerli tasarımlardan Pareto cephesi (4 amaç) ve her senaryonun en iyisi seçilir; bunlar AVL'de daha
sık girdap ağıyla (varsayılan 8 × 8 mm; 12 × 5 mm ile C_Di farkı %0.1) yeniden değerlendirilir. Düşük ve yüksek
çözünürlük değerleri, farkları ve sıralama tutarlılığı (Spearman) yazılır.
Kullanım: py -3.12 ga_dogrula.py --ad kosu1 [--nchord 8 --serit 8 --isci 6]
"""
import argparse
import csv
import json
import os
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scipy.stats import spearmanr

import ga
import ga_izle
import performans_uk as pu

ALAN = ["t_dk", "menzil_km", "Vs", "Rmin", "Cnb", "SM", "elevon_seyir", "LDmax", "CLmax"]


def _yeniden(arg):
    x, z, nc, sm = arg
    pu.au.NCHORD, pu.au.SERIT_MM = nc, sm
    P, K = ga.coz(x, z)
    return pu.degerlendir(P, K, klasor=os.path.join(pu.KLASOR, f"is_d{os.getpid()}"))


def calistir(ad, nc, sm, isci):
    R = ga_izle.oku(ad)
    ref = ga_izle.ref_degerler(R)
    V = [r for r in R if r["gecerli"]]
    F = np.array([[-r["t_dk"], -r["menzil_km"], r["Vs"], r["Rmin"]] for r in V])
    sec = set(ga_izle.pareto(F))
    for w in pu.SENARYO.values():
        sec.add(int(np.argmax([ga_izle.pi_hesap(r, ref, w) for r in V])))
    S = [V[i] for i in sorted(sec)]
    adlar = [k for k, _ in ga.SUREKLI]
    args = [(np.array([r[k] for k in adlar]),
             np.array([ga.KESIKLI[i][1].index(r.get(ga.KESIKLI[i][0]) or "naca0009") for i in range(len(ga.KESIKLI))]), nc, sm) for r in S]
    with ProcessPoolExecutor(isci) as ex:
        D = list(ex.map(_yeniden, args))
    sat = []
    for r, d in zip(S, D):
        s = {"nesil": int(r["nesil"]), "gecerli_yuksek": d.get("gecerli"), "neden_yuksek": "; ".join(d.get("neden", []))}
        for k in ALAN:
            s[k + "_dusuk"] = r[k]; s[k + "_yuksek"] = d.get(k, np.nan)
        for sen, w in pu.SENARYO.items():
            s["PI_" + sen + "_dusuk"] = ga_izle.pi_hesap(r, ref, w)
            s["PI_" + sen + "_yuksek"] = ga_izle.pi_hesap(d, ref, w) if "t_dk" in d else np.nan
        s["tasarim"] = ga_izle._kimlik(r)
        sat.append(s)
    yol = os.path.join(ga.KLASOR, f"{ad}_dogrulama.csv")
    with open(yol, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(sat[0])); w.writeheader(); w.writerows(sat)
    ozet = {"n": len(sat), "yuksekte_gecerli": sum(bool(s["gecerli_yuksek"]) for s in sat)}
    for k in ["t_dk", "menzil_km", "Vs", "Rmin", "Cnb"]:
        a = np.array([s[k + "_dusuk"] for s in sat]); b = np.array([s[k + "_yuksek"] for s in sat], float)
        m = np.isfinite(b)
        ozet[k] = {"ort_fark_%": float(np.mean((b[m] - a[m]) / a[m]) * 100),
                   "en_buyuk_fark_%": float(np.max(np.abs((b[m] - a[m]) / a[m])) * 100),
                   "spearman": float(spearmanr(a[m], b[m]).statistic)}
    json.dump(ozet, open(os.path.join(ga.KLASOR, f"{ad}_dogrulama_ozet.json"), "w"), indent=1)
    return ozet


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--ad", default="kosu1")
    ap.add_argument("--nchord", type=int, default=8)
    ap.add_argument("--serit", type=float, default=8.0)
    ap.add_argument("--isci", type=int, default=6)
    a = ap.parse_args()
    print(json.dumps(calistir(a.ad, a.nchord, a.serit, a.isci), indent=1, ensure_ascii=False))
