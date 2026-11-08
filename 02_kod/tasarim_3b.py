"""İP-1: parametrik uçan kanat tasarımının 3B yüzeyi ve üstten / önden / eğik görünüşleri.

Yüzey AVL modelindeki tanımın aynısıdır: her açıklık istasyonunda iki komşu kontrol profilinin karışımı, veterle
ölçeklenmiş, burulma açısıyla çeyrek veter çevresinde döndürülmüş ve dihedral yüksekliğine konmuş; uçta winglet
(NACA 0009, kök veteri kanat ucu veterine eşit, eğim ve ok açısıyla). İki yarı simetriktir.
Kullanım:
  py -3.12 tasarim_3b.py                         -> Chupito karşılığı
  py -3.12 tasarim_3b.py --ad kosu1 --senaryo sure  -> veri setinde bu senaryonun en iyisi
  py -3.12 tasarim_3b.py --ad kosu1 --satir 512    -> veri setindeki 512. satır
"""
import argparse
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import avl_ucan_kanat as au
import ucan_kanat_param as uk


def _naca00(t, n=41):
    x = 0.5 * (1 - np.cos(np.linspace(0, np.pi, n)))
    y = 5 * t * (0.2969 * np.sqrt(x) - 0.126 * x - 0.3516 * x**2 + 0.2843 * x**3 - 0.1036 * x**4)
    return x, y, -y


def kanat_yuzeyi(P, K, n_y=45, ys=None):
    """Yarım kanat yüzeyi: (X, Y, Z) ızgaraları, mm; satır = açıklık istasyonu, sütun = profil çevresi.
    ys verilirse o istasyonlar kullanılır (ör. AVL'nin uyarlamalı kesitleri)."""
    if ys is None:
        ys = np.unique(np.r_[np.linspace(0, uk.S_YARI, n_y), au.kontrol_y(P)])
    le, te = uk.planform(P, ys)
    X, Y, Z = [], [], []
    for y, l, t in zip(ys, le, te):
        a1, a2, w, teta, z = au.kesit_degeri(P, K, y)
        xp, u, al = au.karisim(a1, a2, w)
        xs = np.r_[xp[::-1], xp[1:]]; zs = np.r_[u[::-1], al[1:]]
        c = t - l
        th = np.radians(teta)                                   # burun yukarı pozitif, çeyrek veter çevresinde
        dx, dz = (xs - 0.25) * c, zs * c
        X.append(l + 0.25 * c + dx * np.cos(th) + dz * np.sin(th))
        n_ = -dx * np.sin(th) + dz * np.cos(th)               # kesit normali boyunca (kalınlık), yerel dihedralla döner
        g = np.radians(float(au.dihedral_aci(P, K, y)))
        Z.append(z + n_ * np.cos(g))
        Y.append(y - n_ * np.sin(g))
    return np.array(X), np.array(Y), np.array(Z)


def winglet_yuzeyi(P, K, n=12):
    W = K.get("winglet") or {}
    if W.get("h", 0) < au.H_YOK:
        return None
    s = uk.S_YARI
    le_s, te_s = uk.planform(P, np.array([s]))
    c0, z0 = te_s[0] - le_s[0], au.kesit_degeri(P, K, s)[4]
    eg, h = np.radians(W["egim"]), W["h"]
    xp, u, al = _naca00(0.09)
    xs = np.r_[xp[::-1], xp[1:]]; ts = np.r_[u[::-1], al[1:]]
    X, Y, Z = [], [], []
    for f in np.linspace(0, 1, n):
        c = c0 * (1 + (W["lam"] - 1) * f)
        x0 = le_s[0] + f * h * np.tan(np.radians(W["ok"]))
        yb, zb = s + f * h * np.sin(eg), z0 + f * h * np.cos(eg)
        X.append(x0 + xs * c)
        Y.append(yb + ts * c * np.cos(eg))                     # kalınlık winglet düzlemine dik
        Z.append(zb - ts * c * np.sin(eg))
    return np.array(X), np.array(Y), np.array(Z)


