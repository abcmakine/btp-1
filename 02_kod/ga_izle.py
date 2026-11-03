"""İP-1: GA evriminin görselleştirilmesi (veri setinden; GA koşarken her nesil sonunda güncellenir).

Dört pano (03_cikti/ga/izleme_<ad>/):
  ilerleme.png  : nesil başına geçerli tasarım oranı, ortalama/en küçük kısıt ihlali, geçerlilerde en iyi senaryo
                  değerleri (Chupito karşılığı kesikli çizgi) ve elenme nedenlerinin dağılımı
  amac_uzayi.png: senaryo değerleri ikili düzlemlerde (süre–menzil, stall hızı–dönüş yarıçapı, süre–stall hızı,
                  menzil–dönüş yarıçapı); renk nesil, siyah halka Pareto cephesi, yıldız Chupito
  planformlar.png: her senaryonun PI'sına göre en iyi geçerli tasarımın yarım planformu ve wingleti, nesiller
                  ilerledikçe (açık renkten koyuya), Chupito ile birlikte
  genler.png    : genlerin aralıklarına göre normalize dağılımı, nesil başına (medyan ve %10–90 bandı) — popülasyonun
                  hangi yöne kaydığını gösterir
Kullanım: py -3.12 ga_izle.py [--ad veri_seti]
"""
import argparse
import csv
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import ucan_kanat_param as uk
from montaj import KOK

KLASOR = os.path.join(KOK, "03_cikti", "ga")
AMAC = [("t_dk", "uçuş süresi (dk)", 1), ("menzil_km", "menzil (km)", 1), ("Vs", "stall hızı (m/s)", -1),
        ("Rmin", "dönüş yarıçapı (m)", -1)]                   # yön: 1 büyük iyi, -1 küçük iyi


def oku(ad):
    R = list(csv.DictReader(open(os.path.join(KLASOR, ad + ".csv"), encoding="utf-8")))
    for r in R:
        for k, v in r.items():
            try:
                r[k] = float(v)
            except (TypeError, ValueError):
                pass
        r["gecerli"] = r["gecerli"] in (True, "True", 1.0)
    return R


def pareto(F):
    """F: (n, m), hepsi küçültülür; baskın olmayanların indeksleri."""
    n = len(F); ok = np.ones(n, bool)
    for i in range(n):
        if ok[i]:
            b = np.all(F <= F[i], 1) & np.any(F < F[i], 1)
            if b.any():
                ok[i] = False
    return np.flatnonzero(ok)


def ref_degerler():
    import performans_uk as pu
    import json
    yol = os.path.join(KLASOR, "chupito_ref.json")
    if not os.path.exists(yol):
        import ga                                         # referans GA ile aynı AVL çözünürlüğünde
        pu.au.NCHORD, pu.au.SERIT_MM = ga.GA_NCHORD, ga.GA_SERIT
        d = pu.degerlendir(pu.au.chupito_param(), pu.au.KESIT_CHUPITO, klasor=os.path.join(pu.KLASOR, "is_ref"))
        json.dump({k: d[k] for k in ("t_dk", "menzil_km", "Vs", "Rmin")}, open(yol, "w"))
    return json.load(open(yol))


def pi_hesap(r, ref, w):
    return (w[0] * r["t_dk"] / ref["t_dk"] + w[1] * r["menzil_km"] / ref["menzil_km"]
            + w[2] * ref["Vs"] / r["Vs"] - w[3] * r["Rmin"] / ref["Rmin"])


