"""İP-1: tasarım uzayının uygun (geçerli) bölgesinin haritalanması ve GA için çeşitli başlangıç nüfusu.

1) tara: tüm genlerde Latin hiperküp (profil genleri rastgele), her tasarım GA çözünürlüğünde değerlendirilir ve
   GA veri seti biçiminde kaydedilir (03_cikti/ga/<ad>.csv, nesil = 0).
2) analiz: geçerli oranı; her kısıtın tek başına ve birlikte eleme oranı; her gen için aralık boyunca geçerli oranı
   (gen başına 8 dilim) -> hangi genlerin uygunluğu belirlediği; geçerli tasarımların 3B örnekleri.
3) cesitli_baslangic: geçerli tasarımlardan, sürekli genler uzayında birbirinden en uzak olanları seçen en uzak nokta
   örneklemesi (maximin); geçerli sayısı yetmezse ihlali en küçük olanlarla tamamlanır.
Kullanım: py -3.12 uygun_bolge.py --n 1200 --isci 6 [--ad tarama1] ; py -3.12 uygun_bolge.py --analiz --ad tarama1
"""
import argparse
from collections import Counter
import os
import time
from concurrent.futures import ProcessPoolExecutor

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import qmc

import ga
import ga_izle as gi
import performans_uk as pu
import ucan_kanat_param as uk

KISITLAR = [("CG", "ulaşılamayan CG / SM"), ("iç hacim", "iç hacim"), ("C_nβ", "yön kararlılığı"),
            ("işletme", "stall payı / elevon"), ("seyirde elevon", "seyir elevonu"), ("AR >", "ek yüzey AR"),
            ("veteri <", "ek yüzey veteri"), ("geometri", "geometri"), ("C_lβ ≥", "C_lβ ≥ 0"), ("aşırı yatış", "C_lβ < −0.15"), ("boy >", "boy ≤ 1.2 Chupito"),
            ("pervane", "pervane boşluğu")]


def tara(n, isci, ad, tohum=11):
    yol = os.path.join(ga.KLASOR, ad + ".csv")
    if os.path.exists(yol):
        os.remove(yol)
    rng = np.random.default_rng(tohum)
    X = qmc.scale(qmc.LatinHypercube(d=len(ga.LO), seed=tohum).random(n), ga.LO, ga.HI)
    Z = [np.array([rng.integers(0, len(k[1])) for k in ga.KESIKLI]) for _ in range(n)]
    t0 = time.time()
    with ProcessPoolExecutor(isci) as ex:
        for i, (x, z, d) in enumerate(zip(X, Z, ex.map(ga._degerlendir, zip(X, Z), chunksize=4)), 1):
            ga.kaydet(yol, 0, x, z, d)
            if i % 100 == 0:
                print(f"{i}/{n}, {time.time() - t0:.0f} s", flush=True)
    return yol


def _norm(r):
    return np.array([(r[k] - lo) / (hi - lo) for k, (lo, hi) in ga.SUREKLI])


def cesitli_baslangic(ad, N, tohum=1):
    """En uzak nokta örneklemesiyle N tasarım: önce geçerliler, sonra ihlali en küçükler. (X, Z) dizileri."""
    R = sum((gi.oku(a) for a in ad.split("+")), [])        # birden çok veri seti birleştirilebilir
    V = [r for r in R if r["gecerli"]]
    G = sorted([r for r in R if not r["gecerli"]], key=lambda r: r["ihlal"])
    havuz = V if len(V) >= N else V + G[:N - len(V)]
    if len(V) >= N:
        U = np.array([_norm(r) for r in V])
        rng = np.random.default_rng(tohum)
        sec = [int(rng.integers(len(U)))]
        d = np.linalg.norm(U - U[sec[0]], axis=1)
        while len(sec) < N:
            i = int(np.argmax(d)); sec.append(i)
            d = np.minimum(d, np.linalg.norm(U - U[i], axis=1))
        havuz = [V[i] for i in sec]
    X = np.array([[r[k] for k, _ in ga.SUREKLI] for r in havuz])
    Z = np.array([[ga.KESIKLI[i][1].index(r.get(ga.KESIKLI[i][0]) or "naca0009") for i in range(len(ga.KESIKLI))] for r in havuz])
    return X, Z


