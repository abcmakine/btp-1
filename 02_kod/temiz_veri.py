"""Temiz parametrik model (TBS Chupito referansli) icin geometri verisi: temiz_parametre.json -> 03_cikti/temiz/temiz_verisi.json.
Fusion'da kurulum: fusion/temiz_kur.py (yeni belge).

Cerceve, mm: x aciklik (0 simetri, sag kanat -x), y yukari (0 motor ekseni), z burun yonu (0 dengeleyici firar kenari /
govde ucu duzlemi).
  kanat   : MH 60 (UIUC), planform Chupito ust gorunusunden: hucum ve firar kenari dogru (x_uc .. x_kok arasi panel),
            uc paneli x_kapak .. x_uc (hucum kenari Chupito uc egrisi), uc kapagi x_kapak'tan uca (dis hat Chupito'dan), kok gecisi x_kok'tan merkez profiline (gorunen kok fillet'i
            Chupito'dan, govde icinde teget devam, merkezde egim 0)
  govde   : Peregrine super-elips anahtar kesitleri k olcegiyle; kuyruk ucu motor yuvasi cemberi; yan profil yumusatilir
  kuyruk  : ust dengeleyici S9027, hucum kenari Chupito yan siluetinden, firar kenari z = 0'da dik; alt dengeleyici plaka
"""
import json
import os

import numpy as np
from scipy.interpolate import CubicSpline, make_smoothing_spline

from fusion_veri import govde_yumusat, secici
from govde_tasarim import super_elips_r
from montaj import KOK

PAR = os.path.join(KOK, "02_kod", "temiz_parametre.json")
CIKTI = os.path.join(KOK, "03_cikti", "temiz", "temiz_verisi.json")
VT = os.path.join(KOK, "coord_seligFmt")
Y_PER, Z_PER = 117.1, -148.53          # Peregrine cercevesinde motor ekseni yuksekligi ve firar duzlemi


def yuvarla(a):
    return np.round(np.asarray(a, float), 4).tolist()


def profil_oku(ad):
    """Selig formatli profil: (x, y) firar ust -> hucum -> firar alt, hucum (0, 0), veter 1."""
    with open(os.path.join(VT, ad + ".dat"), encoding="latin-1") as f:
        P = np.array([[float(v) for v in s.split()[:2]] for s in f.read().splitlines()[1:] if len(s.split()) >= 2])
    i = int(np.argmin(P[:, 0]))
    P = P - P[i]
    P /= np.ptp(P[:, 0])
    _, ix = np.unique(np.round(P, 7), axis=0, return_index=True)       # tekrarlanan noktalar
    P = P[np.sort(ix)]
    return P, int(np.argmin(P[:, 0]))


def kesit_3b(P, x, y0, z_le, c, i_le=None, t_te=0.0):
    """Aciklik istasyonu x'te (dik duzlem) profil: hucum (x, y0, z_le), veter c, burun +z. t_te > 0: firar kenarina
    dogru dogrusal artan kalinlik payi (mm; sivri firar uc kapaginda loft'u bozuyor, baski icin de gercekci)."""
    y = P[:, 1] * c
    if t_te and i_le is not None:
        isaret = np.where(np.arange(len(P)) <= i_le, 1.0, -1.0)
        y = y + isaret * P[:, 0] * t_te / 2
    return np.c_[np.full(len(P), x), y0 + y, z_le - P[:, 0] * c]


