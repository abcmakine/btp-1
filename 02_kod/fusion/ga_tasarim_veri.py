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


def kuyruk_duz(kesitler, firar_oran=0.6):
    """Dikey kuyruk kesitlerini Fusion için düzleştirir: her kesit tek bir z'de (kök, gövde konturunu izleyen eğri
    kesit yerine konturun en alçak noktasında, yani gövdenin içine gömülü), NACA 00xx biçimi aynı; firar açık
    (sıfır kalınlıklı firar ve eğri kök kesiti katı loft'u bozuyor, kuyruk yüzey kalıyordu). Firar yarı kalınlığı
    firara komşu noktanınkinin firar_oran katı: daha kalın açılırsa kesit firarda içe kıvrılıyor ve loft kurulmuyor."""
    z0, z1 = min(p[2] for p in kesitler[0]), float(np.mean([p[2] for p in kesitler[-1]]))
    out = []
    for i, s in enumerate(kesitler):
        z = z0 + (z1 - z0) * i / (len(kesitler) - 1)
        s = [[x, y, z] for x, y, _ in s]
        t = firar_oran * min(abs(s[1][1]), abs(s[-2][1]))
        s[0][1], s[-1][1] = t, -t                             # ilk nokta +y yüzünde, son nokta -y yüzünde
        out.append(s)
    return out


def dogrulama_satirlari(yol):
    """ANN vekil GA'sının AVL doğrulama kaydı (<koşu>_avl_dogrulama.csv) -> AVL'de geçerli tasarımlar, değerleri AVL'ninki."""
    import csv
    out = []
    for d in csv.DictReader(open(yol, encoding="utf-8")):
        if d["avl_gecerli"] != "True":
            continue
        r = {}
        for k, v in d.items():
            if k.startswith(("vekil_", "avl_")):
                continue
            try:
                r[k] = float(v)
            except ValueError:
                r[k] = v
        r.update({k[4:]: float(v) for k, v in d.items() if k.startswith("avl_") and k not in ("avl_gecerli", "avl_neden")
                  and v not in ("", None) and k != "avl_ihlal"})
        r["gecerli"] = True
        out.append(r)
    return out


def veri(ad, sira=1, senaryo="genel", n_y=16, n_nokta=31, dogrulama=None, nesil=None):
    R = gi.oku(ad)
    ref, w = gi.ref_degerler(R), gi.senaryolar()[senaryo]
    if dogrulama:
        R = dogrulama_satirlari(dogrulama)
    V = [nr._ek(r) for r in R if r["gecerli"] and isinstance(r.get("t_dk"), float)
         and (nesil is None or int(r["nesil"]) == nesil)]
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
    kuyruk = [kuyruk_duz(_seyrelt(*s, n_nokta)) for s in t3.kuyruk_yuzeyleri(P, K, n=6)]
    ozet = {k: r[k] for k in ("nesil", "PI", "t_dk", "menzil_km", "Vs", "Rmin", "kutle_g", "S_m2", "AR", "Lo")}
    return {"ad": ad, "sira": sira, "senaryo": senaryo, "ozet": ozet, "profiller": K["profil"],
            "kanat": kanat, "kuyruk": kuyruk, "parca": parca, "kesit_y": yc}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--ad", required=True)
    ap.add_argument("--sira", type=int, default=1)
    ap.add_argument("--senaryo", default="genel")
    ap.add_argument("--dogrulama", help="ANN vekil koşusunun _avl_dogrulama.csv'si: tasarım AVL'de geçerli olanlardan seçilir "
                                        "(--ad yalnız Chupito referansı için)")
    ap.add_argument("--cikti", default="ga_tasarim.json", help="03_cikti/fusion/ altındaki dosya adı")
    ap.add_argument("--nesil", type=int, help="yalnız bu nesilde bulunan tasarımlar arasından seç")
    a = ap.parse_args()
    d = veri(a.ad, a.sira, a.senaryo, dogrulama=a.dogrulama, nesil=a.nesil)
    if a.dogrulama:
        d["kaynak"] = a.dogrulama
    os.makedirs(CIKTI, exist_ok=True)
    json.dump(d, open(os.path.join(CIKTI, a.cikti), "w", encoding="utf-8"))
    print(d["ozet"], d["profiller"], len(d["kanat"]), "kanat kesiti,", len(d["kuyruk"]), "kuyruk")