def analiz(ad):
    R = gi.oku(ad)
    cikti = os.path.join(ga.KLASOR, f"izleme_{ad}"); os.makedirs(cikti, exist_ok=True)
    n = len(R); V = [r for r in R if r["gecerli"]]
    oz = {"n": n, "gecerli": len(V)}
    for anahtar, et in KISITLAR:
        oz[et] = sum(anahtar in str(r["neden"]) for r in R) / n * 100
    # genlere göre geçerli oranı
    adlar = [k for k, _ in ga.SUREKLI]
    sut = 6; sat = int(np.ceil(len(adlar) / sut))
    fig, ax = plt.subplots(sat, sut, figsize=(17, 2.3 * sat))
    for a, (k, (lo, hi)) in zip(ax.flat, ga.SUREKLI):
        b = np.linspace(lo, hi, 9)
        oran = [np.mean([r["gecerli"] for r in R if b[i] <= r[k] <= b[i + 1]] or [0]) * 100 for i in range(8)]
        a.bar(0.5 * (b[:-1] + b[1:]), oran, width=(hi - lo) / 8 * 0.9, color="C2")
        a.axhline(len(V) / n * 100, color="k", lw=0.8, ls=":")
        a.set_title(k, fontsize=8); a.tick_params(labelsize=6)
    for a in list(ax.flat)[len(adlar):]:
        a.axis("off")
    fig.suptitle(f"Gen aralığı boyunca geçerli tasarım oranı (%) — {n} örnek, {len(V)} geçerli (noktalı: ortalama)")
    fig.tight_layout(); fig.savefig(os.path.join(cikti, "gen_uygunluk.png"), dpi=100); plt.close(fig)
    # elenme nedenleri
    fig, a = plt.subplots(figsize=(8, 4))
    et = [e for _, e in KISITLAR]; v = [oz[e] for e in et]
    a.barh(et, v, color="C3"); a.set_xlabel("elenen tasarımların oranı (%, bir tasarım birden çok nedenle)")
    a.set_title(f"Uygun bölge taraması: {len(V)}/{n} geçerli (%{len(V)/n*100:.1f})")
    fig.tight_layout(); fig.savefig(os.path.join(cikti, "elenme.png"), dpi=110); plt.close(fig)
    # geçerlilerden çeşitli 8 örnek, 3B
    if len(V) >= 2:
        import tasarim_3b as t3
        X, Z = cesitli_baslangic(ad, min(8, len(V)))
        ref = gi.ref_degerler(R)
        T = []
        for x, z in zip(X, Z):
            r = next(q for q in V if all(abs(q[k] - xv) < 1e-6 for (k, _), xv in zip(ga.SUREKLI, x)))
            T.append((t3.etiket(r), *t3.satirdan(r), f"C{len(T) % 10}"))
        t3.ciz(T, os.path.join(cikti, "gecerli_cesitli_3b.png"), "Uygun bölgeden birbirine en uzak geçerli tasarımlar")
    return oz


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=1200)
    ap.add_argument("--isci", type=int, default=6)
    ap.add_argument("--ad", default="tarama1")
    ap.add_argument("--analiz", action="store_true")
    a = ap.parse_args()
    if not a.analiz:
        tara(a.n, a.isci, a.ad)
    import json
    print(json.dumps(analiz(a.ad), indent=1, ensure_ascii=False))


