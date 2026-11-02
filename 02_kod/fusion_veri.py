"""Fusion timeline modeli (fusion/model_kur.py) icin kesit ve kilavuz noktalari: gecis_model.py ile ayni kurgu.
Koordinatlar mm, simetri duzlemi x = 0 (x - X_SIM); y ve z degismez.

  govde         : 11 anahtar super-elips kesit (24 nokta, 0/90/180/270 derece dahil) + 4 kilavuz (ust, alt, iki yan;
                  PCHIP, anahtar kesitlerden gecer). Burun kamera duzlemi cizgisi.
  motor_koku    : R, eksen yuksekligi, z araligi.
  kanat         : sag kanat istasyon kesitleri (CST, TE ust -> LE -> TE alt) + 4 kilavuz: hucum, firar, ust ve alt
                  yuzeyin en kalin noktasi (her biri 20'den az nokta); en uc istasyon yok. Govde icinde hucum kenari teget devam eder, x = 0'da
                  buyuk merkez profili (bkz. K_KOK).
  ust/alt deng. : ust: y duzlemlerinde kesitler + 4 kilavuz (hucum, firar, iki yanda kalinlik); hucum kenari ve
                  tepe Chupito siluetinden (Peregrine'de 3B yazici icin kesilmis), t/c Peregrine STL'den; alt: simetri
                  duzleminde dis hat.
Cikti: 03_cikti/fusion/model_verisi.json
"""
import json
import os

import numpy as np

from gecis_model import PLAN, Z_DENG_UC, motor_koku
from govde_cad import GOVDE, X_SIM
from govde_tasarim import alt_dengeleyici, dis_kontur_z, super_elips_r
from cst import cst_y
from kanat_tasarim import on_gorunus_le, planform
from kesitler import montaj_parcasi
from montaj import KOK
from parametrik_model import Z_SON, govde_kilavuzlari, ust_dengeleyici_p

CIKTI = os.path.join(KOK, "03_cikti", "fusion", "model_verisi.json")
BURUN_UC_Z = 353.0    # govde loft'unun burunda bittigi z (kamera kesim duzleminin tamamen gerisinde)
GOVDE_EK_Z = ()      # STL ara olcumleri (govde_ek_olcum); (160, 240, 300) denendi: sapma 0.62 -> 0.33 mm ama
                      # tek yumusatma parametresiyle arka govdedeki dalga geri geliyor; gorunus oncelikli, kapali
GOVDE_TOL_EK = 0.25  # ara olcumlerde izin verilen sapma (mm)
GOVDE_TOL = 1.0       # yan profil yumusatmasinda anahtar kesit basina izin verilen degisim (mm)
N_GOVDE = 24          # kesit basina nokta (4'un kati: eksen noktalari kilavuzlarla kesisir)
N_PROFIL = 30         # kanat profili yari basina nokta
# kanat istasyonlari: uc ofsetleri (x_uc'den mm) + aciklikta esit aralikli N_ARA; kok istasyonlari sabit.
# Uc dizilimi kanat_uc_dalga.py ile secildi (B-rep aciklik yonu egrilik salinimi; 03_cikti/fusion/kanat_uc_dalga.json):
# 4 kilavuz + 30 nokta ile sik kosinus dizilimi en puruzsuz (onceki 4 uclu dizilim kanat_istasyon_dene.py ile)
# x_uc + 0.6 istasyonu eklenince loft uc noktasinda (uc_nokta) kapaniyor ama yuzey kilavuzlarda bolunuyor ve son 10 mm'de
# sapma artiyor; kullanilmiyor (model_kur uc noktali loft olmazsa noktasiz kurar).
# Ortam degiskeni KANAT_UC="1.7,12,40" ve KANAT_ARA=2 ile denemede degistirilir.
# kanat kilavuz noktasi siniri: 19 noktada hucum / ust / alt kilavuz yogun veriden 0.27-0.45 mm sapiyor ve uc
# yuvarlatmasinda dalga yapiyordu; 30 noktada 0.08-0.10 mm
KANAT_KILAVUZ_N = 30
# iki eskizli kurguda panel ile kok loft'unun ayrildigi istasyon: -58.4'te (govde yan yuzeyi) panel loft'u hucum
# kenarinin x ~ -90'daki V donusunde kendini kesiyor; donus kok loft'una birakilir
X_KOK_KESIT = X_SIM + float(os.environ.get("X_KOK", "-120"))
UC_KAPAK = float(os.environ.get("UC_KAPAK", "12"))       
UC_OFSET = [float(v) for v in os.environ.get("KANAT_UC", "1.66,5.4,11.4,19.6,29.5,41,60").split(",")]
N_ARA = int(os.environ.get("KANAT_ARA", "2"))
# ust dengeleyici istasyonlari (y, mm): ilk deger govde icindeki alt uc, son deger tepe (UST_Y ile denenir).
# Varsayilan ust_deng_istasyon_dene.py ile secildi (03_cikti/fusion/ust_deng_istasyon_denemesi.json).
UST_Y = [float(v) for v in os.environ.get("UST_Y", "114,178,243").split(",")]
MOTOR_UZATMA = 13.0   # motor koku dengeleyici firar kenarinin (Z_SON) bu kadar gerisine uzanir: Chupito kilavuzu s. 28
                      # (01_referans/chupito_kuyruk_siluet.csv olceginde). Peregrine'de 3B yazici icin Z_SON'da kesik.
