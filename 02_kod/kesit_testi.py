"""İP-1: AVL kesit yerleşimi testi — eski kosinüs dağılımı ile geometriye göre uyarlamalı yerleşimin karşılaştırılması.

AVL iki kesit arasını doğrusal birleştirir; girdap şeritleri kesitlerden bağımsızdır (SERIT_MM). Kesitlerin tek işi
geometriyi tarif etmektir. Her tasarım üç kesit yerleşimiyle, AYNI girdap çözünürlüğünde (varsayılan GA çözünürlüğü: 6 veter girdabı,
10 mm şerit; --nchord/--serit ile doğrulama çözünürlüğü) değerlendirilir; fark kesit yerleşiminden gelir (her kesit
aralığında en az bir şerit olduğundan çok sık kesitte şeritler de daralır):
  kosinus    : eski dağılım (31 kesit; merkezde 4 sabit, dış kanatta uca sıklaşan yarım kosinüs + zorunlu noktalar)
  uyarlamali : zorunlu kesitler + doğrusal ara değerin sapması 1 mm'nin altına inene kadar en büyük sapmaya kesit
  referans   : uyarlamalı, tolerans 0.1 mm (gerçek geometriye en yakın)
Ölçüt: kosinüs ve uyarlamalı sonuçların referanstan sapması (nötr nokta, C_nβ, C_lβ, (L/D)max, süre, menzil, V_s,
R_min, seyir elevonu), geçerlilik değişimi, kesit sayısı ve süre.

Kullanım: py -3.12 kesit_testi.py --ad havuz --n 200   -> 03_cikti/kesit_testi/
"""
import argparse
import json
import os
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import ga
import ga_izle as gi
import performans_uk as pu
import tasarim_3b as t3
from montaj import KOK

CIKTI = os.path.join(KOK, "03_cikti", "kesit_testi")
YONTEMLER = {"kosinus": ("kosinus", None), "uyarlamali": ("uyarlamali", 1.0), "referans": ("uyarlamali", 0.1)}
BUYUKLUK = ["Xnp_mm", "Cnb", "Clb", "LDmax", "t_dk", "menzil_km", "Vs", "Rmin", "elevon_seyir"]


def _tek(arg):
    i, r, nchord, serit = arg
    P, K = t3.satirdan(r)
    pu.au.NCHORD, pu.au.SERIT_MM = nchord, serit
    pu.au.KESIT_MAX = 120
    klasor = os.path.join(pu.KLASOR, f"kt_{os.getpid()}")
    out = {"i": i}
    for ad, (yontem, tol) in YONTEMLER.items():
        pu.au.KESIT_YONTEM = yontem
        if tol is not None:
            pu.au.KESIT_TOL_MM = tol
        ys = pu.au.istasyonlar(P, K)
        h = pu.au.kesit_hatasi(P, K, ys)
        t0 = time.time()
        try:
            d = pu.degerlendir(P, K, klasor=klasor)
        except Exception as e:
            d = {"gecerli": False, "neden": [str(e)]}
        out[ad] = {"sure_s": time.time() - t0, "n_kesit": len(ys), "hata_mm": max(h.values()), **h,
                   "gecerli": bool(d.get("gecerli")), **{k: d.get(k) for k in BUYUKLUK}}
    return out


def ozet(S):
    oz = {}
    for ad in ("kosinus", "uyarlamali"):
        o = {"n_kesit_ort": float(np.mean([s[ad]["n_kesit"] for s in S])),
             "sure_ort_s": float(np.mean([s[ad]["sure_s"] for s in S])),
             "geometri_hata_medyan_mm": float(np.median([s[ad]["hata_mm"] for s in S])),
             "geometri_hata_max_mm": float(np.max([s[ad]["hata_mm"] for s in S])),
             "gecerlilik_degisen": int(sum(s[ad]["gecerli"] != s["referans"]["gecerli"] for s in S))}
        for k in BUYUKLUK:
            fark = []
            for s in S:
                a, b = s[ad].get(k), s["referans"].get(k)
                if isinstance(a, (int, float)) and isinstance(b, (int, float)) and a is not None and b is not None:
                    fark.append(abs(a - b) if k in ("elevon_seyir", "Xnp_mm") else abs(a - b) / max(abs(b), 1e-9) * 100)
            o[k] = {"medyan": float(np.median(fark)), "p95": float(np.percentile(fark, 95)), "max": float(np.max(fark))} \
                if fark else None
        oz[ad] = o
    oz["referans"] = {"n_kesit_ort": float(np.mean([s["referans"]["n_kesit"] for s in S])),
                      "sure_ort_s": float(np.mean([s["referans"]["sure_s"] for s in S]))}
    return oz


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--ad", default="havuz")
    ap.add_argument("--n", type=int, default=200)
    ap.add_argument("--isci", type=int, default=6)
    ap.add_argument("--nchord", type=int, default=ga.GA_NCHORD)        # varsayılan: GA çözünürlüğü (GA'nın gördüğü)
    ap.add_argument("--serit", type=float, default=ga.GA_SERIT)
    a = ap.parse_args()
    CIKTI = os.path.join(CIKTI, f"c{a.nchord}_s{a.serit:g}")
    os.makedirs(CIKTI, exist_ok=True)
    R = [r for r in gi.oku(a.ad) if r["gecerli"]]
    rng = np.random.default_rng(3)
    sec = rng.choice(len(R), min(a.n, len(R)), replace=False)
    S = []
    with ProcessPoolExecutor(a.isci) as ex:
        for j, s in enumerate(ex.map(_tek, [(int(i), R[int(i)], a.nchord, a.serit) for i in sec])):
            S.append(s)
            if (j + 1) % 20 == 0:
                print(f"{j+1}/{len(sec)}", flush=True)
    json.dump(S, open(os.path.join(CIKTI, "sonuclar.json"), "w"), default=float)
    oz = ozet(S)
    json.dump(oz, open(os.path.join(CIKTI, "ozet.json"), "w"), indent=1, ensure_ascii=False)
    print(json.dumps(oz, indent=1, ensure_ascii=False))
