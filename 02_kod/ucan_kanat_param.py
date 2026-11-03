"""İP-1: sabit açıklıkta parametrik uçan kanat planformu (tüm uçak tek kanat; ayrı gövde yok).

Yarım planform üç bölgeden kurulur (x: burundan geriye, y: açıklık, mm; yarı açıklık s sabit):
  merkez gövde  0 ≤ y ≤ yk : hücum x = xk (y/yk)^p (p > 1: küt burun), firar kökte c0'dan kırılma firarına doğrusal
  dış kanat     yk ≤ y ≤ yt: hücum ok açısı Λo ile doğrusal, firar kırılmadan uca doğrusal; veter ck -> ct = λ ck
  uç            yt ≤ y ≤ s : firar doğrusal sürer, veter ε + (1-ε)√(1-u²) oranıyla küçülür (yuvarlak uç)
Kırılmada hücum kenarı 2d genişliğinde kübik Hermite eğrisiyle teğet sürekli birleştirilir (Fusion'daki teğet tutamaklı
geçişin karşılığı). Açıklık sabit olduğundan alan, AR ve sivrilme veter parametrelerinden türer.

Chupito karşılığı: gövde üstten görünüşü ile kanat planformunun zarfı; parametreler en küçük kareler ile uydurulur.
Kullanım: py -3.12 ucan_kanat_param.py  -> 03_cikti/ucan_kanat/{chupito_param.json, parametreler.png, ornekler.png}
"""
import json
import os

import numpy as np
from scipy.optimize import least_squares
from scipy.stats import qmc

from montaj import KOK

VERI = os.path.join(KOK, "03_cikti", "temiz", "temiz_verisi.json")
KLASOR = os.path.join(KOK, "03_cikti", "ucan_kanat")
S_YARI = 395.0                                  # mm, sabit yarı açıklık (b = 790 mm)
ADLAR = ["c0", "yk", "xk", "p", "ck", "Lo", "lam", "yt_f", "eps", "d"]
ACIKLAMA = {
    "c0": "kök veteri (burundan firara), mm", "yk": "merkez gövde yarı genişliği (kırılma), mm",
    "xk": "kırılmada hücum kenarının burundan uzaklığı, mm", "p": "burun biçim üssü (>1 küt)",
    "ck": "kırılma veteri, mm", "Lo": "dış kanat hücum ok açısı, derece (+ geriye)",
    "lam": "sivrilme, uç bölgesi başı veteri / kırılma veteri", "yt_f": "uç yuvarlamasının başladığı yer (dış kanat oranı)",
    "eps": "uçta kalan veter oranı", "d": "kırılma geçişinin yarı genişliği, mm"}
# tasarım uzayı (Chupito değerini içerir); açıklık sabit (790 mm ≤ Chupito'nun 800 mm'si)
# kök ve uç veterleri geniş (kullanıcı kararı): kök veteri üstte uçağın boyu kısıtıyla (≤ 1.2 × Chupito) sınırlanır,
# λ > 1 uç bölgesinde kırılmadan geniş veter (ters sivrilme) demektir
ARALIK = {"c0": (300, 620), "yk": (40, 140), "xk": (80, 300), "p": (1.0, 4.0), "ck": (140, 420), "Lo": (-15, 35),
          "lam": (0.3, 1.2), "yt_f": (0.6, 0.9), "eps": (0.2, 0.6), "d": (3, 45)}


# dış kanatta iki dihedral geçiş noktası (A, B): yalnız önden görünüşü (dihedral) değiştirir, planforma dokunmaz.
# Yerleri dış kanadın (y_k -> y_t) oranı olarak: A'nın yeri ve A–B aralığı. Dihedral değişimleri ga.py'de.
ADLAR_EK = ["fa", "fg"]
ARALIK_EK = {"fa": (0.15, 0.6), "fg": (0.15, 0.6)}
NOTR = {"fa": 0.35, "fg": 0.30}
# eski kayıtlarda bulunmayan genlerin nötr değerleri (dihedral değişimi 0: aynı geometri)
GEN_NOTR = {**NOTR, "dihedral_d2": 0.0, "dihedral_d3": 0.0}


def ara_y(P):
    """A ve B dihedral geçiş noktalarının y'si (mm)."""
    yk = P["yk"]
    yt = yk + P["yt_f"] * (S_YARI - yk)
    fa = float(P.get("fa", NOTR["fa"]))
    fb = min(fa + float(P.get("fg", NOTR["fg"])), 0.9)
    return yk + fa * (yt - yk), yk + fb * (yt - yk)


