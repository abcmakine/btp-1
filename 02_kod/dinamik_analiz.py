"""Chupito ve tt12 liderleri: bileşen ataletleri + AVL özdeğerleri (mod analizi) + kanatçık yatış hızı, birkaç hızda."""
import os, sys, subprocess
os.environ["GA_CST"] = "1"
os.environ["GA_CST2"] = "1"                 # profil listelerinde v1 ve v2 CST profilleri de olsun
sys.path.insert(0, r"C:\Users\celeb\Desktop\btp1\02_kod")
import numpy as np, ga, ga_izle as gi, performans_uk as pu, kutle, ucan_kanat_param as uk
from avl_calistir import AVL, oku
ga.genislet()
HIZ = [13.0, 16.0, 20.0, 25.0]
DA = 10.0                                   # kanatçık sapması (derece) yatış hızı için


def atalet(P, K, xcg_mm, m_kg):
    """Bileşen noktaları + planform boyunca dağılmış yapı -> Ixx, Iyy, Izz (kg m²), CG etrafında."""
    P = pu.au.uc_duzelt(P, K)
    e0, _ = pu.au.elevon_y(P)
    le0, te0 = uk.planform(P, np.array([e0]))
    elx = le0[0] + pu.au.ELEVON_MENTESE * (te0[0] - le0[0]) - 10.0
    Kt = kutle.kutle_ve_cg(P, K["profil"][0], elx, pu.au.ek_kutle(P, K), rho=pu.au.rho_yapi())
    c0, m = P["c0"], Kt["_m"]
    xb = (xcg_mm * m - Kt["_M0"]) / kutle.BATARYA["kutle"]
    S = kutle.SABIT
    nokta = [(S["kamera_verici"] + kutle.HD_EK, 0.06 * c0, 0), (S["motor_pervane"], c0 + kutle.MOTOR_ARKA, 0), (S["esc"], 0.8 * c0, 0),
             (S["alici_kablo"], 0.35 * c0, 0), (S["servo"] / 2, elx, e0), (S["servo"] / 2, elx, -e0),
             (kutle.BAGLANTI, 0.5 * c0, 0), (kutle.BATARYA["kutle"], xb, 0)]
    Ixx = sum(mi * y**2 for mi, x, y in nokta); Iyy = sum(mi * (x - xcg_mm)**2 for mi, x, y in nokta)
    # yapı: alan yoğunluğu ile planform şeritleri (iki yarı)
    m_yapi = Kt["m_yapi_g"]
    y = np.linspace(0, uk.S_YARI, 400); le, te = uk.planform(P, y); c = te - le
    dm = c * np.gradient(y); dm = dm / (2 * dm.sum()) * m_yapi          # bir yarıdaki şerit kütleleri
    xm = le + 0.45 * c
    Ixx += 2 * np.sum(dm * y**2); Iyy += 2 * np.sum(dm * ((xm - xcg_mm)**2 + c**2 / 12))
    k = 1e-9                                                             # g mm² -> kg m²
    toplam = sum(mi for mi, *_ in nokta) + m_yapi
    return Ixx * k, Iyy * k, (Ixx + Iyy) * k, toplam, m * 1000 if m < 50 else m


def kanatcik_ekle(yol):
    L = open(yol).read().splitlines(); out = []
    for i, s in enumerate(L):
        out.append(s)
        if s.startswith("elevon ") and i > 0 and L[i - 1] == "CONTROL":
            p = s.split(); out += ["CONTROL", f"aileron 1.0 {p[2]} 0.0 0.0 0.0 -1.0"]
    open(yol, "w").write("\n".join(out) + "\n")


def mod_sinifla(ev):
    ev = [complex(a, b) for a, b in ev]
    gercek = sorted([e for e in ev if abs(e.imag) < 1e-6], key=lambda e: e.real)
    cift = sorted([e for e in ev if e.imag > 1e-6], key=lambda e: abs(e))
    r = {}
    if gercek:
        r["yatış sönümü τ (s)"] = -1 / gercek[0].real
        if len(gercek) > 1:
            s = gercek[-1].real
            r["spiral T2/T½ (s)"] = (np.log(2) / s) if s > 0 else -(np.log(2) / s)
            r["spiral kararlı"] = s < 0
    if cift:
        ph = cift[0]; r["fugoid ωn, ζ"] = (abs(ph), -ph.real / abs(ph))
        kalan = cift[1:]
        if len(kalan) >= 2:
            z = [(-e.real / abs(e), e) for e in kalan]
            sp = max(z, key=lambda t: t[0])[1]; dr = min(z, key=lambda t: t[0])[1]
            r["kısa periyot ωn, ζ"] = (abs(sp), -sp.real / abs(sp))
            r["dutch roll ωn, ζ"] = (abs(dr), -dr.real / abs(dr))
    return r


