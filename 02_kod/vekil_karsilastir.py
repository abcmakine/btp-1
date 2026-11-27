"""ANN vekil GA'sı ile AVL GA'sının (tt15) tutarlılığı (danışman madde 3).

1) Vekil cephesinden seçilen tasarımların vekil tahmini – AVL + XFOIL değeri (amaçlar, kısıtlar, geçerlilik).
2) AVL ile doğrulanmış geçerli vekil tasarımları ile tt15'in gerçek cephesi: eşit bütçe (tt15 100. nesil, 20 000
   değerlendirme) ve tt15 200. nesil. Hipervolüm (ga.hipervolum), baskınlık, amaç uzayı izdüşümleri.
3) Gen/geometri uzayında: iki cephenin tasarım değişkenlerinin karşılaştırması (aynı aileleri mi buluyorlar?).
Çıktılar: 03_cikti/tablolar/vekil_tutarlilik.csv, vekil_cephe_geometri.csv; 03_cikti/figurler/vekil/*.png
Kullanım: py -3.12 vekil_karsilastir.py [--ad vekil_tt15]
"""
import argparse
import csv
import os
import sys

import numpy as np

os.environ.setdefault("GA_CST2", "1")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import yollar

AMAC = [("t_dk", "uçuş süresi (dk)"), ("menzil_km", "menzil (km)"), ("Vs", "V_s (m/s)"), ("Rmin", "R_min (m)")]
GEO = ["S_m2", "AR", "kutle_g", "Lo", "c0", "yk", "LD_seyir", "SM", "Clb"]


def fn(r, ref):
    return [-r["t_dk"] / ref["t_dk"], -r["menzil_km"] / ref["menzil_km"], r["Vs"] / ref["Vs"], r["Rmin"] / ref["Rmin"]]


