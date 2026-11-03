"""GA nesil raporu: bir neslin (birikimli) en iyi 10 tasarımı neye benziyor, hangi özellikler baskın geliyor?

Her nesilden sonra mühendislik değerlendirmesi için: en iyi 10 (genel PI'ya göre) geçerli tasarımın genleri ve türetilen
büyüklükleri, o nesle kadarki tüm geçerli tasarımlarla karşılaştırılır.
  baskın özellikler : en iyi 10'un medyanının geçerli nüfusun dağılımındaki yeri (yüzdelik); uçlarda (< %20 ya da
                      > %80) olanlar o yönde seçilim olduğunu gösterir
  sınıra dayananlar : en iyi 10'un yarısından çoğu gen aralığının en dış %5'inde
  profiller ve çözümler: profil seçimi, yön kararlılığı çözümü (kuyruk / kıvrım), dihedral biçimi
  görsel            : en iyi 10'un üstten ve önden görünüşü (Chupito gri)
Kullanım: py -3.12 nesil_raporu.py --ad ga2 [--nesil 3] [--senaryo genel]  -> 03_cikti/ga/izleme_<ad>/nesil_<g>.{txt,png}
"""
import argparse
import os
from collections import Counter

import numpy as np

import ga
import ga_izle as gi
import performans_uk as pu
import tasarim_3b as t3

TURETILEN = [("t_dk", "süre dk"), ("menzil_km", "menzil km"), ("Vs", "V_s"), ("Rmin", "R_min"), ("kutle_g", "kütle g"),
             ("S_m2", "alan m²"), ("AR", "AR"), ("yuk", "kanat yükü g/dm²"), ("V_seyir_kmh", "seyir km/h"),
             ("P_seyir_W", "seyir W"), ("LDmax", "(L/D)max"), ("CLmax", "C_L,max"), ("SM", "SM"), ("Cnb", "C_nβ"),
             ("Clb", "C_lβ"), ("elevon_seyir", "elevon °"), ("boy_mm", "boy mm"), ("p1", "Γ kırılma–A"),
             ("p2", "Γ A–B"), ("p3", "Γ B–uç"), ("Γort", "Γ ort. (dış kanat)")]


def _ek(r):
    r = dict(r)
    r["yuk"] = r["kutle_g"] / (r["S_m2"] * 100)
    r["V_seyir_kmh"] = r.get("V_seyir", np.nan) * 3.6
    p1 = r["dihedral2"]; p2 = float(np.clip(p1 + r["dihedral_d2"], *pu.au.PANEL_DIHEDRAL))
    p3 = float(np.clip(p2 + r["dihedral_d3"], *pu.au.PANEL_DIHEDRAL))
    r["p1"], r["p2"], r["p3"] = p1, p2, p3
    r["Γort"] = (p1 + p2 + p3) / 3
    return r


