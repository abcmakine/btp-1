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
        for k, v in uk.GEN_NOTR.items():                  # eski kayıtlar: geçiş noktası genleri yok -> nötr (aynı geometri)
            if r.get(k) in (None, ""):
                r[k] = v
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


def ref_degerler(R=None):
    """Chupito referansı. Koşu 1 (kuyruk genleri yok) eski referansıyla (wingletsiz, kuyruksuz Chupito karşılığı)
    okunur; yeni koşular gerçek Chupito'yla (üst ve alt dikey kuyruklu) karşılaştırılır."""
    import performans_uk as pu
    import json
    eski = R is not None and len(R) and "u_h" not in R[0]
    yol = os.path.join(KLASOR, "chupito_ref.json" if eski else "chupito_ref_kuyruklu.json")
    if not os.path.exists(yol):
        import ga                                         # referans GA ile aynı AVL çözünürlüğünde
        pu.au.NCHORD, pu.au.SERIT_MM = ga.GA_NCHORD, ga.GA_SERIT
        d = pu.degerlendir(pu.au.chupito_param(), pu.au.KESIT_CHUPITO, klasor=os.path.join(pu.KLASOR, "is_ref"))
        json.dump({k: d[k] for k in ("t_dk", "menzil_km", "Vs", "Rmin")}, open(yol, "w"))
    return json.load(open(yol))


def senaryolar():
    """Dört görev senaryosu + 'genel': dört senaryonun PI'larının ortalaması (= ağırlıkların ortalamasıyla PI;
    süre 0.325, menzil 0.25, irtifa 0.2, dönüş 0.225). Görevler arasında en dengeli tasarımı gösterir."""
    import performans_uk as pu
    W = np.array(list(pu.SENARYO.values()))
    return {**pu.SENARYO, "genel": tuple(W.mean(0))}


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
    fig, ax = plt.subplots(1, 5, figsize=(21, 5.5))
    y = np.linspace(0, uk.S_YARI, 300)
    ch = pu.au.chupito_param()
    lc, tc = uk.planform(ch, y)
    nmax = max(r["nesil"] for r in R) or 1
    cmap = plt.get_cmap("viridis")
    for a, (sen, w) in zip(ax, senaryolar().items()):
        a.fill_between(y, lc, tc, color="0.85", lw=0, label="Chupito")
        if V:
            G = sorted({int(r["nesil"]) for r in V})
            for g in G:                                   # her nesilde (birikimli) bu senaryonun en iyisi
                aday = [r for r in V if r["nesil"] <= g]
                b = max(aday, key=lambda r: pi_hesap(r, ref, w))
                import tasarim_3b as t3
                P_, K_ = t3.satirdan(b)
                le, te = uk.planform(pu.au.uc_duzelt(P_, K_), y)     # winglet varsa kesik uç
                renk = cmap(g / nmax)
                a.plot(y, le, color=renk, lw=1.4 if g == G[-1] else 0.7)
                a.plot(y, te, color=renk, lw=1.4 if g == G[-1] else 0.7)
                if g == G[-1] and b.get("w_h", 0) > 0:          # son en iyinin wingleti (yandan değil, uçta dikey çizgi)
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


def _sureler(ad):
    """GA günlüğünden nesil sonu süreleri (s): 'nesil g/N: ..., T s'."""
    import re
    yol = os.path.join(KLASOR, ad + "_log.txt")
    if not os.path.exists(yol):
        return {}
    return {int(m.group(1)): float(m.group(2)) for m in
            re.finditer(r"nesil (\d+)/\d+:.*?, (\d+) s", open(yol, encoding="utf-8", errors="replace").read())}


def _kimlik(r):
    uc = f"wl {r['w_h']:.0f} mm" if "w_h" in r else f"kıvrım {r['dihedral3']:.0f}°"
    kuy = f" kuyruk {r['u_h']:.0f}/{r['a_h']:.0f}" if "u_h" in r else ""
    return (f"S {r['S_m2']:.3f} AR {r['AR']:.2f} Λo {r['Lo']:+.0f}° {uc}{kuy} "
            f"{r['profil_kok']}/{r['profil_kirilma']}/{r['profil_uc']} {r['kutle_g']:.0f} g")