def kanat_iki_cizgi(K):
    """En sade kanat (kullanicinin 'ucak' tasarimi gibi): merkez (x = 0) ve uc (x_uc) kesiti, hucum ve firar kenari duz
    cizgi (Chupito paneli dogrusal konikli: iki kesitli loft profili veterle orantili tasir). Profil eskizde firar
    tarafindan firar_kesim veter oraninda dik cizgiyle kesilir (kut firar); firar dogrusu kesim cizgisidir. Govde icinden
    gecer; kok fillet'i ve winglet sonra."""
    P, i_le = profil_oku(K["profil"])
    fk = K["firar_kesim"]

    def kes_yuzey(Q):                    # Q: hucumdan firara (x artan); x <= fk kismi + fk'da enterpolasyon
        Q = Q[np.argsort(Q[:, 0])]
        y_fk = float(np.interp(fk, Q[:, 0], Q[:, 1]))
        return np.vstack([Q[Q[:, 0] < fk - 1e-4], [fk, y_fk]])

    ust = kes_yuzey(P[:i_le + 1][::-1])[::-1]          # firar ust (kesim) -> hucum
    alt = kes_yuzey(P[i_le:])                           # hucum -> firar alt (kesim)
    Pk = np.vstack([ust, alt[1:]])
    hd, fd = K["hucum_dogrusu"], K["firar_dogrusu"]
    y0 = K["y"]

    HE = K.get("hucum_egri")              # hucum kenari kokte egri (Chupito kok gecisi): x_bas'tan merkeze kubik Hermite,
                                          # x_bas'ta dogruya teget, merkezde (x = 0) egim sifir, merkez tam veteri c_kok

    def le_z(x):
        z = hd["z0"] + hd["egim"] * x
        if HE and x > HE["x_bas"]:
            xb = HE["x_bas"]
            z0, z1 = hd["z0"] + hd["egim"] * xb, fd["z0"] + HE["c_kok"] * fk
            L, u = -xb, (x - xb) / -xb
            z = ((2 * u ** 3 - 3 * u ** 2 + 1) * z0 + (u ** 3 - 2 * u ** 2 + u) * hd["egim"] * L
                 + (-2 * u ** 3 + 3 * u ** 2) * z1)
        return z

    def kes(x):
        le, te = le_z(x), fd["z0"] + fd["egim"] * x
        c = (le - te) / fk                              # tam profil veteri (kesim firar dogrusunda)
        return kesit_3b(Pk, x, y0, le, c)

    def kes_egik(x_p):
        """Uc supurmesi varken uc profili firar dogrusuna dik (acili) duzlemde: duzlem firar noktasi x_p'den gecer;
        her profil noktasi (xi, eta) icin duz panelin o xi'deki noktasi duzleme oturtulur (supurme kesitleriyle ayni
        duzlem: loft ile supurme ayni kesitten teget devam eder)."""
        a, zp = -fd["egim"], fd["z0"] + fd["egim"] * x_p
        L0, L1, T0, T1 = hd["z0"], hd["egim"], fd["z0"], fd["egim"]
        A = L0 - Pk[:, 0] * (L0 - T0) / fk
        B = L1 - Pk[:, 0] * (L1 - T1) / fk
        x = (x_p + a * (A - zp)) / (1 - a * B)
        c = ((L0 - T0) + (L1 - T1) * x) / fk
        return np.c_[x, y0 + Pk[:, 1] * c, A + B * x]

    x_uc = K["x_uc"]
    xs = [x_uc, HE["x_bas"], 0.0] if HE else [x_uc, 0.0]   # egri hucumda ara kesit x_bas: dis panel dogrusal kalir
    ks = [kes(x) for x in xs]
    egik = bool(K.get("uc_supurme"))
    if egik:
        ks[0] = kes_egik(x_uc)
    x_le0 = float(ks[0][len(ust) - 1][0])
    orta = lambda q: 0.5 * (q[0] + q[-1])
    if HE:
        xr = np.r_[np.linspace(x_le0, HE["x_bas"], 6), np.linspace(HE["x_bas"], 0.0, 9)[1:]]
        hucum = [[float(x), float(ks[0][len(ust) - 1][1]), le_z(x)] for x in xr]
    else:
        hucum = [ks[0][len(ust) - 1], ks[-1][len(ust) - 1]]
    return {"kurgu": "iki_cizgi", "profil": K["profil"], "x": [float(x) for x in xs], "uc_egik": egik,
            "kesitler": [yuvarla(k) for k in ks],
            "referans": {"hucum": yuvarla(hucum), "firar": yuvarla([orta(k) for k in ks])},
            "firar_kalinligi_mm": [float(np.ptp(ks[-1][[0, -1], 1])), float(np.ptp(ks[0][[0, -1], 1]))],
            "uc": kanat_uc_supurme(K, ks[0], len(ust) - 1) if K.get("uc_supurme") else None,
            "kontrol": {"le": [[float(x), le_z(x)] for x in np.arange(x_uc, 1, 10.0)],
                        "te": [[float(x), fd["z0"] + fd["egim"] * x] for x in np.arange(x_uc, 1, 10.0)]}}


def kanat_uc_supurme(K, k_uc, i_le, n=16):
    """Kanat ucu (kullanici: acili duzleme supurme): x_uc profili firar dogrusu boyunca (yol, firar ortasi) supurulur,
    kilavuz hucum kenari = kanat hucum dogrusu - G2 polinom (Chupito uc planformuna uydurulmus); profil olcegi yol-kilavuz uzakligiyla (veter ve kalinlik birlikte). Fusion kesitleri yola dik (firar
    dogrusuna dik, ~24 derece acili) duzlemlere koyar: yol, son acili duzlem hucum kilavuzunun ucundan (x_ray_son) gececek
    kadar uzatilir (uc yuzu kucuk kalir). x_kalkis'tan sonra yol ve kilavuz kesit kesit birlikte kalkis mm yukari kivrilir
    (Peregrine ucu gibi)."""
    U, hd, fd = K["uc_supurme"], K["hucum_dogrusu"], K["firar_dogrusu"]
    C = np.loadtxt(os.path.join(KOK, "01_referans", "chupito_ust_planform.csv"), delimiter=",")
    x0, xs = K["x_uc"], U["x_ray_son"]
    x_le0 = float(k_uc[i_le][0])                               # acili uc profilinin hucum noktasi (x0'dan iceride)
    a, z0 = -fd["egim"], fd["z0"]
    # hucum kenari: kanat hucum dogrusu - g(s), s = x0 - x; g = s^3 .. s^5 (x0'da deger, egim ve egrilik sifir: G2 gecis,
    # kokte sirt kalmasin), Chupito uc planformuna en kucuk kareler
    hat = lambda x: hd["z0"] + hd["egim"] * x
    m = (C[:, 0] <= x0) & (C[:, 0] >= xs - 2)
    sc = x0 - C[m, 0]
    us = range(3, 6)
    kat = np.linalg.lstsq(np.c_[[sc ** u for u in us]].T, hat(C[m, 0]) - C[m, 1], rcond=None)[0]

    def le(x):
        sx = max(0.0, x0 - x)
        return float(hat(x) - sum(c * sx ** u for c, u in zip(kat, us)))

    x_yol = lambda x, z: (x - a * z + a * z0) / (1 + a * a)      # hucum noktasinin dik kesit duzlemindeki yol noktasi
    xp_son = x_yol(xs, le(xs))
    kalk = lambda xp: U["kalkis"] * max(0.0, (U["x_kalkis"] - xp) / (U["x_kalkis"] - xp_son)) ** 2
    t = np.linspace(0, 1, n)
    xr = x_le0 + (xs - x_le0) * (1 - np.cos(np.pi * t)) / 2   # uclarda sik
    y_le, y_te = float(k_uc[i_le][1]), 0.5 * float(k_uc[0][1] + k_uc[-1][1])
    xpr = x0 + (xp_son - x0) * (1 - np.cos(np.pi * t)) / 2
    ray = [[float(x), y_le + kalk(min(x0, x_yol(x, le(x)))), le(x)] for x in xr]
    yol = [[float(xp), y_te + kalk(xp), z0 - a * xp] for xp in xpr]
    return {"yol": yuvarla(yol), "ray": yuvarla(ray),
            "veter_son": float(np.hypot(xs - xp_son, le(xs) - (z0 - a * xp_son)))}

