"""CST profil GA'sı, 2. sürüm: göreve göre (kök / kanat) çok noktalı tasarım, pürüzsüzlük ve imalat kısıtları.

1. sürümün zayıflıkları (evrim_notlari "CST profil GA'sı"): tek Re (400k) ve tek C_L (0.2); dalgalı yüzeyler (cst13/19/20);
%30'a varan kalınlık (XFOIL güvenilirliği düşük; cst17/18 (L/D)max ~24); C_m yalnız bir noktada.

Tasarım noktaları dengeli gövdeli liderin (govde_dengeli) ve tt11 liderinin AVL şerit yüklemesinden (scratchpad/yerel_cl.py):
  kök (y = 0):         hızlı c_l 0.10 Re ~750k | seyir c_l 0.33 Re ~450k | yavaş c_l 0.50 Re ~350k
  kanat (0.4–0.9 b/2): hızlı c_l 0.25 Re ~250k | seyir c_l 0.60 Re ~150k | yavaş c_l 0.90 Re ~100k (en yüklü şerit
                       yavaşta c_l 1.16'ya çıkıyor -> c_l,max(100k) ≥ 1.25)
Amaçlar (en küçükle): kök [c_d ağırlıklı ortalama, −t/c]; kanat [c_d ağırlıklı ortalama, −c_l,max(en düşük Re)].
c_d ağırlıkları: seyir 0.5, hızlı ve yavaş 0.25.
Kısıtlar: C_m tüm noktalarda ≥ CM_MIN (kök −0.01, kanat −0.04; kanat burulmayla dengelenir), t/c görev aralığında
(kök 0.13–0.22, kanat 0.08–0.13), c_l,max (kök ≥ 0.9 @350k, kanat ≥ 1.25 @100k), kalınlık konumu %20–45, kambur
(kök ≤ %3, kanat ≤ %5), eğrilik işaret değişimi x = 0.05–0.95'te üstte ≤ 1 (refleks), altta ≤ 1 (dalgasız), firar
kama açısı ≥ 5°, hücum yarıçapı r = A0²/2 ≥ 0.006, polar yakınsamış.
GA altyapısı 1. sürümden (Deb + NSGA-II, SBX + normal mutasyon).

Kullanım: py -3.12 cst_profil_ga2.py --gorev kok|kanat [--nufus 48] [--nesil 30] [--isci 4]
          py -3.12 cst_profil_ga2.py --gorev kok --yalniz_sec      (son nüfustan seçim ve yazma)
Çıktı: 03_cikti/cst_profil2/<görev>/ (log, nesiller.csv, son_nufus.json, secilen.csv, secilen.png);
       profiller coord_seligFmt/ck01..ck10.dat (kök), cu01..cu10.dat (kanat).
"""
import argparse
import csv
import json
import os

import numpy as np

import cst_profil_ga as v1
import profil_tara as pt
from montaj import KOK

GOREV = {
    "kok": {"noktalar": [(750e3, 0.10, 0.25), (450e3, 0.33, 0.50), (350e3, 0.50, 0.25)],
            "tc": (0.13, 0.22), "cm_min": -0.01, "clmax_min": 0.90, "kambur_max": 0.03, "olcek": (1.0, 1.6),
            "onek": "ck"},
    "kanat": {"noktalar": [(250e3, 0.25, 0.25), (150e3, 0.60, 0.50), (100e3, 0.90, 0.25)],
              "tc": (0.08, 0.13), "cm_min": -0.04, "clmax_min": 1.25, "kambur_max": 0.05, "olcek": (0.6, 1.15),
              "onek": "cu"},
}
N_SEC = 10
KAMA_MIN, RLE_MIN = 5.0, 0.006
G = None                                          # seçili görev


def egrilik_degisimi(y):
    """x = 0.05–0.95 aralığında y''nin işaret değişimi sayısı (kosinüs ızgarasında türev)."""
    X = v1.X
    d2 = np.gradient(np.gradient(y, X), X)
    m = (X > 0.05) & (X < 0.95)
    s = np.sign(d2[m]); s = s[s != 0]
    return int(np.sum(s[1:] != s[:-1]))


def geometri2(g):
    geo = v1.geometri(g)
    yu, yl = v1.koordinat(g)
    i9 = np.argmin(abs(v1.X - 0.9))
    kama = float(np.degrees(np.arctan((yu[i9] - yl[i9] - v1.TE) / 0.1)))
    rle = float(min(g[0], -g[v1.N_DER + 1]) ** 2 / 2) if g[0] > 0 and g[v1.N_DER + 1] < 0 else 0.0
    return {**geo, "kama": kama, "rle": rle, "egr_ust": egrilik_degisimi(yu), "egr_alt": egrilik_degisimi(yl)}


