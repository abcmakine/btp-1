"""Pareto cephesi, cephenin önerdiği geometriler ve Chupito ile fiziksel karşılaştırma (danışman madde 4).

Koşunun birikimli arşivinden geçerli tasarımların 4 amaçlı Pareto cephesi (süre ↑, menzil ↑, V_s ↓, R_min ↓) bulunur.
Seçilen tasarımlar: dört senaryonun ve genel PI'nın lideri, diz noktası (normalize cephede ideale en yakın) ve Chupito'ya
baskın olup gen uzayında Chupito'ya en yakın tasarım ("en Chupito-benzeri iyileştirme").
Chupito koşunun kendi ayarlarıyla (aynı ekipman, HD FPV ek kütlesi, aynı AVL çözünürlüğü) yeniden değerlendirilir; PI
referansı (chupito_ref_kuyruklu.json) ayrıca gösterilir.

Çıktılar: 03_cikti/figurler/pareto_<ad>/{izdusumler.png, planformlar.png, cephe_paralel.png}
          03_cikti/tablolar/pareto_<ad>_secilen.csv, pareto_<ad>_cephe.csv
Kullanım: py -3.12 pareto_chupito.py --ad temel_tarama_15
"""
import argparse
import csv
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import yollar


def chupito_degerlendir(ga, xc, zc):
    """Chupito, koşunun ayarlarıyla. Gen kodlamasında kök kütüphanesi Chupito'nun simetrik kökünü (KESIT_CHUPITO,
    NACA 0009) içermediği için kök profili çözümden sonra değiştirilir; önbellek (gen anahtarlı) atlanır."""
    import tempfile
    import performans_uk as pu
    coz0, yol0 = ga.coz, ga._onbellek_yolu
    gecici = os.path.join(tempfile.mkdtemp(prefix="chupito_"), "ch.json")

    def coz(x, z):
        P, K = coz0(x, z)
        K["profil"][0] = pu.au.KESIT_CHUPITO["profil"][0]
        return P, K
    ga.coz, ga._onbellek_yolu = coz, (lambda x, z: gecici)
    try:
        return ga._degerlendir((xc, zc))
    finally:
        ga.coz, ga._onbellek_yolu = coz0, yol0


def ortam_kur(ayar):
    """GA modülü yüklenmeden önce koşunun ortam değişkenleri (kütüphane ve kısıtlar modül yüklenirken okunur)."""
    E = {"GA_CST2": "1" if ayar.get("cst2") else "", "GA_CST": "1" if ayar.get("cst") else "",
         "GA_GOVDE_HW": str(ayar.get("govde_hw_max") or ""), "GA_DR_ZETA": str(ayar.get("dr_zeta_min") or ""),
         "GA_FPV": "1" if ayar.get("fpv") else "", "GA_HD_EK_G": str(ayar.get("hd_ek_g") or ""),
         "GA_CLB_MAX": str(ayar.get("clb_max") or ""), "GA_GOVDE_FIRAR_OK": str(ayar.get("govde_firar_ok") or "")}
    for k, v in E.items():
        if v:
            os.environ[k] = v
        else:
            os.environ.pop(k, None)


AMAC = [("t_dk", "uçuş süresi (dk)"), ("menzil_km", "menzil (km)"), ("Vs", "stall hızı V_s (m/s)"),
        ("Rmin", "en küçük dönüş yarıçapı (m)")]