def kanat_teget(K):
    """Kanat (kullanici: az nokta + teget yonu/agirligi; kok ve uc profilleri paralel): hucum referansi = kok egrisi
    (2 noktali spline) + duz hucum dogrusu + uc egrisi (3 noktali spline), tutamaklar Fusion'da olculerek uydurulmus
    (fusion/kanat_teget_sur.py -> kanat_teget.json; egrilerin Fusion'daki ornekleri de orada). Firar duz dogru. Tum
    profiller aciklik duzlemine dik (paralel) istasyonlarda: kok, kok gecisi, uc paneli sonu ve winglet kesitleri;
    tek loft (dikis yok). Kalinlik veterle orantili (profil her istasyonda MH 60, firar kesimli)."""
    P, i_le = profil_oku(K["profil"])
    fk = K["firar_kesim"]
    Tg = json.load(open(os.path.join(KOK, "03_cikti", "temiz", "kanat_teget.json"), encoding="utf-8"))

    def kes_yuzey(Q):
        Q = Q[np.argsort(Q[:, 0])]
        y_fk = float(np.interp(fk, Q[:, 0], Q[:, 1]))
        return np.vstack([Q[Q[:, 0] < fk - 1e-4], [fk, y_fk]])

    ust = kes_yuzey(P[:i_le + 1][::-1])[::-1]
    alt = kes_yuzey(P[i_le:])
    Pk = np.vstack([ust, alt[1:]])
    fd, y0 = K["firar_dogrusu"], K["y"]
    ek, eu = np.array(Tg["kok"]["egri"]), np.array(Tg["uc"]["egri"])
    (xb, zb), (xu, zu) = Tg["hat"]

    def le_z(x):
        if x >= xb:
            q = ek[np.argsort(ek[:, 0])]
        elif x >= xu:
            return zb + (zu - zb) * (x - xb) / (xu - xb)
        else:
            q = eu[np.argsort(eu[:, 0])]
        return float(np.interp(x, q[:, 0], q[:, 1]))

    W = K.get("winglet") or {"kalkis": 0.0, "x_bas": -1e9, "us": 2.0}

    def kalk(x):
        """Winglet: x_bas'tan uca (son kesit) yukari kivrim, kalkis * s^us (s = 0 .. 1); x_bas'ta deger ve egim sifir."""
        s = (W["x_bas"] - x) / (W["x_bas"] - xs[-1])
        return W["kalkis"] * max(0.0, s) ** W["us"]

    def kalk_egim(x, h=0.05):
        return (kalk(x + h) - kalk(x - h)) / (2 * h)

    def kesit(x, Pi=None):
        le, te = le_z(x), fd["z0"] + fd["egim"] * x
        k = kesit_3b(Pk if Pi is None else Pi, x, y0, le, (le - te) / fk)
        k[:, 1] += kalk(x)
        return k

    xs = K["teget_kesit_x"]
    ks = []
    for i, x in enumerate(xs):
        Pi = None
        if i == len(xs) - 1 and K.get("uc_kalinlik_oran"):
            # uc profili kalinlastirilir: ara profil olmadan kalinlik loft'ta dogrusal azaldigi icin araya t/c dususu olmasin
            Pi = Pk.copy()
            Pi[:, 1] *= K["uc_kalinlik_oran"]
        ks.append(kesit(x, Pi))
    yay = bool(K.get("firar_yuvarlak_veri"))

    def orta(q):
        m = 0.5 * (q[0] + q[-1])
        if yay:                                              # yuvarlak firar: yay tepesi (yarim kalinlik arkada, -z)
            m = m - np.array([0.0, 0.0, 0.5 * float(np.linalg.norm(q[0] - q[-1]))])
        return m
    # firar referansi: kesitlerin firar ortalari + winglet boyunca ara noktalar (kivrim firarda da izlensin)
    x_ek = [x for x in np.linspace(W["x_bas"], xs[-1], 5)[:-1] if W["kalkis"] and all(abs(x - q) > 3 for q in xs)]
    firar = sorted([orta(k) for k in ks] + [orta(kesit(x)) for x in x_ek], key=lambda q: -q[0])
    uc = {k: Tg["uc"][k] for k in ("noktalar", "aci", "uzunluk")}
    uc["kalkis"] = [kalk(n[0]) for n in uc["noktalar"]]          # fit noktalarinin yuksekligi
    uc["kalkis_egim"] = [kalk_egim(n[0]) for n in uc["noktalar"]]   # dy/dx (tutamagin y bileseni icin)
    return {"kurgu": "teget", "profil": K["profil"], "x": [float(x) for x in xs], "kesitler": [yuvarla(k) for k in ks],
            "g2": bool(K.get("teget_g2")), "uc_egim_agirlik": K.get("uc_egim_agirlik"),
            "uc_kalinlik_oran": K.get("uc_kalinlik_oran"), "i_le": int(len(ust) - 1), "winglet": W,
            "hucum": {"y": y0, "kok": {k: Tg["kok"][k] for k in ("noktalar", "aci", "uzunluk")}, "uc": uc},
            "firar": yuvarla(firar),
            "kontrol": {"le": [[float(x), le_z(x)] for x in np.arange(xs[-1], 1, 5.0)],
                        "kalkis": [[float(x), kalk(x)] for x in np.arange(xs[-1], W["x_bas"] + 1, 5.0)] if W["kalkis"] else []}}


