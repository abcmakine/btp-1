"""Algoritma parametrelerinin etkisi: mevcut koşu kayıtlarından (danışman madde 2a).

Her koşu için nesil başına: birikimli değerlendirme sayısı, birikimli geçerli arşivin hipervolümü (ga.hipervolum, Chupito'ya
normalize, sabit Monte Carlo örnekleri), en iyi genel PI, nesilde geçerli çocuk oranı, geçerli çocukların gen yayılımı
(0–1 ölçekli genlerin standart sapmalarının ortalaması; düzgün dağılım 0.29).
Karşılaştırmalar (her biri birden çok ayarın birlikte değiştiğini belirtir):
  çeşitlilik: tt2 (yalnız ε) → tt3 (+ rezerv %30) → tt4 (+ temizleme k15 σ0.6) → tt6 (+ modül çaprazlama, η 10, blok mut. %10)
              → tt7 (k5 σ0.8, blok mut. %20; tt6'nın 24. neslinden sürdürme)
  nüfus: tt9 (100) – tt10 (200), aynı kısıtlar, farklı tohum; eşit değerlendirme sayısında
  ön eleme + ε nabzı + genişletilmiş kutu: tt10 → tt11
  kısıt kuralı: deney1 (deb / nabız / IDEA × 2 tohum)
Çıktılar: 03_cikti/tablolar/parametre_etkisi_kosular.csv, parametre_etkisi_butce.csv, parametre_etkisi_deney1.csv;
          03_cikti/figurler/parametre_etkisi/*.png
"""
import csv
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import yollar

KOSULAR = {   # ad: (değişen ayar, değerlendirme ofseti: sürdürülen koşularda önceki değerlendirmeler)
    "temel_tarama_2": ("ε ≤ 0.1 (tt1: sınırsız ε)", 0),
    "temel_tarama_3": ("+ çeşitlilik rezervi %30", 0),
    "temel_tarama_4": ("+ temizleme (nişte ≤ 15, σ 0.6)", 0),
    "temel_tarama_6": ("+ modül çaprazlama, SBX/mut. η 15/20 → 10, blok mut. %10, nişte ≤ 10", 0),
    "temel_tarama_7": ("nişte ≤ 5, σ 0.8, blok mut. %20 (tt6 g24'ten)", 2500),
    "temel_tarama_8": ("tt7 ayarları, 0'dan, tohum 37", 0),
    "temel_tarama_9": ("gevşetilmiş yerleşim (SM 0.04, enine batarya), tohum 53", 0),
    "temel_tarama_10": ("nüfus 100 → 200, tohum 61", 0),
    "temel_tarama_11": ("+ genişletilmiş kutu, kNN ön eleme, ε nabzı 0.046", 0),
    "temel_tarama_12": ("+ CST v1 profilleri (algoritma aynı)", 0),
    "temel_tarama_13": ("CST v2, h/w ≤ 0.9, alt kuyruksuz (kısıt kümesi değişti)", 0),
    "temel_tarama_14": ("+ ζ_DR ≥ 0.05", 0),
    "temel_tarama_15": ("+ HD FPV, +13 g", 0),
}