SUTUN = [("S_m2", "S (m²)", 3), ("b_m", "b (m)", 3), ("AR", "AR", 2), ("kutle_g", "kütle (g)", 0),
         ("WS", "W/S (g/dm²)", 1), ("Lo", "Λo (°)", 1), ("MAC_mm", "MAC (mm)", 0), ("CL_seyir", "C_L seyir", 3),
         ("V_seyir", "V seyir (m/s)", 1), ("P_seyir_W", "P seyir (W)", 1), ("LD_seyir", "L/D seyir", 1),
         ("LDmax", "(L/D)max", 1), ("CLmax", "C_L,max", 2), ("SM", "SM", 3), ("Cnb", "C_nβ", 3), ("Clb", "C_lβ", 3),
         ("zeta_dr", "ζ_DR", 3), ("hacim_oran", "iç hacim / Chupito", 2), ("govde_hw", "gövde h/w", 2),
         ("govde_firar_ok", "gövde firar oku (°)", 0), ("RC_max", "tırmanma (m/s, 150 W)", 2),
         ("t_dk", "süre (dk)", 1), ("menzil_km", "menzil (km)", 1), ("Vs", "V_s (m/s)", 2), ("Rmin", "R_min (m)", 2)]


def turet(r, ga):
    r = dict(r)
    r["b_m"] = float(np.sqrt(r["AR"] * r["S_m2"]))
    r["WS"] = r["kutle_g"] / (r["S_m2"] * 100)
    if not isinstance(r.get("govde_firar_ok"), float):
        r["govde_firar_ok"] = float(np.degrees(np.arctan2(r["c0"] - r["xk"] - r["ck"], r["yk"])))
    return r


