"""Parametrik model plani: anahtar kesitler ve kilavuz egrileri (STL'den olculur, model kurulmaz).

  1. govde      : burundan kuyruga ~11 super-elips kesit |dx/a|^n + |dy/b|^n = 1 (ust/alt yarida ayri b ve n),
                  kilavuzlar: ust cizgi (yc + b_ust), alt cizgi (yc - b_alt), yan cizgiler (+/- a, yc'de)
  2. kanat      : kok + uc kesiti (tek CST profili), kilavuzlar: hucum kenari, firar kenari (ustten),
                  hucum kenari yuksekligi (onden)
  3. dengeleyici: ust -> asagidan yukari 3 kesit (NACA 00xx), kilavuz: hucum kenari (firar kenari dik);
                  alt -> R3 yuvarlak kenarli 6 mm plaka, kilavuz: dis hat egrisi
Parametreler 03_cikti/oml/plan/plan.json'a yazilir; gorseller 03_cikti/render/plan/.
"""
import json
import os

import matplotlib
import numpy as np
from scipy.interpolate import make_smoothing_spline
from scipy.optimize import least_squares

from govde_cad import GOVDE, X_SIM, en_buyuk, poligon_birlesimi
from govde_tasarim import (cekirdek_uydur, dis_kontur_z, kuyruk_borusu_olcumu, n_semasi, oval_kesit,
                           simetri_konturu, super_elips_r)
from kanat_parametre import kesit_from_param
from kanat_tasarim import on_gorunus_le, planform
from kesitler import montaj_parcasi
from montaj import KOK

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

PLAN = os.path.join(KOK, "03_cikti", "oml", "plan")
GORSEL = os.path.join(KOK, "03_cikti", "render", "plan")
Z_GOVDE = [-146.0, -115.0, -80.0, -45.0, -10.0, 45.0, 120.0, 200.0, 275.0, 325.0, 349.0]


# ---------------------------------------------------------------- 1. govde
def super_elips_uydur(P, p0, n_serbest=True, n_sabit=None):
    """P: (x, y) noktalari. Donus (a, b_ust, b_alt, yc, n_ust, n_alt, rms)."""
    x, y = P[:, 0] - X_SIM, P[:, 1]

    def acil(p):
        return (p[0], p[1], p[2], p[3], p[4], p[5]) if n_serbest else (p[0], p[1], p[2], p[3], *n_sabit)

    def artik(p):
        q = acil(p)
        th = np.arctan2(y - q[3], x)
        return np.hypot(x, y - q[3]) - super_elips_r(q, th)

    if n_serbest:
        r = least_squares(artik, list(p0) + [2.3, 2.3], bounds=([2, 2, 2, 60, 1.6, 1.6], [80, 80, 80, 180, 6, 6]))
    else:
        r = least_squares(artik, p0, bounds=([2, 2, 2, 60], [80, 80, 80, 180]))
    q = acil(r.x)
    return (*q, float(np.sqrt(np.mean(artik(r.x) ** 2))))


def govde_parametreleri(meshler):
    """Yogun olcum: kuyruk (B-rep oval kesitleri -> super-elips), on govde (STL kesitleri, kanat koku olan
    yerde kosegen sektorler), burun (tam kontur, n serbest). Donus: satirlar [z, a, bu, bl, yc, nu, nl, rms]."""
    S = []
    B = kuyruk_borusu_olcumu()
    B = B[B[:, 4] < 0.6]
    for z, cx, cy, r, _ in B:
        S.append([z, *super_elips_uydur(oval_kesit(max(cx, 0), cy, r, z)[:, :2], (cx + r, r, r, cy))])
    F = cekirdek_uydur(meshler, np.arange(42.0, 325.0, 3.0))
    for z, a, bu, bl, yc, rms in F:
        if rms < 1.0:
            S.append([z, a, bu, bl, yc, *n_semasi(z), rms])
    # burun: gövde loft'u burun ucuna kadar surer, on tarafi egik kamera duzlemiyle kesilir. Bu bolgede kesit
    # yalnizca duzlemin ustunde kalan noktalardan uydurulur (yc sabit, alt yari zaten kesilip atilir)
    zmax = max(m.bounds[1][2] for m in meshler)
    duz = burun_duzlemi(meshler)
    yc0 = float(np.median([s[4] for s in S if 300 < s[0] < 326]))
    for z in np.arange(327.0, zmax - 0.4, 2.0):
        P = dis_kontur_z(meshler, z, kapama=2.0)
        P = P[P[:, 1] > duz["y0"] + duz["egim"] * (z - duz["z0"]) + 1.5]
        x, y = P[:, 0] - X_SIM, P[:, 1]

        def artik(p):
            q = (p[0], p[1], p[1], yc0, p[2], p[2])
            th = np.arctan2(y - yc0, x)
            return np.hypot(x, y - yc0) - super_elips_r(q, th)

        r = least_squares(artik, [25, 20, 2.3], bounds=([2, 2, 1.6], [60, 60, 6]))
        S.append([z, r.x[0], r.x[1], r.x[1], yc0, r.x[2], r.x[2], float(np.sqrt(np.mean(artik(r.x) ** 2)))])
    return np.array(S), duz


