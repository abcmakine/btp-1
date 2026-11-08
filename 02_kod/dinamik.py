"""Dinamik kararlılık: bileşen ataletleri ve AVL kararlılık türevlerinden yanal modlar (dutch roll, yatış, spiral).

GA için hafif: değerlendirmede AVL'nin zaten yazdığı st_<i>.txt dosyalarındaki türevlerden 4×4 yanal sistem
(β, p, r, φ; kararlılık eksenleri, düz uçuş, Ixz ≈ 0) kurulur; ayrı bir AVL MODE oturumu gerekmez.
Doğrulama: dinamik_analiz.py'deki AVL MODE özdeğerleriyle (evrim_notlari "dinamik kısıt").

dr_kisit(d, P, K, klasor): değerlendirmenin klasöründen her trim noktasının (C_L) dutch roll ωn, ζ'sı; işletme hız
aralığında (V_ALT ile seyir hızı arası) en kötü ζ.
"""
import os

import numpy as np

import kutle
import performans_uk as pu
import ucan_kanat_param as uk
from avl_calistir import oku

RHO, G = 1.225, 9.81
V_ALT = 13.0          # m/s: dinamik kısıtın bakıldığı en düşük hız (yavaş uçuş / yaklaşma)


def atalet(P, K, xcg_mm):
    """Bileşen noktaları + planform boyunca dağılmış yapı -> (Ixx, Iyy, Izz) kg m², CG etrafında."""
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
    y = np.linspace(0, uk.S_YARI, 400); le, te = uk.planform(P, y); c = te - le
    dm = c * np.gradient(y); dm = dm / (2 * dm.sum()) * Kt["m_yapi_g"]
    xm = le + 0.45 * c
    Ixx += 2 * np.sum(dm * y**2); Iyy += 2 * np.sum(dm * ((xm - xcg_mm)**2 + c**2 / 12))
    k = 1e-9                                                             # g mm² -> kg m²
    return Ixx * k, Iyy * k, (Ixx + Iyy) * k


def yanal_ozdeger(ds, m, Ixx, Izz, V, S, b):
    """Kararlılık türevleri (oku()'nun ds'i) -> yanal sistem özdeğerleri (β, p, r, φ)."""
    q = 0.5 * RHO * V**2
    t = {k: ds(k) for k in ("CYb", "Clb", "Cnb", "CYp", "Clp", "Cnp", "CYr", "Clr", "Cnr")}
    if any(v is None for v in t.values()):
        return None
    # gövde eksenindeki atalet (Ixz = 0) kararlılık eksenlerine: hücum açısı α ile döndürülür (Ixz_s ≠ 0)
    a = np.radians(ds("Alpha") or 0.0); ca, sa = np.cos(a), np.sin(a)
    Ix, Iz, Ixz = Ixx * ca**2 + Izz * sa**2, Izz * ca**2 + Ixx * sa**2, (Ixx - Izz) * sa * ca
    Yb, Yp, Yr = q * S * t["CYb"] / m, q * S * b * t["CYp"] / (2 * V * m), q * S * b * t["CYr"] / (2 * V * m)
    Lm = q * S * b * np.array([t["Clb"], b * t["Clp"] / (2 * V), b * t["Clr"] / (2 * V)])   # L / (β, p, r)
    Nm = q * S * b * np.array([t["Cnb"], b * t["Cnp"] / (2 * V), b * t["Cnr"] / (2 * V)])
    LN = np.linalg.solve(np.array([[Ix, -Ixz], [-Ixz, Iz]]), np.vstack([Lm, Nm]))        # (ṗ, ṙ) satırları
    A = np.array([[Yb / V, Yp / V, Yr / V - 1.0, G / V],
                  [*LN[0], 0.0],
                  [*LN[1], 0.0],
                  [0.0, 1.0, 0.0, 0.0]])
    return np.linalg.eigvals(A)


def dutch_roll(ev):
    """Yanal özdeğerlerden dutch roll (tek karmaşık çift) ωn, ζ; yoksa (aşırı sönümlü) ζ = 1."""
    c = [e for e in ev if e.imag > 1e-6]
    if not c:
        return np.nan, 1.0
    e = max(c, key=lambda e: e.imag)
    return float(abs(e)), float(-e.real / abs(e))


def dr_kisit(d, P, K, klasor, ad="uk"):
    """Değerlendirme klasöründeki trim noktalarından dutch roll ζ: V_ALT ile seyir hızı arasındaki en kötü değer.
    Dönüş: {"zeta_dr", "wn_dr", "V_dr"} ya da None."""
    try:
        son = open(os.path.join(klasor, ad + ".mass")).read().splitlines()[-1].split()
        m, xcg = float(son[0]), float(son[1])
    except (OSError, ValueError, IndexError):
        return None
    Ixx, _, Izz = atalet(P, K, xcg * 1000)
    S, b = d["S_m2"], 2 * uk.S_YARI / 1000
    W = d["kutle_g"] / 1000 * G
    V_seyir = d.get("V_seyir") or 16.0
    noktalar = []
    i = 0
    while os.path.exists(os.path.join(klasor, f"st_{i}.txt")):
        try:
            _, ds = oku(os.path.join(klasor, f"st_{i}.txt"))
            CL = ds("CLtot")
            if CL and CL > 0:
                V = float(np.sqrt(2 * W / (RHO * S * CL)))
                ev = yanal_ozdeger(ds, m, Ixx, Izz, V, S, b)
                if ev is not None:
                    wn, z = dutch_roll(ev)
                    noktalar.append((V, wn, z))
        except (OSError, ValueError):
            pass
        i += 1
    if not noktalar:
        return None
    aralik = [p for p in noktalar if V_ALT - 0.5 <= p[0] <= max(V_seyir, V_ALT) + 0.5]
    if not aralik:                                       # aralıkta trim noktası yoksa V_ALT'a en yakın nokta
        aralik = [min(noktalar, key=lambda p: abs(p[0] - V_ALT))]
    V, wn, z = min(aralik, key=lambda p: p[2])
    return {"zeta_dr": z, "wn_dr": wn, "V_dr": V}