def main(ad, sm_alt):
    ayar = json.load(open(yollar.dosya(ad, "_durum.json"), encoding="utf-8"))["ayar"]
    ortam_kur(ayar)
    os.environ["GA_SM_ALT"] = str(sm_alt)                      # SM alt sınırı ayarda saklanmıyor
    import ga
    import ga_izle as gi
    import performans_uk as pu
    import tasarim_3b as t3
    import ucan_kanat_param as uk
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    for i, k in enumerate(ga._AD):                             # koşunun gen kutusu
        ga.LO[i], ga.HI[i] = ayar["aralik"][k]

    R = gi.oku(ad)
    ref = gi.ref_degerler(R)
    V = [r for r in R if r["gecerli"] and isinstance(r.get("t_dk"), float)]
    tek = {}
    for r in V:                                                # aynı tasarımın tekrarları (elitler) bir kez
        tek.setdefault(gi._kimlik(r), r)
    V = list(tek.values())
    F = np.array([[-r["t_dk"], -r["menzil_km"], r["Vs"], r["Rmin"]] for r in V])
    P = gi.pareto(F)
    C = [V[i] for i in P]

    # Chupito: koşunun ayarlarıyla, aynı model
    xc, zc = ga.chupito_genleri()
    ch = chupito_degerlendir(ga, xc, zc)
    ch = {**dict(zip(ga._AD, map(float, xc))), **{k: v for k, v in ch.items() if not isinstance(v, (list, dict))},
          "nesil": -1, "neden": "; ".join(ch.get("neden", [])),
          **{ga.KESIKLI[i][0]: ga.KESIKLI[i][1][int(zc[i])] for i in range(4)},
          "profil_kok": pu.au.KESIT_CHUPITO["profil"][0]}
    ch = turet(ch, ga)

    # seçilen tasarımlar
    sec = {}
    for sen, w in gi.senaryolar().items():
        b = max(V, key=lambda r: gi.pi_hesap(r, ref, w))
        sec.setdefault(gi._kimlik(b), [b, []])[1].append(f"{sen} lideri")
    Fc = F[P]
    lo, hi = Fc.min(0), Fc.max(0)
    Fn = (Fc - lo) / np.where(hi > lo, hi - lo, 1)
    diz = C[int(np.argmin(np.linalg.norm(Fn, axis=1)))]
    sec.setdefault(gi._kimlik(diz), [diz, []])[1].append("diz noktası")
    fch = np.array([-ch["t_dk"], -ch["menzil_km"], ch["Vs"], ch["Rmin"]])
    bas = [r for r, f in zip(C, Fc) if np.all(f <= fch) and np.any(f < fch)]
    if bas:
        gn = lambda r: (np.array([r[k] for k in ga._AD], float) - ga.LO) / (ga.HI - ga.LO)
        g0 = (xc - ga.LO) / (ga.HI - ga.LO)
        yak = min(bas, key=lambda r: np.linalg.norm(gn(r) - g0))
        sec.setdefault(gi._kimlik(yak), [yak, []])[1].append("Chupito'ya baskın, en benzer")
    S = [(" + ".join(e), turet(r, ga)) for r, e in sec.values()]

    tab = yollar.TABLOLAR
    os.makedirs(tab, exist_ok=True)
    kol = [k for k, _, _ in SUTUN]
    with open(os.path.join(tab, f"pareto_{ad}_secilen.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["tasarım", "nesil"] + [e for _, e, _ in SUTUN] + ["kök/kırılma/uç başı/uç profili"]
                   + [f"PI {s}" for s in gi.senaryolar()])
        for etk, r in [("Chupito (aynı model ve ekipman)", ch)] + S:
            w.writerow([etk, int(r["nesil"])] + [round(float(r[k]), n) if isinstance(r.get(k), (int, float)) else ""
                                                  for k, _, n in SUTUN]
                       + ["/".join(str(r[k]) for k, _ in ga.KESIKLI)]
                       + [round(gi.pi_hesap(r, ref, w_), 3) for w_ in gi.senaryolar().values()])
    with open(os.path.join(tab, f"pareto_{ad}_cephe.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["nesil"] + kol + ga._AD + [k for k, _ in ga.KESIKLI])
        for r in sorted((turet(r, ga) for r in C), key=lambda r: -r["t_dk"]):
            w.writerow([int(r["nesil"])] + [r.get(k) for k in kol] + [r[k] for k in ga._AD] + [r[k] for k, _ in ga.KESIKLI])

    # --- figürler ---
    cikti = os.path.join(yollar.FIGURLER, f"pareto_{ad}")
    os.makedirs(cikti, exist_ok=True)
    renk = plt.get_cmap("tab10")
    ciftler = [(0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3)]
    fig, ax = plt.subplots(2, 3, figsize=(16, 9.5))
    for a, (i, j) in zip(ax.flat, ciftler):
        ki, ei = AMAC[i]; kj, ej = AMAC[j]
        a.scatter([r[ki] for r in V], [r[kj] for r in V], s=4, c="0.82", lw=0, label="geçerli (arşiv)")
        a.scatter([r[ki] for r in C], [r[kj] for r in C], s=14, c="0.25", lw=0, label="4B Pareto cephesi")
        # bu iki amacın 2B cephesi (çizgi)
        F2 = np.array([[-r[ki] if i < 2 else r[ki], -r[kj] if j < 2 else r[kj]] for r in V])
        p2 = gi.pareto(F2); o = np.argsort(F2[p2, 0])
        a.plot([V[p2[q]][ki] for q in o], [V[p2[q]][kj] for q in o], "-", c="k", lw=1, label="2B cephe")
        a.plot(ch[ki], ch[kj], "r*", ms=15, label="Chupito (aynı model)")
        for n, (etk, r) in enumerate(S):
            a.plot(r[ki], r[kj], "o", ms=8, mfc="none", mew=2, c=renk(n), label=etk if a is ax[0, 0] else None)
        a.set_xlabel(ei); a.set_ylabel(ej); a.grid(alpha=0.3)
    ax[0, 0].legend(fontsize=7, loc="best")
    fig.suptitle(f"{ad}: Pareto cephesinin 2B izdüşümleri ({len(V)} geçerli tasarım, 4B cephede {len(C)})")
    fig.tight_layout(); fig.savefig(os.path.join(cikti, "izdusumler.png"), dpi=120); plt.close(fig)

    # planformlar: Chupito üstüne
    y = np.linspace(0, uk.S_YARI, 300)
    lc, tc = uk.planform(pu.au.chupito_param(), y)
    fig, ax = plt.subplots(1, len(S), figsize=(4.2 * len(S), 5.5), squeeze=False)
    for n, (a, (etk, r)) in enumerate(zip(ax[0], S)):
        a.fill_between(y, lc, tc, color="0.85", lw=0, label="Chupito")
        P_, K_ = t3.satirdan(r)
        le, te = uk.planform(pu.au.uc_duzelt(P_, K_), y)
        a.plot(y, le, c=renk(n), lw=1.6); a.plot(y, te, c=renk(n), lw=1.6)
        a.set_title(f"{etk}\nS {r['S_m2']:.3f} m², AR {r['AR']:.1f}, Λo {r['Lo']:.0f}°, {r['kutle_g']:.0f} g\n"
                    f"{r['t_dk']:.0f} dk, {r['menzil_km']:.0f} km, V_s {r['Vs']:.1f}, R_min {r['Rmin']:.1f}", fontsize=8)
        a.invert_yaxis(); a.set_aspect("equal"); a.grid(alpha=0.2); a.set_xlabel("y (mm)")
    ax[0, 0].set_ylabel("x, burundan geriye (mm)"); ax[0, 0].legend(fontsize=7)
    fig.suptitle(f"{ad}: cephenin önerdiği geometriler (yarım planform; gri: Chupito)")
    fig.tight_layout(); fig.savefig(os.path.join(cikti, "planformlar.png"), dpi=120); plt.close(fig)

    # cephe boyunca fiziksel büyüklükler (süreye göre sıralı), Chupito yatay çizgi
    Cs = sorted((turet(r, ga) for r in C), key=lambda r: r["t_dk"])
    gos = ["S_m2", "AR", "WS", "Lo", "kutle_g", "LD_seyir", "CL_seyir", "V_seyir", "P_seyir_W", "SM", "Clb", "Vs"]
    ad_ = {k: e for k, e, _ in SUTUN}
    fig, ax = plt.subplots(3, 4, figsize=(16, 10))
    tt = [r["t_dk"] for r in Cs]
    for a, k in zip(ax.flat, gos):
        a.scatter(tt, [r[k] for r in Cs], s=10, c=[r["Vs"] for r in Cs], cmap="coolwarm")
        a.axhline(ch[k], c="r", ls="--", lw=1)
        a.set_title(ad_[k], fontsize=9); a.grid(alpha=0.3)
    for a in ax[-1]:
        a.set_xlabel("cephedeki tasarımın uçuş süresi (dk)")
    fig.suptitle(f"{ad}: Pareto cephesi boyunca fiziksel büyüklükler (renk: V_s, mavi düşük; kırmızı kesikli: Chupito)")
    fig.tight_layout(); fig.savefig(os.path.join(cikti, "cephe_fiziksel.png"), dpi=120); plt.close(fig)

    print(f"geçerli {len(V)}, cephe {len(C)}, Chupito: {ch['t_dk']:.1f} dk {ch['menzil_km']:.1f} km "
          f"V_s {ch['Vs']:.2f} R_min {ch['Rmin']:.2f}, geçerli={ch.get('gecerli')} ({ch['neden']})")
    print("PI referansı:", ref)
    print(f"Chupito'ya baskın cephe tasarımı: {len(bas)}/{len(C)}")
    for etk, r in [("Chupito", ch)] + S:
        print(f"{etk:40s} " + " ".join(f"{k}={r[k]:.3g}" for k in ("S_m2", "AR", "WS", "Lo", "kutle_g", "LD_seyir",
              "CL_seyir", "V_seyir", "P_seyir_W", "SM", "Cnb", "Clb", "zeta_dr", "hacim_oran", "t_dk", "menzil_km", "Vs", "Rmin")
              if isinstance(r.get(k), (int, float))))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--ad", default="temel_tarama_15")
    ap.add_argument("--sm_alt", type=float, default=0.04, help="koşunun SM alt sınırı (tt15 0.04, tt16 0.05)")
    a = ap.parse_args()
    main(a.ad, a.sm_alt)
