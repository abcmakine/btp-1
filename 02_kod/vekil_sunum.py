"""ANN vekil (danışman madde 3) için sunum figürleri: az sayıda, tek mesajlı, büyük yazılı.

1_duzenek.png       : klasik yol (GA + AVL) ile ML yolu (GA + ANN + uyarlamalı örnekleme), süreleriyle
2_ag_yapisi.png     : sinir ağlarının yapısı (girdi kodlaması, katmanlar, çıktılar, topluluk)
3_dogruluk.png      : vekil ne kadar iyi tahmin ediyor (R², aynı koşu – başka koşu) ve öğrenme eğrisi
4_uyarlamali.png    : vekil sömürüsü ve uyarlamalı örnekleme turları (60 tasarımın AVL'deki akıbeti, HV)
5_tahmin_gercek.png : vekil tahmini → AVL değeri okları, tt15 cepheleriyle (süre – V_s)
6_geometri.png      : iki yolun bulduğu en iyi planformlar (Chupito ile)
7_karne.png         : sonuç karnesi (HV, süre, baskınlık)
Veriler mevcut tablolardan ve doğrulama kayıtlarından; eğitim ya da GA koşusu yok.
Kullanım: py -3.12 vekil_sunum.py
"""
import csv
import os
import sys

os.environ.setdefault("GA_CST2", "1")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
import numpy as np

import yollar

FD = os.path.join(yollar.FIGURLER, "vekil", "sunum")
TAB = yollar.TABLOLAR
DENEY = os.path.join(yollar.GA, "deneyler", "vekil_ga")
TURLAR = ["vekil_tt15"] + [f"vekil_tt15_i{i}" for i in range(1, 5)]

MAVI, TURUNCU, CAMGOBEGI = "#2a78d6", "#eb6834", "#1baf7a"     # AVL GA, ANN vekil, doğrulama
MUREKKEP, IKINCIL, SOLUK, IZGARA = "#0b0b0b", "#52514e", "#a3a29c", "#e4e3df"
plt.rcParams.update({"font.size": 13, "axes.titlesize": 15, "axes.labelsize": 13, "axes.edgecolor": SOLUK,
                     "axes.labelcolor": MUREKKEP, "xtick.color": IKINCIL, "ytick.color": IKINCIL, "axes.grid": True,
                     "grid.color": IZGARA, "grid.linewidth": 0.8, "axes.spines.top": False, "axes.spines.right": False,
                     "legend.frameon": False, "figure.facecolor": "white", "savefig.facecolor": "white"})


def kaydet(fig, ad):
    os.makedirs(FD, exist_ok=True)
    fig.savefig(os.path.join(FD, ad), dpi=150, bbox_inches="tight")
    plt.close(fig)
    print("yazıldı:", ad, flush=True)


def baslik(fig, ana, alt=None):
    fig.text(0.01, 1.0, ana, fontsize=19, weight="bold", color=MUREKKEP, va="bottom")
    if alt:
        fig.text(0.01, 0.985, alt, fontsize=13, color=IKINCIL, va="top")


def sayi(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return np.nan


def dogrulama(ad):
    return list(csv.DictReader(open(os.path.join(DENEY, ad, ad + "_avl_dogrulama.csv"), encoding="utf-8")))


# ---------------------------------------------------------------------------------------------------- 1
def kutu(ax, x, y, w, h, metin, renk, alt=None):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.12", fc=renk + "22", ec=renk, lw=2))
    ax.text(x + w / 2, y + h / 2 + (0.14 if alt else 0), metin, ha="center", va="center", fontsize=13.5, weight="bold",
            color=MUREKKEP)
    if alt:
        ax.text(x + w / 2, y + h / 2 - 0.24, alt, ha="center", va="center", fontsize=11, color=IKINCIL)


def ok(ax, a, b, renk=IKINCIL, rad=0.0, metin=None, mxy=None):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=18, lw=1.8, color=renk,
                                 connectionstyle=f"arc3,rad={rad}"))
    if metin:
        ax.text(*mxy, metin, ha="center", va="center", fontsize=11, color=renk, style="italic")


