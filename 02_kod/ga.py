"""İP-1: kuyruksuz uçan kanat için çok amaçlı genetik algoritma (NSGA-II, Deb vd. 2002) ve veri seti.

Genler (25): planform 10 (ucan_kanat_param.ARALIK), burulma 3 (kırılma, uç başı, uç; kök 0°), dihedral 3 panel,
winglet 5 (h, eğim, ok, λ_w, toe), profil 4 (kök: merkez kesit kütüphanesi; kırılma, uç başı, uç: kanat kütüphanesi).
Amaçlar (4, hepsi küçültülür): -t (uçuş süresi), -R (menzil), V_s (stall hızı), R_min (dönüş yarıçapı).
Kısıtlar: Deb'in kısıtlı baskınlığı; ihlal derecesi kısıtların normalize aşımlarının toplamı (performans_uk).
Operatörler: sürekli genlerde SBX çaprazlama (η=15) ve polinom mutasyon (η=20, p=1/n); profil genlerinde tekdüze
çaprazlama ve rastgele yeniden seçim. Başlangıç nüfusu: Chupito karşılığı + Latin hiperküp.
Her değerlendirme veri setine yazılır (03_cikti/ga/veri_seti.csv): genler, senaryo değerleri, kısıtlar, nesil.
Senaryo PI'ları veri setinden sonradan hesaplanır (performans_uk.SENARYO).

Kullanım: py -3.12 ga.py --nufus 48 --nesil 30 --isci 6 [--devam]
"""
import argparse
import csv
import json
import os
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scipy.stats import qmc

import performans_uk as pu
import ucan_kanat_param as uk
from montaj import KOK

KLASOR = os.path.join(KOK, "03_cikti", "ga")
_KLASOR0 = KLASOR


def _kl(ad):
    """Koşunun çıktı klasörü. Varsayılan: yollar.py düzeni (03_cikti/ga/kosular/<ad>/ ya da koşunun mevcut deneyler/,
    iptal/ klasörü); KLASOR dışarıdan değiştirildiyse (ör. vekil_ga) eski düz düzen: KLASOR/<ad>.csv, KLASOR/yedek_<ad>/."""
    if KLASOR != _KLASOR0:
        return KLASOR
    import yollar
    return yollar.kosu_klasoru(ad) or os.path.join(KLASOR, "kosular", ad)


def _dosya(ad, ek):
    return os.path.join(_kl(ad), ad + ek)


def _yedek(ad):
    return os.path.join(KLASOR, "yedek_" + ad) if KLASOR != _KLASOR0 else os.path.join(_kl(ad), "yedek")


TARAMA = os.path.join(KOK, "03_cikti", "profil_tarama")
BURULMA_ARALIK = [(-3, 3), (-6, 2), (-8, 2)]               # kırılma, uç başı, uç (derece; kök 0°)
DIHEDRAL_ARALIK = [(-3, 3), (-15, 15), (-5, 60)]            # merkez, dış kanadın ilk paneli, uç kıvrımı (derece);
# merkez ve paneller sıfıra göre simetrik: pozitif ve negatif dihedral eş olasılıklı (kullanıcı kararı)
DIHEDRAL_FARK_ARALIK = [(-20, 20), (-20, 20)]                # A ve B'de bir önceki panele göre değişim (martı vb.)
WINGLET_ADLAR = ["h", "egim", "ok", "lam", "toe", "k"]
KUYRUK_ADLAR = ["h", "c", "lam", "ok"]                     # üst (u_) ve alt (a_) dikey kuyruk
MUTASYON_K = 2.0                                           # gen başına mutasyon olasılığı = MUTASYON_K / n
GOC_ORAN = 0.10                                            # her nesilde çocukların bu oranı göçmen (yeni tasarım)
IZLE = True                                                # her nesil sonunda ga_izle panolarını güncelle
GA_NCHORD, GA_SERIT = 6, 10.0                              # GA'da AVL çözünürlüğü (12 × 5 mm'ye göre C_Di ~%3 düşük,
                                                           # kararlılık türevleri aynı; Pareto cephesi sonda 12 × 5 ile yenilenir)


def kutuphane():
    oku_ = lambda ad: [r["profil"] for r in csv.DictReader(open(os.path.join(TARAMA, ad), encoding="utf-8"))]
    M, K = oku_("merkez_secilen.csv"), oku_("secilen.csv")
    if os.environ.get("GA_CST"):                           # --cst: CST profil GA'sının 20 profili (işçiler de görsün diye ortam değişkeni)
        C = list(csv.DictReader(open(os.path.join(KOK, "03_cikti", "cst_profil", "secilen.csv"), encoding="utf-8")))
        M = M + [r["profil"] for r in C if float(r["tc"]) >= CST_MERKEZ_TC]
        K = K + [r["profil"] for r in C if float(r["tc"]) <= CST_KANAT_TC]
    if os.environ.get("GA_CST2"):                          # CST v2: görev bazlı profiller (kök ck*, kanat cu*)
        d2 = os.path.join(KOK, "03_cikti", "cst_profil2")
        for gorev, liste in (("kok", M), ("kanat", K)):
            yol = os.path.join(d2, gorev, "secilen.csv")
            if os.path.exists(yol):
                liste += [r["profil"] for r in csv.DictReader(open(yol, encoding="utf-8"))]
    return M, K


CST_MERKEZ_TC, CST_KANAT_TC = 0.12, 0.16                   # CST profillerinden kök listesine / kanat listesine girenler


MERKEZ, KANAT = kutuphane()
SUREKLI = ([(k, uk.ARALIK[k]) for k in uk.ADLAR] + [(f"burulma{i+1}", a) for i, a in enumerate(BURULMA_ARALIK)]
           + [(f"dihedral{i+1}", a) for i, a in enumerate(DIHEDRAL_ARALIK)]
           + [(k, uk.ARALIK_EK[k]) for k in uk.ADLAR_EK]
           + [(f"dihedral_d{i+2}", a) for i, a in enumerate(DIHEDRAL_FARK_ARALIK)]
           + [(f"{o}_{k}", pu.au.KUYRUK_ARALIK[t][k]) for o, t in (("u", "ust"), ("a", "alt")) for k in KUYRUK_ADLAR])
KESIKLI = [("profil_kok", MERKEZ), ("profil_kirilma", KANAT), ("profil_ucbas", KANAT), ("profil_uc", KANAT)]
LO = np.array([a[0] for _, a in SUREKLI], float)
HI = np.array([a[1] for _, a in SUREKLI], float)


def coz(x, z):
    """Gen vektörü -> (planform P, kesit K)."""
    v = dict(zip([k for k, _ in SUREKLI], x))
    P = {k: float(v[k]) for k in uk.ADLAR + uk.ADLAR_EK}
    K = {"profil": [KESIKLI[i][1][int(z[i])] for i in range(4)],
         "burulma": [0.0] + [float(v[f"burulma{i+1}"]) for i in range(3)],
         "dihedral": [float(v[f"dihedral{i+1}"]) for i in range(3)],
         "dihedral_fark": [float(v["dihedral_d2"]), float(v["dihedral_d3"])],
         "winglet": {"h": 0.0},                       # ayrı winglet yok: uç kıvrımı (uç paneli dihedralı) ile
         "kuyruk": {t: {k: float(v[f"{o}_{k}"]) for k in KUYRUK_ADLAR} for o, t in (("u", "ust"), ("a", "alt"))}}
    return P, K