def nokta_degeri(P, cl_h):
    """Polar (alfa, cl, cd, cdp, cm) -> artan kolda c_l = cl_h'deki c_d, c_m; c_l,max."""
    if len(P) < 8:
        return None
    _, i = np.unique(P[:, 0], return_index=True); P = P[i]
    a, cl, cd, cm = P[:, 0], P[:, 1], P[:, 2], P[:, 4]
    im = int(np.argmax(cl)); kol = slice(0, im + 1)
    clk, cdk, cmk = cl[kol], cd[kol], cm[kol]
    if not (clk.min() <= cl_h <= clk.max()) or np.any(np.diff(clk) <= 0):
        o = np.argsort(clk); clk, cdk, cmk = clk[o], cdk[o], cmk[o]
        if not (clk.min() <= cl_h <= clk.max()):
            return None
    return {"cd": float(np.interp(cl_h, clk, cdk)), "cm": float(np.interp(cl_h, clk, cmk)), "clmax": float(cl.max()),
            "cm_aralik": (float(cmk.min()), float(cmk.max()))}


def degerlendir2(arg):
    i, g = arg
    geo = geometri2(g)
    if geo["t_min"] <= 0:
        return {**geo, "gecerli": False, "ihlal": 10.0}
    t0, t1 = G["tc"]
    uzak = max(0.0, t0 - 0.02 - geo["tc"], geo["tc"] - t1 - 0.02)
    if uzak > 0:                                         # kalınlık aralığın çok dışında: XFOIL'e sokma (kalın profiller
        return {**geo, "gecerli": False, "ihlal": 3.0 + uzak / 0.01}   # yüksek Re'de yakınsamıyor, zaman sınırını yiyor)
    ad = f"a{i}"
    yol = os.path.join(v1.ADAY, ad + ".dat")
    v1.dat_yaz(g, yol, ad)
    sonuc, cd_ort, cm_min, clmax_dusuk = [], 0.0, 9.0, None
    try:
        for re_, cl_h, w in G["noktalar"]:
            P = pt.xfoil_profil(ad, re_, ncrit=v1.NCRIT, a0=-5.0, a1=15.0, da=0.5)
            n = nokta_degeri(P, cl_h) if len(P) else None
            if n is None:
                return {**geo, "gecerli": False, "ihlal": 5.0}
            sonuc.append(n); cd_ort += w * n["cd"]; cm_min = min(cm_min, n["cm"])
        clmax_dusuk = sonuc[-1]["clmax"]                 # noktalar yüksek Re'den düşüğe: son = en düşük Re
    finally:
        try:
            os.remove(yol)
        except OSError:
            pass
    t0, t1 = G["tc"]
    v = (max(0.0, G["cm_min"] - cm_min) / 0.01 + max(0.0, G["clmax_min"] - clmax_dusuk) / 0.1
         + max(0.0, t0 - geo["tc"]) / 0.01 + max(0.0, geo["tc"] - t1) / 0.01
         + max(0.0, 0.20 - geo["x_tc"]) / 0.05 + max(0.0, geo["x_tc"] - 0.45) / 0.05
         + max(0.0, geo["kambur"] - G["kambur_max"]) / 0.01
         + max(0, geo["egr_ust"] - 1) + max(0, geo["egr_alt"] - 1)
         + max(0.0, KAMA_MIN - geo["kama"]) / 2.0 + max(0.0, RLE_MIN - geo["rle"]) / 0.002)
    return {**geo, "cd_seyir": cd_ort, "cm_seyir": cm_min, "cl_max": clmax_dusuk,
            "LD_max": float(G["noktalar"][1][1] / sonuc[1]["cd"]),
            "noktalar": [[n["cd"], n["cm"], n["clmax"]] for n in sonuc], "gecerli": v == 0, "ihlal": float(v)}


def amac2(d):
    if "cd_seyir" not in d:
        return np.array([np.inf, np.inf])
    return np.array([d["cd_seyir"], -d["tc"] if GOREV_AD == "kok" else -d["cl_max"]])