def sekil_duzenek():
    fig, ax = plt.subplots(figsize=(15, 6.6))
    ax.set_xlim(0, 15); ax.set_ylim(0, 6.6); ax.axis("off")
    ax.text(0.1, 6.2, "Klasik yol: her tasarım fizik modeliyle", fontsize=14, weight="bold", color=MAVI)
    kutu(ax, 0.3, 4.6, 3.0, 1.2, "NSGA-II", MAVI, "nüfus 200")
    kutu(ax, 4.6, 4.6, 3.6, 1.2, "AVL + XFOIL", MAVI, "≈ 1 s / tasarım")
    kutu(ax, 9.6, 4.6, 5.0, 1.2, "tt15: 100 nesil ≈ 6 saat", MAVI, "200 nesil: ~41 bin tasarım")
    ok(ax, (3.35, 5.35), (4.55, 5.35)); ok(ax, (4.55, 5.0), (3.35, 5.0), metin="amaçlar,\nkısıtlar", mxy=(3.95, 4.15))
    ok(ax, (8.25, 5.2), (9.55, 5.2))

    ax.text(2.3, 3.55, "ML yolu: fizik modeli yerine ANN vekil", fontsize=14, weight="bold", color=TURUNCU)
    kutu(ax, 0.3, 1.9, 3.0, 1.25, "tt15 kayıtları", MAVI, "36 174 tasarım (%90)")
    kutu(ax, 4.0, 1.9, 3.4, 1.25, "ANN vekil", TURUNCU, "5 MLP · 134 girdi → 23 çıktı")
    kutu(ax, 8.1, 1.9, 3.0, 1.25, "NSGA-II + ANN", TURUNCU, "0.1 ms / tasarım")
    kutu(ax, 11.8, 1.9, 2.9, 1.25, "AVL doğrulama", CAMGOBEGI, "cepheden 60 tasarım")
    ok(ax, (3.35, 2.52), (3.95, 2.52)); ok(ax, (7.45, 2.52), (8.05, 2.52)); ok(ax, (11.15, 2.52), (11.75, 2.52))
    ok(ax, (13.25, 1.85), (5.7, 1.85), renk=CAMGOBEGI, rad=-0.28)
    ax.text(9.5, 0.12, "uyarlamalı örnekleme: doğrulanan tasarımlar eğitime geri eklenir (4 tur)", ha="center",
            fontsize=12, color=CAMGOBEGI, style="italic")
    ok(ax, (1.8, 4.55), (1.8, 3.2), renk=SOLUK)
    ax.text(1.95, 4.2, "eğitim verisi", fontsize=11, color=IKINCIL, style="italic")
    ax.text(5.7, 3.3, "eğitim 22 dk", ha="center", fontsize=11, color=IKINCIL)
    ax.text(9.6, 3.3, "100 nesil 7 dk", ha="center", fontsize=11, color=IKINCIL)
    baslik(fig, "Makine öğrenmesi düzeneği: aynı GA, değerlendirici olarak yapay sinir ağı",
           "ANN, AVL'den ~10 000 kat hızlı; ama kendi verisini AVL koşusundan alıyor ve sonucu yine AVL ile doğrulanıyor")
    fig.subplots_adjust(left=0.0, right=1.0)
    kaydet(fig, "1_duzenek.png")


# ---------------------------------------------------------------------------------------------------- 2
def ag_ciz(ax, xs, boy, yc, yuk, renk, goster=7, etiket=True, r=0.09):
    """Katmanları örnek düğümlerle çizer; boy: gerçek nöron sayıları. -> her katmanın düğüm koordinatları."""
    D = []
    for x, n in zip(xs, boy):
        k = min(n, goster)
        ys = np.linspace(yc + yuk / 2, yc - yuk / 2, k) if k > 1 else np.array([yc])
        D.append((x, ys, n))
    for (x0, y0, _), (x1, y1, _) in zip(D[:-1], D[1:]):
        for a in y0:
            for b in y1:
                ax.plot([x0, x1], [a, b], c=renk, lw=0.5, alpha=0.18, zorder=1)
    for x, ys, n in D:
        for j, y in enumerate(ys):
            if n > goster and j == len(ys) // 2:
                ax.text(x, y, "⋮", ha="center", va="center", fontsize=16, color=IKINCIL, zorder=3)
                continue
            ax.add_patch(plt.Circle((x, y), r, fc="white", ec=renk, lw=1.8, zorder=2))
        if etiket:
            ax.text(x, ys[-1] - 0.32, f"{n}", ha="center", va="top", fontsize=12.5, weight="bold", color=MUREKKEP)
    return D


