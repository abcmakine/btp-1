"""Kontrollü parametre deneyi, ANN vekil üstünde (danışman madde 2b).

Problem tt15 (vekilin eğitildiği koşu). Temel: tt15/tt16 ayarları (nüfus 200, modül çaprazlama, SBX/mut. η 10, blok mut. %20, nişte ≤ 5, σ 0.8, rezerv %30,
ε nabzı 0.046, ön eleme). Her seferinde tek bir ayar değişir (one-at-a-time), her varyant N_TOHUM tohumla;
bütçe eşit: 20 000 değerlendirme (nüfus 100 → 200 nesil). Ölçüt: vekile göre birikimli geçerli arşivin hipervolümü ve
en iyi genel PI (100. nesil = 20k değerlendirme; ara: 5k, 10k).
Vekilin mutlak değerleri gerçek modelden sapabilir; burada yalnız varyantların BİRBİRİNE göre farkı yorumlanır.

Kullanım: py -3.12 vekil_parametre.py [--tohum 5] [--nesil 100] [--varyant baz sbx5 ...]
Çıktı: 03_cikti/ga/deneyler/vekil_parametre_i3/<varyant>_t<tohum>/, 03_cikti/tablolar/vekil_parametre.csv,
       03_cikti/figurler/parametre_etkisi/vekil_parametre.png
"""
import argparse
import csv
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vekil_ga
import yollar

VARYANT = {   # ad: (açıklama, ga değişkenleri, nüfus)
    "baz": ("tt15/tt16 ayarları", {}, 200),
    "nufus100": ("nüfus 100 (200 nesil)", {}, 100),
    "sbx5": ("SBX η 5", {"SBX_ETA": 5.0}, 200),
    "sbx20": ("SBX η 20", {"SBX_ETA": 20.0}, 200),
    "mut5": ("mutasyon η 5", {"MUT_ETA": 5.0}, 200),
    "mut20": ("mutasyon η 20", {"MUT_ETA": 20.0}, 200),
    "sigma04": ("niş σ 0.4", {"NIS_SIGMA": 0.4}, 200),
    "sigma12": ("niş σ 1.2", {"NIS_SIGMA": 1.2}, 200),
    "nisk10": ("nişte ≤ 10", {"NIS_K": 10}, 200),
    "blok10": ("blok mutasyonu %10", {"MODUL_MUT": 0.1}, 200),
    "blok40": ("blok mutasyonu %40", {"MODUL_MUT": 0.4}, 200),
    "rezerv10": ("çeşitlilik rezervi %10", {"REZERV_ORAN": 0.1}, 200),
    "nabizsiz": ("ε nabzı yok (Deb)", {"EPS_NABIZ": 0.0}, 200),
    "elemesiz": ("ön eleme yok", {"ON_ELEME": False}, 200),
    "sbx_op": ("gen gen SBX (modül çaprazlama yok)", {"OPERATOR": "sbx"}, 200),
}
DENEY = "vekil_parametre_i3"            # model_tt15_i3 (uyarlamalı örneklemenin en iyi turu); eski klasör: ilk vekil
TOHUMLAR = [201, 202, 203, 204, 205, 206, 207, 208, 209, 210]


def ozet(gecmis, nufus):
    """gecmis: [(g, hv, pis)] -> {değerlendirme: (hv, genel PI)}."""
    out = {}
    for g, hv, pis in gecmis:
        out[(g + 1) * nufus] = (hv, pis.get("genel", np.nan))
    return out


def deger_at(oz, b):
    k = [n for n in oz if n <= b]
    return oz[max(k)] if k else (np.nan, np.nan)