def burun_duzlemi(meshler):
    """Burun on yuzu (kamera) egik duzlem: simetri duzlemindeki alt kenarin z = 336-349 arasi dogrusu."""
    alt = []
    for z in np.arange(336.0, 349.5, 1.0):
        g = poligon_birlesimi(meshler, "z", z, [0, 1])
        alt.append((z, g.bounds[1]))
    alt = np.array(alt)
    e, b = np.polyfit(alt[:, 0], alt[:, 1], 1)
    return {"z0": 340.0, "y0": float(e * 340.0 + b), "egim": float(e), "aci_deg": float(np.degrees(np.arctan(e))),
            "kenar_R": 2.0}


def kilavuz_egrileri(S, lam=(4e3, 4e3, 4e3, 4e3, 2e4, 2e4)):
    """Parametre egrileri (a, b_ust, b_alt, yc, n_ust, n_alt) z boyunca: kesitler ve kilavuzlar bunlardan."""
    w = 1.0 / (S[:, 7] + 0.1)
    return [make_smoothing_spline(S[:, 0], S[:, 1 + i], w=w, lam=l) for i, l in enumerate(lam)]


def govde_kesit_noktalari(p, z, n=200):
    th = np.linspace(0, 2 * np.pi, n)
    r = super_elips_r(p, th)
    return np.c_[X_SIM + r * np.cos(th), p[3] + r * np.sin(th), np.full(n, z)]


# ---------------------------------------------------------------- 2. kanat
def kanat_plani():
    """Kok kesiti simetri duzleminde (x = X_SIM): kanat govdenin icinden merkeze kadar uzanir, iki kanat orada
    ayni kesitte bulusur (boolean ile govde icindeki kismi yok olur). Kilavuzlar govde icinde son egimleriyle
    uzatilir (planform: hucum kenari x > 694'te dogrusal, firar kenari tek dogru; onden: LE yuksekligi sabit)."""
    with open(os.path.join(KOK, "03_cikti", "oml", "kanat_parametre.json"), encoding="utf-8") as f:
        par = json.load(f)
    le_f, te_f, te_dogru = planform(par)
    kanat_stl = [montaj_parcasi(a) for a in ("kanat_ic_sag", "kanat_uc_sag", "elevon_sag")]
    le_y = on_gorunus_le(kanat_stl, par["x_uc"])
    x_kok, x_uc = X_SIM, par["x_uc"] + 0.4
    xs = np.linspace(x_uc, x_kok, 160)
    kes = {}
    for ad, x in (("kok (merkez)", x_kok), ("uc", x_uc + 1.5)):
        uv = kesit_from_param(par["profil"], float(le_f(x)), le_y(x), float(le_f(x) - te_f(x)), par["burulma_deg"], n=80)
        kes[ad] = np.c_[np.full(len(uv), x), uv[:, 1], uv[:, 0]]
    kes["uc (sol)"] = kes["uc"] * [-1, 1, 1] + [2 * X_SIM, 0, 0]
    kil = {"hucum kenari": np.c_[xs, [le_y(x) for x in xs], le_f(xs)],
           "firar kenari": np.c_[xs, [le_y(x) for x in xs], te_f(xs)]}
    for k in list(kil):
        kil[k + " (sol)"] = kil[k] * [-1, 1, 1] + [2 * X_SIM, 0, 0]
    deger = {"x_kok": x_kok, "x_uc": x_uc, "kok_veter": float(le_f(x_kok) - te_f(x_kok)),
             "kok_le_z": float(le_f(x_kok)), "uc_veter": float(le_f(x_uc + 1.5) - te_f(x_uc + 1.5)),
             "firar_egimi": float(te_dogru[0]), "le_y_kok": le_y(x_kok), "le_y_uc": le_y(x_uc + 1.5)}
    return kes, kil, deger, kanat_stl