def chupito_genleri():
    ch = pu.au.chupito_param()
    v = {**{k: ch[k] for k in uk.ADLAR}, **uk.GEN_NOTR,           # dış kanat tek düz panel (geçiş noktaları nötr)
         "burulma1": 0, "burulma2": 0, "burulma3": 0, "dihedral1": 0, "dihedral2": 0, "dihedral3": 3,
         **{f"u_{k}": a for k, a in zip(KUYRUK_ADLAR, (114, 0.25, 0.6, 30))},     # Chupito: üst ~114 mm,
         **{f"a_{k}": a for k, a in zip(KUYRUK_ADLAR, (47, 0.25, 0.6, 30))}}      # alt ~47 mm kuyruk
    x = np.array([v[k] for k, _ in SUREKLI], float)
    # kök kütüphanesi %12+ profillerden oluşur; Chupito'nun simetrik NACA 0009 kökü orada yok: tohum bireyi en yakın
    # kalın kök (naca23018) ile kodlanır. Bu, Chupito'nun tanımı değil (Chupito: avl_ucan_kanat.KESIT_CHUPITO).
    z = np.array([MERKEZ.index("naca23018"), KANAT.index("mh60"), KANAT.index("mh60"), KANAT.index("mh60")])
    return np.clip(x, LO, HI), z


def ihlal(d):
    """Kısıt ihlal derecesi (0: uygun)."""
    if not d.get("neden"):
        return 0.0
    if "t_dk" not in d:                                   # performans hesaplanamadı (geometri, CG, AVL, işletme)
        sm = d.get("SM")
        boy = 5 * max(0.0, (d.get("boy_mm", 0.0) - pu.au.boy_max()) / pu.au.boy_max())
        return (10.0 if sm is None or not np.isfinite(sm) else 2.0 + abs(sm - 0.08) * 10) + boy
    v = 0.0
    if d.get("Cnb") is not None:
        v += max(0.0, (pu.CNB_MIN - d["Cnb"]) / pu.CNB_MIN)
    v += 1.0 if (d.get("Clb") is None or d["Clb"] >= 0) else max(0.0, (pu.CLB_MIN - d["Clb"]) / abs(pu.CLB_MIN))
    v += max(0.0, (abs(d.get("elevon_seyir", 0)) - pu.ELEVON_MAX) / pu.ELEVON_MAX)
    v += max(0.0, (0.85 - min(d.get("hacim_oran", 1), d.get("kalinlik_oran", 1))) / 0.85)
    v += d.get("ek_ihlal", 0.0)
    if GOVDE_HW_MAX and d.get("govde_hw") is not None:
        v += max(0.0, (d["govde_hw"] - GOVDE_HW_MAX) / GOVDE_HW_MAX)
    if DR_ZETA_MIN and d.get("zeta_dr") is not None:
        v += max(0.0, (DR_ZETA_MIN - d["zeta_dr"]) / DR_ZETA_MIN)
    v += d.get("fpv_acik", 0.0) or 0.0
    v += (d.get("firar_acik", 0.0) or 0.0) + (d.get("clb_acik", 0.0) or 0.0)
    v += 5 * max(0.0, (d.get("boy_mm", 0.0) - pu.au.boy_max()) / pu.au.boy_max())
    return v


def amaclar(d):
    if "t_dk" not in d:
        return np.full(4, np.inf)
    return np.array([-d["t_dk"], -d["menzil_km"], d["Vs"], d["Rmin"]])


# --- değerlendirme önbelleği ---
# Aynı tasarım (elitler, havuzdan gelen göçmenler, 0. nesil, tekrar eden koşular) yeniden hesaplanmaz. Anahtar: modelin
# imzası (değerlendirmeyi belirleyen kaynak dosyalar + GA çözünürlüğü) ve yuvarlanmış genler; model değişince imza
# değişir ve önbellek kendiliğinden geçersizleşir (eski imzaların klasörleri silinebilir).
ONBELLEK = os.path.join(KLASOR, "onbellek")
MODEL_DOSYALARI = ["performans_uk.py", "avl_ucan_kanat.py", "kutle.py", "ucan_kanat_param.py", "performans.py",
                   "avl_calistir.py"]
_IMZA = []


def model_imzasi():
    if not _IMZA:
        import hashlib
        import inspect
        h = hashlib.sha1()
        for f in MODEL_DOSYALARI:
            h.update(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), f), "rb").read())
        h.update(inspect.getsource(coz).encode())
        h.update(f"{GA_NCHORD} {GA_SERIT}".encode())
        import kutle                                       # SM aralığı CG yerleşimini ve geçerliliği belirler; GA_SM_ALT
        h.update(f"sm {kutle.SM_ARALIK}".encode())        # ortam değişkeniyle değişebildiği için imzaya girer
        if os.environ.get("GA_HD_EK_G"):                  # HD FPV ek kütlesi: ayrı önbellek
            h.update(f"hd {float(os.environ['GA_HD_EK_G'])}".encode())
        _IMZA.append(h.hexdigest()[:12])
    return _IMZA[0]


def _onbellek_yolu(x, z):
    import hashlib
    k = hashlib.sha1((" ".join(f"{v:.5g}" for v in x) + "|" + " ".join(str(int(v)) for v in z)).encode()).hexdigest()
    return os.path.join(ONBELLEK, model_imzasi(), k[:2], k + ".json")


GOVDE_HW_MAX = float(os.environ.get("GA_GOVDE_HW", "0")) or None   # merkez gövde yükseklik/genişlik üst sınırı
DR_ZETA_MIN = float(os.environ.get("GA_DR_ZETA", "0")) or None     # dutch roll sönümü alt sınırı (13 m/s – seyir arası en kötü)
FPV = bool(os.environ.get("GA_FPV"))                                # HD FPV (kamera + verici) burna sığmalı (yerlesim.py)
# Yatış kararlılığı payı: C_lβ < 0 tek başına −0.007 gibi neredeyse nötr tasarımları geçiriyordu (tt15 g200 genel lideri,
# Λo 35° + aşağı kıvrık uç). Chupito −0.017; GA_CLB_MAX verilirse C_lβ ≤ GA_CLB_MAX istenir (ör. −0.015).
CLB_MAX = float(os.environ.get("GA_CLB_MAX", "0")) or None
# Gövde firar oku: merkez gövdenin firarı kökte c0'dan kırılmada xk+ck'ya iner; c0 çok büyük, yk dar olunca gövde firar
# kenarının gerisine iğne gibi uzar (tt15 g200 liderleri: ~255 mm, ok ~79°). Firar oku atan((c0 − xk − ck)/yk) ≤
# GA_GOVDE_FIRAR_OK derece istenir (Chupito ~28°).
GOVDE_FIRAR_OK = float(os.environ.get("GA_GOVDE_FIRAR_OK", "0")) or None
_H_CH = []                                                          # (kök kalınlığı / 2·yk); ortam değişkeni: işçiler de görür