def kanat_verisi(K):
    if K.get("kurgu") == "teget":
        return kanat_teget(K)
    if K.get("kurgu") == "iki_cizgi":
        return kanat_iki_cizgi(K)
    P, i_le = profil_oku(K["profil"])
    i_ust = int(np.argmax(P[:i_le + 1, 1]))
    i_alt = i_le + int(np.argmin(P[i_le:, 1]))
    C = np.loadtxt(os.path.join(KOK, "01_referans", "chupito_ust_planform.csv"), delimiter=",")
    C = C[np.argsort(C[:, 0])]
    hd, fd = K["hucum_dogrusu"], K["firar_dogrusu"]
    le_d = lambda x: hd["z0"] + hd["egim"] * x
    te = lambda x: fd["z0"] + fd["egim"] * np.asarray(x, float)
    x_uc, x_kok, x_n, x_g = K["x_uc"], K["x_kok"], K["x_uc_nokta"], K["x_govde_yani"]
    # uc: Chupito hucum kenari (yumusatilmis), x_uc'de dogruya kaydirilip baglanir
    m = (C[:, 0] >= x_n + 1) & (C[:, 0] <= x_uc + 5)
    uc_spl = make_smoothing_spline(C[m, 0], C[m, 1], lam=20.0)
    uc_kay = le_d(x_uc) - float(uc_spl(x_uc))
    # kok: gorunen fillet Chupito'dan (x_kok .. x_g), govde icinde teget devam, merkezde egim 0 (K_KOK = parabol)
    m = (C[:, 0] >= x_kok - 5) & (C[:, 0] <= x_g)
    kok_spl = make_smoothing_spline(C[m, 0], C[m, 1], lam=2.0)
    kok_kay = le_d(x_kok) - float(kok_spl(x_kok))
    p0 = float(kok_spl(x_g)) + kok_kay
    m0 = float(kok_spl.derivative()(x_g))
    L = 0.0 - x_g

    def le(x):
        if x < x_uc:
            return float(uc_spl(x)) + uc_kay
        if x <= x_kok:
            return le_d(x)
        if x <= x_g:
            return float(kok_spl(x)) + kok_kay
        t = (x - x_g) / L
        return p0 + K["kok_merkez_k"] * m0 * L * (3 * t ** 2 - 2 * t ** 3) + m0 * L * (t ** 3 - 2 * t ** 2 + t)

    y0 = K["y"]
    kes = lambda x: kesit_3b(P, x, y0, le(x), le(x) - float(te(x)), i_le, K.get("firar_kalinligi", 0.0))

    def raylar(x0, x1, adlar):
        xx = np.unique(np.r_[np.linspace(x0, x1, 150), x0, x1])
        Q = np.array([kes(x) for x in xx])
        r = {}
        for ad, i in (("hucum", i_le), ("firar", 0), ("ust", i_ust), ("alt", i_alt)):
            if ad in adlar:
                idx, hata = secici(Q[:, i, :], [0, len(xx) - 1], tol=0.05, n_maks=K["kilavuz_nokta"])
                r[ad], r[ad + "_sapma"] = yuvarla(Q[idx, i, :]), hata
        return r

    # uc kapagi: x_kapak profilinin ust / alt yarisi + veter duzleminde planform (hucum spline'i ucta firar dogrusuyla
    # bulusur). x_uc .. x_kapak arasi uc paneli (hucum kenari Chupito uc egrisi): kapak veterin ~1/3'u kadar kalir
    # (x_uc'den uca 110 mm'lik kapak loft'u kendini kesiyordu)
    x_kp = K["x_kapak"]
    pr = kes(x_kp)
    z_n = 0.5 * (le(x_n) + float(te(x_n)))
    xl = x_n + (x_kp - x_n) * 0.5 * (1 - np.cos(np.linspace(0, np.pi, 16)))
    hucum = np.c_[xl, np.full(len(xl), y0), [le(x) for x in xl]]
    hucum[0, 2] = z_n
    kapak = {"x": float(x_kp), "ust_yari": yuvarla(pr[:i_le + 1]), "alt_yari": yuvarla(pr[i_le:]),
             "te_orta": yuvarla(0.5 * (pr[0] + pr[-1])), "y_veter": float(y0), "planform_hucum": yuvarla(hucum),
             "planform_firar": yuvarla([[x_kp, y0, float(te(x_kp))], [x_n, y0, z_n]])}
    return {"profil": K["profil"], "x": [float(x_kp), float(x_uc), float(x_kok), 0.0],
            "kesitler": [yuvarla(kes(x_kp)), yuvarla(kes(x_uc)), yuvarla(kes(x_kok)), yuvarla(kes(0.0))],
            "uc_panel": raylar(x_kp, x_uc, ("hucum", "firar", "ust", "alt")),
            "panel": raylar(x_uc, x_kok, ("hucum", "firar")), "kok": raylar(x_kok, 0.0, ("hucum", "firar", "ust", "alt")),
            "uc_kapak": kapak,
            "kontrol": {"le": [[float(x), le(x)] for x in np.arange(x_n + 1, 1, 10.0)],
                        "te": [[float(x), float(te(x))] for x in np.arange(x_n, 1, 10.0)]}}