F_KALIN = 0.30        # ust dengeleyici kalinlik kilavuzlarinin veter orani (NACA 00xx en kalin yeri)
X_B = 694.0           # kanat kok kivrimi gövde yuzeyinde biter (STL olcusu bu noktaya kadar)
K_KOK = 0.5           # govde icinde hucum kenari: X_B'deki egimle teget, merkezde egim 0; 0.5 = parabol
                      # (merkez veteri ~340 mm; yunus denemesindeki buyuk merkez profili gibi)


def yuvarla(a):
    return np.round(np.asarray(a, float), 4).tolist()


def govde_yumusat(za, v, ek_z=(), ek_v=(), tol=GOVDE_TOL, tol_ek=GOVDE_TOL_EK):
    """Anahtar kesit degerleri (+ ara olcumler) uzerinden yumusatma spline'i (C2); donus: z -> deger.
    Her anahtar en fazla tol, her ara olcum en fazla tol_ek mm sapar; burun (z >= 275) ve kuyruk ucu anahtarlari
    sabit. Kubik spline'in egriliginin anahtarlarda isaret degistiren sicramalari (yan gorunuste dalga) azalir,
    ara olcumler genis anahtar araliklarindaki dolgunluk / incelik hatasini duzeltir."""
    from scipy.interpolate import make_smoothing_spline
    z = np.r_[za, ek_z]
    y = np.r_[v, ek_v]
    o = np.argsort(z)
    w = np.r_[np.where((za >= 275) | (za <= za[0] + 0.5), 1e4, 1.0), np.ones(len(ek_z))]
    sinir = np.r_[np.full(len(za), tol), np.full(len(ek_z), tol_ek)]
    yap = lambda lam: make_smoothing_spline(z[o], y[o], w=w[o], lam=lam)
    lo, hi = 1e-2, 1e9
    for _ in range(60):
        lam = np.sqrt(lo * hi)
        if np.any(np.abs(yap(lam)(z) - y) > sinir):
            hi = lam
        else:
            lo = lam
    if not len(ek_z):
        # ara olcum yoksa yumusatilmis anahtar degerlerinden kubik spline: yumusatma spline'inin kendisinden daha puruzsuz
        from scipy.interpolate import CubicSpline
        return CubicSpline(za, yap(lo)(za))
    return yap(lo)