# ---------------------------------------------------------------- 3. dengeleyiciler
def naca00(f, t):
    return 5 * t * (0.2969 * np.sqrt(f) - 0.1260 * f - 0.3516 * f ** 2 + 0.2843 * f ** 3 - 0.1036 * f ** 4)


def ust_dengeleyici_plani(meshler, z_te=-148.53, y_ler=(178.0, 212.0, 243.0), y_merkez=120.0):
    """Kesitler asagidan yukari: govde merkez cizgisinde (y_merkez, govdenin icinde) kok kesiti + 3 olculen kesit.
    Hucum kenari kilavuzu y < 182'de olculen duz kisminin (y = 182-215) dogrusuyla merkeze iner; firar kenari dik.
    Kok kesitinin mutlak kalinligi y = 178 kesitininkiyle ayni (plaka govdeye sabit kalinlikta girer)."""
    from shapely.geometry import LineString
    P = simetri_konturu(meshler, "ust")
    tepe = P[:, 1].max()
    ray = P[(P[:, 1] > 174) & (P[:, 1] < tepe - 0.3) & (P[:, 0] > z_te + 1)]
    ray = ray[np.argsort(ray[:, 1])]
    le_spl = make_smoothing_spline(ray[:, 1], ray[:, 0], lam=2.0)
    duz = ray[(ray[:, 1] > 182) & (ray[:, 1] < 215)]
    dogru = np.polyfit(duz[:, 1], duz[:, 0], 1)

    def le_f(y):
        return float(le_spl(y)) if y >= 182.0 else float(le_spl(182.0) + dogru[0] * (y - 182.0))

    kirp = (z_te - 1, X_SIM - 30, 30, X_SIM + 30)
    f = 0.5 * (1 - np.cos(np.linspace(0, np.pi, 41)))
    stl_kes, deger = [], []
    for y in y_ler:
        y = min(y, tepe - 0.6)
        g = en_buyuk(poligon_birlesimi(meshler, "y", y, [2, 0], kirp=kirp).buffer(0.5).buffer(-0.5))
        le = le_f(y)
        c = le - z_te
        h = np.array([LineString([(le - fi * c, X_SIM - 30), (le - fi * c, X_SIM + 30)]).intersection(g).length / 2
                      for fi in f])
        t = least_squares(lambda p: naca00(f[1:-1], p[0]) * c - h[1:-1], [0.08]).x[0]
        stl_kes.append(np.asarray(g.exterior.coords))
        deger.append({"y": y, "veter": c, "t_c": float(t), "le_z": le})
    c0 = le_f(y_merkez) - z_te
    deger.insert(0, {"y": y_merkez, "veter": c0, "t_c": deger[0]["t_c"] * deger[0]["veter"] / c0,
                     "le_z": le_f(y_merkez), "not": "govde icinde kok kesiti"})
    kes = []
    for d in deger:
        z = d["le_z"] - f * d["veter"]
        hp = naca00(f, d["t_c"]) * d["veter"]
        kes.append(np.r_[np.c_[X_SIM + hp, np.full_like(f, d["y"]), z],
                         np.c_[X_SIM - hp, np.full_like(f, d["y"]), z][::-1]])
    ys = np.linspace(y_merkez, tepe - 0.6, 80)
    kil = {"hucum kenari": np.c_[np.full_like(ys, X_SIM), ys, [le_f(y) for y in ys]],
           "firar kenari": np.c_[np.full(2, X_SIM), [y_merkez, tepe], np.full(2, z_te)]}
    return kes, kil, deger, stl_kes