def ilerleme(R, ref, cikti):
    G = sorted({int(r["nesil"]) for r in R})
    fig, ax = plt.subplots(2, 3, figsize=(15, 8))
    oran = [np.mean([r["gecerli"] for r in R if r["nesil"] == g]) * 100 for g in G]
    ax[0, 0].plot(G, oran, "o-"); ax[0, 0].set_title("geçerli tasarım oranı (%)"); ax[0, 0].set_ylim(0, 100)
    ih = [[r["ihlal"] for r in R if r["nesil"] == g] for g in G]
    ax[0, 1].plot(G, [np.mean(v) for v in ih], "o-", label="ortalama")
    ax[0, 1].plot(G, [np.min(v) for v in ih], "s-", label="en küçük")
    ax[0, 1].set_title("kısıt ihlali"); ax[0, 1].legend(); ax[0, 1].set_yscale("symlog", linthresh=0.1)
    # elenme nedenleri (nesil başına oran)
    nedenler = ["CG", "iç hacim", "C_nβ", "işletme", "seyirde elevon", "geometri", "AVL", "C_lβ"]
    alt = np.zeros(len(G))
    for k, n in enumerate(nedenler):
        v = np.array([np.mean([n in str(r["neden"]) for r in R if r["nesil"] == g]) * 100 for g in G])
        if v.any():
            ax[0, 2].bar(G, v, bottom=alt, label=n, color=f"C{k}"); alt += v
    ax[0, 2].set_title("elenme nedenleri (% tasarım, üst üste)"); ax[0, 2].legend(fontsize=7)
    for a, (k, et, yon) in zip([ax[1, 0], ax[1, 1], ax[1, 2]], AMAC[:3]):
        en = []
        for g in G:
            v = [r[k] for r in R if r["nesil"] <= g and r["gecerli"]]
            en.append((max if yon > 0 else min)(v) if v else np.nan)
        a.plot(G, en, "o-", label="en iyi geçerli (birikimli)")
        a.axhline(ref[k], color="k", ls="--", lw=1, label="Chupito karşılığı")
        a.set_title(et); a.legend(fontsize=8)
    for a in ax.flat:
        a.set_xlabel("nesil"); a.grid(alpha=0.3)
    fig.suptitle(f"GA ilerlemesi: {len(R)} tasarım, {sum(r['gecerli'] for r in R)} geçerli")
    fig.tight_layout(); fig.savefig(os.path.join(cikti, "ilerleme.png"), dpi=110); plt.close(fig)


def amac_uzayi(R, ref, cikti):
    V = [r for r in R if r["gecerli"]]
    Rall = [r for r in R if isinstance(r.get("t_dk"), float)]
    fig, ax = plt.subplots(2, 2, figsize=(12, 9))
    ciftler = [(0, 1), (2, 3), (0, 2), (1, 3)]
    if V:
        F = np.array([[-r["t_dk"], -r["menzil_km"], r["Vs"], r["Rmin"]] for r in V])
        P = set(pareto(F))
    nmax = max(r["nesil"] for r in R) or 1
    for a, (i, j) in zip(ax.flat, ciftler):
        ki, ei, _ = AMAC[i]; kj, ej, _ = AMAC[j]
        a.scatter([r[ki] for r in Rall if not r["gecerli"]], [r[kj] for r in Rall if not r["gecerli"]], s=8,
                  c="0.8", label="geçersiz (performansı hesaplanan)")
        if V:
            sc = a.scatter([r[ki] for r in V], [r[kj] for r in V], s=18, c=[r["nesil"] for r in V], cmap="viridis",
                           vmin=0, vmax=nmax, label="geçerli")
            a.scatter([V[p][ki] for p in P], [V[p][kj] for p in P], s=60, facecolor="none", edgecolor="k",
                      lw=1.2, label="Pareto cephesi")
        a.plot(ref[ki], ref[kj], "r*", ms=14, label="Chupito karşılığı")
        a.set_xlabel(ei); a.set_ylabel(ej); a.grid(alpha=0.3)
    ax[0, 0].legend(fontsize=7)
    if V:
        fig.colorbar(sc, ax=ax, label="nesil", shrink=0.6)
    fig.suptitle("Amaç uzayı (geçerli tasarımlar nesle göre renkli)")
    fig.savefig(os.path.join(cikti, "amac_uzayi.png"), dpi=110); plt.close(fig)


