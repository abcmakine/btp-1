"""İP-1: GA profil kütüphanesi için UIUC profil veritabanının (coord_seligFmt) taranması.

1) Geometri elemesi: tek parça profil, t/c ve kamburluk aralığı, yeterli nokta; kamburluk çizgisinden refleks tespiti
   (son %25 veterde kamburluk çizgisi yukarı kıvrılıyorsa refleks).
2) XFOIL taraması: seyir Re'sinde (varsayılan 150 000, N 9) α -4..12°, paralel işçiler; her profil için C_m0, c_l,max,
   (c_l^1.5/c_d)_max, (c_l/c_d)_max, seyir c_l'sinde c_d.
3) Seçim: refleks ve geleneksel profillerden puana göre, t/c ve C_m çeşitliliği gözetilerek toplam N_SEC profil.
Çıktı: 03_cikti/profil_tarama/{geometri.csv, xfoil.csv, secilen.csv, secilen.png}
Kullanım: py -3.12 profil_tara.py [--asama geometri|xfoil|sec|hepsi] [--isci 6] [--re 150000]
"""
import argparse
import csv
import os
import shutil
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed

import numpy as np

from montaj import KOK

VT = os.path.join(KOK, "coord_seligFmt")
XFOIL = os.path.join(KOK, "04_araclar", "xfoil", "xfoil.exe")
KLASOR = os.path.join(KOK, "03_cikti", "profil_tarama")
IS = os.path.join(KLASOR, "_is")                         # XFOIL çalışma klasörleri (geçici)
TC = (0.07, 0.13)          # kalınlık oranı aralığı (Chupito kökü ~%10)
KAMBUR_MAX = 0.045
CL_SEYIR = 0.35            # seyir c_l (C_L 0.32, trimli kesit yüklemesi)
N_SEC = 20
DISLA = ("flap", "slat", "main", "-il", "naca00")   # çok elemanlı / simetrik seri dışı


def oku(yol):
    """Selig formatlı profil -> (x, y) firar üst -> hücum -> firar alt; veter 1'e ölçekli. Okunamazsa None."""
    try:
        with open(yol, encoding="latin-1") as f:
            P = []
            for s in f.read().splitlines()[1:]:
                p = s.split()
                if len(p) >= 2:
                    try:
                        P.append([float(p[0]), float(p[1])])
                    except ValueError:
                        pass
        P = np.array(P)
        if len(P) < 30 or P[:, 0].max() > 1.5:          # Lednicer biçimi / bozuk
            return None
        i = int(np.argmin(P[:, 0]))
        P = (P - P[i]) / np.ptp(P[:, 0])
        return P, i
    except Exception:
        return None


def geometri(P, i):
    ust, alt = P[:i + 1][::-1], P[i:]                 # ikisi de hücumdan firara
    if len(ust) < 10 or len(alt) < 10 or np.any(np.diff(ust[:, 0]) < -1e-6) or np.any(np.diff(alt[:, 0]) < -1e-6):
        return None
    x = 0.5 * (1 - np.cos(np.linspace(0, np.pi, 201)))
    yu = np.interp(x, ust[:, 0], ust[:, 1]); ya = np.interp(x, alt[:, 0], alt[:, 1])
    t = yu - ya; k = 0.5 * (yu + ya)
    if t.min() < -1e-3:
        return None
    j = int(np.argmax(k))
    kuyruk = x > 0.75
    refleks = bool(np.any(np.diff(k[kuyruk]) > 1e-5) and k[-1] > k[kuyruk].min() + 1e-3)
    return {"tc": float(t.max()), "x_tc": float(x[np.argmax(t)]), "kambur": float(k.max()), "x_kambur": float(x[j]),
            "refleks": refleks, "firar_kal": float(t[-1])}