def govde_ek_olcum(meshler, plan, zs=GOVDE_EK_Z):
    """Genis anahtar araliklarinda STL'den super-elips olcumu (n anahtarlardan; z < 250'de ust kapak sektoru
    disarida). Donus: z, ust cizgi, alt cizgi, a dizileri."""
    from scipy.interpolate import CubicSpline
    from scipy.optimize import least_squares
    K = plan["govde"]
    za = np.array([k["z"] for k in K])
    cs = {ad: CubicSpline(za, [k[ad] for k in K]) for ad in ("a", "b_ust", "b_alt", "yc", "n_ust", "n_alt")}
    satir = []
    for z in zs:
        P = dis_kontur_z(meshler, z)
        x, y = P[:, 0] - X_SIM, P[:, 1]
        n = (float(cs["n_ust"](z)), float(cs["n_alt"](z)))
        aci = np.degrees(np.arctan2(y - 125, x)) % 360
        m = ~((aci > 70) & (aci < 110)) if z < 250 else np.ones(len(x), bool)
        art = lambda q: np.hypot(x[m], y[m] - q[3]) - super_elips_r((*q, *n), np.arctan2(y[m] - q[3], x[m]))
        a, bu, bl, yc = least_squares(art, [float(cs[ad](z)) for ad in ("a", "b_ust", "b_alt", "yc")]).x
        satir.append((z, yc + bu, yc - bl, a))
    return np.array(satir).T


def govde_verisi(plan, meshler):
    """Kesit parametreleri anahtar kesitler arasinda kubik spline (C2) ile: PCHIP (parametrik_model) yalnizca C1,
    egriligi her anahtar kesitte sicriyor ve yuzeyde kesit hizalarinda dalgalanma yapiyordu. Kilavuzlar: ust, alt,
    iki yan ve dort omuz (45/135/225/315 derece; super-elipsin omuz dolgunlugunu kesitler arasinda tasir)."""
    from scipy.interpolate import CubicSpline
    K = plan["govde"]
    za = np.array([k["z"] for k in K])
    adlar = ("a", "b_ust", "b_alt", "yc", "n_ust", "n_alt")
    deger = {ad: np.array([k[ad] for k in K]) for ad in adlar}
    # yan profil: ust cizgi, alt cizgi ve genislik anahtarlar + ara olcumler uzerinden yumusatilir (yc, n anahtarlardan)
    ez, eu, el, ea = govde_ek_olcum(meshler, plan) if GOVDE_EK_Z else ((),) * 4
    kil = {ad: CubicSpline(za, deger[ad]) for ad in ("yc", "n_ust", "n_alt")}
    ust = govde_yumusat(za, deger["yc"] + deger["b_ust"], ez, eu)
    alt = govde_yumusat(za, deger["yc"] - deger["b_alt"], ez, el)
    kil["a"] = govde_yumusat(za, deger["a"], ez, ea)
    kil["b_ust"] = lambda z: ust(z) - kil["yc"](z)
    kil["b_alt"] = lambda z: kil["yc"](z) - alt(z)
    p = lambda z: tuple(float(kil[ad](z)) for ad in adlar)
    # kapali spline'in baslangic noktasi (loft dikisi) alt orta cizgide: burunda kamera kesimiyle gider, ustte gorunmez
    th = 1.5 * np.pi + np.linspace(0, 2 * np.pi, N_GOVDE, endpoint=False)
    # burun: son anahtar kesitin (z = 349) duz kapagi kamera kesim duzleminin ustunde 4 mm'lik serit birakiyordu;
    # govde egrilerin dogal devamiyla (kubik spline disi) BURUN_UC_Z'ye uzatilir, kesim yuzu her yandan govde
    # yuzeyiyle cevrilir ve kapak kesimle tamamen gider
    zk = np.r_[za, BURUN_UC_Z]
    kesitler = []
    for z in zk:
        q = p(z)
        r = super_elips_r(q, th)
        kesitler.append({"z": float(z), "noktalar": yuvarla(np.c_[r * np.cos(th), q[3] + r * np.sin(th),
                                                                 np.full(N_GOVDE, z)])})
    zs = np.unique(np.r_[np.arange(za[0], zk[-1], 4.0), zk])
    zorunlu = [int(np.argmin(np.abs(zs - z))) for z in zk]
    # ilk kilavuz Fusion'da loft yuzeyinin dikisini belirliyor: alt orta cizgi (burunda kamera kesimiyle gider)
    acilar = {"alt": 270, "ust": 90, "sag": 180, "sol": 0, "omuz_ust_sag": 135, "omuz_ust_sol": 45,
              "omuz_alt_sag": 225, "omuz_alt_sol": 315}
    kil_n, sapma = {}, {}
    for ad, aci in acilar.items():
        t = np.radians(aci)
        P = np.array([(lambda q: (lambda r: (r * np.cos(t), q[3] + r * np.sin(t), z))(float(super_elips_r(q, t))))(p(z))
                      for z in zs])
        P = np.round(P, 10)
        idx, sapma[ad] = secici(P, zorunlu)
        kil_n[ad] = yuvarla(P[idx])
    return {"kesitler": kesitler, "kilavuzlar": kil_n, "kilavuz_sapma_mm": sapma, "burun": plan["burun_duzlemi"]}


