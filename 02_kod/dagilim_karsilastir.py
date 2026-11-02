"""Rapor görseli: dış kanat istasyon dağılımının kaldırma dağılımına etkisi (C_L = 0.72, trimli).

Tam kosinüs ve yarım kosinüs (31 istasyon), 2.5 mm aralıklı referans modelle (~160 istasyon) karşılaştırılır.
Kullanım: py -3.12 dagilim_karsilastir.py  -> 03_cikti/planform/dagilim_karsilastirma.png
"""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import avl_model
from montaj import KOK
from performans import avl_tarama

KLASOR = os.path.join(KOK, "03_cikti", "planform")
CL = 0.72


def kos(mod):
    V = json.load(open(avl_model.VERI, encoding="utf-8"))
    orj = avl_model.planform_istasyonlari, avl_model.DIS_DAGILIM
    if mod == "referans":
        sab = (0, 46.4, 59.4, 85, *avl_model.ELEVON_Y, 290, 363.903, 395)
        avl_model.planform_istasyonlari = lambda V, le, x_uc, n=0: sorted(
            set(np.round(np.r_[np.arange(0, -395, -2.5), [-v for v in sab]], 3)), reverse=True)
    else:
        avl_model.DIS_DAGILIM = mod
    try:
        avl_model.yaz(V, 250.0)
        r = avl_tarama([CL])[0]
    finally:
        avl_model.planform_istasyonlari, avl_model.DIS_DAGILIM = orj
        avl_model.yaz(V, 250.0)
    return np.array([s["y"] * 1000 for s in r["seritler"]]), np.array([s["cl"] for s in r["seritler"]]), r


if __name__ == "__main__":
    fig, ax = plt.subplots(figsize=(10, 5))
    stil = {"referans": ("k", "-", 2.5, 0.35), "kosinus": ("C3", "-", 1.3, 1), "yarim": ("C0", "-", 1.3, 1)}
    ad = {"referans": "referans (2.5 mm aralık)", "kosinus": "tam kosinüs (31)", "yarim": "yarım kosinüs (31)"}
    for m in ("referans", "kosinus", "yarim"):
        y, cl, r = kos(m)
        c, ls, lw, a = stil[m]
        ax.plot(y, cl, color=c, ls=ls, lw=lw, alpha=a, marker="" if m == "referans" else ".", ms=3,
                label=f"{ad[m]}: CDi = {r['CDi']:.4f}, elevon {r['elevon']:.1f}°")
        print(m, len(y), r["CDi"], r["elevon"])
    ax.axvline(85, color="0.5", ls=":", lw=1)
    ax.text(86, ax.get_ylim()[0] + 0.02, "y = 85 (dış kanat kökü)", fontsize=8, color="0.4")
    ax.set_xlabel("y, açıklık (mm)"); ax.set_ylabel("yerel c_l")
    ax.set_title(f"Kaldırma dağılımı, C_L = {CL} (trimli)")
    ax.grid(alpha=0.3); ax.legend(fontsize=9)
    fig.tight_layout()
    fig.savefig(os.path.join(KLASOR, "dagilim_karsilastirma.png"), dpi=150)
