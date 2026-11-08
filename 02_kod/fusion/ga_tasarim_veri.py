"""GA koşusundaki bir tasarımın kesitlerini Fusion için yazar (ga_tasarim_kur.py okur).

Kullanım: py -3.12 fusion/ga_tasarim_veri.py --ad temel_tarama_10 [--sira 1] [--senaryo genel]
  sira: senaryo PI'ya göre geçerli tasarımlar arasındaki sıra (1 = en iyi).
Kesitler tasarim_3b ile aynı geometri (mm; x geriye, y açıklık, z yukarı): yarım kanat istasyonları ve dikey kuyruklar.
Çıktı: 03_cikti/fusion/ga_tasarim.json
"""
import argparse
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import avl_ucan_kanat as au           # noqa: E402
import ga_izle as gi                  # noqa: E402
import nesil_raporu as nr             # noqa: E402
import tasarim_3b as t3               # noqa: E402

CIKTI = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "03_cikti", "fusion")


def _seyrelt(X, Y, Z, n_nokta):
    """Her satırdan çevre boyunca n_nokta nokta (uçlar korunur)."""
    k = np.unique(np.round(np.linspace(0, X.shape[1] - 1, n_nokta)).astype(int))
    return [np.c_[X[i, k], Y[i, k], Z[i, k]].round(3).tolist() for i in range(X.shape[0])]


def _aralikli(satirlar, min_mm=8.0):
    """Açıklıkta birbirine min_mm'den yakın kesitleri at (kırılmada farklı eğimli yakın kesitler loft'u kendisiyle kestirir)."""
    yc = [np.mean(np.array(s)[:, 1]) for s in satirlar]
    tut = [0]
    for i in range(1, len(satirlar)):
        if yc[i] - yc[tut[-1]] >= min_mm or i == len(satirlar) - 1:
            if i == len(satirlar) - 1 and yc[i] - yc[tut[-1]] < min_mm:
                tut.pop()
            tut.append(i)
    return [satirlar[i] for i in tut]


def veri(ad, sira=1, senaryo="genel", n_y=16, n_nokta=31):
    R = gi.oku(ad)
    ref, w = gi.ref_degerler(R), gi.senaryolar()[senaryo]
    V = [nr._ek(r) for r in R if r["gecerli"] and isinstance(r.get("t_dk"), float)]
    for r in V:
        r["PI"] = gi.pi_hesap(r, ref, w)
    V.sort(key=lambda r: -r["PI"])
    r = V[sira - 1]
    P, K = t3.satirdan(r)
    P = au.uc_duzelt(P, K)
    # kesitler = AVL'nin uyarlamalı kesitleri: çizim, analizin gördüğü geometrinin aynısı (doğrusal ara değer
    # gerçek planformdan ≤ 1 mm sapar). Eşit aralıklı kesitler kırılma geçişini atlayıp çizimde sahte köşe yapıyordu.
    ys = au.istasyonlar(P, K)
    kanat = _aralikli(_seyrelt(*t3.kanat_yuzeyi(P, K, ys=ys), n_nokta), min_mm=au.KESIT_MIN_MM)
    # merkez gövde / dış kanat ayrımı: kırılma geçişinin sonu (yk + d); geçiş tümüyle merkez loft'ta kalır,
    # dış kanadın hücum kenarı oradan doğrusal başladığından teğetsiz birleşim köşe yapmaz
    yc = [float(np.mean(np.array(s)[:, 1])) for s in kanat]
    _, yk, yt, _ = au.kontrol_y(P)
    y_gec = yk + min(P["d"], 0.9 * yk, 0.9 * (yt - yk))
    parca = int(np.argmin(np.abs(np.array(yc) - y_gec)))
    kuyruk = [_seyrelt(*s, n_nokta) for s in t3.kuyruk_yuzeyleri(P, K, n=6)]
    ozet = {k: r[k] for k in ("nesil", "PI", "t_dk", "menzil_km", "Vs", "Rmin", "kutle_g", "S_m2", "AR", "Lo")}
    return {"ad": ad, "sira": sira, "senaryo": senaryo, "ozet": ozet, "profiller": K["profil"],
            "kanat": kanat, "kuyruk": kuyruk, "parca": parca, "kesit_y": yc}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--ad", required=True)
    ap.add_argument("--sira", type=int, default=1)
    ap.add_argument("--senaryo", default="genel")
    a = ap.parse_args()
    d = veri(a.ad, a.sira, a.senaryo)
    os.makedirs(CIKTI, exist_ok=True)
    json.dump(d, open(os.path.join(CIKTI, "ga_tasarim.json"), "w", encoding="utf-8"))
    print(d["ozet"], d["profiller"], len(d["kanat"]), "kanat kesiti,", len(d["kuyruk"]), "kuyruk")