def sekil_ag():
    boyR, boyH, boyG = [134, 256, 256, 128, 23], [134, 128, 128, 1], [134, 256, 128, 1]
    par = lambda b: sum(a * c + c for a, c in zip(b[:-1], b[1:]))
    fig, ax = plt.subplots(figsize=(16, 9))
    ax.set_xlim(0, 16.6); ax.set_ylim(-0.4, 9.5); ax.axis("off"); ax.set_aspect("equal")
    # girdi blokları
    girdi = [("28 sürekli gen", "c0, yk, Λ, burulma, dihedral,\nuç, kuyruk ... (0–1 ölçekli)", 28),
             ("kök profili", "one-hot, 16 seçenek", 16), ("kırılma profili", "one-hot, 30 seçenek", 30),
             ("uç başı profili", "one-hot, 30 seçenek", 30), ("uç profili", "one-hot, 30 seçenek", 30)]
    y = 8.3
    ax.text(0.1, 8.75, "GİRDİ: 28 + 106 = 134", fontsize=14, weight="bold", color=MUREKKEP)
    for ad, alt, n in girdi:
        h = 0.55 + n / 30 * 0.55
        ax.add_patch(FancyBboxPatch((0.1, y - h), 2.75, h - 0.08, boxstyle="round,pad=0,rounding_size=0.08",
                                    fc=MAVI + "18", ec=MAVI, lw=1.4))
        ax.text(0.22, y - 0.2, ad, fontsize=12, weight="bold", va="top")
        ax.text(0.22, y - 0.5, alt, fontsize=9, color=IKINCIL, va="top")
        y -= h
    ax.add_patch(FancyArrowPatch((2.8, 4.6), (3.45, 6.1), arrowstyle="-|>", mutation_scale=16, lw=1.6, color=IKINCIL))
    ax.add_patch(FancyArrowPatch((2.8, 4.4), (3.45, 2.2), arrowstyle="-|>", mutation_scale=16, lw=1.6, color=IKINCIL))
    # 1) regresyon
    xs = [3.8, 5.6, 7.4, 9.2, 11.0]
    ag_ciz(ax, xs, boyR, 6.15, 3.4, TURUNCU, goster=9)
    for x, e in zip(xs, ["girdi", "gizli 1\nReLU", "gizli 2\nReLU", "gizli 3\nReLU", "çıktı\ndoğrusal"]):
        ax.text(x, 8.25, e, ha="center", va="bottom", fontsize=11, color=IKINCIL)
    ax.text(3.5, 9.1, f"1) Regresyon ağı (MLP): 23 büyüklüğü tahmin eder  ·  {par(boyR):,} parametre".replace(",", " "),
            fontsize=14, weight="bold", color=TURUNCU)
    cikti = [("amaçlar (4)", "süre, menzil, V_s, R_min"), ("kararlılık, trim (5)", "SM, C_nβ, C_lβ, ζ_DR, elevon"),
             ("hacim, yerleşim (5)", "iç hacim, kalınlık, FPV, boy, ek ihlal"), ("kütle, geometri (3)", "kütle, S, AR"),
             ("aerodinamik (6)", "L/D, C_L, V, P seyir; L/D_max, C_L,max")]
    for i, (a, b) in enumerate(cikti):
        yy = 7.75 - i * 0.72
        ax.add_patch(plt.Rectangle((11.45, yy - 0.5), 0.07, 0.55, color=TURUNCU, lw=0))
        ax.text(11.65, yy, a, fontsize=12, weight="bold", va="top")
        ax.text(11.65, yy - 0.3, b, fontsize=10, color=IKINCIL, va="top")
    # 2) sınıflandırıcılar
    ax.text(3.5, 3.55, "2) Sınıflandırıcılar: tasarım sayılabilir mi?", fontsize=14, weight="bold", color=CAMGOBEGI)
    ag_ciz(ax, [3.8, 5.0, 6.2, 7.4], boyH, 1.95, 1.9, CAMGOBEGI, goster=6, r=0.08)
    ax.text(7.65, 2.1, f"AVL hesaplayabilir mi?\n(sigmoid; AUC 0.96)\n{par(boyH):,} parametre".replace(",", " "),
            fontsize=11, va="center")
    ag_ciz(ax, [10.7, 11.9, 13.1, 14.3], boyG, 1.95, 1.9, CAMGOBEGI, goster=6, r=0.08)
    ax.text(14.55, 2.1, f"kısıtları sağlar mı?\n(sigmoid; AUC 0.91)\n{par(boyG):,} parametre".replace(",", " "),
            fontsize=11, va="center")
    # topluluk
    ax.add_patch(FancyBboxPatch((3.5, -0.35), 13.1, 0.62, boxstyle="round,pad=0,rounding_size=0.1", fc="#f6f5f2", ec=IZGARA))
    ax.text(3.7, -0.04, "Topluluk: her ağdan farklı tohumla 5 tane (uyarlamalı turlarda 3)  →  tahmin = ortalama, belirsizlik = ağlar arası "
            "std  ·  Adam, early stopping", fontsize=10.5, va="center", color=MUREKKEP)
    baslik(fig, "Yapay sinir ağının yapısı",
           "Bir tasarımın genlerini alır, AVL + XFOIL'in ~1 saniyede hesapladığını ~0.1 ms'de tahmin eder (scikit-learn MLP)")
    kaydet(fig, "2_ag_yapisi.png")