def kisit_haritasi(ad, n_gen=10):
    """Her ana kısıtın elenme oranı, genin aralığı boyunca (8 dilim); kısıtları en çok etkileyen n_gen gen
    (dilimler arası en büyük fark) çizilir: hangi gen hangi kısıtı belirliyor."""
    R = gi.oku(ad)
    K = [("CG", "ulaşılamayan CG", "C3"), ("C_nβ", "yön kararlılığı", "C0"), ("iç hacim", "iç hacim", "C2"),
         ("işletme", "stall payı / elevon", "C1"), ("boy >", "boy ≤ 1.2 Chupito", "C4")]
    etki = {}
    for k, (lo, hi) in ga.SUREKLI:
        b = np.linspace(lo, hi, 9)
        egri = {}
        for an, *_ in K:
            egri[an] = [np.mean([an in str(r["neden"]) for r in R if b[i] <= r[k] <= b[i + 1]] or [0]) * 100
                        for i in range(8)]
        etki[k] = (max(max(v) - min(v) for v in egri.values()), b, egri)
    sec = sorted(etki, key=lambda k: -etki[k][0])[:n_gen]
    sut = 5; sat = int(np.ceil(n_gen / sut))
    fig, ax = plt.subplots(sat, sut, figsize=(17, 3.2 * sat))
    for a, k in zip(ax.flat, sec):
        _, b, egri = etki[k]
        x = 0.5 * (b[:-1] + b[1:])
        for an, et, renk in K:
            a.plot(x, egri[an], "o-", color=renk, ms=3, label=et)
        a.set_title(k, fontsize=9); a.set_ylim(0, 100); a.grid(alpha=0.3); a.tick_params(labelsize=7)
    ax.flat[0].legend(fontsize=7); ax.flat[0].set_ylabel("elenme oranı (%)")
    fig.suptitle(f"Kısıtları en çok belirleyen {n_gen} gen: gen değeri boyunca elenme oranı ({len(R)} örnek)")
    fig.tight_layout()
    yol = os.path.join(ga.KLASOR, f"izleme_{ad}", "kisit_haritasi.png")
    fig.savefig(yol, dpi=105); plt.close(fig)
    return yol, {k: round(etki[k][0], 1) for k in sec}


def nesil0_yaz(kaynak, N, ad, tohum=1):
    """Kaynak veri setlerinin ('+' ile) geçerli tasarımlarından gen uzayında birbirine en uzak N tanesi (maximin),
    0. nesil olarak ayrı bir veri setine yazılır (değerlendirme sonuçlarıyla birlikte, yeniden hesaplanmadan)."""
    import csv
    ham = [r for a in kaynak.split("+") for r in gi.oku(a) if r["gecerli"]]
    U = np.array([[(float(r[k]) - lo) / (hi - lo) for k, (lo, hi) in ga.SUREKLI] for r in ham])
    _, ix = np.unique(np.round(U, 6), axis=0, return_index=True)       # aynı tasarım iki kez olmasın
    ham, U = [ham[i] for i in sorted(ix)], U[sorted(ix)]
    rng = np.random.default_rng(tohum)
    sec = [int(rng.integers(len(U)))]
    d = np.linalg.norm(U - U[sec[0]], axis=1)
    while len(sec) < min(N, len(U)):
        i = int(np.argmax(d)); sec.append(i); d = np.minimum(d, np.linalg.norm(U - U[i], axis=1))
    yol = os.path.join(ga.KLASOR, ad + ".csv")
    with open(yol, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ga.ANAHTARLAR, extrasaction="ignore")
        w.writeheader()
        for i in sec:
            w.writerow({**ham[i], "nesil": 0})
    return yol, len(ham), len(sec)


