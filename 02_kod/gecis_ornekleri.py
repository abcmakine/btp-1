"""Ön izleme: dış kanata iki ek geçiş noktası (A, B) eklenirse ne tür geometriler çıkabilir?

Model değiştirilmeden, mevcut merkez gövde (ucan_kanat_param.planform, y ≤ y_k) korunur; dış kanat kırılma (y_k),
A, B ve uç bölgesi başı (y_t) arasında üç panele bölünür. Her panelin kendi hücum ok açısı (Λ) ve dihedralı (Γ),
her istasyonun kendi veteri (c) vardır; uç bölgesi (y_t → s) yuvarlak uç ve uç kıvrımıyla mevcut modeldeki gibidir.
Görünüş için kalınlık yaklaşık (merkezde %18, dış kanatta %10 simetrik).

Kullanım: py -3.12 gecis_ornekleri.py  -> 03_cikti/ucan_kanat/gecis_ornekleri.png
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import avl_ucan_kanat as au
import ucan_kanat_param as uk

CIKTI = os.path.join(uk.KLASOR, "gecis_ornekleri.png")
YUMUSAK = 12.0                                   # mm: dihedral geçişleri bu genişlikte yumuşatılır (köşe yok)


def geometri(G, n=500):
    """G: merkez gövde (Chupito), fa/fb (A, B'nin dış kanattaki yeri), L (3 panel ok açısı), C (y_k, A, B, y_t
    veterleri), D (merkez + 3 panel dihedralı), Dt (uç kıvrımı). -> y, le, te, z (yarım kanat, mm)."""
    P = au.chupito_param()
    yk, yt, s = P["yk"], au.kontrol_y(P)[2], uk.S_YARI
    ya, yb = yk + G["fa"] * (yt - yk), yk + G["fb"] * (yt - yk)
    Y = np.array([yk, ya, yb, yt])
    y = np.linspace(0, s, n)
    le_m, te_m = uk.planform(P, y)
    le = le_m.copy(); te = te_m.copy()
    # dış kanat: hücum kenarı panel panel ok açısıyla, veter istasyonlar arasında doğrusal
    LE = [le_m[np.searchsorted(y, yk)]]
    for j in range(3):
        LE.append(LE[-1] + np.tan(np.radians(G["L"][j])) * (Y[j + 1] - Y[j]))
    dis = y > yk
    le[dis] = np.interp(y[dis], Y, LE, right=np.nan)
    c = np.interp(y, Y, G["C"])
    te[dis] = le[dis] + c[dis]
    ic = y <= yk                                     # merkez firarı kökten kırılmadaki yeni firara doğrusal
    te[ic] = P["c0"] + (LE[0] + G["C"][0] - P["c0"]) * y[ic] / yk
    # uç bölgesi: son panelin ok açısı sürer, veter yuvarlak biçimde küçülür (ε = 0.25)
    uc = y > yt
    u = (y[uc] - yt) / (s - yt)
    le_lin = LE[-1] + np.tan(np.radians(G["L"][2])) * (y[uc] - yt)
    te[uc] = le_lin + G["C"][-1]
    le[uc] = te[uc] - G["C"][-1] * (0.25 + 0.75 * np.sqrt(1 - u**2))
    # dihedral: merkez, 3 panel, uç kıvrımı (uç bölgesinin ilk yarısında rampa); geçişler yumuşatılır
    sinir = np.array([yk, ya, yb, yt])
    aci = np.full_like(y, G["D"][0])
    for j, y0 in enumerate(sinir[:3]):
        aci += (G["D"][j + 1] - G["D"][j]) * 0.5 * (1 + np.tanh((y - y0) / (YUMUSAK / 2)))
    r = np.clip((y - yt) / (0.5 * (s - yt)), 0, 1)
    aci += (G["Dt"] - G["D"][3]) * r
    z = np.r_[0, np.cumsum(np.tan(np.radians(0.5 * (aci[1:] + aci[:-1]))) * np.diff(y))]
    return y, le, te, z, (ya, yb, yt)


def yuzey(y, le, te, z, m=30):
    """Üst ve alt yüzey (tam kanat, aynalı)."""
    xs = 0.5 * (1 - np.cos(np.linspace(0, np.pi, m)))
    t = np.where(y < au.chupito_param()["yk"] * 1.5, 0.18, 0.10)
    kal = 5 * (0.2969 * np.sqrt(xs) - 0.126 * xs - 0.3516 * xs**2 + 0.2843 * xs**3 - 0.1015 * xs**4)
    c = te - le
    X = le[:, None] + c[:, None] * xs[None, :]
    Zu = z[:, None] + (t * c)[:, None] * kal[None, :]
    Zl = z[:, None] - (t * c)[:, None] * kal[None, :]
    Yy = np.repeat(y[:, None], m, 1)
    return [(np.r_[-Yy[::-1], Yy], np.r_[X[::-1], X], np.r_[Zs[::-1], Zs]) for Zs in (Zu, Zl)]


ORNEKLER = [
    ("1. Mevcut model karşılığı (A, B pasif)",
     dict(fa=0.35, fb=0.65, L=[-8.7, -8.7, -8.7], C=[215, 190, 165, 144], D=[0, 0, 0, 0], Dt=3)),
    ("2. Martı kanat: iç panel yukarı, dış paneller düz",
     dict(fa=0.35, fb=0.60, L=[-5, -5, -5], C=[215, 195, 170, 144], D=[0, 16, 1, -2], Dt=30)),
    ("3. Ters martı: iç panel aşağı, dış yukarı",
     dict(fa=0.35, fb=0.60, L=[-5, -5, -5], C=[215, 195, 170, 144], D=[0, -8, 6, 10], Dt=45)),
    ("4. Kırık ok (cranked): ok açısı dışa doğru değişir",
     dict(fa=0.30, fb=0.65, L=[5, 28, 15], C=[260, 220, 160, 130], D=[0, 2, 2, 2], Dt=20)),
    ("5. Kuş kanadı: iç ileri ok + martı, dış geri ok",
     dict(fa=0.35, fb=0.65, L=[-12, 30, 20], C=[240, 230, 170, 120], D=[0, 12, 0, -3], Dt=15)),
    ("6. Çift sivrilme: geniş iç kanat, ince dış kanat",
     dict(fa=0.40, fb=0.60, L=[0, 25, 15], C=[300, 290, 150, 120], D=[0, 2, 4, 6], Dt=50)),
    ("7. Dalgalı (sınırsız bırakılırsa): ok ve dihedral her panelde yön değiştirir",
     dict(fa=0.30, fb=0.60, L=[10, -5, 20], C=[230, 200, 210, 140], D=[0, 8, -4, 12], Dt=25)),
]


def ciz():
    os.makedirs(uk.KLASOR, exist_ok=True)
    n = len(ORNEKLER)
    fig = plt.figure(figsize=(18, 3.4 * n))
    for i, (baslik, G) in enumerate(ORNEKLER):
        y, le, te, z, (ya, yb, yt) = geometri(G)
        boy = np.nanmax(te) - np.nanmin(le)
        # üstten
        a = fig.add_subplot(n, 3, 3 * i + 1)
        for sg in (1, -1):
            a.fill(np.r_[sg * y, sg * y[::-1]], -np.r_[le, te[::-1]], color="#2f6fb0", alpha=0.35, lw=0)
            a.plot(sg * y, -le, "#2f6fb0", lw=1); a.plot(sg * y, -te, "#2f6fb0", lw=1)
            for yy, et in ((au.chupito_param()["yk"], "k"), (ya, "A"), (yb, "B"), (yt, "t")):
                j = np.searchsorted(y, yy)
                a.plot([sg * yy] * 2, [-le[j], -te[j]], color="C3" if et in "AB" else "0.5", lw=1.2 if et in "AB" else 0.8,
                       ls="-" if et in "AB" else "--")
                if sg == 1:
                    a.text(yy, -le[j] + 12, et, ha="center", fontsize=8, color="C3" if et in "AB" else "0.4")
        a.set_aspect("equal"); a.set_xlim(-420, 420); a.set_ylim(-640, 40); a.axis("off")
        a.set_title(f"{baslik}\nüstten (boy {boy:.0f} mm, sınır 608)", fontsize=9, loc="left")
        # önden
        a = fig.add_subplot(n, 3, 3 * i + 2)
        c = te - le
        t = np.where(y < au.chupito_param()["yk"] * 1.5, 0.18, 0.10)
        for sg in (1, -1):
            a.fill_between(sg * y, z - 0.6 * t * c, z + 0.6 * t * c, color="#2f6fb0", alpha=0.45, lw=0)
            a.plot(sg * y, z, "#2f6fb0", lw=1)
            for yy in (ya, yb):
                j = np.searchsorted(y, yy)
                a.plot(sg * yy, z[j], "o", color="C3", ms=4)
        a.axhline(0, color="0.8", lw=0.6)
        a.set_aspect("equal"); a.set_xlim(-420, 420); a.set_ylim(-80, 160); a.axis("off")
        a.set_title(f"önden   Γ: merkez {G['D'][0]}°, panel {G['D'][1]}° / {G['D'][2]}° / {G['D'][3]}°, uç {G['Dt']}°\n"
                    f"Λ: {G['L'][0]}° / {G['L'][1]}° / {G['L'][2]}°   veter k/A/B/t: "
                    + "/".join(str(v) for v in G["C"]) + " mm", fontsize=8, loc="left")
        # eğik 3B
        a = fig.add_subplot(n, 3, 3 * i + 3, projection="3d")
        for Yy, X, Z in yuzey(y, le, te, z):
            a.plot_surface(Yy, -X, Z, color="#2f6fb0", alpha=0.8, lw=0, rstride=6, cstride=3, shade=True)
        a.view_init(elev=24, azim=-60)
        a.set_xlim(-410, 410); a.set_ylim(-560, 0); a.set_zlim(-60, 160)
        a.set_box_aspect((820, 560, 220), zoom=1.25)
        a.axis("off")
    fig.subplots_adjust(left=0.01, right=0.99, top=0.98, bottom=0.01, hspace=0.35, wspace=0.02)
    fig.savefig(CIKTI, dpi=110)
    return CIKTI


if __name__ == "__main__":
    print(ciz())