def planform(P, y):
    c0, yk, xk, p, ck, Lo, lam, yt_f, eps, d = (P[k] for k in ADLAR)
    s = S_YARI
    yt = yk + yt_f * (s - yk)
    t = np.tan(np.radians(Lo))
    f_ic = lambda q: xk * (np.clip(q, 0, None) / yk) ** p
    f_dis = lambda q: xk + t * (q - yk)
    le = np.where(y <= yk, f_ic(y), f_dis(y))
    # kırılmada teğet sürekli geçiş (kübik Hermite)
    d = min(d, 0.9 * yk, 0.9 * (yt - yk))
    a, b = yk - d, yk + d
    m0, m1 = xk * p / yk * (a / yk) ** (p - 1), t
    g = (y > a) & (y < b)
    u = (y[g] - a) / (b - a); h = b - a
    le[g] = ((2 * u**3 - 3 * u**2 + 1) * f_ic(a) + (u**3 - 2 * u**2 + u) * h * m0
             + (-2 * u**3 + 3 * u**2) * f_dis(b) + (u**3 - u**2) * h * m1)
    # firar: kökten kırılmaya, kırılmadan uca doğrusal
    ct = lam * ck
    te_k, te_t = xk + ck, f_dis(yt) + ct
    te = np.where(y <= yk, c0 + (te_k - c0) * y / yk, te_k + (te_t - te_k) * (y - yk) / (yt - yk))
    # uç: veter yuvarlak biçimde küçülür, firar doğrusal sürer
    u = np.clip((y - yt) / (s - yt), 0, 1)
    c_lin = te - f_dis(y)
    uc = y > yt
    le[uc] = te[uc] - c_lin[uc] * (eps + (1 - eps) * np.sqrt(1 - u[uc] ** 2))
    return le, te


def ozellik(P, n=2000):
    y = np.linspace(0, S_YARI, n)
    le, te = planform(P, y)
    c = te - le
    S = 2 * np.trapezoid(c, y)
    b = 2 * S_YARI
    mac = 2 * np.trapezoid(c**2, y) / S
    return {"S_m2": S / 1e6, "AR": b**2 / S, "MAC_mm": mac, "c_min": float(c.min())}


def gecerli(P):
    y = np.linspace(0, S_YARI, 800)
    le, te = planform(P, y)
    c = te - le
    return bool(c.min() > 5 and P["ck"] <= P["c0"] and np.all(np.isfinite(le)))


def chupito_hedef():
    """Chupito'nun uçan kanat zarfı: her y'de hücum = gövde burnu ile kanat hücumunun öndeki, firar = arkadaki."""
    V = json.load(open(VERI, encoding="utf-8"))
    K = np.array(V["govde"]["kontrol"])                        # z, a (yarı genişlik), ...
    z_burun = K[:, 0].max()
    le_k = np.array(V["kanat"]["kontrol"]["le"]); le_k = le_k[np.argsort(-le_k[:, 0])]
    fd = V["parametreler"]["kanat"]["firar_dogrusu"]
    y = np.linspace(0, S_YARI, 400)
    zl_k = np.interp(-y, le_k[::-1, 0], le_k[::-1, 1])
    zt_k = fd["z0"] - fd["egim"] * y
    zl, zt = zl_k.copy(), zt_k.copy()
    for i, yi in enumerate(y):
        ic = K[K[:, 1] >= yi, 0]                               # bu y'de gövdenin içinde kalan z'ler
        if len(ic):
            zl[i] = max(zl[i], ic.max()); zt[i] = min(zt[i], ic.min())
    return y, z_burun - zl, z_burun - zt                       # x = burundan geriye


def chupito_uydur():
    y, le_h, te_h = chupito_hedef()
    P0 = {"c0": 480, "yk": 85, "xk": 235, "p": 1.8, "ck": 200, "Lo": -10, "lam": 0.75, "yt_f": 0.66, "eps": 0.27, "d": 25}
    lo = [ARALIK[k][0] for k in ADLAR]; hi = [ARALIK[k][1] for k in ADLAR]

    def art(v):
        P = dict(zip(ADLAR, v))
        le, te = planform(P, y)
        return np.r_[le - le_h, te - te_h]
    r = least_squares(art, [P0[k] for k in ADLAR], bounds=(lo, hi))
    P = dict(zip(ADLAR, map(float, r.x)))
    # sapma eğriye dik uzaklıkla: gövde kenarında zarf neredeyse dikey, x farkı yanıltıcı olur
    yy = np.linspace(0, S_YARI, 8000)
    le, te = planform(P, yy)

    def dik(h):
        M = np.c_[yy, h]
        return np.array([np.min(np.hypot(*(M - q).T)) for q in np.c_[y, h_]])
    h_ = le_h; d_le = dik(le)
    h_ = te_h; d_te = dik(te)
    return P, {"le_max_mm": float(d_le.max()), "le_rms_mm": float(np.sqrt(np.mean(d_le**2))),
               "le_p95_mm": float(np.percentile(d_le, 95)), "te_max_mm": float(d_te.max())}, (y, le_h, te_h)


def ornekle(n, tohum=1):
    """Latin hiperküp: tasarım uzayından n geçerli planform."""
    o = qmc.LatinHypercube(d=len(ADLAR), seed=tohum)
    lo = np.array([ARALIK[k][0] for k in ADLAR]); hi = np.array([ARALIK[k][1] for k in ADLAR])
    sec = []
    while len(sec) < n:
        for v in qmc.scale(o.random(4 * n), lo, hi):
            P = dict(zip(ADLAR, map(float, v)))
            if gecerli(P):
                sec.append(P)
            if len(sec) == n:
                break
    return sec