def yeniden_degerlendir(ad, isci=6):
    """Bir veri setindeki tasarımları güncel modelle yeniden değerlendirip aynı adla yazar (nesil korunur)."""
    R = gi.oku(ad)
    X = [np.array([r[k] for k, _ in ga.SUREKLI]) for r in R]
    Z = [np.array([ga.KESIKLI[i][1].index(r.get(ga.KESIKLI[i][0]) or "naca0009") for i in range(len(ga.KESIKLI))]) for r in R]
    with ProcessPoolExecutor(isci) as ex:
        D = list(ex.map(ga._degerlendir, zip(X, Z)))
    yol = os.path.join(ga.KLASOR, ad + ".csv"); os.remove(yol)
    for r, x, z, d in zip(R, X, Z, D):
        ga.kaydet(yol, int(r["nesil"]), x, z, d)
    return sum(bool(d.get("gecerli")) for d in D), len(D)


def genis_tohum(kaynak, ad, n=240, genler=("c0", "ck", "lam"), isci=6, tohum=5):
    """Aralığı genişletilen genleri doğrudan tohumlar: kaynaktaki geçerli tasarımlardan rastgele birine, verilen genlerin
    TÜM (yeni) aralığından LHS ile değer atanır, diğer genler aynen kalır. Küçük adımlı GA araması genişleyen bölgeye
    ulaşamadığında (cesit2'de ck > 320 hiç denenmedi) yeni bölgeyi temsil etmek için."""
    rng = np.random.default_rng(tohum)
    R = ([r for a in kaynak.split("+") for r in gi.oku(a) if r["gecerli"]] if isinstance(kaynak, str)
         else [r for r in kaynak if r["gecerli"]])                # kayıt adı ya da önceden okunmuş satırlar
    adlar = [k for k, _ in ga.SUREKLI]
    j = [adlar.index(g) for g in genler]
    lo, hi = ga.LO[j], ga.HI[j]
    X, Z = [], []
    for u in qmc.LatinHypercube(d=len(genler), seed=tohum).random(4 * n):
        if len(X) == n:
            break
        r = R[int(rng.integers(len(R)))]
        x = np.clip(np.array([r[k] for k in adlar], float), ga.LO, ga.HI)
        x[j] = lo + u * (hi - lo)
        if not uk.gecerli(dict(zip(uk.ADLAR, x[:len(uk.ADLAR)]))):
            continue
        X.append(x); Z.append(np.array([ga.KESIKLI[i][1].index(r[ga.KESIKLI[i][0]]) for i in range(len(ga.KESIKLI))]))
    yol = os.path.join(ga.KLASOR, ad + ".csv")
    if os.path.exists(yol):
        os.remove(yol)
    D = []
    with ProcessPoolExecutor(isci) as ex:                   # her sonuç geldikçe kayda
        for x, z, d in zip(X, Z, ex.map(ga._degerlendir, zip(X, Z), chunksize=1)):
            ga.kaydet(yol, 0, x, z, d); D.append(d)
    return sum(bool(d.get("gecerli")) for d in D), len(D)


def _on_eleme(xz):
    """AVL'siz geometrik kısıtlar (planform geçerliliği, boy, iç hacim): bunlara takılan tasarım hiç değerlendirilmez."""
    P, K = ga.coz(*xz)
    if not uk.gecerli(P):
        return "geometri"
    if pu.au.boy(P, K) > pu.au.boy_max():
        return "boy"
    if not pu.au.hacim_kisit(P, K)["saglar"]:
        return "iç hacim"
    return ""


