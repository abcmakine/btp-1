"""Gecis plani (v2): tasarimcinin kurgusu ile yuzeylerin nasil olusacagi (model kurulmaz, yalnizca plan + gorsel).

  1. govde (onden arkaya)   : super-elips kesitler, n sabit (2.33 ust / 2.38 alt). Olcum z >= -80'de (motor koku ve
                              fillet'lerinden uzak noktalar); arkasi -80'deki egimle dogrusal surdurulur, gövde uca
                              dogru incelip motor cemberinin icine iner.
  2. motor koku (arkadan one): z = -148.53'te R18.5 cember (STL ucu), eksen boyunca one supurulur; gövde onu tamamen
                              icine aldigi yerin biraz otesinde biter.
  3. kanat, dengeleyiciler  : kesit_plani.py'deki planlar (merkez cizgisinde biten kesitler ve kilavuzlar).
  4. birlesim + fillet      : gövde U motor koku -> gecis fillet'i; + kanat (R10, firar-bor R26); + dengeleyiciler (R16).
Cikti: 03_cikti/oml/plan/gecis_plan.json, 03_cikti/render/plan_v2/*.png
"""
import json
import os

import matplotlib
import numpy as np
from scipy.interpolate import make_smoothing_spline
from scipy.optimize import least_squares

from govde_cad import GOVDE, X_SIM, poligon_birlesimi
from govde_tasarim import dis_kontur_z, super_elips_r
from kesit_plani import (alt_dengeleyici_plani, govde_kesit_noktalari, govde_parametreleri, kanat_plani,
                         ust_dengeleyici_plani)
from kesitler import montaj_parcasi
from montaj import KOK

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

PLAN = os.path.join(KOK, "03_cikti", "oml", "plan")
GORSEL = os.path.join(KOK, "03_cikti", "render", "plan_v2")
Z_SON = -148.53
N_GOVDE = (2.33, 2.38)
MOTOR = {"yc": 117.1, "R": 18.5}
Z_OLCUM_ARKA = -80.0
Z_GOVDE = [Z_SON, -115.0, -80.0, -45.0, -10.0, 45.0, 120.0, 200.0, 275.0, 325.0, 349.0]


def arka_govde_olcumu(meshler, zs, pay=1.5):
    """Gövde super-elipsi; yalnizca kosegen sektorler (kanat/dengeleyici/kizak disi) ve motor koku cemberinin
    pay kadar disinda kalan noktalar. Donus: satirlar [z, a, bu, bl, yc, nu, nl, rms]."""
    S = []
    for z in zs:
        P = dis_kontur_z(meshler, z)
        x, y = P[:, 0] - X_SIM, P[:, 1]
        th0 = np.arctan2(y - 123, x)
        eksene = np.degrees(np.abs(((th0 + np.pi / 4) % (np.pi / 2)) - np.pi / 4))
        m = (eksene > 30) & ~((np.abs(np.abs(x) - 32) < 9) & (y < 108))
        m &= np.hypot(x, y - MOTOR["yc"]) > MOTOR["R"] + pay

        def artik(p):
            t = np.arctan2(y[m] - p[3], x[m])
            return np.hypot(x[m], y[m] - p[3]) - super_elips_r((*p, *N_GOVDE), t)

        r = least_squares(artik, [30, 25, 25, 122], bounds=([5, 5, 5, 90], [70, 70, 70, 160]))
        S.append([z, *r.x, *N_GOVDE, float(np.sqrt(np.mean(artik(r.x) ** 2)))])
    return np.array(S)


class Kilavuz:
    """Olcum araliginda yumusatma spline'i, arkasinda (z < z0) z0'daki egimle dogrusal devam."""

    def __init__(self, z, v, w, lam, z0):
        self.s = make_smoothing_spline(z, v, w=w, lam=lam)
        self.z0, self.v0, self.d0 = z0, float(self.s(z0)), float(self.s.derivative()(z0))

    def __call__(self, z):
        z = np.asarray(z, float)
        return np.where(z < self.z0, self.v0 + self.d0 * (z - self.z0), self.s(np.maximum(z, self.z0)))


def govde_kilavuzlari(S):
    w = 1.0 / (S[:, 7] + 0.1)
    lam = (4e3, 4e3, 4e3, 4e3, 2e4, 2e4)
    return [Kilavuz(S[:, 0], S[:, 1 + i], w, lam[i], Z_OLCUM_ARKA) for i in range(6)]


def govde_p(E, z):
    return [float(e(z)) for e in E]


def motor_icinde_mi(E, z, pay=2.0):
    """Motor koku cemberi gövdenin pay kadar icinde mi."""
    p = govde_p(E, z)
    t = np.linspace(0, 2 * np.pi, 120)
    x, y = (MOTOR["R"] + pay) * np.cos(t), MOTOR["yc"] + (MOTOR["R"] + pay) * np.sin(t)
    return bool(np.all(np.hypot(x, y - p[3]) < super_elips_r(p, np.arctan2(y - p[3], x))))


def cember(z, R=MOTOR["R"], yc=MOTOR["yc"], n=120):
    t = np.linspace(0, 2 * np.pi, n)
    return np.c_[X_SIM + R * np.cos(t), yc + R * np.sin(t), np.full(n, z)]