def alt_dengeleyici_plani(meshler, R=3.0, y_merkez=120.0):
    """Asagidan yukari 3 olculen kesit + govde merkez cizgisinde ust kesit. Dis hat kilavuzu y > 84'te (STL'de
    orasi kok fillet'i) son egimiyle merkeze uzatilir."""
    P = simetri_konturu(meshler, "alt")
    z_te_olcu = P[np.argmin(P[:, 1]), 0]
    egri = P[(P[:, 1] < 84.0) & (P[:, 0] > z_te_olcu + 0.3) & (P[:, 0] < 10)]
    egri = egri[np.argsort(egri[:, 0])]
    y_alt = P[:, 1].min()
    spl = make_smoothing_spline(np.r_[z_te_olcu, egri[:, 0]], np.r_[y_alt, egri[:, 1]], lam=5.0)
    z1 = egri[:, 0].max()
    e1, y1 = float(spl.derivative()(z1)), float(spl(z1))
    z_uc = z1 + (y_merkez - y1) / e1

    def y_f(z):
        return float(spl(z)) if z <= z1 else y1 + e1 * (z - z1)

    zs = np.linspace(z_te_olcu, z_uc, 80)
    yz = np.array([y_f(z) for z in zs])
    kil = {"dis hat": np.c_[np.full_like(zs, X_SIM), yz, zs],
           "firar kenari": np.c_[np.full(2, X_SIM), [y_alt, y_merkez], np.full(2, z_te_olcu)]}
    kes, deger = [], []
    for y in (52.0, 66.0, 80.0, y_merkez):
        z_on = float(zs[np.argmin(np.abs(yz - y))])          # bu yukseklikte dis hattin z'si
        t = np.linspace(-np.pi / 2, np.pi / 2, 30)
        on = np.c_[X_SIM + R * np.sin(t), np.full_like(t, y), z_on - R + R * np.cos(t)]
        kutu = np.array([[X_SIM + R, y, z_te_olcu], [X_SIM - R, y, z_te_olcu]])
        kes.append(np.r_[kutu[:1], on, kutu[1:], kutu[:1]])
        deger.append({"y": y, "z_on": z_on, "kalinlik": 2 * R})
    deger[-1]["not"] = "govde icinde ust kesit"
    return kes, kil, deger


def delme_noktasi(kilavuz, govde_disi):
    """Kilavuzun govde yuzeyini kestigi noktalar (govde_disi isaret degistirir)."""
    d = np.array([govde_disi(p) for p in kilavuz])
    return [tuple(float(v) for v in np.round(kilavuz[j], 1)) for j in np.where(np.diff(np.sign(d)) != 0)[0]]