def govde_verisi(G, k, motor):
    with open(os.path.join(KOK, "03_cikti", "oml", "plan", "gecis_plan.json"), encoding="utf-8") as f:
        plan = json.load(f)
    K = plan["govde"]
    za = np.array([k * (q["z"] - Z_PER) for q in K])
    d = {"a": np.array([k * q["a"] for q in K]), "b_ust": np.array([k * q["b_ust"] for q in K]),
         "b_alt": np.array([k * q["b_alt"] for q in K]), "yc": np.array([k * (q["yc"] - Y_PER) for q in K]),
         "n_ust": np.array([q["n_ust"] for q in K]), "n_alt": np.array([q["n_alt"] for q in K])}
    if G["kuyruk_motor_cemberi"]:
        # kuyruk ucu motor yuvasi cemberi (Chupito: govde yuva capina iner, yuva disari tasmaz)
        R = motor["R"]
        for ad, v in (("a", R), ("b_ust", R), ("b_alt", R), ("yc", 0.0), ("n_ust", 2.0), ("n_alt", 2.0)):
            d[ad][0] = v
    ust = govde_yumusat(za, d["yc"] + d["b_ust"], tol=G["yumusatma_tol"])
    alt = govde_yumusat(za, d["yc"] - d["b_alt"], tol=G["yumusatma_tol"])
    kil = {ad: CubicSpline(za, d[ad]) for ad in ("yc", "n_ust", "n_alt")}
    kil["a"] = govde_yumusat(za, d["a"], tol=G["yumusatma_tol"])
    kil["b_ust"] = lambda z: ust(z) - kil["yc"](z)
    kil["b_alt"] = lambda z: kil["yc"](z) - alt(z)
    p = lambda z: tuple(float(kil[ad](z)) for ad in ("a", "b_ust", "b_alt", "yc", "n_ust", "n_alt"))
    zk = np.r_[za, za[-1] + G["burun_uzatma"]]
    az = G.get("kurgu") == "az_kesit"
    if az:
        # az kesit (kullanici: 3-4 profil + 2 referans): kesitler kesit_z + burun ucu; referanslar yan gorunus (ust/alt cizgi) ve ust gorunus (sag/sol kontur)
        kz = os.environ.get("GOVDE_KESIT")
        zk = np.r_[[float(v) for v in kz.split(",")] if kz else G["kesit_z"], za[-1] + G["burun_uzatma"]]
    th = 1.5 * np.pi + np.linspace(0, 2 * np.pi, 24, endpoint=False)
    nokta = lambda z: (lambda q: (lambda r: np.c_[r * np.cos(th), q[3] + r * np.sin(th), np.full(24, z)])(
        super_elips_r(q, th)))(p(z))
    zs = np.unique(np.r_[np.arange(za[0], zk[-1], 4.0), zk])
    zor = [int(np.argmin(np.abs(zs - z))) for z in zk]
    kil_n = {}
    acilar = ({"alt": 270, "ust": 90, "sag": 180, "sol": 0} if (os.environ.get("GOVDE_YAN") or G.get("yan_referans")) else {"alt": 270, "ust": 90}) if az else {"alt": 270, "ust": 90, "sag": 180, "sol": 0, "omuz_ust_sag": 135,
                                                  "omuz_ust_sol": 45, "omuz_alt_sag": 225, "omuz_alt_sol": 315}
    for ad, aci in acilar.items():
        t = np.radians(aci)
        Pk = np.array([(lambda q: (lambda r: (r * np.cos(t), q[3] + r * np.sin(t), z))(float(super_elips_r(q, t))))(p(z))
                       for z in zs])
        idx, _ = secici(Pk, zor)
        kil_n[ad] = yuvarla(Pk[idx])
    b = plan["burun_duzlemi"]
    tg_yol = os.path.join(KOK, "03_cikti", "temiz", "govde_teget.json")
    TG = json.load(open(tg_yol)) if G.get("teget") and os.path.exists(tg_yol) else {}

    def teget(z):
        """Kesit: 4 noktali kapali spline + tutamaklar (fusion/govde_teget_sur.py); kuyruk motor cemberi tam cember."""
        T = next((v for kz, v in TG.items() if abs(float(kz) - z) < 1e-3), None)
        if T is not None and abs(z) < 1e-6 and G.get("kuyruk_motor_cemberi"):
            q = p(z)
            return {"cember": True, "R": q[0], "yc": q[3]}
        return T

    th96 = 1.5 * np.pi + np.linspace(0, 2 * np.pi, 96, endpoint=False)
    yogun = lambda z: (lambda q: (lambda r: np.c_[r * np.cos(th96), q[3] + r * np.sin(th96)])(super_elips_r(q, th96)))(p(z))
    return {"kesitler": [{"z": float(z), "noktalar": yuvarla(nokta(z)), "yogun": yuvarla(yogun(z)),
                          "q": [float(v) for v in p(z)], "teget": teget(z)} for z in zk], "kilavuzlar": kil_n,
            "kilavuz_teget": kilavuz_teget(G, p, zk), "kurgu": G.get("kurgu"),
            "burun": {"y0": k * (b["y0"] - Y_PER), "z0": k * (b["z0"] - Z_PER), "egim": b["egim"]},
            "kontrol": [[float(z), *p(z)] for z in np.linspace(za[0], zk[-1], 120)]}


def kilavuz_teget(G, p, zk):
    """Govde referanslari az nokta + teget tutamagi (fusion/govde_kilavuz_sur.py -> govde_kilavuz.json): ust / alt
    yan gorunuste (z, y), sag / sol ust gorunuste (z, x) + fit noktalarinda yukseklik yc ve egimi dyc/dz. Sol, sagin
    aynasi."""
    yol = os.path.join(KOK, "03_cikti", "temiz", "govde_kilavuz.json")
    if not (G.get("kilavuz_teget") and os.path.exists(yol)):
        return None
    T = json.load(open(yol))
    yc = lambda z: p(z)[3]
    egim = lambda z, h=0.5: (yc(z + h) - yc(max(0.0, z - h))) / (z + h - max(0.0, z - h))
    k = {ad: {q: T[ad][q] for q in ("noktalar", "aci", "uzunluk")} for ad in ("ust", "alt", "sag")}
    k["sol"] = {"noktalar": [[z, -v] for z, v in T["sag"]["noktalar"]], "aci": [-t for t in T["sag"]["aci"]],
                "uzunluk": list(T["sag"]["uzunluk"])}
    for ad in ("sag", "sol"):
        k[ad]["kalkis"] = [yc(z) for z in zk]
        k[ad]["kalkis_egim"] = [egim(z) for z in zk]
    return k