def sekil_dogruluk():
    D = list(csv.DictReader(open(os.path.join(TAB, "vekil_dogruluk.csv"), encoding="utf-8")))
    goster = [("menzil_km", "menzil"), ("kutle_g", "kütle"), ("hacim_oran", "iç hacim oranı"), ("Cnb", "C_nβ"),
              ("Clb", "C_lβ"), ("Vs", "V_s"), ("Rmin", "R_min"), ("t_dk", "uçuş süresi"), ("zeta_dr", "ζ_DR (dutch roll)"),
              ("fpv_acik", "FPV açıklığı"), ("SM", "statik marj")]
    r2 = {(d["küme"], d["büyüklük"]): sayi(d["R2 / AUC"]) for d in D}
    k15, k16 = "tt15 %10 (aynı koşu)", "tt16 (başka koşu)"
    fig, ax = plt.subplots(1, 2, figsize=(15, 6.4), gridspec_kw={"width_ratios": [1.15, 1]})
    a = ax[0]
    for i, (k, e) in enumerate(goster):
        x15, x16 = r2[(k15, k)], r2[(k16, k)]
        a.plot([x16, x15], [i, i], c=SOLUK, lw=2, zorder=1)
        a.scatter(x15, i, s=90, c=MAVI, zorder=3, edgecolor="white", lw=1.5)
        a.scatter(x16, i, s=90, c=TURUNCU, zorder=3, edgecolor="white", lw=1.5)
        a.text(min(x15, x16) - 0.02, i, f"{x16:.2f}", ha="right", va="center", fontsize=11, color=IKINCIL)
    a.set_yticks(range(len(goster))); a.set_yticklabels([e for _, e in goster]); a.invert_yaxis()
    a.set_xlim(0.2, 1.02); a.set_xlabel("R² (1 = kusursuz tahmin)")
    a.axvspan(0.9, 1.02, color=CAMGOBEGI, alpha=0.07, lw=0)
    a.scatter([], [], s=90, c=MAVI, label="aynı koşu (tt15'ten ayrılan %10)")
    a.scatter([], [], s=90, c=TURUNCU, label="başka koşu (tt16, hiç görmediği)")
    a.legend(loc="upper left", fontsize=11.5)
    a.set_title("Amaçlar iyi, kısıt sınırları zayıf", loc="left", color=MUREKKEP)
    a.grid(axis="y", visible=False)

    E = list(csv.DictReader(open(os.path.join(TAB, "vekil_ogrenme_egrisi.csv"), encoding="utf-8")))
    n = np.array([sayi(e["n_egitim"]) for e in E])
    b = ax[1]
    renk = {"R2_menzil_km": (MAVI, "menzil"), "R2_Vs": (TURUNCU, "V_s"), "R2_Rmin": (CAMGOBEGI, "R_min"),
            "R2_t_dk": ("#6250d6", "uçuş süresi")}
    for k, (c, e) in renk.items():
        y = np.array([sayi(r[k]) for r in E])
        b.semilogx(n, y, "o-", c=c, lw=2, ms=8, mec="white", mew=1.5)
        b.text(n[-1] * 1.12, y[-1] + {"R2_Vs": 0.02, "R2_Rmin": -0.02}.get(k, 0), f"{e}  {y[-1]:.2f}", va="center", fontsize=12, color=MUREKKEP)
    b.set_xlim(800, 60000); b.set_ylim(0, 1.02)
    b.set_xticks([1000, 2000, 5000, 10000, 18679]); b.set_xticklabels(["1k", "2k", "5k", "10k", "18.7k"])
    b.set_xlabel("eğitimdeki tasarım sayısı (performansı hesaplanan)"); b.set_ylabel("R² (tt16, başka koşu)")
    b.set_title("Veri arttıkça hâlâ iyileşiyor: doymadı", loc="left", color=MUREKKEP)
    baslik(fig, "Vekil ne kadar iyi tahmin ediyor?",
           "Menzil ve kütle neredeyse kusursuz; statik marj ve FPV açıklığı gibi kısıt büyüklükleri başka koşuda dağılıyor")
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    kaydet(fig, "3_dogruluk.png")