def kuyruk_yuzeyleri(P, K, n=10):
    """Dikey kuyruklar (simetri düzleminde): kalınlık y yönünde, NACA 00xx (gen); kök gövde konturunu izler."""
    out = []
    for ad, ((x0, y0, z0, c0), (x1, y1, z1, c1), cift) in au.ek_yuzeyler(P, K).items():
        if cift:
            continue
        xp, u, al = _naca00(int(au.kuyruk_profili(K, ad)[-2:]) / 100)
        xs = np.r_[xp[::-1], xp[1:]]; ts = np.r_[u[::-1], al[1:]]
        isaret = 1 if z1 > z0 else -1
        z_kok = isaret * au.govde_yuzeyi(P, K, x0 + xs * c0, isaret)
        X, Y, Z = [], [], []
        for f in np.linspace(0, 1, n):
            c = c0 + f * (c1 - c0)
            X.append(x0 + f * (x1 - x0) + xs * c); Y.append(ts * c)
            Z.append((1 - f) * z_kok + f * z1)
        out.append((np.array(X), np.array(Y), np.array(Z)))
    return out


def pervane_diski(P, n=24):
    """İtici pervane diski (yarı saydam çizim için): x = c0 + PERVANE_X, yarıçap PERVANE_R."""
    r = np.linspace(0, au.PERVANE_R, 2); q = np.linspace(0, 2 * np.pi, n)
    R_, Q = np.meshgrid(r, q)
    return (np.full_like(R_, P["c0"] + au.PERVANE_X), R_ * np.cos(Q), R_ * np.sin(Q), {"renk": "0.5", "alfa": 0.25})


def yuzeyler(P, K):
    """Kanat iki yarısıyla tek ızgara (soldan sağa; matplotlib bir yüzeyin içini derinliğe göre sıralar, ayrı
    yüzeyleri sıralamaz), iki winglet ve dikey kuyruklar. Winglet varsa uç kesiktir (avl_ucan_kanat.uc_duzelt)."""
    P = au.uc_duzelt(P, K)
    X, Y, Z = kanat_yuzeyi(P, K)
    parca = [(np.r_[X[::-1], X[1:]], np.r_[-Y[::-1], Y[1:]], np.r_[Z[::-1], Z[1:]])]
    w = winglet_yuzeyi(P, K)
    if w is not None:
        parca += [w, (w[0], -w[1], w[2])]
    return parca + kuyruk_yuzeyleri(P, K) + [pervane_diski(P)]


GORUNUS = {"üstten": (90, -90), "önden": (0, 90), "eğik": (35, 65)}     # burun +y yönünde
YANDAN = (0, 0)                                                            # sağ yandan, burun sağda


def ciz_eksen(ax, parcalar, gorunus, renk="#7fa7cf"):
    for p in parcalar:
        X, Y, Z = p[:3]; stil = p[3] if len(p) > 3 else {}
        # AVL/temiz çerçeve: x geriye, y sağa, z yukarı; çizimde burun yukarı ve önden bakışta pilot gözünden
        ax.plot_surface(Y, -X, Z, color=stil.get("renk", renk), linewidth=0, antialiased=True, shade=not stil,
                        alpha=stil.get("alfa", 1.0))
    tum = np.concatenate([np.c_[p[1].ravel(), -p[0].ravel(), p[2].ravel()] for p in parcalar])
    mn, mx = tum.min(0), tum.max(0)
    ax.set_box_aspect(mx - mn + 1e-6)
    ax.set_xlim(mn[0], mx[0]); ax.set_ylim(mn[1], mx[1]); ax.set_zlim(mn[2], mx[2])
    ax.view_init(*(YANDAN if gorunus == "yandan" else GORUNUS[gorunus])); ax.set_proj_type("ortho")
    ax.set_axis_off()