def ciz(P_ch, hedef, ornekler):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    y = np.linspace(0, S_YARI, 600)
    tam = lambda le, te: (np.r_[-y[::-1], y], np.r_[le[::-1], le], np.r_[te[::-1], te])
    # 1) parametre tanımları + Chupito uydurması
    fig, ax = plt.subplots(figsize=(11, 6.5))
    yh, leh, teh = hedef
    ax.plot(yh, leh, color="0.6", lw=5, alpha=0.5, label="Chupito (gövde + kanat zarfı)")
    ax.plot(yh, teh, color="0.6", lw=5, alpha=0.5)
    le, te = planform(P_ch, y)
    ax.plot(y, le, "C0", lw=1.8, label="parametrik model"); ax.plot(y, te, "C0", lw=1.8)
    c0, yk, xk, ck = P_ch["c0"], P_ch["yk"], P_ch["xk"], P_ch["ck"]
    yt = yk + P_ch["yt_f"] * (S_YARI - yk)
    for q, et in ((yk, "yk (kırılma)"), (yt, "yt (uç başı)"), (S_YARI, "s = b/2 (sabit)")):
        ax.axvline(q, color="0.5", ls=":", lw=1); ax.text(q + 3, -25, et, fontsize=8, color="0.3")
    ax.annotate("", (0, 0), (0, c0), arrowprops=dict(arrowstyle="<->", color="C3"))
    ax.text(5, c0 / 2, "c0", color="C3")
    ax.annotate("", (yk, xk), (yk, xk + ck), arrowprops=dict(arrowstyle="<->", color="C3"))
    ax.text(yk + 4, xk + ck / 2, "ck", color="C3")
    ax.annotate("", (yk, 0), (yk, xk), arrowprops=dict(arrowstyle="<->", color="C2"))
    ax.text(yk + 4, xk / 2, "xk", color="C2")
    lt, tt = planform(P_ch, np.array([yt]))
    ax.annotate("", (yt, lt[0]), (yt, tt[0]), arrowprops=dict(arrowstyle="<->", color="C3"))
    ax.text(yt + 4, (lt[0] + tt[0]) / 2, "ct = λ·ck", color="C3")
    ax.text((yk + yt) / 2, xk - 25, f"Λo = {P_ch['Lo']:.1f}°", color="C2")
    ax.text(20, xk * 0.35, f"burun x = xk (y/yk)^p\np = {P_ch['p']:.2f}", fontsize=8, color="C2")
    ax.invert_yaxis(); ax.set_aspect("equal"); ax.grid(alpha=0.25)
    ax.set_xlabel("y, açıklık (mm)"); ax.set_ylabel("x, burundan geriye (mm)")
    ax.set_title("Parametrik uçan kanat planformu ve Chupito karşılığı (yarım)")
    ax.legend(loc="lower left", fontsize=9)
    fig.tight_layout(); fig.savefig(os.path.join(KLASOR, "parametreler.png"), dpi=150)
    # 2) aynı açıklıkta örnek geometriler
    n = len(ornekler) + 1
    fig, axs = plt.subplots(2, (n + 1) // 2, figsize=(14, 7.5))
    x_max = max(planform(P, y)[1].max() for P in [P_ch] + list(ornekler)) + 20
    for a, (P, et) in zip(axs.flat, [(P_ch, "Chupito (temel)")] + [(q, f"örnek {i+1}") for i, q in enumerate(ornekler)]):
        le, te = planform(P, y)
        Y, L, T = tam(le, te)
        a.fill_between(Y, L, T, color="C0" if et.startswith("Ch") else "C1", alpha=0.35, lw=0)
        a.plot(Y, L, "k", lw=0.8); a.plot(Y, T, "k", lw=0.8)
        o = ozellik(P)
        a.set_title(f"{et}\nS = {o['S_m2']:.3f} m², AR = {o['AR']:.2f}, Λo = {P['Lo']:.0f}°", fontsize=9)
        a.set_aspect("equal"); a.invert_yaxis(); a.set_xlim(-410, 410); a.set_ylim(x_max, -30); a.axis("off")
    for a in list(axs.flat)[n:]:
        a.axis("off")
    fig.suptitle("Aynı açıklık (b = 790 mm), farklı planformlar: Latin hiperküp örnekleri")
    fig.tight_layout(); fig.savefig(os.path.join(KLASOR, "ornekler.png"), dpi=150)


if __name__ == "__main__":
    os.makedirs(KLASOR, exist_ok=True)
    P, hata, hedef = chupito_uydur()
    o = ozellik(P)
    json.dump({"parametreler": P, "aciklama": ACIKLAMA, "aralik": ARALIK, "uydurma_hatasi": hata, "ozellik": o},
              open(os.path.join(KLASOR, "chupito_param.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(json.dumps({k: round(v, 2) for k, v in P.items()}), hata, o)
    orn = ornekle(5, tohum=7)
    ciz(P, hedef, orn)
    for q in orn:
        print({k: round(v, 1) for k, v in q.items()}, {k: round(v, 3) for k, v in ozellik(q).items()})