def asama_geometri():
    os.makedirs(KLASOR, exist_ok=True)
    sat = []
    for ad in sorted(os.listdir(VT)):
        if not ad.endswith(".dat") or any(d in ad.lower() for d in DISLA):
            continue
        r = oku(os.path.join(VT, ad))
        g = geometri(*r) if r else None
        if not g:
            continue
        uygun = TC[0] <= g["tc"] <= TC[1] and -0.005 <= g["kambur"] <= KAMBUR_MAX and g["firar_kal"] < 0.02
        sat.append({"profil": ad[:-4], **{k: round(v, 4) if isinstance(v, float) else v for k, v in g.items()},
                    "uygun": uygun})
    yaz(sat, "geometri.csv")
    u = [s for s in sat if s["uygun"]]
    print(f"okunan {len(sat)}, geometri uygun {len(u)} (refleks {sum(s['refleks'] for s in u)})")
    return u


def xfoil_profil(ad, re, ncrit=9.0, a0=-4.0, a1=12.0, da=0.5):
    """Tek profil, tek Re: α taraması parçalı (takılmaya karşı), her parça ayrı oturum + zaman sınırı."""
    os.makedirs(IS, exist_ok=True)
    d = tempfile.mkdtemp(prefix="x", dir=IS)               # sistem geçici klasöründe XFOIL dosya açamıyor
    try:
        shutil.copy(os.path.join(VT, ad + ".dat"), os.path.join(d, "p.dat"))
        satir = []
        for k, (b, e) in enumerate([(0.0, 4.0), (4.5, 8.0), (8.5, a1), (-0.5, a0)]):
            adim = da if e >= b else -da
            kom = ["PLOP", "G", "", "LOAD p.dat", "", "PPAR", "N 160", "", "", "PANE", "OPER", "VPAR", f"N {ncrit}", "",
                   f"VISC {re:.0f}", "ITER 120", "PACC", f"p{k}.pol", "", f"ASEQ {b} {e} {adim}", "PACC", "", "QUIT"]
            try:
                subprocess.run([XFOIL], input="\n".join(kom) + "\n", capture_output=True, text=True, cwd=d, timeout=40)
            except subprocess.TimeoutExpired:
                pass
            yp = os.path.join(d, f"p{k}.pol")
            if os.path.exists(yp):
                for L in open(yp).read().splitlines()[12:]:
                    p = L.split()
                    if len(p) >= 5:
                        try:
                            satir.append([float(v) for v in p[:5]])
                        except ValueError:
                            pass
        return np.array(satir)
    finally:
        shutil.rmtree(d, ignore_errors=True)


def ozet(P):
    """Polar (alfa, cl, cd, cdp, cm) -> tarama ölçütleri; yetersiz polar -> None."""
    if len(P) < 15:
        return None
    _, i = np.unique(P[:, 0], return_index=True); P = P[i]
    a, cl, cd, cm = P[:, 0], P[:, 1], P[:, 2], P[:, 4]
    if a.min() > -1.0 or a.max() < 6.0:
        return None
    im = int(np.argmax(cl))
    dal = slice(0, im + 1)
    E = np.where(cl > 0, np.clip(cl, 0, None) ** 1.5 / cd, 0)
    cl_d, cd_d = cl[dal], cd[dal]
    o = np.argsort(cl_d)
    cd_s = float(np.interp(CL_SEYIR, cl_d[o], cd_d[o])) if cl_d.max() > CL_SEYIR else np.nan
    cm_s = float(np.interp(CL_SEYIR, cl_d[o], cm[dal][o])) if cl_d.max() > CL_SEYIR else np.nan
    return {"cm0": float(np.interp(0.0, a, cm)), "cm_seyir": cm_s, "cl_max": float(cl[im]), "a_clmax": float(a[im]),
            "a_L0": float(np.interp(0.0, cl_d[o], a[dal][o])), "cd_seyir": cd_s, "LD_max": float((cl / cd).max()),
            "E_max": float(E.max()), "nokta": len(P)}


def xfoil_dosya(re):
    return "xfoil.csv" if int(re) == 150000 else f"xfoil_Re{int(re)}.csv"