def rastgele_nesil0(N=100, ad="nesil0_rastgele", isci=6, parti=600, tohum=31, en_cok=40000):
    """Tamamen rastgele 0. nesil: tüm gen uzayından (sürekli genler LHS, profiller rastgele) parti parti örnekleyip
    N geçerli tasarım birikene kadar değerlendirir; hiçbir havuz ya da önceki koşu kullanılmaz. Geometrik kısıtlara
    takılanlar AVL'ye gönderilmeden elenir (sayıları günlüğe yazılır). Değerlendirilen tüm tasarımlar kayda girer."""
    yol = os.path.join(ga.KLASOR, ad + ".csv")
    if os.path.exists(yol):
        os.remove(yol)
    rng = np.random.default_rng(tohum)
    gecerli, denenen, elenen, t0 = 0, 0, Counter(), time.time()
    with ProcessPoolExecutor(isci) as ex:
        while gecerli < N and denenen < en_cok:
            X = qmc.scale(qmc.LatinHypercube(d=len(ga.LO), seed=int(rng.integers(1 << 30))).random(parti), ga.LO, ga.HI)
            Z = [np.array([rng.integers(0, len(k[1])) for k in ga.KESIKLI]) for _ in range(parti)]
            on = list(ex.map(_on_eleme, zip(X, Z), chunksize=20))
            denenen += parti
            elenen.update(o for o in on if o)
            aday = [(x, z) for x, z, o in zip(X, Z, on) if not o]
            for (x, z), d in zip(aday, ex.map(ga._degerlendir, aday, chunksize=1)):
                ga.kaydet(yol, 0, x, z, d)
                gecerli += bool(d.get("gecerli"))
            print(f"denenen {denenen}, ön elemede {sum(elenen.values())} {dict(elenen)}, değerlendirilen "
                  f"{denenen - sum(elenen.values())}, geçerli {gecerli}, {time.time()-t0:.0f} s", flush=True)
    return gecerli, denenen


def clb_kisiti_uygula(ad):
    """Sonradan eklenen C_lβ ≥ CLB_MIN kısıtını mevcut kayda uygular (C_lβ değerleri kayıtta olduğundan sonuç yeniden
    değerlendirmeyle aynıdır): ihlal edenler geçersiz sayılır, nedeni ve ihlal derecesi eklenir."""
    import csv
    yol = os.path.join(ga.KLASOR, ad + ".csv")
    R = list(csv.DictReader(open(yol, encoding="utf-8")))
    alan = list(R[0].keys())
    n = 0
    for r in R:
        try:
            clb = float(r.get("Clb") or "nan")
        except ValueError:
            continue
        if np.isfinite(clb) and clb < pu.CLB_MIN:
            neden = f"C_lβ < {pu.CLB_MIN} (aşırı yatış kararlılığı)"
            if neden not in r["neden"]:
                n += r["gecerli"] == "True"
                r["gecerli"] = "False"
                r["neden"] = "; ".join(x for x in (r["neden"], neden) if x)
                r["ihlal"] = f"{float(r['ihlal'] or 0) + (pu.CLB_MIN - clb) / abs(pu.CLB_MIN):.4f}"
    with open(yol, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, alan); w.writeheader(); w.writerows(R)
    return n


def havuz_yenile(kaynak="havuz6", ad="havuz7", isci=6):
    """Kaynak veri setlerindeki geçerli tasarımları güncel modelle yeniden değerlendirir (genler güncel aralıklara
    kırpılır) ve yeni bir veri setine yazar: model değiştiğinde uygun havuzu baştan aramadan tazelemek için."""
    R = [r for a in kaynak.split("+") for r in gi.oku(a) if r["gecerli"]]
    U = np.array([[r[k] for k, _ in ga.SUREKLI] for r in R])
    _, ix = np.unique(np.round(U, 6), axis=0, return_index=True)
    R = [R[i] for i in sorted(ix)]
    X = [np.clip(np.array([r[k] for k, _ in ga.SUREKLI]), ga.LO, ga.HI) for r in R]
    Z = [np.array([ga.KESIKLI[i][1].index(r[ga.KESIKLI[i][0]]) for i in range(len(ga.KESIKLI))]) for r in R]
    yol = os.path.join(ga.KLASOR, ad + ".csv")
    if os.path.exists(yol):
        os.remove(yol)
    D = []
    with ProcessPoolExecutor(isci) as ex:                   # her sonuç geldikçe kayda (EvaluationLogViewer canlı izler)
        for x, z, d in zip(X, Z, ex.map(ga._degerlendir, zip(X, Z), chunksize=1)):
            ga.kaydet(yol, 0, x, z, d); D.append(d)
    return sum(bool(d.get("gecerli")) for d in D), len(D)