def _govde_hw(arg):
    """Önbelleğe dokunmadan gövde biçimi kısıtı: h/w > GOVDE_HW_MAX ise tasarım geçersiz ('balık' gövde)."""
    x, z = arg
    d = _degerlendir_ham(arg)
    if d.get("kalinlik_oran") is None:
        return d
    if not _H_CH:
        _H_CH.append(pu.au.chupito_gereksinim()["h_mm"])
    d = dict(d, govde_hw=d["kalinlik_oran"] * _H_CH[0] / (2 * x[_AD.index("yk")]))
    if GOVDE_HW_MAX and d["govde_hw"] > GOVDE_HW_MAX:
        d["neden"] = list(d.get("neden", [])) + [f"gövde h/w > {GOVDE_HW_MAX}"]
        d["gecerli"] = False
    if DR_ZETA_MIN and d.get("zeta_dr") is not None and d["zeta_dr"] < DR_ZETA_MIN:
        d["neden"] = list(d.get("neden", [])) + [f"dutch roll ζ < {DR_ZETA_MIN}"]
        d["gecerli"] = False
    c0, yk, xk, ck = (float(x[_AD.index(k)]) for k in ("c0", "yk", "xk", "ck"))
    uz = c0 - xk - ck                                     # gövde firarının kırılma firarı gerisine uzantısı, mm
    d = dict(d, govde_firar_ok=float(np.degrees(np.arctan2(uz, yk))))
    if GOVDE_FIRAR_OK and d["govde_firar_ok"] > GOVDE_FIRAR_OK:
        d["firar_acik"] = (uz - np.tan(np.radians(GOVDE_FIRAR_OK)) * yk) / c0
        d["neden"] = list(d.get("neden", [])) + [f"gövde firar oku > {GOVDE_FIRAR_OK:g}°"]
        d["gecerli"] = False
    if CLB_MAX and d.get("Clb") is not None and CLB_MAX < d["Clb"] < 0:
        d["clb_acik"] = (d["Clb"] - CLB_MAX) / abs(CLB_MAX)
        d["neden"] = list(d.get("neden", [])) + [f"C_lβ > {CLB_MAX:g} (yatış kararlılığı payı)"]
        d["gecerli"] = False
    if FPV and "t_dk" in d:
        import yerlesim
        P, K = coz(x, z)
        ok, a = yerlesim.on_yerlesim(P, K)
        # açık: 0 sığar; kamera sığıyor ama verici sığmıyor 0.5; kamera ancak x'te sığıyor (x − sınır)/50; hiç 2
        acik = 0.0 if ok else ((a["kamera_ilk_x"] - yerlesim.KAMERA_ON_MAX) / 50.0 if a.get("kamera_ilk_x") is not None
                                and a["kamera_ilk_x"] > yerlesim.KAMERA_ON_MAX else (0.5 if a.get("kamera_ilk_x") is not None else 2.0))
        d = dict(d, fpv_acik=acik)
        if acik > 0:
            d["neden"] = list(d.get("neden", [])) + ["HD FPV burna sığmıyor"]
            d["gecerli"] = False
    return d


def _degerlendir(arg):
    return _govde_hw(arg)


def _degerlendir_ham(arg):
    x, z = arg
    yol = _onbellek_yolu(x, z)
    if os.path.exists(yol):
        try:
            d = json.load(open(yol, encoding="utf-8"))
            if not (DR_ZETA_MIN and "t_dk" in d and "zeta_dr" not in d):   # dinamik kısıt açık, önbellekte ζ yok: yeniden
                return d
        except (OSError, ValueError):
            pass
    pu.au.NCHORD, pu.au.SERIT_MM = GA_NCHORD, GA_SERIT
    P, K = coz(x, z)
    klasor = os.path.join(pu.KLASOR, f"is_{os.getpid()}")
    try:
        d = pu.degerlendir(P, K, klasor=klasor)
    except Exception as e:                                # tek bir tasarımın hatası GA'yı durdurmasın
        return {"gecerli": False, "neden": [f"hata: {e}"]}   # hatalar önbelleğe yazılmaz
    if "t_dk" in d:                                       # yanal modlar (AVL'nin yazdığı st dosyalarından, ek koşu yok)
        try:
            import dinamik
            d.update(dinamik.dr_kisit(d, P, K, klasor) or {})
        except Exception:
            pass
    os.makedirs(os.path.dirname(yol), exist_ok=True)
    gecici = f"{yol}.{os.getpid()}"
    json.dump(d, open(gecici, "w", encoding="utf-8"), default=float)
    try:
        os.replace(gecici, yol)
    except PermissionError:                               # paralel koşu aynı tasarımı aynı anda yazıyor (Windows)
        try:
            os.remove(gecici)
        except OSError:
            pass
    return d


# --- NSGA-II ---
def baskin(a, b, va, vb):
    if va == 0 and vb == 0:
        return np.all(a <= b) and np.any(a < b)
    if va == 0 or vb == 0:
        return va == 0
    return va < vb


def siralama(F, V):
    n = len(F)
    S = [[] for _ in range(n)]; c = np.zeros(n, int); cephe = [[]]
    for i in range(n):
        for j in range(n):
            if i != j:
                if baskin(F[i], F[j], V[i], V[j]):
                    S[i].append(j)
                elif baskin(F[j], F[i], V[j], V[i]):
                    c[i] += 1
        if c[i] == 0:
            cephe[0].append(i)
    k = 0
    while cephe[k]:
        yeni = []
        for i in cephe[k]:
            for j in S[i]:
                c[j] -= 1
                if c[j] == 0:
                    yeni.append(j)
        k += 1; cephe.append(yeni)
    rank = np.zeros(n, int)
    for k, f in enumerate(cephe):
        rank[f] = k
    return rank, cephe[:-1]


def kalabalik(F, idx):
    d = np.zeros(len(idx))
    if len(idx) <= 2:
        return d + np.inf
    G = F[idx]
    G = np.where(np.isfinite(G), G, 1e9)
    for m in range(G.shape[1]):
        o = np.argsort(G[:, m]); aralik = G[o[-1], m] - G[o[0], m] + 1e-12
        d[o[0]] = d[o[-1]] = np.inf
        d[o[1:-1]] += (G[o[2:], m] - G[o[:-2], m]) / aralik
    return d


def kalabalik_ortak(F, X, idx):
    """Kalabalık mesafesi amaç uzayında ve gen uzayında (aralığa göre normalize) toplanır: aynı amaç değerlerine
    farklı geometriyle ulaşan tasarımlar da korunur (çeşitlilik)."""
    U = (np.asarray(X, float) - LO) / (HI - LO)
    return kalabalik(F, idx) + kalabalik(U, idx)


def sec_hayatta(F, V, N, X=None):
    rank, cephe = siralama(F, V)
    secilen = []
    for f in cephe:
        if len(secilen) + len(f) <= N:
            secilen += f
        else:
            d = kalabalik(F, f) if X is None else kalabalik_ortak(F, X, f)
            secilen += [f[i] for i in np.argsort(-d)[:N - len(secilen)]]
            break
    return np.array(secilen), rank


REZERV_ORAN = 0.3   # her nesilde nüfusun bu oranı, seçilenlerden gen uzayında en uzak tasarımlara ayrılır (uygun
                    # olmasalar da): tek bir uygun atanın nüfusu ele geçirmesini önler (temel_tarama_2'de 5. nesilde
                    # gen yayılımı 0.026'ya çöktü, nüfus ilk bulunan uygun atanın tek ailesine döndü)


NIS_SIGMA, NIS_K = 0.6, 10   # temizleme (Pétrowski): gen uzayında (0–1 ölçekli) σ yarıçaplı her nişte en çok K tasarım
                             # (temel_tarama_3'te rezerv tek başına yetmedi: 10. nesilde geçerlilerin yayılımı 0.031)


def temizleme(sira, X, n, sigma=None, k=None):
    """Sıralı adaylardan (iyiden kötüye) n tane: her niş en çok k üye alır; fazlası temizlenir ve yalnız yer kalırsa
    sıralarıyla eklenir. Tek bir ailenin nüfusu doldurmasını önler, açılan yerlere başka bölgelerin en iyileri girer."""
    sigma = NIS_SIGMA if sigma is None else sigma; k = NIS_K if k is None else k
    U = (np.asarray(X) - LO) / (HI - LO)
    merkez, say, kazanan, temiz = [], [], [], []
    for i in sira:
        if merkez:
            d = np.linalg.norm(U[merkez] - U[i], axis=1); c = int(np.argmin(d))
            if d[c] < sigma:
                if say[c] < k:
                    say[c] += 1; kazanan.append(i)
                else:
                    temiz.append(i)
                if len(kazanan) == n:
                    break
                continue
        merkez.append(i); say.append(1); kazanan.append(i)
        if len(kazanan) == n:
            break
    return np.array((kazanan + temiz)[:n], int)


def cesitlilik_rezervi(secilen, X, n):
    """Seçilmeyenler arasından, seçilenlere (ve birbirine) gen uzayında en uzak n tasarım (maximin)."""
    U = (np.asarray(X) - LO) / (HI - LO)
    kalan = [i for i in range(len(U)) if i not in set(secilen)]
    if not kalan or n <= 0:
        return []
    d = np.min(np.linalg.norm(U[kalan][:, None, :] - U[list(secilen)][None, :, :], axis=2), axis=1)
    rez = []
    for _ in range(min(n, len(kalan))):
        j = int(np.argmax(d)); rez.append(kalan[j]); d[j] = -1
        d = np.minimum(d, np.linalg.norm(U[kalan] - U[kalan[j]], axis=1)); d[[kalan.index(r) for r in rez]] = -1
    return rez