def ust_deng_verisi(U, k):
    P, i_le = profil_oku(U["profil"])
    i_ust = int(np.argmax(P[:i_le + 1, 1]))                 # simetrik: yan (+x) en kalin nokta
    i_alt = i_le + int(np.argmin(P[i_le:, 1]))
    C = np.loadtxt(os.path.join(KOK, "01_referans", "chupito_kuyruk_siluet.csv"), delimiter=",")
    z, yu = k * (C[:, 0] - Z_PER), k * (C[:, 1] - Y_PER)
    y0, y1 = U["y_kok"], U["y_tepe"]
    ys = np.arange(k * (170 - Y_PER), y1 - 0.5, 1.0)
    zle = np.array([z[yu >= y].max() for y in ys])
    spl = make_smoothing_spline(ys, zle, lam=20.0)
    ya = float(ys[0])
    ea = float(spl.derivative()(ya))
    le = lambda y: float(spl(y)) if y >= ya else float(spl(ya)) + ea * (y - ya)
    y1 = min(y1, float(ys[-1]))

    fk = U.get("firar_kesim")
    if fk:
        # firar kut kesilir (kanattaki gibi): sifir kalinlikli bicak firar fillet kabul etmez. Profil fk'da dik kesilir,
        # veter c / fk olur; hucum (z = c) ve firar (z = 0) yerinde kalir
        def kes_yuzey(Q):
            Q = Q[np.argsort(Q[:, 0])]
            return np.vstack([Q[Q[:, 0] < fk - 1e-4], [fk, float(np.interp(fk, Q[:, 0], Q[:, 1]))]])
        ust_ = kes_yuzey(P[:i_le + 1][::-1])[::-1]
        alt_ = kes_yuzey(P[i_le:])
        P = np.vstack([ust_, alt_[1:]])
        i_le = len(ust_) - 1
        i_ust = int(np.argmax(P[:i_le + 1, 1]))
        i_alt = i_le + int(np.argmin(P[i_le:, 1]))
    olcek = 1.0 / fk if fk else 1.0

    def kes(y):
        c = le(y)                                            # firar kenari z = 0
        return np.c_[P[:, 1] * c * olcek, np.full(len(P), y), c - P[:, 0] * c * olcek]   # x = kalinlik yonu, z = burun

    yy = np.unique(np.r_[np.linspace(y0, y1, 120)])
    Q = np.array([kes(y) for y in yy])
    kil = {}
    for ad, i in (("hucum", i_le), ("firar", 0), ("ust", i_ust), ("alt", i_alt)):
        R = Q[:, i, :]
        if ad == "firar" and fk:
            R = 0.5 * (Q[:, 0, :] + Q[:, -1, :])               # kut firarin ortasi
            if U.get("firar_yuvarlak_veri"):                    # yuvarlak firar: yay tepesi (yarim kalinlik arkada, -z)
                R = R - np.c_[np.zeros(len(R)), np.zeros(len(R)), 0.5 * np.linalg.norm(Q[:, 0, :] - Q[:, -1, :], axis=1)]
        idx, _ = secici(R, [0, len(yy) - 1], tol=0.05, n_maks=19)
        kil[ad] = yuvarla(R[idx])
    return {"profil": U["profil"], "y": [float(y0), float(y1)], "kesitler": [yuvarla(kes(y0)), yuvarla(kes(y1))],
            "kilavuzlar": kil}


def alt_deng_verisi(A, k, govde_alt, L_gecis=30.0):
    """Dis hat Chupito yan siluetinin alt kenarindan: alt kenar duz bolumden sonra yukselip govdeye kavusur. Siluetin
    egimi yeniden 0.2'nin altina dustugu yerde (govde altina gecis) biter, oradan modelin govde alt cizgisine L_gecis mm
    boyunca teget Hermite egrisiyle baglanip govdenin 1 mm icinde biter (onde basamak kalmasin)."""
    C = np.loadtxt(os.path.join(KOK, "01_referans", "chupito_kuyruk_siluet.csv"), delimiter=",")
    z, ya = k * (C[:, 0] - Z_PER), k * (C[:, 2] - Y_PER)
    m = (z >= 0.5) & (ya < A["y_ic"] - 4)
    o = np.argsort(z[m])
    spl = make_smoothing_spline(z[m][o], ya[m][o], lam=5.0)
    zt = np.linspace(0.5, z[m].max(), 400)
    eg = spl.derivative()(zt)
    i_max = int(np.argmax(eg))
    sonra = np.where(eg[i_max:] < 0.2)[0]
    z_bit = float(zt[i_max + sonra[0]]) if len(sonra) else float(zt[-1])
    zz = np.linspace(0.5, z_bit, 36)
    yy = spl(zz)
    p0, m0 = float(yy[-1]), float(spl.derivative()(z_bit))
    z1 = z_bit + L_gecis
    p1 = govde_alt(z1) + 1.0
    m1 = (govde_alt(z1 + 0.5) - govde_alt(z1 - 0.5))
    t = np.linspace(0, 1, 12)[1:]
    h00, h10, h01, h11 = 2 * t ** 3 - 3 * t ** 2 + 1, t ** 3 - 2 * t ** 2 + t, -2 * t ** 3 + 3 * t ** 2, t ** 3 - t ** 2
    zz = np.r_[zz, z_bit + t * L_gecis]
    yy = np.r_[yy, h00 * p0 + h10 * m0 * L_gecis + h01 * p1 + h11 * m1 * L_gecis]
    dis = np.c_[np.zeros(len(zz)), yy, zz]
    dis = np.vstack([[0.0, yy[0], 0.0], dis])               # firar kenari z = 0'da dik
    sonuc = {"kurgu": A.get("kurgu", "plaka"), "kalinlik": A["kalinlik"], "y_ic": A["y_ic"], "dis_hat": yuvarla(dis),
             "yuvarlama": A.get("yuvarlama")}
    if A.get("kurgu") == "omurga":
        sonuc.update(alt_deng_omurga(A, dis, govde_alt))
    if A.get("dort_nokta"):
        sonuc["dort_nokta"] = alt_deng_dort_nokta(dis, govde_alt, z_bit)
        tg = os.path.join(KOK, "03_cikti", "temiz", "alt_teget.json")
        if A.get("teget") and os.path.exists(tg):
            # 4 nokta + teget tutamaklari (yon + uzunluk), Fusion'da olculerek uydurulmus (fusion/teget_sur.py)
            T = json.load(open(tg, encoding="utf-8"))
            D = sonuc["dort_nokta"]
            D["noktalar"] = yuvarla([[0.0, y, z] for z, y in T["noktalar"]])
            D["alt_kose"] = yuvarla([0.0, T["noktalar"][0][1], 0.0])
            D.update({"aci": T["aci"], "uzunluk": T["uzunluk"], "sapma_maks": T["sapma_maks"], "sapma_rms": T["sapma_rms"]})
    return sonuc