def kosu_egrisi(ad, ga, gi, ofset=0, adim=5):
    R = gi.oku(ad)
    ref = gi.ref_degerler(R)
    w = gi.senaryolar()["genel"]
    G = sorted({int(r["nesil"]) for r in R})
    lo, hi = ga.LO.copy(), ga.HI.copy()
    K = [k for k in ga._AD if k in R[0]]
    ix = [ga._AD.index(k) for k in K]
    out, arsiv, n_top, en_pi = [], [], ofset, -np.inf
    by_g = {}
    for r in R:
        by_g.setdefault(int(r["nesil"]), []).append(r)
    for g in G:
        Rg = by_g[g]
        n_top += len(Rg)
        V = [r for r in Rg if r["gecerli"] and isinstance(r.get("t_dk"), float)]
        for r in V:
            arsiv.append([-r["t_dk"] / ref["t_dk"], -r["menzil_km"] / ref["menzil_km"], r["Vs"] / ref["Vs"],
                          r["Rmin"] / ref["Rmin"]])
            en_pi = max(en_pi, gi.pi_hesap(r, ref, w))
        if V:
            U = (np.array([[r[k] for k in K] for r in V]) - lo[ix]) / (hi[ix] - lo[ix])
            yay = float(np.mean(U.std(0))) if len(V) > 1 else np.nan
        else:
            yay = np.nan
        if arsiv and (g % adim == 0 or g == G[-1]):
            A = np.array(arsiv); A = A[gi.pareto(A)]; arsiv = A.tolist()   # yalnız cephe HV'yi belirler
            hv = ga.hipervolum(A)
        else:
            hv = np.nan
        out.append({"kosu": ad, "nesil": g, "degerlendirme": n_top, "hv": hv, "genel_pi": en_pi if np.isfinite(en_pi) else np.nan,
                    "gecerli_oran": len(V) / len(Rg), "gecerli_yayilim": yay})
    return out