def turnuva(rank, kd, rng):
    i, j = rng.integers(0, len(rank), 2)
    if rank[i] != rank[j]:
        return i if rank[i] < rank[j] else j
    return i if kd[i] > kd[j] else j


def sbx(a, b, rng, eta=15.0, pc=0.9):
    c1, c2 = a.copy(), b.copy()
    if rng.random() > pc:
        return c1, c2
    for k in range(len(a)):
        if rng.random() < 0.5 and abs(a[k] - b[k]) > 1e-12:
            u = rng.random()
            beta = (2 * u) ** (1 / (eta + 1)) if u <= 0.5 else (1 / (2 * (1 - u))) ** (1 / (eta + 1))
            c1[k] = 0.5 * ((1 + beta) * a[k] + (1 - beta) * b[k])
            c2[k] = 0.5 * ((1 - beta) * a[k] + (1 + beta) * b[k])
    return np.clip(c1, LO, HI), np.clip(c2, LO, HI)


def mutasyon(x, rng, eta=20.0):
    x = x.copy(); p = MUTASYON_K / len(x)
    for k in range(len(x)):
        if rng.random() < p:
            u, d = rng.random(), HI[k] - LO[k]
            dq = (2 * u) ** (1 / (eta + 1)) - 1 if u < 0.5 else 1 - (2 * (1 - u)) ** (1 / (eta + 1))
            x[k] = np.clip(x[k] + dq * d, LO[k], HI[k])
    return x


OPERATOR = "sbx"        # "sbx" (eski: gen gen ara değer) ya da "modul" (yapı blokları bütün olarak aktarılır)
SBX_ETA, MUT_ETA = 15.0, 20.0
MODUL_MUT = 0.1         # "modul": çocukların bu oranında rastgele bir blok tümden yeniden örneklenir
# yapı blokları: çocuk her bloğu bütün olarak bir ebeveynden alır (A'nın gövdesi + B'nin kanadı + C'nin dihedralı ...).
# temel_tarama_1–5'te SBX genleri ebeveynlerin arasına koyuyor, gen alışverişi yapmıyordu: aynı aileden ebeveynler aynı
# gövdeyi ve dihedralı üretti ("yeterince karma yok").
MODULLER = {"gövde": ["c0", "yk", "xk", "p", "d"], "dış kanat": ["ck", "Lo", "lam", "yt_f", "eps"],
            "burulma": ["burulma1", "burulma2", "burulma3"],
            "dihedral": ["dihedral1", "dihedral2", "dihedral3", "fa", "fg", "dihedral_d2", "dihedral_d3"],
            "üst kuyruk": ["u_h", "u_c", "u_lam", "u_ok"], "alt kuyruk": ["a_h", "a_c", "a_lam", "a_ok"]}
_AD = [k for k, _ in SUREKLI]
_MODUL_IX = [[_AD.index(k) for k in v] for v in MODULLER.values()]


def caprazla(a, b, rng):
    """Çaprazlama: OPERATOR = 'modul' iken her blok bütün olarak ebeveynlerden birinden gelir (iki çocuk tümleyen), sonra
    blok içinde SBX (η = SBX_ETA); 'sbx' iken eski gen gen SBX."""
    if OPERATOR != "modul":
        return sbx(a, b, rng, eta=SBX_ETA)
    c1, c2 = a.copy(), b.copy()
    for ix in _MODUL_IX:
        if rng.random() < 0.5:
            c1[ix], c2[ix] = b[ix], a[ix]
    return sbx(c1, c2, rng, eta=SBX_ETA)


def blok_mutasyonu(x, rng):
    if OPERATOR == "modul" and rng.random() < MODUL_MUT:
        ix = _MODUL_IX[int(rng.integers(len(_MODUL_IX)))]
        x = x.copy(); x[ix] = LO[ix] + rng.random(len(ix)) * (HI[ix] - LO[ix])
    return x


def kesikli_cocuk(a, b, rng, p=0.1):
    z = np.where(rng.random(len(a)) < 0.5, a, b)
    for i in range(len(z)):
        if rng.random() < p:
            z[i] = rng.integers(0, len(KESIKLI[i][1]))
    return z


def kaydet(yol, nesil, x, z, d):
    satir = {"nesil": nesil, **dict(zip([k for k, _ in SUREKLI], np.round(x, 4))),
             **{KESIKLI[i][0]: KESIKLI[i][1][int(z[i])] for i in range(len(KESIKLI))},
             **{k: (round(v, 5) if isinstance(v, float) else v) for k, v in d.items()
                if k not in ("neden", "elevon_aralik")},
             "neden": "; ".join(d.get("neden", [])), "ihlal": round(ihlal(d), 4)}
    yeni = not os.path.exists(yol)
    alanlar = ANAHTARLAR
    with open(yol, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, alanlar, extrasaction="ignore")
        if yeni:
            w.writeheader()
        w.writerow(satir)


ANAHTARLAR = (["nesil"] + [k for k, _ in SUREKLI] + [k for k, _ in KESIKLI]
              + ["gecerli", "ihlal", "neden", "kutle_g", "S_m2", "AR", "MAC_mm", "Xnp_mm", "SM", "CL_seyir", "V_seyir", "P_seyir_W", "RC_max", "gamma_max", "t_1000_s", "E_1000_Wh", "boy_mm", "Cnb",
                 "Clb", "spiral", "elevon_seyir", "LD_seyir", "t_dk", "menzil_km", "Vs", "Rmin", "CLmax", "Emax",
                 "LDmax", "CL_Emax", "CL_LDmax", "hacim_oran", "kalinlik_oran", "govde_hw", "zeta_dr", "wn_dr", "V_dr", "ek_ihlal", "eps_uc", "balast_g",
                 "Winglet_alan_m2", "Winglet_AR", "Winglet_veter_mm", "Ust_kuyruk_alan_m2", "Ust_kuyruk_AR",
                 "Ust_kuyruk_veter_mm", "Alt_kuyruk_alan_m2", "Alt_kuyruk_AR", "Alt_kuyruk_veter_mm", "fpv_acik", "govde_firar_ok"])   # yeni sütunlar SONA (dal eski kaydı kopyalar)


# --- yakınsama ve durdurma ---
# Hipervolüm: geçerli tasarımların (birikimli arşiv) Pareto cephesinin, Chupito'ya göre normalize amaç uzayında sabit bir
# kutunun ne kadarını baskıladığı (Monte Carlo, her nesilde aynı örnek noktalar: farklar gürültüsüz, değer azalmaz).
# Amaçlar en küçüklenir: (−t/t_ref, −R/R_ref, V_s/V_s,ref, R_min/R_min,ref); kutu [−2, −2, 0.5, 0.4] … [−0.5, −0.5, 1.5, 1.5]
# (referans noktası: Chupito'nun yarı süre/menzili, 1.5 katı stall hızı ve dönüş yarıçapı).
# Durdurma: son DURDUR_PENCERE nesilde hipervolüm göreli HV_ESIK'ten ve her senaryonun (ve genelin) en iyi PI'sı PI_ESIK'ten
# az arttıysa evrim durgunlaşmıştır (PI_ESIK, modelin tasarımları ayırt etme belirsizliğinin altında: süre ~%3, menzil ~%2).
DURDUR_PENCERE, HV_ESIK, PI_ESIK = 15, 0.005, 0.01
_HV_ALT, _HV_UST = np.array([-2.0, -2.0, 0.5, 0.4]), np.array([-0.5, -0.5, 1.5, 1.5])
_HV_ORNEK = []