# ---------------------------------------------------------------------------------------------------- 3, 4, 5, 6
def hazirla():
    import ga
    import ga_izle as gi
    R15 = gi.oku("temel_tarama_15")
    ref = gi.ref_degerler(R15)
    nf = lambda r: [-r["t_dk"] / ref["t_dk"], -r["menzil_km"] / ref["menzil_km"], r["Vs"] / ref["Vs"], r["Rmin"] / ref["Rmin"]]
    G15 = [r for r in R15 if r["gecerli"] and isinstance(r.get("t_dk"), float)]
    cephe = {}
    for g in (100, 200):
        Rg = [r for r in G15 if r["nesil"] <= g]
        F = np.array([nf(r) for r in Rg]); ix = gi.pareto(F)
        cephe[g] = ([Rg[i] for i in ix], ga.hipervolum(F[ix]))
    tur = []
    for ad in TURLAR:
        D = dogrulama(ad)
        gec = [d for d in D if d["avl_gecerli"] == "True"]
        hes = [d for d in D if d["avl_t_dk"] != ""]
        Fv = np.array([nf({k: sayi(d[f"avl_{k}"]) for k in ("t_dk", "menzil_km", "Vs", "Rmin")}) for d in gec])
        tur.append({"ad": ad, "D": D, "gecerli": len(gec), "hesaplanan": len(hes), "n": len(D),
                    "hv": ga.hipervolum(Fv) if len(Fv) else 0.0})
    return ga, gi, R15, ref, nf, cephe, tur


def sekil_uyarlamali(cephe, tur):
    fig, ax = plt.subplots(1, 2, figsize=(15, 5.8), gridspec_kw={"width_ratios": [1.25, 1]})
    a = ax[0]
    x = np.arange(len(tur))
    g = np.array([t["gecerli"] for t in tur]); h = np.array([t["hesaplanan"] for t in tur]); n = np.array([t["n"] for t in tur])
    a.bar(x, g, 0.62, color=CAMGOBEGI, label="AVL'de geçerli")
    a.bar(x, h - g, 0.62, bottom=g, color=CAMGOBEGI + "55", label="hesaplandı ama kısıt ihlali")
    a.bar(x, n - h, 0.62, bottom=h, color=IZGARA, label="AVL'ye gelmeden elendi (CG, gövde h/w)")
    for i, t in enumerate(tur):
        a.text(i, n[i] + 1.2, f"{g[i]}/60", ha="center", fontsize=14, weight="bold", color=MUREKKEP)
    a.set_xticks(x); a.set_xticklabels(["ilk vekil"] + [f"tur {i}" for i in range(1, 5)])
    a.set_ylim(0, 70); a.set_ylabel("vekil cephesinden doğrulanan 60 tasarım")
    a.legend(loc="upper center", ncol=3, fontsize=11, bbox_to_anchor=(0.5, -0.09))
    a.grid(axis="x", visible=False)
    a.text(0, 36, "GA, vekilin\nyanıldığı\nbölgeyi\nsömürdü", ha="center", va="center", fontsize=11.5, color=IKINCIL)
    a.set_title("Doğrulanan tasarımların akıbeti", loc="left")

    b = ax[1]
    hv = [t["hv"] for t in tur]
    b.bar(x, hv, 0.62, color=TURUNCU)
    for i, v in enumerate(hv):
        b.text(i, v + 0.002, f"{v:.3f}", ha="center", fontsize=12, color=MUREKKEP)
    for gg, ls, e in ((100, "--", "tt15, eşit bütçe (100 nesil)"), (200, ":", "tt15, 200 nesil")):
        b.axhline(cephe[gg][1], c=MAVI, ls=ls, lw=2)
        b.text(4.45, cephe[gg][1] + 0.0015, f"{e}: {cephe[gg][1]:.3f}", ha="right", fontsize=11.5, color=MAVI)
    b.set_xticks(x); b.set_xticklabels(["ilk"] + [f"tur {i}" for i in range(1, 5)])
    b.set_ylim(0, 0.12); b.set_ylabel("AVL'de geçerli vekil tasarımlarının HV'si")
    b.grid(axis="x", visible=False)
    b.set_title("Hipervolüm (Chupito'ya normalize)", loc="left")
    baslik(fig, "Vekil kendi hatasını sömürüyor; uyarlamalı örnekleme kısmen düzeltiyor",
           "Her turda vekil cephesi AVL ile ölçülüp eğitime eklendi; en iyi tur (3) bile tt15'in eşit bütçedeki cephesine ulaşmadı")
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    kaydet(fig, "4_uyarlamali.png")