def secici(P, zorunlu, tol=0.2, n_maks=19):
    """Yogun kilavuz P'den eskiz noktalari: zorunlu indisler (istasyonlar) + yay uzunlugu parametreli kubik
    spline'in yogun veriden en cok saptigi yere nokta ekleyerek (tol mm altina inene ya da n_maks'a kadar)."""
    from scipy.interpolate import CubicSpline
    idx = sorted(set(zorunlu))

    def sapma(idx):
        Q = P[idx]
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]
        C = CubicSpline(s, Q, bc_type="natural")(np.linspace(0, s[-1], 3000))
        return np.min(np.linalg.norm(P[:, None, :] - C[None], axis=2), axis=1)

    d = sapma(idx)
    while d.max() > tol and len(idx) < n_maks:
        yeni = int(np.argmax(np.where(np.isin(np.arange(len(P)), idx), -1.0, d)))   # secilmemis en kotu nokta
        if yeni in idx or d[yeni] <= 0:
            break
        idx = sorted(set(idx) | {yeni})
        d = sapma(idx)
    return idx, float(d.max())


def kanat_verisi(uc_ofset=UC_OFSET, n_ara=N_ARA):
    with open(os.path.join(KOK, "03_cikti", "oml", "kanat_parametre.json"), encoding="utf-8") as f:
        par = json.load(f)
    le_f, te_f, _ = planform(par)
    le_y = on_gorunus_le([montaj_parcasi(a) for a in ("kanat_ic_sag", "kanat_uc_sag", "elevon_sag")], par["x_uc"])
    p0 = float(le_f(X_B))
    m0 = float(le_f(X_B) - le_f(X_B - 0.1)) / 0.1
    L = X_SIM - X_B

    def le(x):
        if x <= X_B:
            return float(le_f(x))
        t = (x - X_B) / L
        return p0 + K_KOK * m0 * L * (3 * t ** 2 - 2 * t ** 3) + m0 * L * (t ** 3 - 2 * t ** 2 + t)

    # profil noktalari: kosinus dagilimi + ust ve alt yuzeyin en kalin noktasi (kalinlik kilavuzlari bunlardan gecer)
    pr = par["profil"]
    ince = np.linspace(0, 1, 4001)
    b_ust = float(ince[np.argmax(cst_y(ince, np.array(pr["Au"]), pr["te_u"]))])
    b_alt = float(ince[np.argmin(cst_y(ince, np.array(pr["Al"]), pr["te_l"]))])
    taban = 0.5 * (1 - np.cos(np.linspace(0, np.pi, N_PROFIL)))

    def b_dizisi(b0):
        b = taban[np.abs(taban - b0) > 0.02]
        return np.sort(np.r_[b, b0])

    bu, bl = b_dizisi(b_ust), b_dizisi(b_alt)
    a = np.radians(par["burulma_deg"])
    eks, dik = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])

    def profil(x):
        """(z, y): TE ust -> LE -> TE alt."""
        c = le(x) - float(te_f(x))
        xx = np.r_[bu[::-1], bl[1:]]
        yy = np.r_[cst_y(bu, np.array(pr["Au"]), pr["te_u"])[::-1], cst_y(bl, np.array(pr["Al"]), pr["te_l"])[1:]]
        return np.array([le(x), le_y(x)])[None, :] - np.outer(xx * c, eks) + np.outer(yy * c, dik)

    def uc_kapagi(x_t):
        """x_t'deki profilin ust ve alt yarisi (veter cizgisiyle kapali) + veter duzleminde x_t'den uca planform dis
        hatti (firar tarafi dogru, hucum tarafi spline; uc noktasinda hucum ve firar kenari bulusur)."""
        pr = profil(x_t)
        ile = len(bu) - 1
        nok = lambda zy: np.c_[np.full(len(zy), x_t - X_SIM), zy[:, 1], zy[:, 0]]
        te_orta = 0.5 * (pr[0] + pr[-1])
        y_c = 0.5 * (pr[ile][1] + te_orta[1])
        x_uc = par["x_uc"]
        xl = x_uc + (x_t - x_uc) * 0.5 * (1 - np.cos(np.linspace(0, np.pi, 14)))      # uca dogru sik
        z_uc = 0.5 * (le(x_uc) + float(te_f(x_uc)))
        hucum = np.c_[xl - X_SIM, np.full(len(xl), y_c), [le(x) for x in xl]]
        hucum[0, 2] = z_uc
        return {"x": float(x_t - X_SIM), "ust_yari": yuvarla(nok(pr[:ile + 1])), "alt_yari": yuvarla(nok(pr[ile:])),
                "te_orta": yuvarla(nok(te_orta[None])[0]), "y_veter": float(y_c),
                "planform_hucum": yuvarla(hucum),                                # uc noktasi -> hucum(x_t)
                "planform_firar": yuvarla([[x_t - X_SIM, y_c, te_orta[0]], [x_uc - X_SIM, y_c, z_uc]]),
                # STL'de kanat ucu yukari kalkiyor (kucuk winglet gibi): uc noktasi on gorunus hucum yuksekliginde
                "uc_nokta": yuvarla([x_uc - X_SIM, le_y(x_uc), z_uc])}

    i_te, i_ust, i_le = 0, len(bu) - 1 - int(np.argmin(np.abs(bu - b_ust))), len(bu) - 1
    i_alt = len(bu) - 1 + int(np.argmin(np.abs(bl - b_alt)))
    # en uc istasyon x_uc + uc_ofset[0] (x_uc + 0.4'te loft kendini kesiyor)
    # uc kapagi kullaniliyorsa kanat loft'u x_uc + UC_KAPAK'ta biter (uc istasyonlari yok), uc ayri loft (kullanicinin
    # 'ucak' tasarimindaki gibi: ust yari profil -> veter duzleminde planform -> alt yari profil)
    uc = par["x_uc"] + (np.r_[UC_KAPAK, [o for o in uc_ofset if o > UC_KAPAK + 3]] if UC_KAPAK else np.array(uc_ofset))
    istasyon = np.r_[uc, np.linspace(uc[-1], 684.0, n_ara + 2)[1:-1], 684.0, X_B, (X_B + X_SIM) / 2, X_SIM]
    kesitler = [{"x": float(x - X_SIM), "noktalar": yuvarla(np.c_[np.full(len(bu) + len(bl) - 1, x - X_SIM),
                                                                  profil(x)[:, 1], profil(x)[:, 0]])}
                for x in istasyon]
    xs = np.unique(np.r_[par["x_uc"] + uc_ofset[0] + 60 * (1 - np.cos(np.linspace(0, np.pi / 2, 30))),
                         np.arange(uc[-1], X_SIM, 6.0), np.arange(X_B, X_SIM, 2.0), istasyon])
    xs = np.unique(np.r_[xs[xs >= uc[0]], uc[0]])
    Pr = np.array([profil(x) for x in xs])
    x_uc = par["x_uc"]
    uc_nokta = np.array([x_uc - X_SIM, le_y(x_uc), 0.5 * (le(x_uc) + float(te_f(x_uc)))])
    zorunlu = [int(np.argmin(np.abs(xs - x))) for x in istasyon]
    kil, yogun, sapma = {}, {}, {}
    for ad, i in (("hucum", i_le), ("firar", i_te), ("ust", i_ust), ("alt", i_alt)):
        P = np.c_[xs - X_SIM, Pr[:, i, 1], Pr[:, i, 0]]
        idx, sapma[ad] = secici(P, zorunlu, tol=0.1, n_maks=KANAT_KILAVUZ_N - 1)
        # uc kapanisi: dort kilavuz da kanat ucunda (hucum ve firar kenarinin bulustugu noktada) birlesir
        if UC_KAPAK:
            kil[ad], yogun[ad] = yuvarla(P[idx]), yuvarla(P)
        else:
            kil[ad], yogun[ad] = yuvarla(np.vstack([uc_nokta, P[idx]])), yuvarla(np.vstack([uc_nokta, P]))
    ek = {"uc_kapak": uc_kapagi(uc[0])} if UC_KAPAK else {"uc_nokta": yuvarla(uc_nokta)}

    # iki eskizli kurgu (kullanicinin 'ucak' tasarimi gibi): panel = uc kapagi istasyonu -> govde kenari istasyonu,
    # kok = govde kenari -> merkez profili; her biri iki kesit + hucum / firar (istenirse ust / alt kalinlik) kilavuzu
    def kesit(x):
        return yuvarla(np.c_[np.full(len(bu) + len(bl) - 1, x - X_SIM), profil(x)[:, 1], profil(x)[:, 0]])

    def raylar(x0, x1):
        xx = np.unique(np.r_[np.linspace(x0, x1, 120), x0, x1])
        Q = np.array([profil(x) for x in xx])
        r = {}
        for ad, i in (("hucum", i_le), ("firar", i_te), ("ust", i_ust), ("alt", i_alt)):
            P = np.c_[xx - X_SIM, Q[:, i, 1], Q[:, i, 0]]
            idx, hata = secici(P, [0, len(xx) - 1], tol=0.05, n_maks=KANAT_KILAVUZ_N)
            r[ad] = yuvarla(P[idx])
            r[ad + "_sapma"] = hata
        return r

    x_t, x_j = uc[0], X_KOK_KESIT
    ek["iki_eskiz"] = {"x": [float(x_t - X_SIM), float(x_j - X_SIM), 0.0],
                       "kesitler": [kesit(x_t), kesit(x_j), kesit(X_SIM)],
                       "panel": raylar(x_t, x_j), "kok": raylar(x_j, X_SIM)}
    return {"kesitler": kesitler, "kilavuzlar": kil, "kilavuz_yogun": yogun, **ek,
            "kilavuz_sapma_mm": sapma, "b_kalin": {"ust": b_ust, "alt": b_alt}}