def hipervolum(Fn, n=100000):
    """Fn: normalize amaçlar (en küçüklenir), satır başına tasarım. Kutunun baskılanan oranı (0–1)."""
    if not _HV_ORNEK:
        _HV_ORNEK.append(_HV_ALT + np.random.default_rng(0).random((n, 4)) * (_HV_UST - _HV_ALT))
    S = _HV_ORNEK[0]
    Fn = np.asarray(Fn, float)
    Fn = Fn[np.all(Fn < _HV_UST, axis=1)]
    if not len(Fn):
        return 0.0
    bask = np.zeros(len(S), bool)
    for i in range(0, len(Fn), 50):
        bask |= np.any(np.all(Fn[i:i + 50, None, :] <= S[None, :, :], axis=2), axis=0)
    return float(bask.mean())


def yakinsama_durumu(ad):
    """Birikimli geçerli arşivden: hipervolüm ve her senaryonun en iyi PI'sı."""
    import ga_izle as gi
    R = [r for r in gi.oku(ad) if r["gecerli"] and isinstance(r.get("t_dk"), float)]
    if not R:
        return 0.0, {}
    ref = gi.ref_degerler(R)
    Fn = np.array([[-r["t_dk"] / ref["t_dk"], -r["menzil_km"] / ref["menzil_km"], r["Vs"] / ref["Vs"],
                    r["Rmin"] / ref["Rmin"]] for r in R])
    pis = {s: float(max(gi.pi_hesap(r, ref, w) for r in R)) for s, w in gi.senaryolar().items()}
    return hipervolum(Fn), pis


def durgun_mu(gecmis):
    """gecmis: [(nesil, hv, {senaryo: en iyi PI})]; son pencerede iyileşme eşiklerin altındaysa (True, açıklama)."""
    if len(gecmis) <= DURDUR_PENCERE:
        return False, ""
    (g0, hv0, p0), (g1, hv1, p1) = gecmis[-1 - DURDUR_PENCERE], gecmis[-1]
    if hv1 <= 0 or not p0:
        return False, ""
    d_hv = (hv1 - hv0) / max(hv0, 1e-9)
    d_pi = max(p1[s] - p0.get(s, -np.inf) for s in p1)
    return (d_hv < HV_ESIK and d_pi < PI_ESIK), f"{g0}→{g1}: hipervolüm +{100 * d_hv:.2f} %, en büyük PI artışı {d_pi:+.4f}"


def _durum_yaz(ad, g, X, Z, F, V, rng, ayar):
    """Nesil sonu kontrol noktası: kaldığı yerden devam (--devam) için nüfus, rastgele üreteç durumu ve ayarlar."""
    yol = _dosya(ad, "_durum.json")
    json.dump({"nesil": g, "X": np.asarray(X).tolist(), "Z": np.asarray(Z).tolist(), "F": np.asarray(F).tolist(),
               "V": np.asarray(V).tolist(), "rng": rng.bit_generator.state, "ayar": ayar}, open(yol + ".tmp", "w"))
    os.replace(yol + ".tmp", yol)
    if g % YEDEK_ARALIK == 0:                          # yedek: kontrol noktası üzerine yazılsa da bu nesle dönülebilir
        import shutil
        os.makedirs(_yedek(ad), exist_ok=True)
        shutil.copyfile(yol, os.path.join(_yedek(ad), f"durum_{g}.json"))


YEDEK_ARALIK = 5


def _dal_kur(kaynak, g, ad):
    """Deney dalı: kaynak koşunun g. nesil kontrol noktası (g yoksa son nokta) ve o nesle kadarki kaydı <ad> adıyla
    kopyalanır; dal oradan kendi tohumu ve ayarlarıyla sürer (hipervolüm aynı geçmişten hesaplanır)."""
    import csv
    yol = (os.path.join(_yedek(kaynak), f"durum_{g}.json") if g is not None
           else _dosya(kaynak, "_durum.json"))
    S = json.load(open(yol))
    g = int(S["nesil"])
    S["ayar"]["gecmis"] = [h for h in S["ayar"].get("gecmis", []) if h[0] <= g]
    S["ayar"]["dal"] = {"kaynak": kaynak, "nesil": g}
    os.makedirs(_kl(ad), exist_ok=True)
    json.dump(S, open(_dosya(ad, "_durum.json"), "w"))
    with open(_dosya(kaynak, ".csv"), newline="", encoding="utf-8") as fi, \
            open(_dosya(ad, ".csv"), "w", newline="", encoding="utf-8") as fo:
        r, w = csv.reader(fi), csv.writer(fo)
        bas = next(r)
        w.writerow(ANAHTARLAR if ANAHTARLAR[:len(bas)] == bas else bas)     # eski başlık önekse yeni sütunlar eklenir
        w.writerows(s for s in r if int(s[0]) <= g)