def calistir(ad, x, z):
    kl = os.path.join(pu.KLASOR, "is_din_" + ad.split()[0])
    pu.au.NCHORD, pu.au.SERIT_MM = ga.GA_NCHORD, ga.GA_SERIT
    P, K = ga.coz(x, z)
    d = pu.degerlendir(P, K, klasor=kl)
    son = open(os.path.join(kl, "uk.mass")).read().splitlines()[-1].split()
    m_kg, xcg = float(son[0]), float(son[1])
    Ixx, Iyy, Izz, _, _ = atalet(P, K, xcg * 1000, m_kg)
    M = open(os.path.join(kl, "uk.mass")).read().splitlines()
    M[-1] = f"{m_kg:.4f}  {xcg:.4f}  0.0  0.0  {Ixx:.5f}  {Iyy:.5f}  {Izz:.5f}"
    open(os.path.join(kl, "uk.mass"), "w").write("\n".join(M) + "\n")
    kanatcik_ekle(os.path.join(kl, "uk.avl"))
    o = uk.ozellik(pu.au.uc_duzelt(P, K)); b = 2 * uk.S_YARI / 1000
    # AVL viskoz değil: profil sürüklemesi (seyirdeki C_D − C_Di, e ≈ 0.95) başlıktaki CDp satırına; yoksa fügoid
    # sönümü (≈ 1/(√2·L/D)) yalnız indüklenmiş sürüklemeyle hesaplanır ve kararsız görünür
    if d.get("CL_seyir") and d.get("LD_seyir"):
        cdp = d["CL_seyir"] / d["LD_seyir"] - d["CL_seyir"] ** 2 / (np.pi * 0.95 * o["AR"])
        A = open(os.path.join(kl, "uk.avl")).read().splitlines(); A[5] = f"{max(cdp, 0.0):.5f}"
        open(os.path.join(kl, "uk.avl"), "w").write("\n".join(A) + "\n")
    print(f"\n== {ad}: {m_kg*1000:.0f} g, b {b*1000:.0f} mm, S {o['S_m2']:.4f}, SM {d.get('SM')}, "
          f"Ixx {Ixx:.4f} Iyy {Iyy:.4f} Izz {Izz:.4f} kg·m²")
    satir = []
    for V in HIZ:
        for f in ("ev.txt", "st.txt"):
            if os.path.exists(os.path.join(kl, f)): os.remove(os.path.join(kl, f))
        kom = ["LOAD uk.avl", "MASS uk.mass", "MSET 0", "OPER", "C1", f"V {V}", "", "d1 pm 0", "x", "st st.txt",
               "", "MODE", "N", "W", "ev.txt", "", "QUIT"]
        subprocess.run([AVL], input="\n".join(kom) + "\n", capture_output=True, text=True, cwd=kl, timeout=60)
        try:
            ev = [tuple(map(float, s.split()[1:3])) for s in open(os.path.join(kl, "ev.txt")) if s.strip() and not s.startswith("#")]
            _, ds = oku(os.path.join(kl, "st.txt"))
        except OSError:
            print(f"  V {V}: AVL çözüm yok"); continue
        r = mod_sinifla(ev)
        clp, cla = ds("Clp"), ds("Cld02")
        p = -(cla * DA) / clp * 2 * V / b if clp and cla else float("nan")      # rad/s; Cld2 1/derece
        r.update({"V": V, "CL": ds("CLtot"), "elevon": ds("elevon"), "pb/2V (10°)": -(cla * DA) / clp if clp else None,
                  "yatış hızı °/s (10°)": np.degrees(p), "Clp": clp, "Cnr": ds("Cnr"), "Cl_da/°": cla})
        satir.append(r)
        sp, dr = r.get("kısa periyot ωn, ζ", (np.nan, np.nan)), r.get("dutch roll ωn, ζ", (np.nan, np.nan))
        print(f"  V {V:4.1f}  C_L {r['CL']:.2f}  elev {r['elevon']:+5.1f}°  yatış {r['yatış hızı °/s (10°)']:5.0f}°/s "
              f"(pb/2V {r['pb/2V (10°)']:.3f})  τ_yatış {r.get('yatış sönümü τ (s)', np.nan):.3f}s  "
              f"kısa per. {sp[0]:.1f} rad/s ζ{sp[1]:.2f}  dutch {dr[0]:.1f} rad/s ζ{dr[1]:.3f}  "
              f"spiral {'kararlı' if r.get('spiral kararlı') else 'kararsız'} {r.get('spiral T2/T½ (s)', np.nan):.0f}s  "
              f"fugoid ζ{r.get('fugoid ωn, ζ', (0, np.nan))[1]:.3f}")
    return satir


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--ad", default="temel_tarama_13")
    a = ap.parse_args()
    R = gi.oku(a.ad); ref = gi.ref_degerler(R)
    V = [r for r in R if r["gecerli"] and isinstance(r.get("t_dk"), float)]
    xz = lambda r: (np.array([r[k] for k in ga._AD], float), np.array([ga.KESIKLI[i][1].index(r[ga.KESIKLI[i][0]]) for i in range(4)]))
    adaylar = {"Chupito": ga.chupito_genleri()}
    for sen, w in gi.senaryolar().items():              # her senaryonun lideri
        for r in V: r["_PI"] = gi.pi_hesap(r, ref, w)
        adaylar[f"{sen}_lideri"] = xz(max(V, key=lambda r: r["_PI"]))
    for ad, (x, z) in adaylar.items():
        calistir(ad, x, z)