def alt_deng_dort_nokta(dis, govde_alt, z_bit, y_tol=0.15):
    """Kullanici: dis hat egrisi 2 kose + 2 ara nokta. Firardan duz alt kenar (dogru) duz bolumun sonuna (kose 1) kadar;
    oradan 4 noktali spline (kose 1'de alt kenara teget) govde altinin 1 mm icindeki kose 2'ye. Ara noktalar (siluet
    uzerinde +-3 mm) ve kose 2'nin z'si siluete (z_bit'e kadar) en kucuk sapma icin secilir (kirisli kubik spline ile
    yaklasik; Fusion fitted spline'i benzer)."""
    from scipy.optimize import minimize
    Tz = dis[:, [2, 1]]
    y0 = float(dis[0, 1])
    z0 = float(Tz[np.abs(Tz[:, 1] - y0) < y_tol, 0].max())
    T = Tz[(Tz[:, 0] >= z0) & (Tz[:, 0] <= z_bit)]
    yT = lambda z: float(np.interp(z, Tz[:, 0], Tz[:, 1]))
    P0 = np.array([z0, yT(z0)])

    def Q(x):
        return np.array([P0, [x[0], yT(x[0]) + x[2]], [x[1], yT(x[1]) + x[3]], [x[4], govde_alt(x[4]) + 1.0]])

    def egri(x, n=600):
        q = Q(x)
        t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
        return CubicSpline(t, q, bc_type=((1, np.array([t[1], 0.0])), "natural"))(np.linspace(0, t[-1], n))

    def hata(x):
        if not (z0 + 10 < x[0] < x[1] - 10 and x[1] < x[4] - 5 and abs(x[2]) < 3 and abs(x[3]) < 3 and x[4] < Tz[-1, 0] + 5):
            return 1e6
        E = egri(x)
        dd = np.min(np.linalg.norm(T[:, None, :] - E[None], axis=2), axis=1)
        Ez = E[E[:, 0] > z_bit]
        ceza = 0.01 * float(np.sum(np.clip(np.array([govde_alt(z) for z in Ez[:, 0]]) - Ez[:, 1], 0, None) ** 2))
        return float(np.mean(dd ** 2) + 0.3 * np.max(dd) ** 2 + ceza)

    best = None
    for z1 in (z0 + 40, z0 + 60, z0 + 75):
        for z2 in (z_bit - 25, z_bit - 15, z_bit - 6):
            for z3 in (z_bit + 6, z_bit + 16, z_bit + 26):
                r = minimize(hata, [z1, z2, 0, 0, z3], method="Nelder-Mead",
                             options={"maxiter": 6000, "xatol": 1e-3, "fatol": 1e-6})
                if best is None or r.fun < best.fun:
                    best = r
    E = egri(best.x)
    dd = np.min(np.linalg.norm(T[:, None, :] - E[None], axis=2), axis=1)
    q = Q(best.x)
    return {"alt_kose": yuvarla([0.0, float(P0[1]), 0.0]),
            "noktalar": yuvarla([[0.0, float(y), float(z)] for z, y in q]),
            "sapma_maks": float(dd.max()), "sapma_rms": float(np.sqrt(np.mean(dd ** 2)))}