def calistir(nufus, nesil, isci, tohum=1, ad="veri_seti", baslangic=None, mod="performans", devam=False,
             nesil0=None, chupito=True, dal=None, dal_nesil=None):
    """baslangic: uygun bölge taramasının adı ('+' ile birden çok); verilirse 0. nesil oradaki geçerli tasarımlardan
    gen uzayında birbirine en uzak olanlardır ve göçmenler de o havuzdan gelir; verilmezse Latin hiperküp.
    nesil0: hazır bir 0. nesil kaydı (ör. nesil0_100); verilirse 0. nesil doğrudan o kayıttaki tasarımlardır.
    mod = 'cesitlilik': uygunluk araması; geçerli tasarımların amaçları eşit sayılır, aralarında seçimi yalnız gen
    uzayındaki uzaklık belirler (uygun bölgenin farklı köşelerine yayılmış geçerli tasarımlar); geçersizler ihlale göre.
    devam: <ad>_durum.json'daki son nesilden 'nesil' kadar daha ilerler (kayıt silinmez; ayarlar, ör. mutasyon ve
    göç oranı, aradaki yorumdan sonra değiştirilebilir). Her nesil sonunda kontrol noktası yazılır."""
    amac = (lambda d: np.zeros(4) if ihlal(d) == 0 else np.full(4, np.inf)) if mod == "cesitlilik" else amaclar
    os.makedirs(_kl(ad), exist_ok=True)
    yol = _dosya(ad, ".csv")
    ayar = {"nufus": nufus, "tohum": tohum, "baslangic": baslangic, "mod": mod, "nesil0": nesil0, "chupito": chupito,
            "faz_a": FAZ_A, "operator": OPERATOR, "sbx_eta": SBX_ETA, "mut_eta": MUT_ETA, "modul_mut": MODUL_MUT, "nis_k": NIS_K, "nis_sigma": NIS_SIGMA,
            "MUTASYON_K": MUTASYON_K, "GOC_ORAN": GOC_ORAN, "eps_nabiz": EPS_NABIZ, "nabiz_aralik": NABIZ_ARALIK,
            "nabiz_sure": NABIZ_SURE, "idea_pay": IDEA_PAY, "idea_esik": IDEA_ESIK, "on_eleme": ON_ELEME, "cst": bool(os.environ.get("GA_CST")), "cst2": bool(os.environ.get("GA_CST2")), "govde_hw_max": GOVDE_HW_MAX, "dr_zeta_min": DR_ZETA_MIN, "fpv": FPV, "clb_max": CLB_MAX, "govde_firar_ok": GOVDE_FIRAR_OK, "hd_ek_g": float(os.environ.get("GA_HD_EK_G", "0")),
            "aralik": {k: [float(LO[i]), float(HI[i])] for i, k in enumerate(_AD)}}
    rng = np.random.default_rng(tohum)
    goc_havuz = None
    if dal:
        _dal_kur(dal, dal_nesil, ad)
        devam = True
    if devam:
        S = json.load(open(_dosya(ad, "_durum.json")))
        g0 = int(S["nesil"]); X, Z = np.array(S["X"]), np.array(S["Z"]).astype(int)
        F, V = np.array(S["F"], float), np.array(S["V"], float)
        if not dal:
            rng.bit_generator.state = S["rng"]           # dal: kaynağın üreteci değil kendi tohumu (dallar ayrışsın)
        baslangic = baslangic or S["ayar"].get("baslangic")
        if "eps0" in S["ayar"]:
            ayar["eps0"] = S["ayar"]["eps0"]
        if "eps_son" in S["ayar"]:
            ayar["eps_son"] = S["ayar"]["eps_son"]   # ε ufku ilk koşudan sabit: nesil sınırı değişse de ε yeniden açılmaz
        for k in ("gecmis", "dal", "nabiz_basla"):
            if k in S["ayar"]:
                ayar[k] = S["ayar"][k]
        if baslangic:
            import uygun_bolge
            goc_havuz = uygun_bolge.cesitli_baslangic(baslangic, 10**6, tohum)
        D = [None] * len(X)
        t0 = time.time()
        with ProcessPoolExecutor(isci) as ex:
            if dal:                                       # dal: kısıt/kütle ayarı değişmiş olabilir -> ebeveynler yeniden
                D = list(ex.map(_degerlendir, zip(X, Z)))
                F = np.array([amac(d) for d in D]); V = np.array([ihlal(d) for d in D])
                _durum_yaz(ad, g0, X, Z, F, V, rng, ayar)
                print(f"dal: ebeveynler yeniden değerlendirildi, geçerli {int((V == 0).sum())}/{len(V)}, "
                      f"{time.time()-t0:.0f} s", flush=True)
            X, Z, F, V = _nesiller(ex, g0, nesil, nufus, X, Z, D, F, V, rng, goc_havuz, amac, yol, ad, ayar, t0)
        return yol
    if os.path.exists(yol):
        os.remove(yol)
    x0, z0 = chupito_genleri()
    if nesil0:
        import ga_izle
        R0 = [r for r in ga_izle.oku(nesil0) if r["gecerli"]]          # yalnız geçerli tasarımlar
        X = [np.clip(np.array([r[k] for k, _ in SUREKLI], float), LO, HI) for r in R0][:nufus]
        Z = [np.array([KESIKLI[i][1].index(r[KESIKLI[i][0]]) for i in range(len(KESIKLI))]) for r in R0][:nufus]
        if baslangic:
            import uygun_bolge
            goc_havuz = uygun_bolge.cesitli_baslangic(baslangic, 10**6, tohum)
    elif baslangic:
        import uygun_bolge
        Xb, Zb = uygun_bolge.cesitli_baslangic(baslangic, nufus - 1, tohum)
        X, Z = [x0] + list(Xb), [z0] + list(Zb)
        Xh, Zh = uygun_bolge.cesitli_baslangic(baslangic, 10**6, tohum)   # tüm geçerliler (yetmezse en az ihlalliler)
        goc_havuz = (Xh, Zh)
    else:
        # tamamen rastgele başlangıç; chupito=False iken Chupito nüfusa konmaz (tek uygun ata nüfusu ele geçirmesin)
        n_r = nufus - 1 if chupito else nufus
        X = ([x0] if chupito else []) + list(qmc.scale(qmc.LatinHypercube(d=len(LO), seed=tohum).random(n_r), LO, HI))
        Z = ([z0] if chupito else []) + [np.array([rng.integers(0, len(k[1])) for k in KESIKLI]) for _ in range(n_r)]
    t0 = time.time()
    with ProcessPoolExecutor(isci) as ex:
        D = list(ex.map(_degerlendir, zip(X, Z)))
        for x, z, d in zip(X, Z, D):
            kaydet(yol, 0, x, z, d)
        X, Z = np.array(X), np.array(Z)
        F = np.array([amac(d) for d in D]); V = np.array([ihlal(d) for d in D])
        _durum_yaz(ad, 0, X, Z, F, V, rng, ayar)
        print(f"nesil 0: geçerli {int((V == 0).sum())}/{len(V)}, {time.time()-t0:.0f} s", flush=True)
        X, Z, F, V = _nesiller(ex, 0, nesil, nufus, X, Z, D, F, V, rng, goc_havuz, amac, yol, ad, ayar, t0)
    return yol


EPS_SON = None      # ε ufku (None: ilk koşunun son nesli; kontrol noktasında saklanır)
EPS_ORAN = 0.2      # ε-kısıt: ε, koşunun bu oranında sıfıra iner (sonrası kesin Deb kuralı)
EPS_MAX = 0.1       # ε'nin üst sınırı (normalize ihlal; ~%10 kısıt aşımı). temel_tarama_1'de sınırsız ε (~1) GA'nın
                    # C_nβ, iç hacim ve kuyruk biçimi kısıtlarını kalıcı olarak gevşetmesine yol açtı (16 nesilde 0 geçerli)


def _eps(V, g, g_son):
    """ε-kısıt yöntemi (Takahama ve Sakai): ihlali ε'nin altındaki tasarımlar seçimde uygun sayılır ve performansıyla
    yarışır; ε, 0. nesildeki ihlallerin %20'lik değerinden (en çok EPS_MAX) başlayıp koşunun EPS_ORAN'ında sıfıra iner. Uygun tasarım
    nadirken rastgele ilk bulunan zayıf uygun atanın nüfusu ele geçirmesini önler; iyi ama sınıra yakın tasarımlar
    uygun bölgeye doğru evrilebilir. Kayıttaki ihlal değişmez."""
    if not hasattr(_eps, "e0"):
        v = V[(V > 0) & np.isfinite(V)]
        _eps.e0 = min(EPS_MAX, float(np.percentile(v, 20))) if len(v) else 0.0
    tc = max(1.0, EPS_ORAN * g_son)
    return _eps.e0 * max(0.0, 1 - g / tc) ** 2


FAZ_A = 0   # iki fazlı evrim: ilk FAZ_A nesil keşif (performansa bakılmaz; uygun/uygunluğa yakın tasarımlar arasında seçimi
            # yalnız gen uzayındaki uzaklık belirler: birbirinden farklı uygun aileler bulunur), sonra performans.
            # temel_tarama_4'te geçerlilerin hepsi ilk atanın gövdesi ve dihedralıyla kaldı (y_k 111–114, x_k 275–278)


def _amac_kesif(d):
    return np.zeros(4) if "t_dk" in d else np.full(4, np.inf)


EPS_NABIZ = 0.0     # ε nabzı: her NABIZ_ARALIK nesilde bir, NABIZ_SURE nesil boyunca ε en az bu değere açılır (0: kapalı).
NABIZ_ARALIK, NABIZ_SURE = 5, 2   # temel_tarama_10'da 64–65. nesillerde kazara açılan ε (0.046) iki nesilde genel PI'yı
                                  # 0.689'dan 0.695'e taşıdı; temiz yol 0.695'i ancak 82. nesilde geçti (tek gözlem)
IDEA_PAY = 0.0      # IDEA (Singh, Isaacs, Ray ve Smith 2008): nüfusun bu payı, ihlali IDEA_ESIK'in altındaki uygunsuz
IDEA_ESIK = 0.05    # tasarımlara ayrılır (en iyi tasarımlar kısıt sınırında; sınırın iki yanından aranır). 0: kapalı
DURDURMA = True     # yakınsama ölçütüyle durma (deney dallarında kapatılır: dallar aynı nesil sayısıyla karşılaştırılır)

# --genis: temel_tarama_10'da aralık sınırına dayanan genlerin aralıkları genişletilir (temel_tarama_11).
# Λo 35 → 45°, d 45 → 70 mm, y_k 40 → 25 mm, üst kuyruk λ 0.3 → 0.2 ve h 150 → 200 mm. Alt kuyruk aralığı olduğu gibi
# (GA onu zaten küçültüyor; a_ok sınırı anlamsız). Model dosyalarına dokunulmaz: yalnız GA'nın arama kutusu büyür.
GENIS = {"Lo": (-15, 45), "d": (3, 70), "yk": (25, 140), "u_lam": (0.2, 1.0), "u_h": (0, 200)}