def main(n_tohum, nesil, secili, parca=""):
    sat = []
    tab = os.path.join(yollar.TABLOLAR, f"vekil_parametre{parca}.csv")
    for v in secili:
        aciklama, degisken, nufus = VARYANT[v]
        ng = nesil * 200 // nufus
        for t in TOHUMLAR[:n_tohum]:
            ad = f"{v}_t{t}"
            kl = os.path.join(yollar.GA, "deneyler", DENEY, ad)
            yol = os.path.join(kl, ad + "_durum.json")
            if os.path.exists(yol) and json.load(open(yol))["nesil"] >= ng and "vekil" in json.load(open(yol))["ayar"]:
                gec = json.load(open(yol))["ayar"]["gecmis"]
            else:
                if os.path.exists(os.path.join(kl, ad + ".csv")):
                    os.remove(os.path.join(kl, ad + ".csv"))
                t0 = time.time()
                gec = vekil_ga.kos(ad, DENEY, nufus, ng, t, sessiz=True, **degisken)
                print(f"{ad}: {time.time() - t0:.0f} s, HV {gec[-1][1]:.4f}, PI {gec[-1][2].get('genel', np.nan):.3f}", flush=True)
            oz = ozet(gec, nufus)
            r = {"varyant": v, "açıklama": aciklama, "tohum": t}
            for b in (5000, 10000, 20000):
                hv, pi = deger_at(oz, b)
                r[f"HV @{b}"] = round(hv, 5); r[f"genel PI @{b}"] = round(pi, 4)
            sat.append(r)
            with open(tab, "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, list(sat[0])); w.writeheader(); w.writerows(sat)
    return sat


def ciz(sat):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    V = list(dict.fromkeys(s["varyant"] for s in sat))
    fig, ax = plt.subplots(1, 2, figsize=(15, 6))
    baz = {k: np.mean([s[k] for s in sat if s["varyant"] == "baz"]) for k in ("HV @20000", "genel PI @20000")}
    ozet_sat = []
    for j, k in enumerate(("HV @20000", "genel PI @20000")):
        for i, v in enumerate(V):
            y = np.array([s[k] for s in sat if s["varyant"] == v])
            ax[j].errorbar(np.mean(y), i, xerr=np.std(y, ddof=1) if len(y) > 1 else 0, fmt="o",
                           c="k" if v == "baz" else "tab:blue", capsize=3)
            ax[j].plot(y, np.full(len(y), i), ".", c="0.6", ms=4)
        ax[j].axvline(baz[k], c="k", ls=":", lw=1)
        ax[j].set_yticks(range(len(V))); ax[j].set_yticklabels([VARYANT[v][0] for v in V], fontsize=8)
        ax[j].set_xlabel(k.replace("@20000", "(20 000 değerlendirme)") + ", ortalama ± std (tohumlar)"); ax[j].grid(alpha=0.3)
        ax[j].invert_yaxis()
    from scipy.stats import mannwhitneyu
    for v in V:
        r = {"varyant": v, "açıklama": VARYANT[v][0]}
        for k in ("HV @5000", "HV @10000", "HV @20000", "genel PI @20000"):
            y = np.array([s[k] for s in sat if s["varyant"] == v]); b = np.array([s[k] for s in sat if s["varyant"] == "baz"])
            r[f"{k} ort"] = round(float(np.mean(y)), 5); r[f"{k} std"] = round(float(np.std(y, ddof=1)), 5) if len(y) > 1 else ""
            if k in ("HV @20000", "genel PI @20000"):
                r[f"{k} fark % (baz)"] = round(100 * (np.mean(y) / np.mean(b) - 1), 2)
                r[f"{k} p (Mann-Whitney)"] = round(float(mannwhitneyu(y, b).pvalue), 3) if v != "baz" and len(y) > 1 else ""
        ozet_sat.append(r)
    with open(os.path.join(yollar.TABLOLAR, "vekil_parametre_ozet.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(ozet_sat[0])); w.writeheader(); w.writerows(ozet_sat)
    fig.suptitle("Parametre etkisi, ANN vekil üstünde (tek değişken; nokta: tohum; dikey çizgi: temel ayarlar)")
    fd = os.path.join(yollar.FIGURLER, "parametre_etkisi"); os.makedirs(fd, exist_ok=True)
    fig.tight_layout(); fig.savefig(os.path.join(fd, "vekil_parametre.png"), dpi=110); plt.close(fig)
    for r in ozet_sat:
        print(r)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tohum", type=int, default=5)
    ap.add_argument("--nesil", type=int, default=100, help="nüfus 200 için nesil (bütçe = 200 × nesil)")
    ap.add_argument("--varyant", nargs="*", default=list(VARYANT))
    ap.add_argument("--parca", default="", help="paralel süreçlerde ara tablo eki (sonra hepsiyle bir kez daha: önbellekten özet)")
    a = ap.parse_args()
    sat = main(a.tohum, a.nesil, a.varyant, a.parca)
    if not a.parca:
        ciz(sat)