def asama_xfoil(adaylar, re, isci):
    sat, eski = [], {}
    yol = os.path.join(KLASOR, xfoil_dosya(re))
    if os.path.exists(yol):                                 # kaldığı yerden devam
        for r in csv.DictReader(open(yol, encoding="utf-8")):
            eski[r["profil"]] = r
    yapilacak = [g for g in adaylar if g["profil"] not in eski]
    sat = list(eski.values())
    print(f"XFOIL: {len(yapilacak)} profil, Re {re:.0f}, {isci} işçi")
    with ThreadPoolExecutor(isci) as ex:
        is_ = {ex.submit(xfoil_profil, g["profil"], re): g for g in yapilacak}
        for n, f in enumerate(as_completed(is_), 1):
            g = is_[f]
            o = ozet(f.result())
            sat.append({**g, "re": re, **({k: round(v, 5) for k, v in o.items()} if o else {}), "yakinsadi": bool(o)})
            if n % 20 == 0 or n == len(yapilacak):
                yaz(sat, xfoil_dosya(re))
                print(f"  {n}/{len(yapilacak)}", flush=True)
    return sat


def asama_sec():
    R = [r for r in csv.DictReader(open(os.path.join(KLASOR, "xfoil.csv"), encoding="utf-8"))
         if r.get("yakinsadi") == "True" and r.get("cd_seyir") not in ("", "nan")]
    f = lambda r, k: float(r[k])
    # sahte yakınsama: Re ~1.5e5'te (c_l/c_d)_max > 150 ya da c_d < 0.006 fiziksel değil (goe315, goe479, npl9660)
    R = [r for r in R if f(r, "LD_max") < 150 and f(r, "cd_seyir") > 0.006]
    for r in R:
        r["refleks"] = r["refleks"] == "True"
    # puan: dayanıklılık ve seyir sürüklemesi ağırlıklı, c_l,max destekli (tasarım değişkeni olarak çeşitlilik amaçlı)
    def puan(grup):
        if not grup:
            return
        for k, w, yon in (("E_max", 0.4, 1), ("cd_seyir", 0.3, -1), ("cl_max", 0.3, 1)):
            v = np.array([f(r, k) for r in grup]) * yon
            z = (v - v.mean()) / (v.std() + 1e-12)
            for r, zi in zip(grup, z):
                r["puan"] = r.get("puan", 0.0) + w * zi
    # uçan kanat şartı: C_m çok negatif profil (trim için aşırı elevon/burulma ister) dışarıda
    ref = [r for r in R if r["refleks"] and f(r, "cm_seyir") > -0.04]
    gel = [r for r in R if not r["refleks"] and -0.10 < f(r, "cm_seyir") <= -0.0]
    puan(ref); puan(gel)
    if COKLU_RE:
        ref, gel = coklu_re_puan(ref, f), coklu_re_puan(gel, f)
    n_ref = N_SEC * 3 // 5
    # geleneksel: puan yüksek kamburluğu ödüllendirir ve hepsi C_m ≈ -0.09'da toplanır; C_m bantlarından ayrı ayrı al
    bant = [(-0.04, 0.0), (-0.07, -0.04), (-0.10, -0.07)]
    n_gel = N_SEC - n_ref
    pay = [n_gel // 3 + (1 if i < n_gel % 3 else 0) for i in range(3)]
    s_ref = cesitli(ref, n_ref)
    s_gel = sum((cesitli([r for r in gel if a < f(r, "cm_seyir") <= b], m) for (a, b), m in zip(bant, pay)), [])
    ana = next((r for r in ref if r["profil"] == "mh60"), None)
    if ana and ana not in s_ref:
        s_ref[-1] = ana                                     # mevcut tasarımın profili referans olarak listede
    secim = s_ref + s_gel
    for r in secim:
        r["sinif"] = "refleks" if r["refleks"] else "geleneksel"
    yaz(secim, "secilen.csv")
    return secim


COKLU_RE = True
RE_PUAN = (60e3, 150e3, 300e3)                       # çok Re'li puan: kanat ucundan merkeze kadar Re aralığı
CD_ALT = {60000: 0.008, 150000: 0.006, 300000: 0.004}   # sahte yakınsama süzgeci (Re'ye göre c_d alt sınırı)
CEZA_STD = 0.5                                       # Re'ler arası puan tutarsızlığı cezası


def coklu_re_puan(grup, f):
    """Her Re'de sınıf içi z-puanı (aynı ölçüt ve ağırlıklar); son puan = ortalama - CEZA_STD·std. Herhangi bir
    Re'de yakınsamayan ya da süzgece takılan profil elenir (tek Re'de iyi görünüp diğerlerinde bozulanlar dahil)."""
    tablo = {150000: {r["profil"]: r for r in grup}}
    for re in RE_PUAN:
        if int(re) == 150000:
            continue
        yol = os.path.join(KLASOR, xfoil_dosya(re))
        tablo[int(re)] = {r["profil"]: r for r in csv.DictReader(open(yol, encoding="utf-8"))
                          if r.get("yakinsadi") == "True" and r.get("cd_seyir") not in ("", "nan")
                          and f(r, "LD_max") < 150 and f(r, "cd_seyir") > CD_ALT[int(re)]}
    ortak = [r for r in grup if all(r["profil"] in tablo[int(re)] for re in RE_PUAN)]
    P = np.zeros((len(ortak), len(RE_PUAN)))
    for j, re in enumerate(RE_PUAN):
        T = tablo[int(re)]
        for k, w, yon in (("E_max", 0.4, 1), ("cd_seyir", 0.3, -1), ("cl_max", 0.3, 1)):
            v = np.array([f(T[r["profil"]], k) for r in ortak]) * yon
            P[:, j] += w * (v - v.mean()) / (v.std() + 1e-12)
    for r, p in zip(ortak, P):
        r["puan_tek_re"] = r["puan"]
        r["puan_re"] = ";".join(f"{q:+.2f}" for q in p)
        r["puan"] = float(p.mean() - CEZA_STD * p.std())
    return ortak


def cesitli(grup, n):
    """Puan sırasıyla al; aynı t/c ve C_m hücresinden (1%, 0.01) ikinciyi ancak liste dolmazsa al."""
    grup = sorted(grup, key=lambda r: -r["puan"])
    secim, hucre = [], set()
    for r in grup:
        h = (round(float(r["tc"]) * 100), round(float(r["cm_seyir"]) * 100))
        if h not in hucre:
            secim.append(r); hucre.add(h)
        if len(secim) == n:
            return secim
    return secim + [r for r in grup if r not in secim][:n - len(secim)]


def yaz(sat, ad):
    anahtar = []
    for s in sat:
        anahtar += [k for k in s if k not in anahtar]
    with open(os.path.join(KLASOR, ad), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, anahtar)
        w.writeheader(); w.writerows(sat)


def ciz(secim):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(5, 4, figsize=(14, 9))
    for a, r in zip(ax.flat, secim):
        P, _ = oku(os.path.join(VT, r["profil"] + ".dat"))
        a.plot(P[:, 0], P[:, 1], color="C0" if r["refleks"] else "C3", lw=1.2)
        a.set_aspect("equal"); a.axis("off")
        a.set_title(f"{r['profil']}  t/c {float(r['tc'])*100:.1f}%\nCm {float(r['cm_seyir']):+.3f}  "
                    f"clmax {float(r['cl_max']):.2f}  E {float(r['E_max']):.0f}", fontsize=8)
    for a in list(ax.flat)[len(secim):]:
        a.axis("off")
    fig.suptitle("Seçilen profiller (mavi: refleks, kırmızı: geleneksel)")
    fig.tight_layout()
    fig.savefig(os.path.join(KLASOR, "secilen.png"), dpi=130)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--asama", default="hepsi", choices=["geometri", "xfoil", "xfoil_ek", "sec", "hepsi"])
    ap.add_argument("--isci", type=int, default=6)
    ap.add_argument("--re", type=float, default=150e3)
    a = ap.parse_args()
    if a.asama in ("geometri", "hepsi", "xfoil"):
        aday = asama_geometri()
    if a.asama in ("xfoil", "hepsi"):
        asama_xfoil(aday, a.re, a.isci)
    if a.asama == "xfoil_ek":                               # çok Re'li puan için ek Re'ler: 150k'da geçerli adaylar
        aday = [r for r in csv.DictReader(open(os.path.join(KLASOR, "xfoil.csv"), encoding="utf-8"))
                if r.get("yakinsadi") == "True" and r.get("cd_seyir") not in ("", "nan")]
        for re in RE_PUAN:
            if int(re) != 150000:
                asama_xfoil([{k: r[k] for k in ("profil", "tc", "x_tc", "kambur", "x_kambur", "refleks", "firar_kal",
                                                 "uygun")} for r in aday], re, a.isci)
    if a.asama in ("sec", "hepsi"):
        s = asama_sec()
        ciz(s)
        for r in s:
            print(f"{r['profil']:>14} {r['sinif']:>10} t/c {float(r['tc'])*100:4.1f}% cm {float(r['cm_seyir']):+.3f} "
                  f"clmax {float(r['cl_max']):.2f} cd {float(r['cd_seyir']):.4f} E {float(r['E_max']):.0f}")


def ciz_dagilim():
    """Rapor: tüm geçerli adaylar C_m(seyir) - (c_l^1.5/c_d)_max düzleminde; seçim bantları ve seçilenler."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    R = [r for r in csv.DictReader(open(os.path.join(KLASOR, "xfoil.csv"), encoding="utf-8"))
         if r.get("yakinsadi") == "True" and r.get("cd_seyir") not in ("", "nan")
         and float(r["LD_max"]) < 150 and float(r["cd_seyir"]) > 0.006]
    S = {r["profil"] for r in csv.DictReader(open(os.path.join(KLASOR, "secilen.csv"), encoding="utf-8"))}
    fig, ax = plt.subplots(figsize=(10, 5.5))
    for b, c in (((-0.04, 0.0), "C3"), ((-0.07, -0.04), "C3"), ((-0.10, -0.07), "C3")):
        ax.axvspan(*b, color=c, alpha=0.05 if b[0] != -0.07 else 0.09, lw=0)
    ax.axvline(-0.04, color="C0", ls="--", lw=1)
    ax.text(-0.038, 5, "refleks sınırı\nC_m > -0.04", color="C0", fontsize=8)
    for ref, c, et in ((True, "C0", "refleks"), (False, "C3", "geleneksel")):
        g = [r for r in R if (r["refleks"] == "True") == ref]
        x = [float(r["cm_seyir"]) for r in g]; y = [float(r["E_max"]) for r in g]
        ax.scatter(x, y, s=8, color=c, alpha=0.25, lw=0, label=f"{et} aday ({len(g)})")
        s = [r for r in g if r["profil"] in S]
        ax.scatter([float(r["cm_seyir"]) for r in s], [float(r["E_max"]) for r in s], s=45, facecolor="none",
                   edgecolor=c, lw=1.5, label=f"seçilen {et} ({len(s)})")
        for r in s:
            ax.annotate(r["profil"], (float(r["cm_seyir"]), float(r["E_max"])), xytext=(3, 3),
                        textcoords="offset points", fontsize=6.5, color=c)
    ax.set_xlim(-0.2, 0.03); ax.set_ylim(0, 110)
    ax.set_xlabel("C_m (seyir c_l = 0.35)"); ax.set_ylabel("(c_l^1.5 / c_d)_max")
    ax.set_title("Profil adayları, Re 150 000 (geleneksel seçim bantları gölgeli)")
    ax.grid(alpha=0.3); ax.legend(fontsize=8, loc="upper left")
    fig.tight_layout()
    fig.savefig(os.path.join(KLASOR, "aday_dagilim.png"), dpi=150)