def genislet():
    for k, (lo, hi) in GENIS.items():
        i = _AD.index(k)
        LO[i], HI[i] = lo, hi


# --on_eleme: uygunluk ön elemesi. Çocuk, değerlendirilmeden önce geçmiş değerlendirmelerin (temel_tarama_10, deney1 ve
# koşunun kendisi; her nesil eklenir) gen uzayındaki en yakın ON_K komşusuna bakılır: hepsi geçersizse ve komşular
# yakınsa (k. komşu uzaklığı < ON_DMAX, 0–1 ölçekli gen uzayında RMS) çocuk ON_SANS olasılığı dışında atılır ve
# yerine yenisi üretilir. Sınama (tt10 → deney1 çocukları, genişletilmiş kutu, ON_DMAX 0.4): geçersizlerin %44'ü elenir,
# geçerlilerin %0.3'ü kaybolur, kalanlarda geçerli oranı %21 → %32. ON_DMAX 0.3'te etki yarıya iner (uzak bölgeye dokunmaz).
ON_ELEME = False
ON_K, ON_DMAX, ON_SANS = 10, 0.4, 0.1
ON_KAYNAK = ["temel_tarama_10", "temel_tarama_11"] + [f"deney1_{k}_t{t}" for k in ("deb", "nabiz", "idea") for t in (1, 2)]
_OE = {}


def _oe_yukle(ad):
    X, Z, y = [], [], []
    for a in dict.fromkeys(ON_KAYNAK + [ad]):
        f = os.path.join(KLASOR, a + ".csv") if KLASOR != _KLASOR0 else _dosya(a, ".csv")
        if not os.path.exists(f):
            continue
        g_min = 101 if a.startswith("deney1_") else 0          # dallar 0–100'ü temel_tarama_10'dan kopyalar
        for r in csv.DictReader(open(f, encoding="utf-8")):
            try:
                if int(r["nesil"]) < g_min:
                    continue
                X.append([float(r[k]) for k in _AD])
                Z.append([KESIKLI[i][1].index(r[KESIKLI[i][0]]) for i in range(len(KESIKLI))])
                y.append(r["gecerli"] == "True")
            except (ValueError, KeyError):
                pass
    _OE.update(A=(np.clip(np.array(X), LO, HI) - LO) / (HI - LO), y=np.array(y, bool))   # aralık daraldıysa kırp
    print(f"ön eleme: {len(y)} geçmiş değerlendirme ({int(np.sum(y))} geçerli)", flush=True)


def _oe_ekle(Xn, Dn):
    _OE["A"] = np.r_[_OE["A"], (np.asarray(Xn) - LO) / (HI - LO)]
    _OE["y"] = np.r_[_OE["y"], [bool(d.get("gecerli")) for d in Dn]]


def _oe_ret(x):
    """Komşuların hepsi geçersiz ve yakın mı (atılmaya aday)."""
    b = (x - LO) / (HI - LO)
    d = np.sqrt(((_OE["A"] - b) ** 2).mean(1))
    j = np.argpartition(d, ON_K)[:ON_K]
    return (not _OE["y"][j].any()) and d[j].max() < ON_DMAX


def _nabiz(g, ayar):
    """ε nabzı açık mı: ayar['nabiz_basla']'dan sonra her NABIZ_ARALIK nesilin ilk NABIZ_SURE nesli."""
    if EPS_NABIZ <= 0:
        return False
    k = (g - ayar.setdefault("nabiz_basla", g)) % NABIZ_ARALIK
    return k < NABIZ_SURE


def _idea_sec(FA, VA, XA, secilen, n):
    """Seçilmeyenler arasında ihlali (0, IDEA_ESIK] olan tasarımlardan, amaçlara göre (uygunmuş gibi) en iyi n'i."""
    if n <= 0:
        return []
    alinan = set(int(i) for i in secilen)
    aday = [i for i in range(len(VA)) if i not in alinan and 0 < VA[i] <= IDEA_ESIK and np.all(np.isfinite(FA[i]))]
    if not aday:
        return []
    s, _ = sec_hayatta(FA[aday], np.zeros(len(aday)), min(n, len(aday)), XA[aday])
    return [aday[i] for i in s]