def main(ad, deney):
    import ga
    import ga_izle as gi
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    kl = os.path.join(yollar.GA, "deneyler", deney, ad)
    D = list(csv.DictReader(open(os.path.join(kl, ad + "_avl_dogrulama.csv"), encoding="utf-8")))
    sayi = lambda v: float(v) if v not in ("", None) else np.nan
    R15 = gi.oku("temel_tarama_15")
    ref = gi.ref_degerler(R15)
    G15 = [r for r in R15 if r["gecerli"] and isinstance(r.get("t_dk"), float)]
    satir = []
    # 1) tahmin – gerçek
    gec = np.array([d["avl_gecerli"] == "True" for d in D])
    hes = np.array([d["avl_t_dk"] != "" for d in D])
    satir.append({"ölçüt": "vekil cephesinden doğrulanan tasarım", "değer": len(D)})
    satir.append({"ölçüt": "AVL'de performansı hesaplanan", "değer": int(hes.sum())})
    satir.append({"ölçüt": "AVL'de geçerli (tt15 kısıtları)", "değer": int(gec.sum())})
    for k, e in AMAC + [("SM", "SM"), ("Cnb", "C_nβ"), ("Clb", "C_lβ"), ("zeta_dr", "ζ_DR"), ("kutle_g", "kütle"), ("LD_seyir", "L/D seyir")]:
        a = np.array([sayi(d[f"vekil_{k}"]) for d in D])[hes]; b = np.array([sayi(d[f"avl_{k}"]) for d in D])[hes]
        m = np.isfinite(a) & np.isfinite(b)
        hata = a[m] - b[m]
        satir.append({"ölçüt": f"{e}: ortalama hata (vekil − AVL)", "değer": round(float(np.mean(hata)), 4)})
        satir.append({"ölçüt": f"{e}: ortalama mutlak hata", "değer": round(float(np.mean(np.abs(hata))), 4)})
        if k in dict(AMAC):
            satir.append({"ölçüt": f"{e}: ortalama mutlak % hata", "değer": round(float(np.mean(np.abs(hata) / np.abs(b[m])) * 100), 2)})
    neden = {}
    for d in D:
        for n in d["avl_neden"].split(";"):
            if n.strip():
                neden[n.strip()[:40]] = neden.get(n.strip()[:40], 0) + 1
    for n, c in sorted(neden.items(), key=lambda t: -t[1])[:6]:
        satir.append({"ölçüt": f"AVL eleme nedeni: {n}", "değer": c})

    # 2) cephe karşılaştırması
    V = [{k: sayi(d[f"avl_{k}"]) for k, _ in AMAC} | {"geo": d} for d, g in zip(D, gec) if g]
    Fv = np.array([fn(r, ref) for r in V]) if V else np.zeros((0, 4))
    out = {}
    for etk, gmax in (("tt15, 100. nesil (eşit bütçe)", 100), ("tt15, 200. nesil", 200)):
        Rg = [r for r in G15 if r["nesil"] <= gmax]
        F = np.array([fn(r, ref) for r in Rg]); F = F[gi.pareto(F)]
        hv_t, hv_v = ga.hipervolum(F), ga.hipervolum(Fv) if len(Fv) else 0.0
        hv_b = ga.hipervolum(np.r_[F, Fv]) if len(Fv) else hv_t
        bask_v = sum(bool(np.any(np.all(F <= f, 1) & np.any(F < f, 1))) for f in Fv)   # tt15 cephesince baskılanan
        bask_t = sum(bool(np.any(np.all(Fv <= f, 1) & np.any(Fv < f, 1)))
                     for f in F) if len(Fv) else 0                                  # vekil (AVL'li) baskılayan
        # IGD benzeri: her vekil tasarımının tt15 cephesine normalize amaç uzayında en kısa uzaklığı
        dmin = [float(np.min(np.linalg.norm(F - f, axis=1))) for f in Fv]
        out[etk] = (F, Rg)
        satir += [{"ölçüt": f"{etk}: cephe HV", "değer": round(hv_t, 5)},
                  {"ölçüt": f"{etk}: AVL'li vekil tasarımlarının HV'si", "değer": round(hv_v, 5)},
                  {"ölçüt": f"{etk}: birleşik HV (tt15 + vekil)", "değer": round(hv_b, 5)},
                  {"ölçüt": f"{etk}: vekil tasarımlarından tt15 cephesince baskılanan", "değer": f"{bask_v}/{len(Fv)}"},
                  {"ölçüt": f"{etk}: tt15 cephesinden vekil tasarımlarınca baskılanan", "değer": f"{bask_t}/{len(F)}"},
                  {"ölçüt": f"{etk}: vekil tasarımının tt15 cephesine uzaklığı, medyan (normalize)", "değer": round(float(np.median(dmin)), 4) if dmin else ""}]
    os.makedirs(yollar.TABLOLAR, exist_ok=True)
    with open(os.path.join(yollar.TABLOLAR, "vekil_tutarlilik.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["ölçüt", "değer"]); w.writeheader(); w.writerows(satir)
    for s in satir:
        print(s["ölçüt"], "=", s["değer"])

    # 3) geometri: iki cephenin değişkenleri (medyan, çeyrekler)
    F200, R200 = out["tt15, 200. nesil"]
    Rg = [r for r in G15 if r["nesil"] <= 200]
    Fall = np.array([fn(r, ref) for r in Rg]); C15 = [Rg[i] for i in gi.pareto(Fall)]
    Rv = gi.oku(ad)
    Gv = [r for r in Rv if r["gecerli"] and isinstance(r.get("t_dk"), float)]
    Fvv = np.array([fn(r, ref) for r in Gv]); Cv = [Gv[i] for i in gi.pareto(Fvv)]
    Dv = [d for d, g in zip(D, gec) if g]
    geo = []
    for k in GEO + ["profil_kok", "profil_kirilma"]:
        r = {"değişken": k}
        for etk, C in (("tt15 cephesi (AVL GA, 200 nesil)", C15), ("vekil cephesi (vekil tahmini)", Cv),
                       ("vekil cephesi, AVL'de geçerli", Dv)):
            if k.startswith("profil"):
                from collections import Counter
                r[etk] = ", ".join(f"{p} {c}" for p, c in Counter(x[k] for x in C).most_common(3))
            else:
                v = np.array([float(x[f"avl_{k}"]) if (etk.endswith("geçerli") and f"avl_{k}" in x) else
                              float(x[k]) for x in C if (x.get(f"avl_{k}", x.get(k)) not in ("", None))])
                r[etk] = f"{np.median(v):.3g} [{np.percentile(v, 25):.3g}–{np.percentile(v, 75):.3g}]" if len(v) else ""
        geo.append(r)
    with open(os.path.join(yollar.TABLOLAR, "vekil_cephe_geometri.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(geo[0])); w.writeheader(); w.writerows(geo)
    for r in geo:
        print(r)

    # figürler
    fd = os.path.join(yollar.FIGURLER, "vekil"); os.makedirs(fd, exist_ok=True)
    ciftler = [(0, 1), (0, 2), (1, 2), (2, 3)]
    fig, ax = plt.subplots(1, 4, figsize=(20, 5))
    for a, (i, j) in zip(ax, ciftler):
        ki, ei = AMAC[i]; kj, ej = AMAC[j]
        for etk, renk in (("tt15, 200. nesil", "0.75"), ("tt15, 100. nesil (eşit bütçe)", "0.35")):
            C = [out[etk][1][q] for q in gi.pareto(np.array([fn(r, ref) for r in out[etk][1]]))]
            a.scatter([r[ki] for r in C], [r[kj] for r in C], s=12, c=renk, label=f"{etk} cephesi (AVL GA)")
        a.scatter([float(r[ki]) for r in Cv], [float(r[kj]) for r in Cv], s=10, marker="x", c="tab:blue", alpha=0.5,
                  label="vekil cephesi (ANN tahmini)")
        for d, g in zip(D, gec):
            if d["avl_t_dk"] != "":
                a.annotate("", (float(d[f"avl_{ki}"]), float(d[f"avl_{kj}"])), (float(d[f"vekil_{ki}"]), float(d[f"vekil_{kj}"])),
                           arrowprops=dict(arrowstyle="-", color="0.6", lw=0.5))
        a.scatter([float(d[f"avl_{ki}"]) for d, g in zip(D, gec) if g], [float(d[f"avl_{kj}"]) for d, g in zip(D, gec) if g],
                  s=30, facecolor="none", edgecolor="tab:red", label="vekil tasarımı, AVL'de geçerli")
        a.scatter([float(d[f"avl_{ki}"]) for d, g, h in zip(D, gec, hes) if h and not g],
                  [float(d[f"avl_{kj}"]) for d, g, h in zip(D, gec, hes) if h and not g], s=20, marker="^", c="tab:orange",
                  label="vekil tasarımı, AVL'de geçersiz")
        a.plot(ref[ki], ref[kj], "k*", ms=12, label="Chupito (PI referansı)")
        a.set_xlabel(ei); a.set_ylabel(ej); a.grid(alpha=0.3)
    ax[0].legend(fontsize=7)
    fig.suptitle("ANN vekil GA'sı ile AVL GA'sının (tt15) Pareto cepheleri; gri çizgi: vekil tahmini → AVL değeri")
    fig.tight_layout(); fig.savefig(os.path.join(fd, "cephe_karsilastirma.png"), dpi=110); plt.close(fig)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--ad", default="vekil_tt15")
    ap.add_argument("--deney", default="vekil_ga")
    a = ap.parse_args()
    main(a.ad, a.deney)