def nesil_kaydi(R, ref, cikti, ad):
    """Nesil başına tek satır: değerlendirme, geçerlilik, ihlal, birikimli en iyiler, Pareto boyu, senaryo PI'ları."""
    import performans_uk as pu
    sure = _sureler(ad)
    G = sorted({int(r["nesil"]) for r in R})
    sat = []
    for g in G:
        bu = [r for r in R if r["nesil"] == g]
        V = [r for r in R if r["nesil"] <= g and r["gecerli"]]
        s = {"nesil": g, "degerlendirme": sum(r["nesil"] <= g for r in R), "gecerli_yuzde": 100 * np.mean(
             [r["gecerli"] for r in bu]), "ihlal_ort": float(np.mean([r["ihlal"] for r in bu])),
             "sure_s": sure.get(g, "")}
        if V:
            F = np.array([[-r["t_dk"], -r["menzil_km"], r["Vs"], r["Rmin"]] for r in V])
            s.update({"t_en_iyi": max(r["t_dk"] for r in V), "menzil_en_iyi": max(r["menzil_km"] for r in V),
                      "Vs_en_iyi": min(r["Vs"] for r in V), "Rmin_en_iyi": min(r["Rmin"] for r in V),
                      "pareto": len(pareto(F))})
            for sen, w in senaryolar().items():
                b = max(V, key=lambda r: pi_hesap(r, ref, w))
                s[f"PI_{sen}"] = pi_hesap(b, ref, w)
                s[f"en_iyi_{sen}"] = _kimlik(b)
        sat.append(s)
    alanlar = []
    for s in sat:
        alanlar += [k for k in s if k not in alanlar]
    with open(os.path.join(cikti, "nesil_kaydi.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, alanlar)
        w.writeheader(); w.writerows(sat)
    return sat


def html_sayfa(R, ref, sat, cikti, ad, bitti=False):
    """Kendini yenileyen izleme sayfası: özet, nesil kaydı, senaryo başına en iyiler, panolar."""
    import time
    import performans_uk as pu
    damga = int(time.time())
    son = sat[-1] if sat else {}
    V = [r for r in R if r["gecerli"]]
    f = lambda v, n=2: f"{v:.{n}f}" if isinstance(v, (int, float)) and v != "" else ("–" if v in ("", None) else v)
    bas = ["nesil", "değerl.", "geçerli %", "ihlal ort.", "süre (dk)", "menzil (km)", "V_s (m/s)", "R_min (m)",
           "Pareto", "PI süre", "PI menzil", "PI irtifa", "PI dönüş", "PI genel", "geçen (s)"]
    satirlar = "".join(
        "<tr>" + "".join(f"<td>{c}</td>" for c in (
            s["nesil"], s["degerlendirme"], f(s["gecerli_yuzde"], 0), f(s["ihlal_ort"]), f(s.get("t_en_iyi", ""), 1),
            f(s.get("menzil_en_iyi", ""), 1), f(s.get("Vs_en_iyi", "")), f(s.get("Rmin_en_iyi", "")),
            s.get("pareto", "–"), f(s.get("PI_sure", "")), f(s.get("PI_menzil", "")), f(s.get("PI_irtifa", "")),
            f(s.get("PI_donus", "")), f(s.get("PI_genel", "")), f(s["sure_s"], 0))) + "</tr>" for s in reversed(sat))
    eniyi = ""
    if V:
        for sen, w in senaryolar().items():
            b = max(V, key=lambda r: pi_hesap(r, ref, w))
            eniyi += (f"<tr><td>{sen}</td><td>{pi_hesap(b, ref, w):.3f}</td><td>{pi_hesap(ref, ref, w):.3f}</td>"
                      f"<td>{b['t_dk']:.1f}</td>"
                      f"<td>{b['menzil_km']:.1f}</td><td>{b['Vs']:.2f}</td><td>{b['Rmin']:.2f}</td>"
                      f"<td>{b['SM']*100:.1f}</td><td>{b['Cnb']:.3f}</td><td>{_kimlik(b)}</td>"
                      f"<td>{int(b['nesil'])}</td></tr>")
    yenile = "" if bitti else '<meta http-equiv="refresh" content="30">'
    durum = "(bitti)" if bitti else "(sürüyor; sayfa 30 saniyede bir yenilenir)"
    html = f"""<!doctype html><html lang="tr"><head><meta charset="utf-8">{yenile}
<title>GA izleme: {ad}</title><style>
body{{font-family:system-ui,sans-serif;margin:16px;background:#fafafa;color:#222}}
table{{border-collapse:collapse;font-size:13px;margin:8px 0 20px}}td,th{{border:1px solid #ccc;padding:3px 7px;text-align:right}}
th{{background:#eee}}td:last-child{{text-align:left}}img{{max-width:100%;border:1px solid #ddd;margin:6px 0;background:#fff}}
.ozet span{{display:inline-block;margin-right:24px}}</style></head><body>
<h2>GA izleme: {ad} {durum}</h2>
<p class="ozet"><span>son güncelleme: {time.strftime('%H:%M:%S')}</span><span>nesil: {son.get('nesil', 0)}</span>
<span>değerlendirme: {len(R)}</span><span>geçerli: {len(V)}</span>
<span>Chupito: {ref['t_dk']:.1f} dk, {ref['menzil_km']:.1f} km, V_s {ref['Vs']:.2f} m/s, R_min {ref['Rmin']:.2f} m</span></p>
<h3>Senaryo başına güncel en iyi</h3>
<table><tr><th>senaryo</th><th>PI</th><th>Chupito PI</th><th>süre (dk)</th><th>menzil (km)</th><th>V_s</th><th>R_min</th><th>SM %</th>
<th>C_nβ</th><th>tasarım</th><th>nesil</th></tr>{eniyi}</table>
<img src="tasarimlar_3b.png?{damga}"><img src="ilerleme.png?{damga}"><img src="planformlar.png?{damga}"><img src="amac_uzayi.png?{damga}">
<h3>Nesil kaydı (en yeni üstte; en iyiler birikimli)</h3>
<table><tr>{''.join(f'<th>{b}</th>' for b in bas)}</tr>{satirlar}</table>
<img src="genler.png?{damga}"></body></html>"""
    open(os.path.join(cikti, "izleme.html"), "w", encoding="utf-8").write(html)


def tasarimlar_3b(R, ref, cikti):
    """Chupito ve her senaryonun en iyi geçerli tasarımı: üstten, önden ve eğik 3B görünüş."""
    import performans_uk as pu
    import tasarim_3b as t3
    V = [r for r in R if r["gecerli"]]
    T = [("Chupito karşılığı (wingletsiz)", pu.au.chupito_param(), pu.au.KESIT_CHUPITO, "0.7")]
    gorulen = {}
    for sen, w in senaryolar().items():
        if not V:
            break
        b = max(V, key=lambda r: pi_hesap(r, ref, w))
        anahtar = id(b)
        if anahtar in gorulen:                            # aynı tasarımı seçen senaryolar tek satırda
            i = gorulen[anahtar]; T[i] = (T[i][0].replace(":", f" + {sen}:", 1), *T[i][1:])
            continue
        gorulen[anahtar] = len(T)
        T.append((f"{sen}: PI {pi_hesap(b, ref, w):.2f}, nesil {int(b['nesil'])} | {t3.etiket(b)}",
                  *t3.satirdan(b), f"C{len(T)-1}"))
    t3.ciz(T, os.path.join(cikti, "tasarimlar_3b.png"), "Senaryo başına en iyi tasarım: üstten, önden, eğik")


def ciz(ad="veri_seti", bitti=False, ucb=True):
    cikti = os.path.join(KLASOR, f"izleme_{ad}")
    os.makedirs(cikti, exist_ok=True)
    R = oku(ad)
    ref = ref_degerler(R)
    for f in (ilerleme, amac_uzayi, planformlar):
        try:
            f(R, ref, cikti)
        except Exception as e:                            # bir panonun hatası diğerlerini engellemesin
            print("izleme:", f.__name__, e)
    try:
        genler(R, cikti)
    except Exception as e:
        print("izleme: genler", e)
    if ucb:
        try:
            tasarimlar_3b(R, ref, cikti)
        except Exception as e:
            print("izleme: 3B", e)
    try:
        html_sayfa(R, ref, nesil_kaydi(R, ref, cikti, ad), cikti, ad, bitti)
    except Exception as e:
        print("izleme: kayıt/sayfa", e)
    return cikti


def izle(ad, aralik=60):
    """GA koşarken veri setini düzenli okuyup kayıt ve sayfayı yeniler; koşu bitince (son nüfus dosyası) durur."""
    import time
    son = os.path.join(KLASOR, ad + "_son_nufus.json")
    while True:
        bitti = os.path.exists(son)
        ciz(ad, bitti)
        print(time.strftime("%H:%M:%S"), "güncellendi", flush=True)
        if bitti:
            return
        time.sleep(aralik)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--ad", default="veri_seti")
    ap.add_argument("--izle", action="store_true", help="koşu bitene kadar dakikada bir güncelle")
    a = ap.parse_args()
    if a.izle:
        izle(a.ad)
    else:
        print(ciz(a.ad, bitti=os.path.exists(os.path.join(KLASOR, a.ad + "_son_nufus.json"))))