if __name__ == "__main__":
    os.makedirs(GORSEL, exist_ok=True)
    meshler = [montaj_parcasi(a) for a in GOVDE]
    S_eski, duz = govde_parametreleri(meshler)
    S_on = S_eski[S_eski[:, 0] >= 42]
    S_arka = arka_govde_olcumu(meshler, np.arange(Z_OLCUM_ARKA, 1.0, 3.0))
    S = np.vstack([S_arka, S_on])
    E = govde_kilavuzlari(S)
    pg = [govde_p(E, z) for z in Z_GOVDE]

    # motor koku: gövdenin onu tamamen icine aldigi ilk z'nin 10 mm otesine kadar
    z_tam = next(z for z in np.arange(Z_SON, 0, 1.0) if motor_icinde_mi(E, z))
    z_motor_on = float(z_tam + 10)
    print(f"motor koku gövdenin icinde kaldigi z: {z_tam:.0f} -> supurme {Z_SON} .. {z_motor_on:.0f}")
    for z, p in zip(Z_GOVDE, pg):
        print(f"  kesit z {z:7.2f}: a {p[0]:5.1f} bu {p[1]:5.1f} bl {p[2]:5.1f} yc {p[3]:6.1f}")

    k_kes, k_kil, k_deger, _ = kanat_plani()
    u_kes, u_kil, u_deger, _ = ust_dengeleyici_plani(meshler)
    a_kes, a_kil, a_deger = alt_dengeleyici_plani(meshler)

    plan = {"govde": [dict(zip(("z", "a", "b_ust", "b_alt", "yc", "n_ust", "n_alt"), [z, *p])) for z, p in zip(Z_GOVDE, pg)],
            "govde_olcum_arka_siniri": Z_OLCUM_ARKA,
            "motor_koku": {"z_arka": Z_SON, "z_on": z_motor_on, "R": MOTOR["R"], "yc": MOTOR["yc"], "x": X_SIM},
            "burun_duzlemi": duz, "kanat": k_deger, "ust_dengeleyici": u_deger, "alt_dengeleyici": a_deger,
            "fillet_sirasi": ["govde-motor koku gecisi", "kanat-govde R10 (firar-bor R26)", "dengeleyici kokleri R16"]}
    with open(os.path.join(PLAN, "gecis_plan.json"), "w", encoding="utf-8") as f:
        json.dump(plan, f, indent=1, ensure_ascii=False)

    # ---------------- 3B: yari saydam STL + kesitler + kilavuzlar
    import trimesh
    import oml_render
    from kesit_gorsel import cizgi_aktoru
    from oml_render import REFERANS, aktor, ciz
    oml_render.CIKTI = GORSEL
    ref = trimesh.util.concatenate([montaj_parcasi(a) for a in REFERANS])
    golge = aktor(ref, renk=(0.85, 0.78, 0.65))
    golge.GetProperty().SetOpacity(0.22)

    zz = np.linspace(Z_SON, S[:, 0].max(), 400)
    Pz = np.array([govde_p(E, z) for z in zz])
    govde_kil = [np.c_[np.full_like(zz, X_SIM), Pz[:, 3] + Pz[:, 1], zz],
                 np.c_[np.full_like(zz, X_SIM), Pz[:, 3] - Pz[:, 2], zz],
                 np.c_[X_SIM - Pz[:, 0], Pz[:, 3], zz], np.c_[X_SIM + Pz[:, 0], Pz[:, 3], zz]]
    govde_kes = [govde_kesit_noktalari(p, z) for p, z in zip(pg, Z_GOVDE)]
    zm = np.linspace(Z_SON, z_motor_on, 7)
    motor_kes = [cember(z) for z in zm]
    R = MOTOR["R"]
    motor_kil = [np.array([[X_SIM, MOTOR["yc"], Z_SON], [X_SIM, MOTOR["yc"], z_motor_on]])] + \
                [np.array([[X_SIM + R * np.cos(t), MOTOR["yc"] + R * np.sin(t), Z_SON],
                           [X_SIM + R * np.cos(t), MOTOR["yc"] + R * np.sin(t), z_motor_on]])
                 for t in np.radians([0, 90, 180, 270])]
    akt = [golge,
           cizgi_aktoru([np.vstack([k, k[:1]]) for k in govde_kes], (0.85, 0.10, 0.10), 4),
           cizgi_aktoru(govde_kil, (0.0, 0.0, 0.0), 2.5),
           cizgi_aktoru(motor_kes, (1.0, 0.55, 0.0), 4),
           cizgi_aktoru(motor_kil, (0.75, 0.35, 0.0), 2.5),
           cizgi_aktoru(list(k_kes.values()), (0.10, 0.30, 0.90), 3.5),
           cizgi_aktoru(list(k_kil.values()), (0.05, 0.15, 0.50), 2),
           cizgi_aktoru(u_kes + a_kes, (0.55, 0.15, 0.75), 3.5),
           cizgi_aktoru(list(u_kil.values()) + list(a_kil.values()), (0.30, 0.05, 0.40), 2)]
    baslik = ("GECIS PLANI - kirmizi: gövde kesitleri (onden arkaya), siyah: gövde kilavuzlari | turuncu: motor koku "
              "cemberi (arkadan one) | mavi: kanat | mor: dengeleyiciler")
    for ad, (yon, yuk, odak, olcek) in {
            "genel": ((-1, 0.7, 0.8), (0, 1, 0), (742, 125, 60), 300),
            "yan": ((-1, 0, 0), (0, 1, 0), (742, 140, 100), 270),
            "kuyruk_iso": ((-1, 0.6, -0.9), (0, 1, 0), (742, 130, -90), 95),
            "kuyruk_yan": ((-1, 0, 0), (0, 1, 0), (742, 125, -90), 90),
            "kuyruk_ust": ((0, 1, 0), (0, 0, -1), (742, 125, -90), 90),
            "kuyruk_alt": ((-0.8, -0.7, -0.6), (0, 1, 0), (742, 110, -90), 95)}.items():
        ciz(akt, f"{ad}.png", yon, yuk, odak, olcek, boyut=(1400, 1000), baslik=baslik)

    # ---------------- 2B: arka kesitler (STL siyah, gövde kirmizi, motor koku turuncu)
    zler = (-148.0, -140, -130, -120, -110, -100, -90, -80, -70, -60, -45, -20)
    fig, ax = plt.subplots(3, 4, figsize=(20, 15))
    for a, z in zip(ax.flat, zler):
        g = poligon_birlesimi(meshler, "z", z, [0, 1])
        for h in getattr(g, "geoms", [g]):
            q = np.asarray(h.exterior.coords)
            a.plot(q[:, 0], q[:, 1], "k-", lw=0.7)
        p = govde_p(E, z)
        k = govde_kesit_noktalari(p, z)
        a.plot(k[:, 0], k[:, 1], "r-", lw=1.8, label="gövde")
        if z <= z_motor_on:
            c = cember(z)
            a.plot(c[:, 0], c[:, 1], "-", color="darkorange", lw=1.8, label="motor koku")
        a.set_aspect("equal")
        a.grid(lw=0.3)
        a.set_xlim(X_SIM - 50, X_SIM + 50)
        a.set_ylim(118 - 45, 118 + 50)
        a.set_title(f"z = {z:.0f}" + ("  (gövde: olcum)" if z >= Z_OLCUM_ARKA else "  (gövde: egimle surdurulen)"))
    ax.flat[0].legend(loc="lower left")
    fig.suptitle("Arka kesitler: siyah STL, kirmizi gövde (önden arkaya), turuncu motor koku (arkadan one). "
                 "Aradaki bosluklari birlesim + fillet doldurur.", fontsize=13)
    fig.tight_layout()
    fig.savefig(os.path.join(GORSEL, "arka_kesitler.png"), dpi=65)
    plt.close(fig)

    # ---------------- kilavuz (parametre) egrileri
    fig, ax = plt.subplots(1, 2, figsize=(20, 6.5))
    for i, (ad, renk) in enumerate((("a (yari genislik)", "C0"), ("b_ust", "C1"), ("b_alt", "C2"))):
        ax[0].plot(S[:, 0], S[:, 1 + i], ".", color=renk, ms=3)
        ax[0].plot(zz, Pz[:, i], "-", color=renk, label=ad)
    ax[0].axhline(MOTOR["R"], color="darkorange", ls="--", label="motor koku R")
    ax[0].axvspan(Z_SON, Z_OLCUM_ARKA, color="0.9", label="egimle surdurulen bolge")
    for z in Z_GOVDE:
        ax[0].axvline(z, color="r", lw=0.5)
    ax[0].legend()
    ax[0].set_xlabel("z (mm)")
    ax[0].set_title("gövde kilavuzlari: nokta olcum, cizgi kilavuz, kirmizi dikey: kesit yerleri")
    ax[1].plot(S[:, 0], S[:, 4], ".", color="C3", ms=3)
    ax[1].plot(zz, Pz[:, 3], "-", color="C3", label="yc (merkez)")
    ax[1].plot(zz, Pz[:, 3] + Pz[:, 1], "-", color="C1", label="ust cizgi")
    ax[1].plot(zz, Pz[:, 3] - Pz[:, 2], "-", color="C2", label="alt cizgi")
    zm2 = np.array([Z_SON, z_motor_on])
    ax[1].axvspan(Z_SON, Z_OLCUM_ARKA, color="0.9", zorder=0)
    ax[1].fill_between(zm2, MOTOR["yc"] - MOTOR["R"], MOTOR["yc"] + MOTOR["R"], color="orange", alpha=0.4,
                       label="motor koku", zorder=1)
    ax[1].set_xlim(Z_SON - 5, 120)
    ax[1].legend()
    ax[1].set_xlabel("z (mm)")
    ax[1].set_title("yandan: gövde ust/alt cizgileri ve motor koku")
    fig.tight_layout()
    fig.savefig(os.path.join(GORSEL, "kilavuzlar.png"), dpi=65)
    plt.close(fig)
    print("tamam")
