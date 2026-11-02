"""Ust dengeleyici profilini UIUC veritabanindaki simetrik profillerle karsilastirir.

STL'de (govde_08) dengeleyici firar kenari z = Z_SON'da sabit ~2.3 mm kalinlikta kesik: profilin gercek ucu kesim
duzleminin delta mm gerisinde. Her yukseklikte olculen yari kalinlik h(z) (hucum kenarindan itibaren), aday profilin
yari kalinligi t(x/C) ile, tam veter C = olculen veter + delta alinarak karsilastirilir; delta tum kesitler icin ortak
uydurulur (0 ... 40 mm). Yalnizca simetrik profiller (kamburluk < %0.3).
Kullanim: py -3.12 kuyruk_profil_bul.py
Cikti: 03_cikti/kuyruk_profil_eslesme.json, 03_cikti/render/kuyruk_profil_eslesme.png
"""
import glob
import json
import os

import matplotlib
import numpy as np
import trimesh

from montaj import KOK
from profil_bul import VT, oku

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

Z_SON = -148.53
Y_KESIT = (195.0, 210.0, 225.0, 238.0)       # kok fillet'i (y < ~178) ve tepe yuvarlatmasi disi
DELTA = np.arange(0.0, 40.1, 1.0)
XP = np.linspace(0.0, 1.0, 400)


def olcum(mesh, y):
    """Hucum kenarindan uzaklik s (mm) ve yari kalinlik h (mm)."""
    v = mesh.section(plane_origin=[0, y, 0], plane_normal=[0, 1, 0]).vertices
    v = v[np.abs(v[:, 0]) < 12]
    z_le = v[:, 2].max()
    s = np.arange(0.3, z_le - Z_SON - 0.5, 0.5)
    h = []
    for si in s:
        w = v[np.abs(v[:, 2] - (z_le - si)) < 0.6]
        h.append(np.ptp(w[:, 0]) / 2 if len(w) >= 2 else np.nan)
    h = np.array(h)
    ok = np.isfinite(h)
    s, h = s[ok], h[ok]
    # ic bosluklar / parca ayrim cizgileri kesitte kalinligi yerel olarak sifira dusuruyor: komsu medyandan 0.5 mm'den
    # fazla dusen noktalar atilir
    from scipy.signal import medfilt
    ok = h > medfilt(h, 15) - 0.5
    return s[ok], h[ok], z_le - Z_SON


def yari_kalinlik(p):
    """Veritabani izgarasindaki profilden t(x/c) (0..1, yari kalinlik / veter)."""
    from profil_bul import X
    t = (p[0] - p[1]) / 2
    return np.interp(XP, np.r_[0.0, X], np.r_[0.0, t])


if __name__ == "__main__":
    m = trimesh.load(os.path.join(KOK, "03_cikti", "fusion", "stl", "govde_08.stl"))
    O = [olcum(m, y) for y in Y_KESIT]
    for y, (s, h, c) in zip(Y_KESIT, O):
        print(f"y {y:.0f}: olculen veter {c:.1f} mm, maks kalinlik {2 * h.max():.2f} mm ({2 * h.max() / c:.3f} c), "
              f"firar {2 * h[-1]:.2f} mm")
    sonuc = []
    for yol in sorted(glob.glob(os.path.join(VT, "**", "*.dat"), recursive=True)):
        ad, p = oku(yol)
        if p is None or not np.all(np.isfinite(np.r_[p[0], p[1]])):
            continue
        if np.max(np.abs((p[0] + p[1]) / 2)) > 0.003:
            continue
        t = yari_kalinlik(p)
        en_iyi = None
        for d in DELTA:
            hata = []
            for s, h, c in O:
                C = c + d
                hata.append(h - C * np.interp(s / C, XP, t))
            e = np.concatenate(hata)
            r = float(np.sqrt(np.mean(e ** 2)))
            if en_iyi is None or r < en_iyi[0]:
                en_iyi = (r, float(d), float(np.abs(e).max()))
        sonuc.append({"dosya": os.path.basename(yol), "ad": ad, "rms_mm": en_iyi[0], "maks_mm": en_iyi[2],
                      "delta_mm": en_iyi[1], "tc": float(2 * t.max())})
    sonuc.sort(key=lambda r: r["rms_mm"])
    print(f"\n{len(sonuc)} simetrik profil karsilastirildi; en yakin 12 (yari kalinlik sapmasi, mm):")
    for r in sonuc[:12]:
        print(f"  {r['dosya']:16s} {r['ad'][:30]:30s} rms {r['rms_mm']:.3f} maks {r['maks_mm']:.3f} | t/c {r['tc']:.3f} "
              f"| kesik kisim delta {r['delta_mm']:.0f} mm")
    with open(os.path.join(KOK, "03_cikti", "kuyruk_profil_eslesme.json"), "w", encoding="utf-8") as f:
        json.dump(sonuc[:40], f, indent=1, ensure_ascii=False)
    fig, ax = plt.subplots(len(Y_KESIT), 1, figsize=(13, 3 * len(Y_KESIT)))
    for a_, y, (s, h, c) in zip(ax, Y_KESIT, O):
        a_.plot(s, h, "k-", lw=2.5, label=f"STL y={y:.0f} (veter {c:.0f} mm)")
        a_.plot(s, -h, "k-", lw=2.5)
        for r in sonuc[:3]:
            _, p = oku(next(iter(glob.glob(os.path.join(VT, "**", r["dosya"]), recursive=True))))
            t = yari_kalinlik(p)
            C = c + r["delta_mm"]
            ss = np.linspace(0, C, 300)
            l, = a_.plot(ss, C * np.interp(ss / C, XP, t), "--", lw=1.1, label=f"{r['ad'][:24]} (delta {r['delta_mm']:.0f})")
            a_.plot(ss, -C * np.interp(ss / C, XP, t), "--", lw=1.1, color=l.get_color())
        a_.axvline(c, color="r", lw=0.8)
        a_.set_aspect("equal")
        a_.legend(fontsize=7, loc="upper right")
        a_.grid(lw=0.3)
    ax[-1].set_xlabel("hucum kenarindan uzaklik (mm); kirmizi: Z_SON kesimi")
    fig.tight_layout()
    fig.savefig(os.path.join(KOK, "03_cikti", "render", "kuyruk_profil_eslesme.png"), dpi=80)