def main():
    os.environ.setdefault("GA_CST2", "1")
    import ga
    import ga_izle as gi
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ga.genislet()                                         # yayılım için ortak (geniş) kutu
    T = []
    for ad, (aciklama, ofset) in KOSULAR.items():
        e = kosu_egrisi(ad, ga, gi, ofset)
        for s in e:
            s["degisen"] = aciklama
        T += e
        print(ad, len(e), "nesil", flush=True)
    D1 = {}
    for k in ("deb", "nabiz", "idea"):
        for t in (1, 2):
            ad = f"deney1_{k}_t{t}"
            e = [s for s in kosu_egrisi(ad, ga, gi, adim=1) if s["nesil"] > 100]
            D1[ad] = e
    tab = yollar.TABLOLAR; os.makedirs(tab, exist_ok=True)
    with open(os.path.join(tab, "parametre_etkisi_kosular.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(T[0])); w.writeheader(); w.writerows(T)

    # eşit bütçe tablosu
    butce = [1000, 2000, 5000, 10000, 20000]
    sat = []
    for ad, (aciklama, _) in KOSULAR.items():
        e = [s for s in T if s["kosu"] == ad]
        r = {"koşu": ad, "değişen ayar": aciklama, "nüfus": json.load(open(yollar.dosya(ad, "_durum.json")))["ayar"].get("nufus")}
        for b in butce:
            c = [s for s in e if s["degerlendirme"] <= b and np.isfinite(s["hv"])]
            r[f"HV @{b}"] = round(c[-1]["hv"], 4) if c and e[-1]["degerlendirme"] >= b * 0.95 else ""
        r["geçerli çocuk % (ilk 20 nesil)"] = round(100 * np.mean([s["gecerli_oran"] for s in e if s["nesil"] <= 20]), 1)
        r["geçerli çocuk % (son 20 nesil)"] = round(100 * np.mean([s["gecerli_oran"] for s in e[-20:]]), 1)
        yy = [s["gecerli_yayilim"] for s in e if 5 <= s["nesil"] <= 15 and np.isfinite(s["gecerli_yayilim"])]
        r["geçerli yayılım (5–15. nesil)"] = round(float(np.mean(yy)), 3) if yy else ""
        r["son nesil"] = e[-1]["nesil"]; r["son HV"] = round([s for s in e if np.isfinite(s["hv"])][-1]["hv"], 4)
        r["son genel PI"] = round(e[-1]["genel_pi"], 3)
        sat.append(r)
    with open(os.path.join(tab, "parametre_etkisi_butce.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(sat[0])); w.writeheader(); w.writerows(sat)
    d1 = []
    for ad, e in D1.items():
        d1.append({"dal": ad, "HV 115": round(e[-1]["hv"], 4), "genel PI 115": round(e[-1]["genel_pi"], 4),
                   "geçerli çocuk %": round(100 * np.mean([s["gecerli_oran"] for s in e]), 1),
                   "geçerli yayılım": round(float(np.nanmean([s["gecerli_yayilim"] for s in e])), 3)})
    with open(os.path.join(tab, "parametre_etkisi_deney1.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(d1[0])); w.writeheader(); w.writerows(d1)
    for s in sat:
        print(s)
    for s in d1:
        print(s)

    # figürler
    fd = os.path.join(yollar.FIGURLER, "parametre_etkisi"); os.makedirs(fd, exist_ok=True)
    gruplar = [("Çeşitlilik mekanizmaları (aynı kısıtlar, aynı tohum 21)", ["temel_tarama_2", "temel_tarama_3", "temel_tarama_4", "temel_tarama_6", "temel_tarama_7"]),
               ("Nüfus 100 → 200 (tt9–tt10, aynı kısıtlar)", ["temel_tarama_9", "temel_tarama_10"]),
               ("Ön eleme + ε nabzı + geniş kutu (tt10 → tt11)", ["temel_tarama_10", "temel_tarama_11"]),
               ("Sonraki koşular (kısıt kümesi her birinde değişir)", ["temel_tarama_12", "temel_tarama_13", "temel_tarama_14", "temel_tarama_15"])]
    fig, ax = plt.subplots(3, 4, figsize=(20, 12))
    for j, (baslik, adlar) in enumerate(gruplar):
        for ad in adlar:
            e = [s for s in T if s["kosu"] == ad]
            n = [s["degerlendirme"] for s in e]
            h = [(s["degerlendirme"], s["hv"]) for s in e if np.isfinite(s["hv"])]
            etk = ad.replace("temel_tarama_", "tt")
            ax[0, j].plot(*zip(*h), "-", label=etk) if h else None
            ax[1, j].plot(n, [s["gecerli_oran"] * 100 for s in e], "-", lw=0.8, label=etk)
            ax[2, j].plot(n, [s["gecerli_yayilim"] for s in e], "-", lw=0.8, label=etk)
        ax[0, j].set_title(baslik, fontsize=9)
        ax[0, j].set_ylabel("hipervolüm (birikimli geçerli arşiv)"); ax[1, j].set_ylabel("geçerli çocuk %")
        ax[2, j].set_ylabel("geçerli çocukların gen yayılımı"); ax[2, j].axhline(0.29, c="0.6", ls=":", lw=1)
        for i in range(3):
            ax[i, j].grid(alpha=0.3); ax[i, j].legend(fontsize=7)
        ax[2, j].set_xlabel("değerlendirme sayısı")
    fig.suptitle("Algoritma ayarlarının etkisi, mevcut koşulardan (eşit değerlendirme bütçesinde)")
    fig.tight_layout(); fig.savefig(os.path.join(fd, "kosular.png"), dpi=110); plt.close(fig)
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.5))
    renk = {"deb": "k", "nabiz": "tab:red", "idea": "tab:blue"}
    for ad, e in D1.items():
        k = ad.split("_")[1]; ls = "-" if ad.endswith("1") else "--"
        ax[0].plot([s["nesil"] for s in e], [s["hv"] for s in e], ls, c=renk[k], label=ad)
        ax[1].plot([s["nesil"] for s in e], [s["genel_pi"] for s in e], ls, c=renk[k], label=ad)
    ax[0].set_ylabel("hipervolüm"); ax[1].set_ylabel("en iyi genel PI")
    for a in ax:
        a.set_xlabel("nesil (tt10'un 100. neslinden dal)"); a.grid(alpha=0.3); a.legend(fontsize=7)
    fig.suptitle("deney1: kısıt kuralı (Deb / ε nabzı / IDEA), 2 tohum")
    fig.tight_layout(); fig.savefig(os.path.join(fd, "deney1.png"), dpi=110); plt.close(fig)


if __name__ == "__main__":
    main()
