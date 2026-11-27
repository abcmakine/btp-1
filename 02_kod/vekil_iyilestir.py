"""Uyarlamalı örnekleme (infill) ile ANN vekil GA'sı (danışman madde 3).

İlk vekil (tt15 verisi) üstünde GA, vekilin hatalı olduğu bölgeyi sömürdü (yk alt sınırda, c0 ~490 mm; cepheden
60 tasarımın 0'ı AVL'de geçerli). Standart düzeltme: her turda
  1) güncel vekil üstünde GA (tt15 ayarları, 200 × 100),
  2) vekil cephesinden n tasarım AVL + XFOIL ile değerlendirilir,
  3) bu tasarımlar eğitim verisine eklenip (EK_AGIRLIK kez tekrarlanarak) vekil yeniden eğitilir.
Tur sonuçları: 03_cikti/tablolar/vekil_iyilestirme.csv (geçerli oranı, amaç hataları, HV).
Kullanım: py -3.12 vekil_iyilestir.py --tur 4 [--n 60 --isci 2]
"""
import argparse
import csv
import glob
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vekil_ga                                             # ortam (tt15) ve iş parçacığı ayarı önce
import vekil
import yollar

DENEY = "vekil_ga"
EK_AGIRLIK = 3


def dogrulama_dosyasi(ad):
    return os.path.join(yollar.GA, "deneyler", DENEY, ad, ad + "_avl_dogrulama.csv")


def tur_ozeti(tur, ad):
    import ga
    import ga_izle as gi
    D = list(csv.DictReader(open(dogrulama_dosyasi(ad), encoding="utf-8")))
    f = lambda v: float(v) if v not in ("", None) else np.nan
    hes = [d for d in D if d["avl_t_dk"] != ""]
    gec = [d for d in D if d["avl_gecerli"] == "True"]
    R15 = gi.oku("temel_tarama_15"); ref = gi.ref_degerler(R15)
    nf = lambda r: [-r["t_dk"] / ref["t_dk"], -r["menzil_km"] / ref["menzil_km"], r["Vs"] / ref["Vs"], r["Rmin"] / ref["Rmin"]]
    F100 = np.array([nf(r) for r in R15 if r["gecerli"] and isinstance(r.get("t_dk"), float) and r["nesil"] <= 100])
    Fv = np.array([nf({k: f(d[f"avl_{k}"]) for k in ("t_dk", "menzil_km", "Vs", "Rmin")}) for d in gec]) if gec else np.zeros((0, 4))
    s = {"tur": tur, "koşu": ad, "doğrulanan": len(D), "AVL hesaplanan": len(hes), "AVL geçerli": len(gec)}
    for k in ("t_dk", "menzil_km", "Vs", "Rmin"):
        a = np.array([f(d[f"vekil_{k}"]) for d in hes]); b = np.array([f(d[f"avl_{k}"]) for d in hes])
        s[f"{k} ort. mutlak % hata"] = round(float(np.nanmean(np.abs(a - b) / np.abs(b)) * 100), 2) if len(hes) else ""
    s["AVL'li geçerli vekil tasarımlarının HV'si"] = round(ga.hipervolum(Fv), 5) if len(Fv) else 0.0
    s["tt15 100. nesil HV"] = round(ga.hipervolum(F100[gi.pareto(F100)]), 5)
    s["birleşik HV"] = round(ga.hipervolum(np.r_[F100, Fv]), 5)
    s["en uzun süre (AVL'de geçerli)"] = round(max((f(d["avl_t_dk"]) for d in gec), default=np.nan), 1)
    s["en küçük V_s (AVL'de geçerli)"] = round(min((f(d["avl_Vs"]) for d in gec), default=np.nan), 2)
    neden = {}
    for d in D:
        for n in d["avl_neden"].split(";"):
            if n.strip():
                neden[n.strip()[:30]] = neden.get(n.strip()[:30], 0) + 1
    s["başlıca eleme nedenleri"] = "; ".join(f"{n} {c}" for n, c in sorted(neden.items(), key=lambda t: -t[1])[:4])
    return s


def yeniden_egit(tur, ek_dosyalar):
    ga = vekil._ga()
    X, Z, H, Y, K, G = vekil.veri(ga, ek=ek_dosyalar)
    rng = np.random.default_rng(0)                              # vekil.sina ile aynı bölme: tt15'in %90'ı
    t15 = K == "temel_tarama_15"
    test15 = t15 & (rng.random(len(K)) < 0.1)
    m = (t15 & ~test15) | (K == "ek")
    idx = np.flatnonzero(m)
    idx = np.r_[idx, np.repeat(np.flatnonzero(K == "ek"), EK_AGIRLIK - 1)]
    L = vekil.etiket(X, H, Y, ga, vekil.ESIK_TT15)
    print(f"tur {tur}: yeniden eğitim, {len(idx)} satır ({int((K == 'ek').sum())} ek tasarım × {EK_AGIRLIK})", flush=True)
    v = vekil.Vekil(ga).egit(X[idx], Z[idx], H[idx], Y[idx], L=L[idx], esik_L=vekil.ESIK_TT15)
    yol = os.path.join(vekil.CIKTI, f"model_tt15_i{tur}.joblib")
    vekil.kaydet_model(v, yol)
    return yol


def main(n_tur, n, isci):
    vekil.N_TOPLULUK = 3                                         # turlarda hız için 3 ağ
    tab = os.path.join(yollar.TABLOLAR, "vekil_iyilestirme.csv")
    ozet = []
    model = "model_tt15.joblib"
    for tur in range(n_tur + 1):
        ad = "vekil_tt15" if tur == 0 else f"vekil_tt15_i{tur}"
        os.environ["VEKIL_MODEL"] = model
        vekil_ga._V.clear()
        t0 = time.time()
        if tur > 0:
            kl = os.path.join(yollar.GA, "deneyler", DENEY, ad)
            if os.path.exists(os.path.join(kl, ad + ".csv")):
                os.remove(os.path.join(kl, ad + ".csv"))
            vekil_ga.kos(ad, DENEY, 200, 100, 121, sessiz=True)
        vekil_ga.dogrula(ad, DENEY, n, isci)
        s = tur_ozeti(tur, ad); s["model"] = model; s["süre (s)"] = round(time.time() - t0)
        ozet.append(s); print(s, flush=True)
        with open(tab, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, list(ozet[0])); w.writeheader(); w.writerows(ozet)
        if tur < n_tur:
            ek = [dogrulama_dosyasi("vekil_tt15" if t == 0 else f"vekil_tt15_i{t}") for t in range(tur + 1)]
            model = os.path.basename(yeniden_egit(tur + 1, ek))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tur", type=int, default=4)
    ap.add_argument("--n", type=int, default=60)
    ap.add_argument("--isci", type=int, default=2)
    a = ap.parse_args()
    main(a.tur, a.n, a.isci)