def ciz(tasarimlar, yol, baslik="", gorunusler=tuple(GORUNUS)):
    """tasarimlar: [(etiket, P, K, renk)]; her satır bir tasarım, sütunlar görünüşler (üstten / önden / eğik /
    yandan)."""
    n = len(tasarimlar); m = len(gorunusler)
    fig = plt.figure(figsize=(5 * m, 3.6 * n))
    for i, (et, P, K, renk) in enumerate(tasarimlar):
        parca = yuzeyler(P, K)
        for j, g in enumerate(gorunusler):
            ax = fig.add_subplot(n, m, m * i + j + 1, projection="3d")
            ciz_eksen(ax, parca, g, renk)
            ax.text2D(0.5, 0.98, g, transform=ax.transAxes, ha="center", fontsize=9, color="0.4")
            if j == 0:
                ax.text2D(0.0, 1.08, et, transform=ax.transAxes, ha="left", fontsize=9)
    fig.suptitle(baslik)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.95, bottom=0.01, wspace=0.02, hspace=0.12)
    fig.savefig(yol, dpi=110); plt.close(fig)
    return yol


def satirdan(r):
    """Veri seti satırı -> (P, K)."""
    import ga
    P = {k: float(r.get(k, uk.GEN_NOTR.get(k, 0.0))) for k in uk.ADLAR + uk.ADLAR_EK}
    K = {"profil": [r[k] for k, _ in ga.KESIKLI[:4]], "burulma": [0.0] + [float(r[f"burulma{i+1}"]) for i in range(3)],
         "dihedral": [float(r[f"dihedral{i+1}"]) for i in range(3)],
         "dihedral_fark": [float(r.get("dihedral_d2", 0.0)), float(r.get("dihedral_d3", 0.0))],
         "winglet": {k: float(r[f"w_{k}"]) for k in ga.WINGLET_ADLAR if f"w_{k}" in r},
         "kuyruk": {t: {**{k: float(r[f"{o}_{k}"]) for k in ga.KUYRUK_ADLAR},
                        "profil": r.get(f"profil_{t}_kuyruk") or "naca0009"}
                    for o, t in (("u", "ust"), ("a", "alt")) if f"{o}_h" in r}}
    return P, K


def etiket(r):
    if "w_h" in r:                                             # koşu 1: ayrı winglet
        uc = f"winglet {r['w_h']:.0f} mm"
    else:
        uc = f"uç kıvrımı {r['dihedral3']:.0f}°"
    kuy = (f", kuyruk ↑{r['u_h']:.0f}/↓{r['a_h']:.0f} mm" if "u_h" in r else "")
    f = lambda k, n: f"{r[k]:.{n}f}" if isinstance(r.get(k), float) else "–"
    return (f"S {f('S_m2', 3)} m², AR {f('AR', 2)}, Λo {r['Lo']:+.0f}°, {uc}{kuy}, "
            f"{f('kutle_g', 0)} g | {f('t_dk', 0)} dk, {f('menzil_km', 0)} km, Vs {f('Vs', 2)}, Rmin {f('Rmin', 2)}")


if __name__ == "__main__":
    import ga_izle
    import performans_uk as pu
    ap = argparse.ArgumentParser()
    ap.add_argument("--ad"); ap.add_argument("--senaryo", choices=list(pu.SENARYO)); ap.add_argument("--satir", type=int)
    a = ap.parse_args()
    ch = au.chupito_param()
    T = [("Chupito karşılığı (wingletsiz)", ch, au.KESIT_CHUPITO, "0.7")]
    if a.ad:
        R = ga_izle.oku(a.ad)
        if a.satir is not None:
            r = R[a.satir]
        else:
            V = [q for q in R if q["gecerli"]]
            r = max(V, key=lambda q: ga_izle.pi_hesap(q, ga_izle.ref_degerler(), pu.SENARYO[a.senaryo or "sure"]))
        T.append((etiket(r), *satirdan(r), "#7fa7cf"))
    yol = os.path.join(ga_izle.KLASOR, f"tasarim_3b_{a.ad or 'chupito'}.png")
    print(ciz(T, yol))
