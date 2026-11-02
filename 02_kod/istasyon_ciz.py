"""Rapor görseli: yarım kanat planformu (Fusion hücum eğrisi + firar doğrusu) ve AVL'nin 31 istasyonu.

Kullanım: py -3.12 istasyon_ciz.py  -> 03_cikti/planform/istasyonlar.png
"""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from avl_model import ELEVON_MENTESE, ELEVON_Y, TEGET, VERI, govde_girisi, kanat_kesitleri
from montaj import KOK

KLASOR = os.path.join(KOK, "03_cikti", "planform")


def ciz():
    V = json.load(open(VERI, encoding="utf-8"))
    T = json.load(open(TEGET, encoding="utf-8"))
    le = np.array(V["kanat"]["kontrol"]["le"]); le = le[np.argsort(np.abs(le[:, 0]))]
    fd = V["parametreler"]["kanat"]["firar_dogrusu"]
    sec = kanat_kesitleri(V)
    y = np.array([abs(s["x"]) for s in sec]); zl = np.array([s["zle"] for s in sec]); c = np.array([s["c"] for s in sec])
    zt = zl - c
    nokta = np.array([[abs(p[0]), p[1]] for k in ("kok", "uc") for p in T[k]["noktalar"]])
    y_gir = govde_girisi(V, le)                              # le: x = 0 -> uç
    y_dis = abs(T["kok"]["noktalar"][-1][0])
    sabit = set(np.round(nokta[:, 0], 1)) | {round(ELEVON_Y[0], 1), round(ELEVON_Y[1], 1), round(y_gir, 1)}
    K = np.array(V["govde"]["kontrol"])

    fig, ax = plt.subplots(figsize=(12, 7.6))
    ax.axvspan(0, y_dis, color="C2", alpha=0.08, lw=0, label=f"merkez gövde (y 0–{y_dis:.0f}, sabit)")
    ax.axvspan(y_dis, y.max(), color="C0", alpha=0.05, lw=0, label="dış kanat (taranan bölge)")
    ax.plot(K[:, 1], K[:, 0], color="C2", lw=2, label="gövde dış hattı (üstten)", zorder=3)
    # elevon bölgesi (menteşe çizgisi ile firar arası)
    ye = np.linspace(*ELEVON_Y, 50)
    zle_e = np.interp(ye, np.abs(le[:, 0]), le[:, 1]); zte_e = fd["z0"] - fd["egim"] * ye
    zm = ELEVON_MENTESE[0] * ye + ELEVON_MENTESE[1]
    ax.fill_between(ye, zte_e, zm, color="C1", alpha=0.18, lw=0, label="elevon (düz menteşe, Peregrine STL)")
    for i, (yi, a, b) in enumerate(zip(y, zl, zt)):
        s = round(yi, 1) in sabit
        ax.plot([yi, yi], [b, a], color="C3" if s else "0.55", lw=1.6 if s else 0.8, zorder=2)
    ax.plot(np.abs(le[:, 0]), le[:, 1], "k", lw=2, label="hücum eğrisi (Fusion)", zorder=3)
    yy = np.linspace(0, y.max(), 2)
    ax.plot(yy, fd["z0"] - fd["egim"] * yy, "k", lw=2, ls="--", label="firar doğrusu (Fusion)", zorder=3)
    ax.plot(nokta[:, 0], nokta[:, 1], "o", ms=8, mfc="w", mec="C0", mew=2, zorder=4,
            label="hücum eğrisi noktaları (5)")
    ax.plot([], [], color="C3", lw=1.6, label=f"sabit istasyon ({len(sabit)})")
    ax.plot([], [], color="0.55", lw=0.8, label=f"ara istasyon, yarım kosinüs ({len(y) - len(sabit)})")
    for i, (yi, b) in enumerate(zip(y, zt)):
        if round(yi, 1) in sabit:
            ax.annotate(f"{yi:.1f}", (yi, b), xytext=(0, -14), textcoords="offset points", ha="center",
                        fontsize=8, color="C3")
    ax.set_aspect("equal"); ax.grid(alpha=0.25)
    ax.set_xlabel("y, açıklık (mm)"); ax.set_ylabel("z, boyuna (mm)")
    ax.set_title("Yarım kanat planformu ve AVL istasyonları (31)")
    ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1.0), fontsize=9)
    fig.tight_layout()
    os.makedirs(KLASOR, exist_ok=True)
    yol = os.path.join(KLASOR, "istasyonlar.png")
    fig.savefig(yol, dpi=150)
    return yol, list(zip(np.round(y, 1), np.round(c, 1)))


if __name__ == "__main__":
    yol, t = ciz()
    print(yol)
    for a, b in t:
        print(a, b)