def chupito_ust_le():
    """Chupito siluetinden (01_referans/chupito_kuyruk_siluet.csv) ust dengeleyici hucum kenari z(y) ve tepe y.
    Her y icin siluetin o yuksekligi astigi en on nokta; y >= 178'de yumusatma spline'i, altinda oradaki egimle
    dogru (parametrik_model.ust_dengeleyici_p'deki STL hucum kenari gibi govde icine uzanir)."""
    from scipy.interpolate import make_smoothing_spline
    C = np.loadtxt(os.path.join(KOK, "01_referans", "chupito_kuyruk_siluet.csv"), delimiter=",")
    z, yu = C[:, 0], C[:, 1]
    tepe = float(yu.max())
    ys = np.arange(170.0, tepe - 1.0, 1.0)
    zle = np.array([z[yu >= y].max() for y in ys])
    spl = make_smoothing_spline(ys, zle, lam=20.0)
    y0 = 178.0
    e0 = float(spl.derivative()(y0))
    return (lambda y: float(spl(y)) if y >= y0 else float(spl(y0)) + e0 * (y - y0)), tepe


def ust_deng_verisi(U, y_ler=UST_Y):
    """Ust dengeleyici: y duzlemlerinde kesitler (u = z, v = x) + 4 kilavuz: hucum, firar (uzatma ucu, +x),
    iki yanda F_KALIN veter oranindaki kalinlik cizgisi. Govde icindeki kok prizmasi yok, loft alt uca uzanir.
    Uc yuvarlatmasi loft'ta degil, Fusion'da elle (kose + kenar fillet'i); loft icinde yuvarlatma denendi
    (kesit_uv dz / olcek ile; gunluk), kullanici elle yuvarlattigi surumu tercih etti."""
    kes, f = U["kesit_uv"], U["f"]
    y0, y1 = U["y_merkez"], U["y_ust"]
    ys_ist = np.unique(np.clip(np.r_[y_ler[0], y_ler[1:-1], y1], y0, y1))
    nokta = lambda y: (lambda uv: np.c_[uv[:, 1] - X_SIM, np.full(len(uv), y), uv[:, 0]])(kes(y))
    k = int(np.argmin(np.abs(f - F_KALIN)))
    n_ust = 2 + len(f)
    indis = {"hucum": n_ust - 1, "firar": 0, "ust": 2 + (len(f) - 1 - k), "alt": n_ust + k - 1}
    ys = np.unique(np.r_[np.arange(y0, y1, 2.0), ys_ist])
    Pr = np.array([nokta(y) for y in ys])
    zorunlu = [int(np.argmin(np.abs(ys - y))) for y in ys_ist]
    kil, sapma = {}, {}
    for ad, i in indis.items():
        idx, sapma[ad] = secici(Pr[:, i, :], zorunlu)
        kil[ad] = yuvarla(Pr[idx, i, :])
    return {"kesitler": [{"y": float(y), "noktalar": yuvarla(nokta(y))} for y in ys_ist], "kilavuzlar": kil,
            "kilavuz_sapma_mm": sapma, "kilavuz_yogun": {ad: yuvarla(Pr[:, i, :]) for ad, i in indis.items()}}


