"""İP-1: XFOIL ile profil polarları (Re listesi x hücum açısı taraması), önbellekli.

Her Re için ayrı XFOIL oturumu (grafik kapalı), PACC ile polar dosyası; yakınsamayan noktalar XFOIL tarafından atlanır.
Çıktı: 03_cikti/xfoil/<profil>_Re<Re>_N<ncrit>.pol ve okuma fonksiyonu.
Kullanım: py -3.12 xfoil_polar.py [--profil mh60] [--re 50000,75000,...]
"""
import argparse
import os
import subprocess

import numpy as np

from montaj import KOK

XFOIL = os.path.join(KOK, "04_araclar", "xfoil", "xfoil.exe")
KLASOR = os.path.join(KOK, "03_cikti", "xfoil")
PROFIL = os.path.join(KOK, "coord_seligFmt")
RE_VARSAYILAN = [40e3, 60e3, 80e3, 100e3, 150e3, 200e3, 300e3, 400e3, 600e3]


def polar_yolu(profil, re, ncrit):
    return os.path.join(KLASOR, f"{profil}_Re{int(re)}_N{ncrit:g}.pol")


def polar_uret(profil="mh60", re=2e5, ncrit=9.0, a0=-6.0, a1=16.0, da=0.5, yeniden=False):
    os.makedirs(KLASOR, exist_ok=True)
    cikti = polar_yolu(profil, re, ncrit)
    if os.path.exists(cikti) and not yeniden:
        return cikti
    if profil.lower().startswith("naca"):
        yukle = [profil.upper().replace("NACA", "NACA ")]
    else:
        src = os.path.join(PROFIL, profil + ".dat")
        tmp = os.path.join(KLASOR, profil + ".dat")
        if not os.path.exists(tmp):
            open(tmp, "w").write(open(src).read())
        yukle = [f"LOAD {profil}.dat"]
    # takilmaya karsi: aci araligi parcalara bolunur, her parca ayri oturum + zaman siniri; parcalar birlestirilir
    parcalar = []
    a = 0.0
    while a <= a1 + 1e-9:
        parcalar.append((a, min(a + 3.5, a1)))
        a += 4.0
    a = -da
    while a >= a0 - 1e-9:
        parcalar.append((a, max(a - 3.5, a0)))
        a -= 4.0
    satirlar, baslik = [], None
    for k_, (b, e) in enumerate(parcalar):
        ad = f"_{profil}_{int(re)}_p{k_}.pol"                  # profil/Re başına ayrı: paralel çalışabilir
        yp = os.path.join(KLASOR, ad)
        if os.path.exists(yp):
            os.remove(yp)
        adim = da if e >= b else -da
        k = ["PLOP", "G", ""] + yukle + ["PANE", "OPER", "VPAR", f"N {ncrit}", "", f"VISC {re:.0f}", "ITER 150",
                                        "PACC", ad, "", f"ASEQ {b} {e} {adim}", "PACC", "", "QUIT"]
        try:
            subprocess.run([XFOIL], input="\n".join(k) + "\n", capture_output=True, text=True, cwd=KLASOR, timeout=45)
        except subprocess.TimeoutExpired:
            pass                                               # run() takılan süreci kendisi sonlandırır
        if os.path.exists(yp):
            L = open(yp).read().splitlines()
            if baslik is None:
                baslik = L[:12]
            satirlar += [x for x in L[12:] if x.strip()]
            os.remove(yp)
    open(cikti, "w").write("\n".join((baslik or []) + satirlar) + "\n")
    return cikti


def polar_oku(yol):
    """(alfa, cl, cd, cdp, cm) dizisi, alfaya göre sıralı ve tekrarsız."""
    v = []
    for satir in open(yol):
        p = satir.split()
        if len(p) >= 7:
            try:
                v.append([float(x) for x in p[:5]])
            except ValueError:
                pass
    a = np.array(v)
    if len(a) == 0:
        return a
    _, i = np.unique(a[:, 0], return_index=True)
    return a[i]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--profil", default="mh60")
    ap.add_argument("--re", default=",".join(str(int(r)) for r in RE_VARSAYILAN))
    ap.add_argument("--ncrit", type=float, default=9.0)
    ap.add_argument("--liste", help="profil listesi CSV'si (sütun 'profil'), ör. 03_cikti/profil_tarama/secilen.csv")
    ap.add_argument("--isci", type=int, default=6)
    a = ap.parse_args()
    if a.liste:
        import csv
        from concurrent.futures import ThreadPoolExecutor
        adlar = [r["profil"] for r in csv.DictReader(open(a.liste, encoding="utf-8"))]
        isler = [(p, float(r)) for p in adlar for r in a.re.split(",")]
        with ThreadPoolExecutor(a.isci) as ex:
            for (p, r), y in zip(isler, ex.map(lambda q: polar_uret(q[0], q[1], a.ncrit), isler)):
                P = polar_oku(y)
                print(f"{p:>16} Re {r:7.0f}: {len(P):3d} nokta" + (f", cl_max {P[:,1].max():.3f}" if len(P) else ""),
                      flush=True)
        raise SystemExit
    for re_ in [float(r) for r in a.re.split(",")]:
        y = polar_uret(a.profil, re_, a.ncrit)
        P = polar_oku(y)
        if len(P):
            i = int(np.argmax(P[:, 1]))
            j = int(np.argmax(P[:, 1] / P[:, 2]))
            print(f"{a.profil} Re {re_:8.0f}: {len(P):3d} nokta, a {P[0,0]:5.1f}..{P[-1,0]:5.1f}, "
                  f"cl_max {P[i,1]:.3f} (a {P[i,0]:.1f}), cd_min {P[:,2].min():.4f}, (l/d)max {P[j,1]/P[j,2]:.0f}")
        else:
            print(a.profil, re_, "polar yok")