def planformlar(R, ref, cikti):
    import performans_uk as pu
    V = [r for r in R if r["gecerli"]]
    fig, ax = plt.subplots(1, 4, figsize=(17, 5.5))
    y = np.linspace(0, uk.S_YARI, 300)
    ch = pu.au.chupito_param()
    lc, tc = uk.planform(ch, y)
    nmax = max(r["nesil"] for r in R) or 1
    cmap = plt.get_cmap("viridis")
    for a, (sen, w) in zip(ax, pu.SENARYO.items()):
        a.fill_between(y, lc, tc, color="0.85", lw=0, label="Chupito")
        if V:
            G = sorted({int(r["nesil"]) for r in V})
            for g in G:                                   # her nesilde (birikimli) bu senaryonun en iyisi
                aday = [r for r in V if r["nesil"] <= g]
                b = max(aday, key=lambda r: pi_hesap(r, ref, w))
                P = {k: b[k] for k in uk.ADLAR}
                le, te = uk.planform(P, y)
                renk = cmap(g / nmax)
                a.plot(y, le, color=renk, lw=1.4 if g == G[-1] else 0.7)
                a.plot(y, te, color=renk, lw=1.4 if g == G[-1] else 0.7)
                if g == G[-1] and b["w_h"] > 0:          # son en iyinin wingleti (yandan değil, uçta dikey çizgi)
                    a.annotate(f"winglet {b['w_h']:.0f} mm", (uk.S_YARI, le[-1]), xytext=(-90, -15),
                               textcoords="offset points", fontsize=8)
            a.set_title(f"{sen}: en iyi PI = {pi_hesap(b, ref, w):.2f}\nS {b['S_m2']:.3f} m², AR {b['AR']:.2f}, "
                        f"Λo {b['Lo']:.0f}°, {b['kutle_g']:.0f} g", fontsize=9)
        else:
            a.set_title(f"{sen}: henüz geçerli tasarım yok", fontsize=9)
        a.invert_yaxis(); a.set_aspect("equal"); a.grid(alpha=0.2); a.set_xlabel("y (mm)")
    ax[0].set_ylabel("x, burundan geriye (mm)")
    sm = plt.cm.ScalarMappable(cmap=cmap, norm=plt.Normalize(0, nmax))
    fig.colorbar(sm, ax=ax, label="nesil", shrink=0.7)
    fig.suptitle("Senaryo başına en iyi geçerli tasarımın evrimi (yarım planform; gri: Chupito)")
    fig.savefig(os.path.join(cikti, "planformlar.png"), dpi=110); plt.close(fig)


def genler(R, cikti):
    import ga
    adlar = [k for k, _ in ga.SUREKLI]
    G = sorted({int(r["nesil"]) for r in R})
    n = len(adlar); sut = 5; sat = int(np.ceil(n / sut))
    fig, ax = plt.subplots(sat, sut, figsize=(16, 2.4 * sat), sharex=True)
    for a, (k, (lo, hi)) in zip(ax.flat, ga.SUREKLI):
        M = [[(r[k] - lo) / (hi - lo) for r in R if r["nesil"] == g] for g in G]
        Mg = [[(r[k] - lo) / (hi - lo) for r in R if r["nesil"] == g and r["gecerli"]] for g in G]
        a.fill_between(G, [np.percentile(m, 10) for m in M], [np.percentile(m, 90) for m in M], alpha=0.25)
        a.plot(G, [np.median(m) for m in M], lw=1.5, label="nüfus medyanı")
        gg = [(g, np.median(m)) for g, m in zip(G, Mg) if m]
        if gg:
            a.plot(*zip(*gg), "k.", ms=5, label="geçerlilerin medyanı")
        a.set_ylim(0, 1); a.set_title(f"{k}  [{lo:g}, {hi:g}]", fontsize=8); a.grid(alpha=0.3)
    for a in list(ax.flat)[n:]:
        a.axis("off")
    ax.flat[0].legend(fontsize=6)
    fig.suptitle("Genlerin evrimi (aralığa göre 0–1; bant: nüfusun %10–90'ı)")
    fig.tight_layout(); fig.savefig(os.path.join(cikti, "genler.png"), dpi=100); plt.close(fig)


def ciz(ad="veri_seti"):
    cikti = os.path.join(KLASOR, f"izleme_{ad}")
    os.makedirs(cikti, exist_ok=True)
    R = oku(ad)
    ref = ref_degerler()
    for f in (ilerleme, amac_uzayi, planformlar):
        try:
            f(R, ref, cikti)
        except Exception as e:                            # bir panonun hatası diğerlerini engellemesin
            print("izleme:", f.__name__, e)
    try:
        genler(R, cikti)
    except Exception as e:
        print("izleme: genler", e)
    return cikti


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--ad", default="veri_seti")
    print(ciz(ap.parse_args().ad))