def sekil_tahmin_gercek(ref, cephe, tur):
    D = tur[3]["D"]
    fig, ax = plt.subplots(figsize=(13, 7.4))
    C200, C100 = cephe[200][0], cephe[100][0]
    ax.scatter([r["t_dk"] for r in C200], [r["Vs"] for r in C200], s=26, c=MAVI + "40", lw=0, label="tt15 cephesi, 200 nesil (AVL GA)")
    ax.scatter([r["t_dk"] for r in C100], [r["Vs"] for r in C100], s=34, c=MAVI, lw=0, label="tt15 cephesi, 100 nesil (eşit bütçe)")
    for d in D:
        if d["avl_t_dk"] == "":
            continue
        p = (sayi(d["vekil_t_dk"]), sayi(d["vekil_Vs"])); q = (sayi(d["avl_t_dk"]), sayi(d["avl_Vs"]))
        ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=9, lw=0.9, color=SOLUK, zorder=2))
    hes = [d for d in D if d["avl_t_dk"] != ""]
    ax.scatter([sayi(d["vekil_t_dk"]) for d in hes], [sayi(d["vekil_Vs"]) for d in hes], s=30, marker="x", c=TURUNCU, lw=1.6,
               zorder=3, label="ANN'in tahmini")
    gec = [d for d in hes if d["avl_gecerli"] == "True"]; gecmez = [d for d in hes if d["avl_gecerli"] != "True"]
    ax.scatter([sayi(d["avl_t_dk"]) for d in gec], [sayi(d["avl_Vs"]) for d in gec], s=80, c=CAMGOBEGI, edgecolor="white",
               lw=1.5, zorder=4, label=f"AVL değeri, geçerli ({len(gec)})")
    ax.scatter([sayi(d["avl_t_dk"]) for d in gecmez], [sayi(d["avl_Vs"]) for d in gecmez], s=60, facecolor="none",
               edgecolor=IKINCIL, lw=1.3, zorder=4, label=f"AVL değeri, kısıt ihlali ({len(gecmez)})")
    ax.scatter(ref["t_dk"], ref["Vs"], s=320, marker="*", c=MUREKKEP, zorder=5)
    ax.annotate("Chupito", (ref["t_dk"], ref["Vs"]), (8, 8), textcoords="offset points", fontsize=13, weight="bold")
    ax.set_xlabel("uçuş süresi (dk)  →  daha iyi"); ax.set_ylabel("stall hızı V_s (m/s)  ↓  daha iyi")
    ax.set_xlim(85, 172); ax.set_ylim(8.7, 15.5)
    ax.legend(loc="upper left", fontsize=11.5)
    bt = np.mean([sayi(d["vekil_t_dk"]) - sayi(d["avl_t_dk"]) for d in hes])
    bv = np.mean([sayi(d["vekil_Vs"]) - sayi(d["avl_Vs"]) for d in hes])
    ax.text(0.99, 0.03, f"ortalama sapma (ANN − AVL): süre {bt:+.1f} dk, V_s {bv:+.2f} m/s\n→ ANN iyimser: oklar sağ-alttan sol-üste",
            transform=ax.transAxes, ha="right", va="bottom", fontsize=12, color=IKINCIL)
    baslik(fig, "ANN'in vaadi ile AVL'nin ölçtüğü: her ok bir tasarım",
           f"Tur 3 vekilinin cephesinden 60 tasarım; {len(hes)} tanesi AVL'de hesaplandı, {len(gec)} tanesi bütün kısıtları sağladı")
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    kaydet(fig, "5_tahmin_gercek.png")