def baslangic2(n, rng):
    taban_u = np.array([0.20, 0.20, 0.18, 0.14, 0.08, 0.08])
    taban_l = np.array([-0.20, -0.20, -0.18, -0.12, 0.02, 0.10])
    lo, hi = G["olcek"]; S = []
    for k in range(n):
        if k % 4 == 3:
            S.append(v1.LO + rng.random(len(v1.LO)) * (v1.HI - v1.LO)); continue
        s = rng.uniform(lo, hi)
        S.append(np.clip(np.r_[taban_u * s, taban_l * s] + rng.normal(0, 0.03, 2 * (v1.N_DER + 1)), v1.LO, v1.HI))
    return np.array(S)


def secim2(Gs, D, n=N_SEC):
    """Uygunların Pareto sırasına göre; ikinci amaç (kök: t/c, kanat: c_l,max) boyunca yayılmış n profil."""
    F = np.array([amac2(d) for d in D]); V = np.array([d["ihlal"] for d in D])
    rank = v1.sirala(F, V)
    aday = sorted([i for i in range(len(D)) if V[i] == 0], key=lambda i: F[i, 1])
    if len(aday) <= n:
        return aday
    f2 = np.array([F[i, 1] for i in aday]); bant = np.linspace(f2.min(), f2.max() + 1e-9, n + 1); s = []
    for a, b in zip(bant[:-1], bant[1:]):
        k = [aday[j] for j in range(len(aday)) if a <= f2[j] < b]
        if k:
            s.append(min(k, key=lambda i: (rank[i], D[i]["cd_seyir"])))
    kalan = sorted([i for i in aday if i not in s], key=lambda i: (rank[i], D[i]["cd_seyir"]))
    return (s + kalan)[:n]


def yaz2(Gs, D, s):
    rows = []
    for k, i in enumerate(sorted(s, key=lambda i: D[i]["tc"])):
        ad = f"{G['onek']}{k + 1:02d}"
        v1.dat_yaz(Gs[i], os.path.join(pt.VT_ASIL, ad + ".dat"), ad)
        rows.append({"profil": ad, **{x: round(D[i][x], 5) for x in ("tc", "x_tc", "kambur", "cm_seyir", "cd_seyir",
                                                                      "cl_max", "LD_max", "kama", "rle")},
                     "katsayilar": " ".join(f"{v:.5f}" for v in Gs[i])})
    if not rows:
        print("geçerli profil yok; seçim yazılmadı")
        return rows
    with open(os.path.join(v1.KLASOR, "secilen.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, rows[0].keys()); w.writeheader(); w.writerows(rows)
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(2, 5, figsize=(16, 4.5))
    for a_, r, i in zip(ax.flat, rows, sorted(s, key=lambda i: D[i]["tc"])):
        yu, yl = v1.koordinat(Gs[i]); a_.fill_between(v1.X, yl, yu, color="#4a78b5", alpha=0.85); a_.set_aspect("equal")
        a_.set_title(f"{r['profil']} t/c {r['tc']:.3f} C_m≥{r['cm_seyir']:+.3f}\nc_d {r['cd_seyir']:.4f} c_l,max {r['cl_max']:.2f}",
                     fontsize=8); a_.axis("off")
    fig.tight_layout(); fig.savefig(os.path.join(v1.KLASOR, "secilen.png"), dpi=110); plt.close(fig)
    return rows


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--gorev", choices=list(GOREV), required=True)
    ap.add_argument("--nufus", type=int, default=48)
    ap.add_argument("--nesil", type=int, default=30)
    ap.add_argument("--isci", type=int, default=4)
    ap.add_argument("--tohum", type=int, default=1)
    ap.add_argument("--yalniz_sec", action="store_true")
    a = ap.parse_args()
    GOREV_AD, G = a.gorev, GOREV[a.gorev]
    v1.KLASOR = os.path.join(KOK, "03_cikti", "cst_profil2", a.gorev)
    v1.ADAY = os.path.join(v1.KLASOR, "_aday")
    v1.degerlendir, v1.amac, v1.baslangic = degerlendir2, amac2, baslangic2     # 1. sürümün döngüsü bunları çağırır
    os.makedirs(v1.KLASOR, exist_ok=True)
    pt.VT_ASIL = pt.VT
    if a.yalniz_sec:
        S = json.load(open(os.path.join(v1.KLASOR, "son_nufus.json")))
        Gs, D = np.array(S["G"]), S["D"]
    else:
        Gs, D = v1.calistir(a.nufus, a.nesil, a.isci, a.tohum)
    pt.VT = pt.VT_ASIL
    for r in yaz2(Gs, D, secim2(Gs, D)):
        print(r["profil"], r["tc"], r["cm_seyir"], r["cd_seyir"], r["cl_max"], r["kama"], r["rle"])
