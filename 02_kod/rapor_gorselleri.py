"""Rapor görselleri (güncel model): havuzdan geçerli tasarım örnekleri ve dihedral geçiş noktası (A, B) örnekleri.

Kullanım: py -3.12 rapor_gorselleri.py --ad havuz  -> 03_cikti/rapor/{havuz_ornekleri.png, dihedral_ornekleri.png}
"""
import argparse
import os

import numpy as np

import ga
import ga_izle as gi
import performans_uk as pu
import tasarim_3b as t3
from montaj import KOK

CIKTI = os.path.join(KOK, "03_cikti", "figurler", "rapor")


def paneller(r):
    p1 = r["dihedral2"]
    p2 = float(np.clip(p1 + r["dihedral_d2"], *pu.au.PANEL_DIHEDRAL))
    p3 = float(np.clip(p2 + r["dihedral_d3"], *pu.au.PANEL_DIHEDRAL))
    return p1, p2, p3


def kisa(r):
    p1, p2, p3 = paneller(r)
    return (f"S {r['S_m2']:.3f} m², AR {r['AR']:.1f}, Λo {r['Lo']:+.0f}°, Γ {p1:+.0f}/{p2:+.0f}/{p3:+.0f}°, "
            f"kıvrım {r['dihedral3']:.0f}° | {r['t_dk']:.0f} dk, {r['menzil_km']:.0f} km, V_s {r['Vs']:.1f} m/s")


def maximin(V, n, tohum=2):
    U = np.array([[(r[k] - lo) / (hi - lo) for k, (lo, hi) in ga.SUREKLI] for r in V])
    sec = [int(np.random.default_rng(tohum).integers(len(U)))]
    d = np.linalg.norm(U - U[sec[0]], axis=1)
    while len(sec) < n:
        i = int(np.argmax(d)); sec.append(i); d = np.minimum(d, np.linalg.norm(U - U[i], axis=1))
    return [V[i] for i in sec]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--ad", default="havuz")
    a = ap.parse_args()
    os.makedirs(CIKTI, exist_ok=True)
    V = [r for r in gi.oku(a.ad) if r["gecerli"]]
    ch = ("Chupito karşılığı", pu.au.chupito_param(), pu.au.KESIT_CHUPITO, "0.7")
    # 1) havuzdan birbirine en uzak 5 geçerli tasarım
    T = [ch] + [(f"{i+1}. {kisa(r)}",) + t3.satirdan(r) + ("#2f6fb0",) for i, r in enumerate(maximin(V, 5))]
    print(t3.ciz(T, os.path.join(CIKTI, "havuz_ornekleri.png"),
                 f"Havuzdan birbirine en uzak 5 geçerli tasarım ({len(V)} geçerli içinden)", ("üstten", "önden", "eğik")))
    # 2) dihedral geçiş noktalarının ürettiği önden biçimler (gerçek, geçerli tasarımlar)
    P = [(r,) + paneller(r) for r in V]
    olcut = {                                              # sırayla; bir tasarım iki kez seçilmez
        "martı (iç panel yukarı, dış düz/aşağı)": lambda q: (q[1] - min(q[2], q[3])) if q[1] > 6 else -99,
        "ters martı (iç panel aşağı, dış yukarı)": lambda q: (q[2] - q[1]) if q[1] < -4 and q[2] > 0 else -99,
        "kademeli polihedral (dışa doğru artan)": lambda q: (q[3] - q[1]) if 0 <= q[1] < q[2] < q[3] else -99,
        "anhedral ağırlıklı": lambda q: -(q[1] + q[2] + q[3]),
    }
    secim, alinan = {}, set()
    for ad, f in olcut.items():
        q = max((q for q in P if id(q[0]) not in alinan), key=f)
        secim[ad] = q[0]; alinan.add(id(q[0]))
    T = [ch] + [(f"{ad}: {kisa(r)}",) + t3.satirdan(r) + ("#2f6fb0",) for ad, r in secim.items()]
    print(t3.ciz(T, os.path.join(CIKTI, "dihedral_ornekleri.png"),
                 "Dihedral geçiş noktaları (A, B): havuzdaki geçerli tasarımlardan örnekler", ("önden", "eğik")))