def alt_deng_omurga(A, dis, govde_alt, n=17):
    """Chupito alt dengeleyicisi (kilavuz s. 26-27): duz plaka degil yumusak kopuk omurga. Yan gorunus dis hatti ayni;
    kesit altta yumusak yuvarlak (super elips, yuvarlama yuksekligi yuvarlama_oran x alt yari genislik, omuzda egrilik
    surekli), yanlar yukari genisleyen, ust ucu govde altinin ic_pay mm icinde. Alt yari genislik firarda
    alt_yari_firar, z_maks'ta alt_yari_maks, burna dogru elips gibi sifira iner; ust yari genislik ust_oran kati.
    Alt cizgi tek bir puruzsuz egriden (kesit alt noktalari ve kilavuz ayni egriden, dalga olmasin); kilavuzlar: yan
    gorunus alt cizgisi + sag / sol omuz cizgisi (alttan gorunus genisligi)."""
    zd, yd = dis[:, 2], dis[:, 1]
    _, i_u = np.unique(zd, return_index=True)
    alt = make_smoothing_spline(zd[i_u], yd[i_u], lam=2.0)
    z_son = float(zd[-1])
    wf, wm, zm = A["alt_yari_firar"], A["alt_yari_maks"], A["z_maks"]
    ro, m = A.get("yuvarlama_oran", 1.6), 3.0

    def w_alt(z):
        if z <= zm:
            return wf + (wm - wf) * np.sin(0.5 * np.pi * z / zm)
        return wm * np.sqrt(max(0.0, 1 - ((z - zm) / (z_son - zm)) ** 2))

    def kesit(z, u):
        yb, yt, wb = float(alt(z)), govde_alt(z) + A["ic_pay"], w_alt(z)
        H, r = yt - yb, ro * wb
        wl = wb + (A["ust_oran"] - 1) * wb * u / H
        sr = np.clip(u / max(r, 1e-6), 0, 1)
        return yb, wl * (1 - (1 - sr) ** m) ** (1 / m)

    kesitler = []
    for z in A["kesit_z"]:
        yb = float(alt(z))
        H = govde_alt(z) + A["ic_pay"] - yb
        u = H * (1 - np.cos(np.linspace(0, np.pi / 2, n)))      # alttan yukari, altta sik
        _, hw = kesit(z, u)
        sag = [[-float(h), float(yb + v), float(z)] for h, v in zip(hw, u)][::-1]   # sag (-x) ust -> alt
        sol = [[float(h), float(yb + v), float(z)] for h, v in zip(hw, u)][1:]      # alt -> sol (+x) ust
        kesitler.append({"z": float(z), "noktalar": yuvarla(sag + sol)})
    kz = sorted(set(np.r_[np.linspace(0, A["kesit_z"][-1], 12), A["kesit_z"]].round(3)))
    zr = sorted(set(np.r_[kz, np.linspace(A["kesit_z"][-1], z_son, 6)[1:]].round(3)))
    ray = [[0.0, float(alt(z)), float(z)] for z in zr[:-1]] + [[0.0, float(yd[-1]), z_son]]
    omuz = {}
    for ad, isaret in (("sag", -1), ("sol", 1)):
        q = []
        for z in zr[:-1]:
            r = ro * w_alt(z)
            yb, hw = kesit(z, r)
            q.append([isaret * float(hw), yb + r, float(z)])
        omuz[ad] = yuvarla(q + [[0.0, float(yd[-1]), z_son]])
    return {"kesitler": kesitler, "burun": yuvarla([0.0, float(yd[-1]), z_son]), "ray": yuvarla(ray), "omuz": omuz}

if __name__ == "__main__":
    with open(PAR, encoding="utf-8") as f:
        par = json.load(f)
    k = par["peregrine_olcek"]
    veri = {"aciklama": "temiz_veri.py; " + par["aciklama"], "parametreler": par,
            "kanat": kanat_verisi(par["kanat"]), "govde": govde_verisi(par["govde"], k, par["motor_yuvasi"]),
            "motor_yuvasi": par["motor_yuvasi"], "ust_dengeleyici": ust_deng_verisi(par["ust_dengeleyici"], k),
            "alt_dengeleyici": None}
    g = np.array(veri["govde"]["kontrol"])                      # z, a, b_ust, b_alt, yc, n, n
    veri["alt_dengeleyici"] = alt_deng_verisi(par["alt_dengeleyici"], k, lambda q: float(np.interp(q, g[:, 0], g[:, 4] - g[:, 3])))
    KF = par.get("kuyruk_firar")
    if KF:
        # kuyruk firarlari Chupito'daki yerinde (kilavuz s. 28 olcumu): govde bitimi halkasinin gerisinde, govde yaninda
        # KF["govde"], ucta KF["uc"] mm; aradaki y'ye dogrusal (egik firar). Ust ve alt kuyruk ayni hizada.
        def dz_y(y, y_g, y_u):
            t = min(1.0, max(0.0, (y - y_g) / (y_u - y_g)))
            return KF["govde"] + (KF["uc"] - KF["govde"]) * t

        def kaydir(o, f):
            if isinstance(o, list) and len(o) == 3 and all(isinstance(v, (int, float)) for v in o):
                o[2] += f(o[1])
            elif isinstance(o, list):
                for v in o:
                    kaydir(v, f)
            elif isinstance(o, dict):
                for v in o.values():
                    kaydir(v, f)
        fu = lambda y: dz_y(y, KF["y_govde_ust"], KF["y_uc_ust"])
        fa = lambda y: dz_y(y, KF["y_govde_alt"], KF["y_uc_alt"])
        kaydir(veri["ust_dengeleyici"]["kesitler"], fu); kaydir(veri["ust_dengeleyici"]["kilavuzlar"], fu)
        A_ = veri["alt_dengeleyici"]
        for ad in ("dis_hat", "dort_nokta", "kesitler", "burun", "ray", "omuz"):
            if A_.get(ad) is not None:
                kaydir(A_[ad], fa)
        A_["z_firar"] = fa(A_["y_ic"])                       # firar ust ucu (govde icinde)
        A_["yuvarlama"] = None                               # plaka yuvarlamasi birlesimden sonra (fillet_tarifi)
    os.makedirs(os.path.dirname(CIKTI), exist_ok=True)
    with open(CIKTI, "w", encoding="utf-8") as f:
        json.dump(veri, f, ensure_ascii=False)
    K = veri["kanat"]
    if K.get("kurgu") == "teget":
        print(f"kanat (teget): kesit x {K['x']}")
    elif K.get("kurgu") == "iki_cizgi":
        print(f"kanat (iki cizgi): kesit x {K['x']}, firar kalinligi kok/uc {K['firar_kalinligi_mm'][0]:.2f} / "
              f"{K['firar_kalinligi_mm'][1]:.2f} mm, nokta/kesit {len(K['kesitler'][0])}")
    else:
        print(f"kanat: kesit x {K['x']}, panel kilavuz {[len(K['panel'][a]) for a in ('hucum', 'firar')]}, "
              f"kok kilavuz {[len(K['kok'][a]) for a in ('hucum', 'firar', 'ust', 'alt')]}")
    print(f"govde: {len(veri['govde']['kesitler'])} kesit; ust deng y {veri['ust_dengeleyici']['y']}; "
          f"alt deng dis hat {len(veri['alt_dengeleyici']['dis_hat'])} nokta")