def rapor(ad, nesil=None, senaryo="genel", n=10):
    R = gi.oku(ad)
    G = sorted({int(r["nesil"]) for r in R})
    g = G[-1] if nesil is None else nesil
    ref = gi.ref_degerler(R)
    w = gi.senaryolar()[senaryo]
    V = [_ek(r) for r in R if r["gecerli"] and int(r["nesil"]) <= g and isinstance(r.get("t_dk"), float)]
    for i, r in enumerate(V):
        r["PI"] = gi.pi_hesap(r, ref, w)
    V.sort(key=lambda r: -r["PI"])
    E = V[:n]
    L = [f"{ad} — nesil {g} (birikimli {len(V)} geçerli), {senaryo} PI'ya göre en iyi {len(E)}",
         f"Chupito: süre {ref['t_dk']:.1f} dk, menzil {ref['menzil_km']:.1f} km, V_s {ref['Vs']:.2f}, "
         f"R_min {ref['Rmin']:.2f}; {senaryo} PI {gi.pi_hesap(ref, ref, w):.3f}", ""]
    L.append(f"{'#':>2} {'PI':>6} {'süre':>6} {'menzil':>6} {'V_s':>5} {'R_min':>5} {'kütle':>5} {'S':>6} {'AR':>4} "
             f"{'Λo':>4} {'Γ1/Γ2/Γ3':>12} {'kıvr':>4} {'üst k':>5} {'alt k':>5}  profiller")
    for i, r in enumerate(E):
        L.append(f"{i+1:>2} {r['PI']:6.3f} {r['t_dk']:6.1f} {r['menzil_km']:6.1f} {r['Vs']:5.2f} {r['Rmin']:5.2f} "
                 f"{r['kutle_g']:5.0f} {r['S_m2']:6.3f} {r['AR']:4.1f} {r['Lo']:+4.0f} "
                 f"{r['p1']:+4.0f}/{r['p2']:+3.0f}/{r['p3']:+3.0f} {r['dihedral3']:4.0f} {r['u_h']:5.0f} {r['a_h']:5.0f}  "
                 + "/".join(str(r[k]) for k, _ in ga.KESIKLI))
    # baskın özellikler: en iyi 10'un medyanının nüfustaki yüzdeliği
    L += ["", "Baskın özellikler (en iyi 10'un medyanı, geçerli nüfusta yüzdelik; <20 ya da >80 seçilim gösterir):"]
    satir = []
    for k, et in [(k, k) for k, _ in ga.SUREKLI] + TURETILEN:
        a = np.array([r[k] for r in V if isinstance(r.get(k), (int, float))], float)
        b = np.array([r[k] for r in E if isinstance(r.get(k), (int, float))], float)
        if len(a) < 5 or len(b) == 0 or np.ptp(a) == 0:
            continue
        m = float(np.median(b)); yz = 100 * float(np.mean(a < m) + 0.5 * np.mean(a == m))
        satir.append((abs(yz - 50), et, m, float(np.median(a)), yz))
    for _, et, m, ma, yz in sorted(satir, reverse=True)[:14]:
        L.append(f"  {et:<22} en iyi 10: {m:9.3f}   nüfus: {ma:9.3f}   yüzdelik {yz:4.0f} {'▲' if yz > 50 else '▼'}")
    # sınıra dayanan genler
    sinir = []
    for k, (lo, hi) in ga.SUREKLI:
        u = np.array([(r[k] - lo) / (hi - lo) for r in E])
        if np.mean(u <= 0.05) > 0.5:
            sinir.append(f"{k} alt sınırda ({lo})")
        if np.mean(u >= 0.95) > 0.5:
            sinir.append(f"{k} üst sınırda ({hi})")
    L += ["", "Sınıra dayanan genler: " + (", ".join(sinir) if sinir else "yok")]
    # profiller ve çözümler
    for k, _ in ga.KESIKLI:
        L.append(f"  {k}: " + ", ".join(f"{p} ×{c}" for p, c in Counter(r[k] for r in E).most_common(4)))
    kuyruk = sum(r["u_h"] >= pu.au.H_YOK for r in E); kivrim = sum(r["dihedral3"] >= 25 for r in E)
    L.append(f"  yön kararlılığı: üst kuyruk {kuyruk}/{len(E)}, uç kıvrımı ≥ 25° {kivrim}/{len(E)}")
    bic = Counter("martı" if r["p1"] > 4 and r["p2"] < r["p1"] - 4 else "ters martı" if r["p1"] < -4 and r["p2"] > r["p1"] + 4
                  else "anhedral" if r["Γort"] < -3 else "polihedral" if r["p3"] > r["p1"] + 4 else "düz" for r in E)
    L.append("  önden biçim: " + ", ".join(f"{b} ×{c}" for b, c in bic.most_common()))
    metin = "\n".join(L)
    cikti = os.path.join(gi.KLASOR, f"izleme_{ad}"); os.makedirs(cikti, exist_ok=True)
    open(os.path.join(cikti, f"nesil_{g}.txt"), "w", encoding="utf-8").write(metin)
    T = [("Chupito", pu.au.chupito_param(), pu.au.KESIT_CHUPITO, "0.7")] + \
        [(f"{i+1}. PI {r['PI']:.3f}: {r['t_dk']:.0f} dk, {r['menzil_km']:.0f} km, V_s {r['Vs']:.1f}, R_min {r['Rmin']:.1f}",)
         + t3.satirdan(r) + ("#2f6fb0",) for i, r in enumerate(E[:6])]
    t3.ciz(T, os.path.join(cikti, f"nesil_{g}.png"), f"{ad} nesil {g}: {senaryo} PI'ya göre en iyi 6", ("üstten", "önden"))
    return metin


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--ad", required=True)
    ap.add_argument("--nesil", type=int)
    ap.add_argument("--senaryo", default="genel")
    a = ap.parse_args()
    print(rapor(a.ad, a.nesil, a.senaryo))