def _nesiller(ex, g0, nesil, nufus, X, Z, D, F, V, rng, goc_havuz, amac, yol, ad, ayar, t0):
    amac_p = amac
    if ON_ELEME and not _OE:
        _oe_yukle(ad)
    if True:
        for g in range(g0 + 1, g0 + nesil + 1):
            faz_a = ayar.get("faz_a", FAZ_A)
            amac = _amac_kesif if g <= faz_a else amac_p
            if g == faz_a + 1 and faz_a > 0 and all(d is not None for d in D):
                F = np.array([amac(d) for d in D])          # faz B'ye geçiş: nüfusun amaçları performansa döner
            elif g <= faz_a:
                F = np.array([amac(d) if d is not None else np.zeros(4) for d in D])
            if "eps0" in ayar:
                _eps.e0 = ayar["eps0"]                     # devam: ε programı kontrol noktasından
            e = _eps(V, g, ayar.setdefault("eps_son", EPS_SON or g0 + nesil)); ayar["eps0"] = _eps.e0
            nabiz = _nabiz(g, ayar)
            if nabiz:
                e = max(e, EPS_NABIZ)
            e_ebeveyn = max(e, IDEA_ESIK) if IDEA_PAY > 0 else e   # IDEA üyeleri ebeveyn seçiminde uygun sayılır
            rank, cephe = siralama(F, np.where(V <= e_ebeveyn, 0.0, V))
            kd = np.zeros(len(F))
            for f in cephe:
                kd[f] = kalabalik_ortak(F, X, f)
            Xc, Zc = [], []
            n_ret = 0
            while len(Xc) < nufus:
                n_r = int(round(REZERV_ORAN * nufus)) if g > 1 else 0   # son n_r üye çeşitlilik rezervi
                if n_r and rng.random() < REZERV_ORAN:                 # rezerv de ürer (yoksa turnuvada hep kaybeder)
                    a, b = (int(v) for v in rng.integers(len(X) - n_r, len(X), 2))
                else:
                    a, b = turnuva(rank, kd, rng), turnuva(rank, kd, rng)
                c1, c2 = caprazla(X[a], X[b], rng)
                m1, m2 = blok_mutasyonu(mutasyon(c1, rng, MUT_ETA), rng), blok_mutasyonu(mutasyon(c2, rng, MUT_ETA), rng)
                k1, k2 = kesikli_cocuk(Z[a], Z[b], rng), kesikli_cocuk(Z[b], Z[a], rng)
                for m, k in ((m1, k1), (m2, k2)):
                    if ON_ELEME and n_ret < 20 * nufus and _oe_ret(m) and rng.random() >= ON_SANS:
                        n_ret += 1                              # öngörülen geçersiz: değerlendirmeden at
                        continue
                    Xc.append(m); Zc.append(k)
            Xc, Zc = np.array(Xc[:nufus]), np.array(Zc[:nufus])
            n_goc = int(round(GOC_ORAN * nufus))               # göçmenler: havuzdan rastgele ya da yeni rastgele tasarım
            for i in rng.choice(nufus, n_goc, replace=False):
                if goc_havuz is not None and len(goc_havuz[0]):
                    j = rng.integers(len(goc_havuz[0])); Xc[i], Zc[i] = goc_havuz[0][j], goc_havuz[1][j]
                else:
                    Xc[i] = LO + rng.random(len(LO)) * (HI - LO)
                    Zc[i] = [rng.integers(0, len(k[1])) for k in KESIKLI]
            Dc = list(ex.map(_degerlendir, zip(Xc, Zc)))
            for x, z, d in zip(Xc, Zc, Dc):
                kaydet(yol, g, x, z, d)
            if ON_ELEME:
                _oe_ekle(Xc, Dc)
            n_gec_c = sum(bool(d.get("gecerli")) for d in Dc)
            XA, ZA, DA = np.r_[X, Xc], np.r_[Z, Zc], D + Dc
            FA = np.r_[F, [amac(d) for d in Dc]]; VA = np.r_[V, [ihlal(d) for d in Dc]]
            n_rez = int(round(REZERV_ORAN * nufus))
            n_idea = int(round(IDEA_PAY * nufus))
            sira, _ = sec_hayatta(FA, np.where(VA <= e, 0.0, VA), len(FA), XA)   # tüm adaylar, iyiden kötüye
            s = list(temizleme(list(sira), XA, nufus - n_rez - n_idea))
            s_idea = _idea_sec(FA, VA, XA, s, n_idea)
            if len(s_idea) < n_idea:                           # yeterli sınır adayı yoksa yer olağan sırayla dolar
                s = list(temizleme(list(sira), XA, nufus - n_rez - len(s_idea)))
                s_idea = _idea_sec(FA, VA, XA, s, n_idea)
            s = s + s_idea                                     # rezerv sonda kalır (ebeveyn seçimi son n_rez'i rezerv sayar)
            s = np.r_[s, cesitlilik_rezervi(s, XA, n_rez)].astype(int)
            X, Z, D, F, V = XA[s], ZA[s], [DA[i] for i in s], FA[s], VA[s]
            n_gec = int((V == 0).sum())
            en = {k: (float(np.min(F[V == 0][:, j])) if n_gec else None)
                  for j, k in enumerate(["-t", "-R", "Vs", "Rmin"])}
            hv, pis = yakinsama_durumu(ad)
            gecmis = ayar.setdefault("gecmis", [])
            gecmis.append((g, hv, pis))
            dur, neden = durgun_mu(gecmis)
            _durum_yaz(ad, g, X, Z, F, V, rng, ayar)
            print(f"nesil {g}/{g0 + nesil}: geçerli {n_gec}/{nufus}, eps {e:.3f}{' (nabız)' if nabiz else ''}"
                  f"{f', IDEA {len(s_idea)}' if IDEA_PAY > 0 else ''}"
                  f"{f', ön eleme {n_ret} attı' if ON_ELEME else ''}, geçerli çocuk {n_gec_c}/{len(Dc)}, ihlal medyanı {np.median(V):.3f}, "
                  f"HV {hv:.4f}, genel PI {pis.get('genel', float('nan')):.3f}, en iyiler {en}, {time.time()-t0:.0f} s",
                  flush=True)
            if dur and DURDURMA:
                print(f"DURDU (yakınsama): {neden}", flush=True)
                break
            if IZLE:
                try:                                       # izleme panoları (03_cikti/ga/izleme_<ad>/), her nesil
                    import ga_izle
                    ga_izle.ciz(ad, ucb=False)    # 3B görünüşler ayrı izleyicide (ga_izle --izle)
                except Exception as e:
                    print("izleme hatası:", e, flush=True)
    json.dump({"X": X.tolist(), "Z": Z.tolist(), "F": F.tolist(), "V": V.tolist()},
              open(_dosya(ad, "_son_nufus.json"), "w"))
    return X, Z, F, V


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--nufus", type=int, default=48)
    ap.add_argument("--nesil", type=int, default=30)
    ap.add_argument("--isci", type=int, default=6)
    ap.add_argument("--tohum", type=int, default=1)
    ap.add_argument("--ad", default="veri_seti")
    ap.add_argument("--baslangic", help="uygun bölge taramasının adı (ör. tarama1 ya da tarama1+cesit1)")
    ap.add_argument("--mod", default="performans", choices=["performans", "cesitlilik"])
    ap.add_argument("--nesil0", help="hazır 0. nesil kaydı (ör. nesil0_100)")
    ap.add_argument("--devam", action="store_true", help="<ad>_durum.json'dan --nesil kadar daha ilerle")
    ap.add_argument("--mutasyon", type=float, help="gen başına mutasyon olasılığı = MUTASYON_K / n (varsayılan 2)")
    ap.add_argument("--goc", type=float, help="her nesilde göçmen oranı (varsayılan 0.10)")
    ap.add_argument("--chupitosuz", action="store_true", help="rastgele 0. nesle Chupito konmaz")
    ap.add_argument("--faz_a", type=int, default=0, help="ilk N nesil keşif fazı (yalnız gen uzaklığı)")
    ap.add_argument("--operator", default="sbx", choices=["sbx", "modul"], help="çaprazlama: gen gen SBX ya da yapı blokları")
    ap.add_argument("--sbx_eta", type=float, default=15.0)
    ap.add_argument("--mut_eta", type=float, default=20.0)
    ap.add_argument("--nis_k", type=int, default=10, help="temizlemede nişte en çok üye")
    ap.add_argument("--nis_sigma", type=float, default=0.6, help="temizleme niş yarıçapı (0–1 ölçekli gen uzayı)")
    ap.add_argument("--modul_mut", type=float, default=0.1, help="blok mutasyonu oranı")
    ap.add_argument("--eps_son", type=int, default=None,
                    help="ε programının ufku (nesil); eski kontrol noktasında nesil sınırı değiştirilirse ilk sınırı ver")
    ap.add_argument("--panosuz", action="store_true", help="her nesil izleme panolarını çizme (hız; viewer yeterli)")
    ap.add_argument("--dal", help="deney dalı: bu koşunun kontrol noktasından --ad adıyla, --tohum ile sür")
    ap.add_argument("--dal_nesil", type=int, help="dalın başlayacağı nesil (yedek_<dal>/durum_<g>.json; yoksa son nokta)")
    ap.add_argument("--eps_nabiz", type=float, default=0.0, help="ε nabzı düzeyi (ör. 0.046; 0 kapalı)")
    ap.add_argument("--nabiz_aralik", type=int, default=5)
    ap.add_argument("--nabiz_sure", type=int, default=2)
    ap.add_argument("--idea_pay", type=float, default=0.0, help="nüfusun sınıra yakın uygunsuzlara ayrılan payı (0 kapalı)")
    ap.add_argument("--idea_esik", type=float, default=0.05)
    ap.add_argument("--durmasiz", action="store_true", help="yakınsama ölçütüyle durma (deney dalları)")
    ap.add_argument("--genis", action="store_true", help="sınıra dayanan genlerin aralıklarını genişlet (GENIS)")
    ap.add_argument("--alt_kuyruksuz", action="store_true", help="alt dikey kuyruğu yasakla (a_h aralığı H_YOK altında)")
    ap.add_argument("--on_eleme", action="store_true", help="geçmiş değerlendirmelerle uygunluk ön elemesi")
    a = ap.parse_args()
    if a.mutasyon is not None:
        MUTASYON_K = a.mutasyon
    if a.goc is not None:
        GOC_ORAN = a.goc
    FAZ_A = a.faz_a
    OPERATOR, SBX_ETA, MUT_ETA = a.operator, a.sbx_eta, a.mut_eta
    NIS_K, NIS_SIGMA, MODUL_MUT = a.nis_k, a.nis_sigma, a.modul_mut
    IZLE = not a.panosuz
    EPS_SON = a.eps_son
    EPS_NABIZ, NABIZ_ARALIK, NABIZ_SURE = a.eps_nabiz, a.nabiz_aralik, a.nabiz_sure
    IDEA_PAY, IDEA_ESIK = a.idea_pay, a.idea_esik
    DURDURMA = not a.durmasiz
    if a.genis:
        genislet()
    if a.alt_kuyruksuz:                                    # alt dikey kuyruk yok (gövde üstü iniş): a_h < H_YOK -> kurulmaz
        LO[_AD.index("a_h")], HI[_AD.index("a_h")] = 0.0, 0.5 * pu.au.H_YOK
    ON_ELEME = a.on_eleme
    print(calistir(a.nufus, a.nesil, a.isci, a.tohum, a.ad, a.baslangic, a.mod, a.devam, a.nesil0,
                   not a.chupitosuz, a.dal, a.dal_nesil))