if __name__ == "__main__":
    with open(PLAN, encoding="utf-8") as f:
        plan = json.load(f)
    meshler = [montaj_parcasi(a) for a in GOVDE]
    _, md = motor_koku(plan, govde_kilavuzlari(plan))
    m = plan["motor_koku"]
    le_c, tepe_c = chupito_ust_le()
    u, _ = ust_dengeleyici_p(meshler, z_te=Z_SON, uzatma=12.0, kok_y=160.0, y_merkez=114.0, veri=True, f_ek=F_KALIN,
                             le_yeni=le_c, tepe_yeni=tepe_c)
    a = alt_dengeleyici(meshler, z_te=Z_DENG_UC, ic_y=120.0, keskin=True, veri=True)
    veri = {
        "aciklama": "fusion_veri.py; mm, simetri duzlemi x = 0",
        "Z_SON": Z_SON,
        "govde": govde_verisi(plan, meshler),
        "motor_koku": {"R": m["R"], "yc": m["yc"], "z_arka": Z_SON - MOTOR_UZATMA, "z_on": md["z_on"]},
        "kanat": kanat_verisi(),
        "ust_dengeleyici": ust_deng_verisi(u),
        "alt_dengeleyici": {"kalinlik": a["kalinlik"], "ic_y": a["ic_y"], "dis_hat": yuvarla(a["dis_hat"])},
    }
    os.makedirs(os.path.dirname(CIKTI), exist_ok=True)
    with open(CIKTI, "w", encoding="utf-8") as f:
        json.dump(veri, f, ensure_ascii=False)
    print(f"govde {len(veri['govde']['kesitler'])} kesit, kanat {len(veri['kanat']['kesitler'])} kesit, "
          f"ust dengeleyici {len(veri['ust_dengeleyici']['kesitler'])} kesit, motor koku z {veri['motor_koku']['z_arka']:.1f} .. {md['z_on']}")