def sekil_geometri(gi, ref, cephe, tur):
    import performans_uk as pu
    import tasarim_3b as t3
    import ucan_kanat_param as uk
    w = gi.senaryolar()["genel"]
    en15 = max(cephe[200][0], key=lambda r: gi.pi_hesap(r, ref, w))
    V = []
    for d in tur[3]["D"]:
        if d["avl_gecerli"] != "True":
            continue
        r = {k: (sayi(v) if not k.startswith("profil") else v) for k, v in d.items()}
        for k in ("t_dk", "menzil_km", "Vs", "Rmin", "S_m2", "AR", "kutle_g", "SM", "LD_seyir"):
            r[k] = sayi(d[f"avl_{k}"])
        V.append(r)
    env = max(V, key=lambda r: gi.pi_hesap(r, ref, w))
    y = np.linspace(0, uk.S_YARI, 300)
    fig, ax = plt.subplots(1, 3, figsize=(16, 6.2), gridspec_kw={"width_ratios": [1, 1, 0.8]})
    ax[1].sharey(ax[0])
    lc, tc = uk.planform(pu.au.chupito_param(), y)
    for a, (r, renk, ad) in zip(ax[:2], ((en15, MAVI, "AVL GA (tt15)"), (env, TURUNCU, "ANN vekil GA (tur 3)"))):
        a.fill_between(np.r_[-y[::-1], y], np.r_[lc[::-1], lc], np.r_[tc[::-1], tc], color=IZGARA, lw=0, label="Chupito")
        P, K = t3.satirdan(r)
        le, te = uk.planform(pu.au.uc_duzelt(P, K), y)
        a.fill_between(np.r_[-y[::-1], y], np.r_[le[::-1], le], np.r_[te[::-1], te], color=renk + "33", lw=0)
        a.plot(np.r_[-y[::-1], y], np.r_[le[::-1], le], c=renk, lw=2.2)
        a.plot(np.r_[-y[::-1], y], np.r_[te[::-1], te], c=renk, lw=2.2)
        a.plot([-y[-1], -y[-1]], [le[-1], te[-1]], c=renk, lw=2.2); a.plot([y[-1], y[-1]], [le[-1], te[-1]], c=renk, lw=2.2)
        a.set_aspect("equal"); a.set_xlabel("y (mm)")
        pi = gi.pi_hesap(r, ref, w)
        a.set_title(f"{ad}\ngenel PI {pi:.3f} · {r['t_dk']:.0f} dk · {r['menzil_km']:.0f} km · V_s {r['Vs']:.1f} m/s",
                    loc="left", color=renk, fontsize=13.5)
        a.grid(alpha=0.5)
    ax[0].set_ylabel("x, burundan geriye (mm)"); ax[0].invert_yaxis()
    ax[0].text(0.02, 0.03, "gri: Chupito", transform=ax[0].transAxes, fontsize=11, color=IKINCIL)
    G = list(csv.DictReader(open(os.path.join(TAB, "vekil_cephe_geometri.csv"), encoding="utf-8")))
    gs = {g["değişken"]: g for g in G}
    k15, kv = "tt15 cephesi (AVL GA, 200 nesil)", "vekil cephesi, AVL'de geçerli"
    sat = [("kök veteri c0 (mm)", "c0"), ("kırılma yeri yk (mm)", "yk"), ("açıklık oranı AR", "AR"), ("ok açısı Λo (°)", "Lo"),
           ("statik marj SM", "SM"), ("kök profili", "profil_kok"), ("kırılma profili", "profil_kirilma")]
    a = ax[2]; a.axis("off")
    a.text(0.0, 0.97, "cephe medyanı", fontsize=13, weight="bold", transform=a.transAxes)
    a.text(0.66, 0.97, "tt15", fontsize=13, weight="bold", color=MAVI, transform=a.transAxes, ha="center")
    a.text(0.9, 0.97, "vekil", fontsize=13, weight="bold", color=TURUNCU, transform=a.transAxes, ha="center")
    for i, (e, k) in enumerate(sat):
        yy = 0.86 - i * 0.105
        f = lambda s: s.split(" [")[0] if not k.startswith("profil") else s.split(" ")[0]
        a.text(0.0, yy, e, fontsize=12, transform=a.transAxes, color=IKINCIL)
        a.text(0.66, yy, f(gs[k][k15]), fontsize=12.5, transform=a.transAxes, ha="center")
        a.text(0.9, yy, f(gs[k][kv]), fontsize=12.5, transform=a.transAxes, ha="center")
        a.plot([0, 1], [yy - 0.04, yy - 0.04], c=IZGARA, lw=0.8, transform=a.transAxes)
    baslik(fig, "İki yol farklı uçaklara gidiyor",
           "Vekil daha kısa kök veterli, daha ince uzun, SM'yi kısıttan uzak tutan bir aile buluyor; AVL'de bu aile daha zayıf")
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    kaydet(fig, "6_geometri.png")


