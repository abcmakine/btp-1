"""İP-1: merkez gövde (kök) kesiti için kalın profil adayları.

Uçan kanadın merkez kesiti iç hacmi taşır (Chupito gövde yüksekliği ~83 mm, kök veterinin ~%17'si), az yüklüdür
ve uçağın momentine büyük katkı verir. Bu yüzden profil_tara.py'den ayrı bir eleme:
  geometri: %14 ≤ t/c ≤ %20, kamburluk ≤ %3, tek parça; XFOIL: Re 400 000 (kök veteri ~0.49 m, 15 m/s), c_l = 0.2'de
  C_m ≥ -0.03 (merkez kesit burun aşağı moment üretmemeli); puan: seyir c_d'si düşük, c_l,max yüksek; t/c çeşitliliği.
Çıktı: 03_cikti/profil_tarama/merkez_{xfoil,secilen}.csv, merkez_secilen.png
Kullanım: py -3.12 merkez_profil_tara.py [--isci 6]
"""
import argparse
import csv
import os
from concurrent.futures import ThreadPoolExecutor, as_completed

import numpy as np

import profil_tara as pt

TC = (0.14, 0.20)
KAMBUR_MAX = 0.03
RE = 400e3
CL_SEYIR = 0.2
CM_MIN = -0.03
N_SEC = 6


def adaylar():
    sat = []
    for ad in sorted(os.listdir(pt.VT)):
        if not ad.endswith(".dat") or any(d in ad.lower() for d in pt.DISLA):
            continue
        r = pt.oku(os.path.join(pt.VT, ad))
        g = pt.geometri(*r) if r else None
        if g and TC[0] <= g["tc"] <= TC[1] and -0.005 <= g["kambur"] <= KAMBUR_MAX and g["firar_kal"] < 0.02:
            sat.append({"profil": ad[:-4], **g})
    return sat


def calis(isci):
    pt.CL_SEYIR = CL_SEYIR
    aday = adaylar()
    print(f"geometri uygun {len(aday)} (refleks {sum(a['refleks'] for a in aday)})", flush=True)
    sat = []
    with ThreadPoolExecutor(isci) as ex:
        isler = {ex.submit(pt.xfoil_profil, a["profil"], RE): a for a in aday}
        for f in as_completed(isler):
            o = pt.ozet(f.result())
            if o:
                sat.append({**isler[f], **o})
    pt.yaz(sat, "merkez_xfoil.csv")
    # sahte yakınsama süzgeci ve moment şartı
    R = [r for r in sat if r["LD_max"] < 150 and r["cd_seyir"] > 0.005 and np.isfinite(r["cm_seyir"])
         and r["cm_seyir"] >= CM_MIN]
    for k, w, yon in (("cd_seyir", 0.6, -1), ("cl_max", 0.4, 1)):
        v = np.array([r[k] for r in R]) * yon
        z = (v - v.mean()) / (v.std() + 1e-12)
        for r, zi in zip(R, z):
            r["puan"] = r.get("puan", 0.0) + w * zi
    # t/c çeşitliliği: her %1'lik kalınlık hücresinden en iyi puanlı
    secim, hucre = [], set()
    for r in sorted(R, key=lambda r: -r["puan"]):
        h = round(r["tc"] * 100)
        if h not in hucre:
            secim.append(r); hucre.add(h)
        if len(secim) == N_SEC:
            break
    pt.yaz(secim, "merkez_secilen.csv")
    print(f"moment şartını geçen {len(R)}")
    return secim


def ciz(secim):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(2, 3, figsize=(12, 5))
    for a, r in zip(ax.flat, secim):
        P, _ = pt.oku(os.path.join(pt.VT, r["profil"] + ".dat"))
        a.plot(P[:, 0], P[:, 1], color="C0" if r["refleks"] else "C3", lw=1.3)
        a.set_aspect("equal"); a.axis("off")
        a.set_title(f"{r['profil']}  t/c {r['tc']*100:.1f}%\nCm {r['cm_seyir']:+.3f}  cd {r['cd_seyir']:.4f}  "
                    f"clmax {r['cl_max']:.2f}", fontsize=8)
    fig.suptitle("Merkez kesit adayları (Re 400 000; mavi: refleks, kırmızı: geleneksel)")
    fig.tight_layout()
    fig.savefig(os.path.join(pt.KLASOR, "merkez_secilen.png"), dpi=130)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--isci", type=int, default=6)
    s = calis(ap.parse_args().isci)
    ciz(s)
    for r in s:
        print(f"{r['profil']:>14} {'refleks' if r['refleks'] else 'geleneksel':>10} t/c {r['tc']*100:4.1f}% "
              f"cm {r['cm_seyir']:+.3f} cd {r['cd_seyir']:.4f} clmax {r['cl_max']:.2f}")