# ---------------------------------------------------------------- gorseller
if __name__ == "__main__":
    os.makedirs(PLAN, exist_ok=True)
    os.makedirs(GORSEL, exist_ok=True)
    meshler = [montaj_parcasi(a) for a in GOVDE]
    S, duz = govde_parametreleri(meshler)
    E = kilavuz_egrileri(S)
    pg = [[float(e(z)) for e in E] for z in Z_GOVDE]
    govde_kes = [govde_kesit_noktalari(p, z) for p, z in zip(pg, Z_GOVDE)]
    zz = np.linspace(S[:, 0].min(), S[:, 0].max(), 300)
    Pz = np.array([[float(e(z)) for e in E] for z in zz])
    govde_kil = {"ust": np.c_[np.full_like(zz, X_SIM), Pz[:, 3] + Pz[:, 1], zz],
                 "alt": np.c_[np.full_like(zz, X_SIM), Pz[:, 3] - Pz[:, 2], zz],
                 "yan sag": np.c_[X_SIM - Pz[:, 0], Pz[:, 3], zz],
                 "yan sol": np.c_[X_SIM + Pz[:, 0], Pz[:, 3], zz]}
    k_kes, k_kil, k_deger, kanat_stl = kanat_plani()
    u_kes, u_kil, u_deger, u_stl = ust_dengeleyici_plani(meshler)
    a_kes, a_kil, a_deger = alt_dengeleyici_plani(meshler)

    def govde_disi(p):          # > 0: nokta govde (super-elips kilavuzlari) disinda
        q = [float(e(p[2])) for e in E]
        dx, dy = p[0] - X_SIM, p[1] - q[3]
        return float(np.hypot(dx, dy) - super_elips_r(q, np.arctan2(dy, dx)))

    delme = {"ust dengeleyici hucum kenari": delme_noktasi(u_kil["hucum kenari"], govde_disi),
             "ust dengeleyici firar kenari": delme_noktasi(
                 np.c_[np.full(80, X_SIM), np.linspace(120, 250, 80), np.full(80, -146.0)], govde_disi),
             "alt dengeleyici dis hat": delme_noktasi(a_kil["dis hat"], govde_disi),
             "kanat hucum kenari": delme_noktasi(k_kil["hucum kenari"], govde_disi),
             "kanat firar kenari": delme_noktasi(k_kil["firar kenari"], govde_disi)}
    print("kilavuzlarin govde yuzeyini kestigi noktalar (x, y, z):")
    for k, v in delme.items():
        print(f"  {k}: {v}")

    plan = {"govde": [dict(zip(("z", "a", "b_ust", "b_alt", "yc", "n_ust", "n_alt"), [z, *p])) for z, p in zip(Z_GOVDE, pg)],
            "burun_duzlemi": duz, "kanat": k_deger, "delme_noktalari": delme, "ust_dengeleyici": u_deger, "alt_dengeleyici": a_deger}
    with open(os.path.join(PLAN, "plan.json"), "w", encoding="utf-8") as f:
        json.dump(plan, f, indent=1, ensure_ascii=False)
    np.save(os.path.join(PLAN, "govde_olcum.npy"), S)

    # --- 3B gorunum: yari saydam STL + kesitler + kilavuzlar
    import trimesh
    from kesit_gorsel import cizgi_aktoru
    import oml_render
    from oml_render import REFERANS, aktor, ciz
    oml_render.CIKTI = GORSEL
    ref = trimesh.util.concatenate([montaj_parcasi(a) for a in REFERANS])
    golge = aktor(ref, renk=(0.85, 0.78, 0.65))
    golge.GetProperty().SetOpacity(0.25)
    akt = [golge,
           cizgi_aktoru([np.vstack([k, k[:1]]) for k in govde_kes], (0.85, 0.10, 0.10), 4),
           cizgi_aktoru(list(k_kes.values()), (0.10, 0.30, 0.90), 4),
           cizgi_aktoru(u_kes + a_kes, (0.55, 0.15, 0.75), 4),
           cizgi_aktoru(list(govde_kil.values()) + list(k_kil.values()) + list(u_kil.values()) + list(a_kil.values()),
                        (0.0, 0.0, 0.0), 2.5)]
    zq = np.array([duz["z0"] - 8, duz["z0"] + 14])
    yq = duz["y0"] + duz["egim"] * (zq - duz["z0"])
    dq = [np.array([[X_SIM - 30, yq[0], zq[0]], [X_SIM + 30, yq[0], zq[0]], [X_SIM + 30, yq[1], zq[1]],
                    [X_SIM - 30, yq[1], zq[1]], [X_SIM - 30, yq[0], zq[0]]])]
    akt.append(cizgi_aktoru(dq, (0.0, 0.6, 0.2), 4))
    baslik = "PLAN - kesitler: kirmizi govde, mavi kanat, mor dengeleyiciler | siyah: kilavuz egrileri | yesil: burun kesme duzlemi"
    for ad, (yon, yuk, odak, olcek) in {
            "genel": ((-1, 0.7, 0.8), (0, 1, 0), (742, 125, 60), 300),
            "yan": ((-1, 0, 0), (0, 1, 0), (742, 140, 100), 270),
            "ust": ((0, 1, 0), (0, 0, 1), (600, 120, 60), 330),
            "kuyruk": ((-1, 0.6, -0.9), (0, 1, 0), (742, 135, -40), 130),
            "on": ((0, 0, 1), (0, 1, 0), (600, 140, 0), 300),
            "burun": ((-1, 0.3, 0.6), (0, 1, 0), (742, 128, 320), 60)}.items():
        ciz(akt, f"plan_{ad}.png", yon, yuk, odak, olcek, boyut=(1400, 1000), baslik=baslik)

    # --- govde kesitleri: STL dis konturu (siyah) ve plan kesiti (kirmizi)
    fig, ax = plt.subplots(2, 6, figsize=(30, 10.5))
    for a, z, k, p in zip(ax.ravel(), Z_GOVDE, govde_kes, pg):
        g = poligon_birlesimi(meshler, "z", z, [0, 1])
        for h in getattr(g, "geoms", [g]):
            q = np.asarray(h.exterior.coords)
            a.plot(q[:, 0], q[:, 1], "k-", lw=0.7)
        a.plot(k[:, 0], k[:, 1], "r-", lw=1.6)
        a.set_aspect("equal")
        a.grid(lw=0.3)
        a.set_xlim(X_SIM - 60, X_SIM + 60)
        a.set_ylim(p[3] - 60, p[3] + 60)
        a.set_title(f"z={z:.0f}  a={p[0]:.1f} bu={p[1]:.1f} bl={p[2]:.1f}\nyc={p[3]:.1f} nu={p[4]:.2f} nl={p[5]:.2f}", fontsize=10)
    a = ax.ravel()[-1]
    for i, (ad, renk) in enumerate((("a", "C0"), ("b_ust", "C1"), ("b_alt", "C2"))):
        a.plot(S[:, 0], S[:, 1 + i], ".", color=renk, ms=2)
        a.plot(zz, Pz[:, i], "-", color=renk, label=ad)
    a.plot(S[:, 0], S[:, 4] - 90, ".", color="C3", ms=2)
    a.plot(zz, Pz[:, 3] - 90, "-", color="C3", label="yc - 90")
    for z in Z_GOVDE:
        a.axvline(z, color="r", lw=0.5)
    a.legend(fontsize=9)
    a.set_title("kilavuz (parametre) egrileri; nokta: olcum, cizgi: kilavuz, kirmizi: kesit yerleri", fontsize=10)
    fig.suptitle("GOVDE: siyah STL dis konturu, kirmizi plan kesiti (super-elips)", fontsize=14)
    fig.tight_layout()
    fig.savefig(os.path.join(GORSEL, "plan_govde_kesitler.png"), dpi=60)
    plt.close(fig)

    # --- kanat ve dengeleyiciler: STL kesitleri ile plan kesitleri
    from kesitler import dis_kontur
    fig, ax = plt.subplots(1, 6, figsize=(34, 6))
    for a, (ad, k) in zip(ax[:2], list(k_kes.items())[:2]):
        x = k[0, 0]
        uv = dis_kontur(kanat_stl, "x", x, kapama=1.2)
        if uv is not None:
            a.plot(uv[:, 0], uv[:, 1], "k-", lw=0.8)
        a.plot(k[:, 2], k[:, 1], "b-", lw=1.4)
        a.set_aspect("equal")
        a.grid(lw=0.3)
        a.set_title(f"kanat {ad} kesiti x={x:.1f}", fontsize=11)
    a = ax[2]
    a.plot(u_kes[0][:, 2], u_kes[0][:, 0], "m-", lw=1.4)
    a.set_aspect("equal")
    a.grid(lw=0.3)
    a.set_title(f"ust dengeleyici kok kesiti y={u_deger[0]['y']:.0f} (govde icinde): veter {u_deger[0]['veter']:.0f}",
                fontsize=11)
    for a, k, q, d in zip(ax[3:], u_kes[1:], u_stl, u_deger[1:]):
        a.plot(q[:, 0], q[:, 1], "k-", lw=0.8)
        a.plot(k[:, 2], k[:, 0], "m-", lw=1.4)
        a.set_aspect("equal")
        a.grid(lw=0.3)
        a.set_xlim(-152, d["le_z"] + 4)
        a.set_ylim(X_SIM - 12, X_SIM + 12)
        a.set_title(f"ust dengeleyici y={d['y']:.0f}: veter {d['veter']:.0f}, NACA t/c={d['t_c']:.3f}", fontsize=11)
    fig.suptitle("siyah: STL kesiti, renkli: plan kesiti", fontsize=13)
    fig.tight_layout()
    fig.savefig(os.path.join(GORSEL, "plan_kanat_dengeleyici.png"), dpi=60)
    plt.close(fig)
    print(json.dumps(plan, indent=1, ensure_ascii=False)[:2500])
