"""Kanat profilini (kanat_parametre.json CST profili; STL'ye ~0.09 mm) UIUC profil veritabaniyla karsilastirir.

Veritabani: coord_seligFmt/*.dat (Selig formati: ad satiri, firar ust -> hucum -> firar alt). Her profil hucum kenari
(0, 0), veter 1 olacak sekilde normallestirilir; ust ve alt yuzey kosinus izgarasinda (x/c 0.005 ... 1) karsilastirilir.
  dogrudan : ust + alt yuzey sapmasinin rms'i (veterin %'si)
  olcekli  : y ekseninde en iyi olcek k ile (ayni aile, farkli kalinlik/kamburluk)
Kullanim: py -3.12 profil_bul.py
Cikti: 03_cikti/profil_eslesme.json, 03_cikti/render/profil_eslesme.png
"""
import glob
import json
import os

import matplotlib
import numpy as np

from cst import cst_y
from montaj import KOK

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

VT = os.path.join(KOK, "coord_seligFmt")
X = 0.5 * (1 - np.cos(np.linspace(0, np.pi, 200)))
X = X[X >= 0.005]


def oku(yol):
    with open(yol, encoding="latin-1") as f:
        satir = f.read().splitlines()
    ad = satir[0].strip()
    P = []
    for s in satir[1:]:
        p = s.replace(",", " ").split()
        if len(p) >= 2:
            try:
                P.append((float(p[0]), float(p[1])))
            except ValueError:
                pass
    P = np.array(P)
    if len(P) < 10 or P[:, 0].max() > 1.5:          # Lednicer ya da bozuk dosya
        return ad, None
    i = int(np.argmin(P[:, 0]))
    le = P[i]
    te = 0.5 * (P[0] + P[-1])
    c = np.hypot(*(te - le))
    a = np.arctan2(te[1] - le[1], te[0] - le[0])    # hafif donuk profilleri veter dogrultusuna cevir
    R = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])
    Q = (P - le) @ R.T / c
    ust, alt = Q[: i + 1][::-1], Q[i:]
    if np.any(np.diff(ust[:, 0]) <= 0) or np.any(np.diff(alt[:, 0]) <= 0):
        ust, alt = ust[np.argsort(ust[:, 0])], alt[np.argsort(alt[:, 0])]
    return ad, (np.interp(X, ust[:, 0], ust[:, 1]), np.interp(X, alt[:, 0], alt[:, 1]))


if __name__ == "__main__":
    with open(os.path.join(KOK, "03_cikti", "oml", "kanat_parametre.json"), encoding="utf-8") as f:
        pr = json.load(f)["profil"]
    yu, yl = cst_y(X, np.array(pr["Au"]), pr["te_u"]), cst_y(X, np.array(pr["Al"]), pr["te_l"])
    hedef = np.r_[yu, yl]
    print(f"bizim profil: t/c {np.max(yu - yl):.4f} (x/c {X[np.argmax(yu - yl)]:.2f}), kamburluk {np.max((yu + yl) / 2):.4f}")
    sonuc = []
    for yol in sorted(glob.glob(os.path.join(VT, "**", "*.dat"), recursive=True)):
        ad, p = oku(yol)
        if p is None:
            continue
        v = np.r_[p]
        v = np.r_[p[0], p[1]]
        if not np.all(np.isfinite(v)):
            continue
        d = v - hedef
        k = float(v @ hedef / (v @ v))
        dk = k * v - hedef
        sonuc.append({"dosya": os.path.basename(yol), "ad": ad, "rms": float(np.sqrt(np.mean(d ** 2)) * 100),
                      "maks": float(np.abs(d).max() * 100), "olcek": k, "rms_olcekli": float(np.sqrt(np.mean(dk ** 2)) * 100),
                      "tc": float(np.max(p[0] - p[1])), "kamburluk": float(np.max((p[0] + p[1]) / 2))})
    sonuc.sort(key=lambda r: r["rms"])
    print(f"{len(sonuc)} profil karsilastirildi\n\nDOGRUDAN en yakin 12 (rms / maks, veterin %'si):")
    for r in sonuc[:12]:
        print(f"  {r['dosya']:18s} {r['ad'][:34]:34s} rms {r['rms']:.3f} maks {r['maks']:.3f} | t/c {r['tc']:.3f} kamb {r['kamburluk']:.3f}")
    ol = sorted(sonuc, key=lambda r: r["rms_olcekli"])
    print("\nOLCEKLI en yakin 10 (ayni aile, farkli kalinlik):")
    for r in ol[:10]:
        print(f"  {r['dosya']:18s} {r['ad'][:34]:34s} rms {r['rms_olcekli']:.3f} olcek {r['olcek']:.3f} | t/c {r['tc']:.3f} -> {r['tc'] * r['olcek']:.3f}")
    with open(os.path.join(KOK, "03_cikti", "profil_eslesme.json"), "w", encoding="utf-8") as f:
        json.dump({"dogrudan": sonuc[:40], "olcekli": ol[:40]}, f, indent=1, ensure_ascii=False)
    fig, ax = plt.subplots(2, 1, figsize=(14, 8))
    for a_, liste, bas in ((ax[0], sonuc[:4], "dogrudan en yakin"), (ax[1], ol[:4], "olcekli en yakin")):
        a_.plot(X, yu, "k-", lw=2.5, label="bizim profil (CST)")
        a_.plot(X, yl, "k-", lw=2.5)
        for r in liste:
            _, p = oku(next(iter(glob.glob(os.path.join(VT, "**", r["dosya"]), recursive=True))))
            k = r["olcek"] if a_ is ax[1] else 1.0
            l, = a_.plot(X, k * p[0], "--", lw=1.2, label=f"{r['ad'][:30]} (rms {r['rms_olcekli' if a_ is ax[1] else 'rms']:.3f}%)")
            a_.plot(X, k * p[1], "--", lw=1.2, color=l.get_color())
        a_.set_aspect("equal")
        a_.grid(lw=0.3)
        a_.legend(fontsize=8)
        a_.set_title(bas)
    fig.tight_layout()
    fig.savefig(os.path.join(KOK, "03_cikti", "render", "profil_eslesme.png"), dpi=90)
