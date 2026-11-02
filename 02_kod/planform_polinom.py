"""İP-1: mevcut kanat planformunu iki polinomla temsil eder (hücum ve firar kenarı).

Değişken: eta = y / (b/2), y = |x| (mm). Hücum z_LE(eta) ve firar z_TE(eta) polinomları en küçük kareler ile
modelin hücum eğrisine (kontrol le) ve firar doğrusuna uydurulur; derece taraması ve sapma tablosu yazılır.
Kullanım: py -3.12 planform_polinom.py [--le 6] [--te 1]  -> 03_cikti/planform/
"""
import argparse
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from montaj import KOK

VERI = os.path.join(KOK, "03_cikti", "temiz", "temiz_verisi.json")
KLASOR = os.path.join(KOK, "03_cikti", "planform")


def hedef_egriler(V):
    le = np.array(V["kanat"]["kontrol"]["le"])
    y = np.abs(le[:, 0]); o = np.argsort(y)
    y, zle = y[o], le[o, 1]
    fd = V["parametreler"]["kanat"]["firar_dogrusu"]
    zte = fd["z0"] + fd["egim"] * (-y)
    return y, zle, zte


def uydur(eta, z, derece):
    k = np.polynomial.polynomial.polyfit(eta, z, derece)
    return k, np.polynomial.polynomial.polyval(eta, k)


def calis(d_le=6, d_te=1):
    V = json.load(open(VERI, encoding="utf-8"))
    y, zle, zte = hedef_egriler(V)
    s = y.max()
    eta = y / s
    os.makedirs(KLASOR, exist_ok=True)
    tablo = []
    for d in range(2, 11):
        _, f = uydur(eta, zle, d)
        h = np.abs(f - zle)
        tablo.append({"derece": d, "max_mm": float(h.max()), "rms_mm": float(np.sqrt((h ** 2).mean())),
                      "max_eta<0.95": float(h[eta < 0.95].max())})
    k_le, f_le = uydur(eta, zle, d_le)
    k_te, f_te = uydur(eta, zte, d_te)
    sonuc = {"yari_aciklik_mm": float(s), "degisken": "eta = |x| / yari_aciklik",
             "hucum": {"derece": d_le, "katsayi": k_le.tolist(), "max_mm": float(np.abs(f_le - zle).max())},
             "firar": {"derece": d_te, "katsayi": k_te.tolist(), "max_mm": float(np.abs(f_te - zte).max())},
             "derece_taramasi": tablo}
    json.dump(sonuc, open(os.path.join(KLASOR, "planform_polinom.json"), "w"), indent=1)

    fig, ax = plt.subplots(1, 2, figsize=(13, 5))
    ax[0].plot(y, zle, "k", lw=2.5, alpha=0.35, label="model hücum")
    ax[0].plot(y, zte, "k", lw=2.5, alpha=0.35, label="model firar")
    ax[0].plot(y, f_le, "C0", label=f"hücum polinomu (derece {d_le})")
    ax[0].plot(y, f_te, "C1", label=f"firar polinomu (derece {d_te})")
    ax[0].set_aspect("equal"); ax[0].set_xlabel("y (mm)"); ax[0].set_ylabel("z (mm, buruna doğru)")
    ax[0].legend(); ax[0].grid(alpha=0.3); ax[0].set_title("Yarım kanat planformu")
    ax[1].plot(y, f_le - zle, "C0", label="hücum sapması")
    ax[1].plot(y, f_te - zte, "C1", label="firar sapması")
    ax[1].set_xlabel("y (mm)"); ax[1].set_ylabel("polinom − model (mm)"); ax[1].grid(alpha=0.3); ax[1].legend()
    ax[1].set_title("Sapma")
    fig.tight_layout(); fig.savefig(os.path.join(KLASOR, "planform_polinom.png"), dpi=130)
    return sonuc


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--le", type=int, default=6)
    ap.add_argument("--te", type=int, default=1)
    a = ap.parse_args()
    r = calis(a.le, a.te)
    print(f"{'derece':>6} {'max':>7} {'rms':>6} {'max(eta<0.95)':>14}")
    for t in r["derece_taramasi"]:
        print(f"{t['derece']:6d} {t['max_mm']:7.2f} {t['rms_mm']:6.2f} {t['max_eta<0.95']:14.2f}")
    print(json.dumps({k: r[k] for k in ("hucum", "firar")}, indent=1))