def sekil_karne(cephe, tur):
    T = {d["ölçüt"]: d["değer"] for d in csv.DictReader(open(os.path.join(TAB, "vekil_tutarlilik.csv"), encoding="utf-8"))}
    fig = plt.figure(figsize=(15, 5.6))
    a = fig.add_axes([0.04, 0.12, 0.42, 0.72])
    etk = ["ANN vekil GA\n(tur 3, 17 tasarım)", "AVL GA, 100 nesil\n(eşit bütçe)", "AVL GA, 200 nesil"]
    hv = [tur[3]["hv"], cephe[100][1], cephe[200][1]]
    a.barh(range(3), hv, 0.6, color=[TURUNCU, MAVI, MAVI + "88"])
    for i, v in enumerate(hv):
        a.text(v + 0.002, i, f"{v:.3f}", va="center", fontsize=15, weight="bold")
    a.set_yticks(range(3)); a.set_yticklabels(etk, fontsize=12.5); a.invert_yaxis()
    a.set_xlim(0, 0.125); a.set_xlabel("hipervolüm (büyük iyi)"); a.grid(axis="y", visible=False)
    a.set_title("Cephe kalitesi", loc="left")
    kart = [("7 dk", "vekil GA, 100 nesil\n(AVL GA ≈ 6 saat)", TURUNCU),
            ("%1–5", "amaç tahmin hatası\n(süre 1.9, menzil 1.1, R_min 5.5)", TURUNCU),
            (T["tt15, 100. nesil (eşit bütçe): vekil tasarımlarından tt15 cephesince baskılanan"],
             "vekil tasarımından\ntt15 cephesince geçilen", MAVI),
            (T["tt15, 100. nesil (eşit bütçe): tt15 cephesinden vekil tasarımlarınca baskılanan"],
             "tt15 cephe tasarımından\nvekilin geçtiği", MAVI)]
    for i, (v, e, c) in enumerate(kart):
        x0 = 0.52 + (i % 2) * 0.24; y0 = 0.50 - (i // 2) * 0.40
        ax = fig.add_axes([x0, y0, 0.22, 0.34]); ax.axis("off")
        ax.add_patch(FancyBboxPatch((0.02, 0.02), 0.96, 0.96, boxstyle="round,pad=0,rounding_size=0.06", fc="#f6f5f2",
                                    ec=IZGARA, transform=ax.transAxes))
        ax.text(0.08, 0.66, v, fontsize=26, weight="bold", color=c, transform=ax.transAxes, va="center")
        ax.text(0.08, 0.27, e, fontsize=11.5, color=IKINCIL, transform=ax.transAxes, va="center")
    baslik(fig, "Sonuç: hızlı ve yakın, ama tek başına optimum vermiyor",
           "Vekil keşif ve ön eleme için değerli; son karar için AVL doğrulaması şart")
    kaydet(fig, "7_karne.png")


if __name__ == "__main__":
    sekil_duzenek()
    sekil_ag()
    sekil_dogruluk()
    ga, gi, R15, ref, nf, cephe, tur = hazirla()
    print({t["ad"]: (t["gecerli"], t["hesaplanan"], round(t["hv"], 5)) for t in tur},
          {g: round(c[1], 5) for g, c in cephe.items()}, flush=True)
    sekil_uyarlamali(cephe, tur)
    sekil_tahmin_gercek(ref, cephe, tur)
    sekil_geometri(gi, ref, cephe, tur)
    sekil_karne(cephe, tur)
