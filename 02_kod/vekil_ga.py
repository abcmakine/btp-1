"""ANN vekil üstünde GA (danışman madde 2 ve 3).

ga.py'nin kendi evrim döngüsü (calistir/_nesiller: modül çaprazlaması, blok mutasyonu, nişleme, rezerv, ε nabzı,
ön eleme) DEĞİŞTİRİLMEDEN çalışır; yalnız değerlendirme vekile yönlendirilir: ga.ProcessPoolExecutor yerine vekil
modelini toplu çağıran sahte bir yürütücü konur, kayıtlar 03_cikti/ga/deneyler/<deney>/<ad>/ altına yazılır.
Problem tt15 (SM ≥ 0.04, h/w ≤ 0.9, ζ_DR ≥ 0.05, HD FPV, +13 g); vekil tt15'in %90'ıyla eğitildi (model_tt15.joblib).

Kullanım:
  py -3.12 vekil_ga.py --ad vekil_tt15 --deney vekil_ga                 # tt15 ayarları, 200 × 100
  py -3.12 vekil_ga.py --dogrula vekil_tt15 --deney vekil_ga --n 60 --isci 2   # cepheden n tasarımı AVL ile doğrula
  (madde 2'nin parametre deneyi: vekil_parametre.py bu modülü kullanır)
"""
import argparse
import csv
import json
import os
import sys
import time

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_k, "1")
# Problem: temel_tarama_15 (vekilin eğitildiği koşu; tutarlılık aynı problemde sınanır). tt16 eşiklerini sağlayan tasarım
# tt15 verisinde neredeyse yok, bu yüzden vekil tt16 problemine genellenemez (vekil.py --sina).
ORTAM_TT15 = {"GA_CST2": "1", "GA_GOVDE_HW": "0.9", "GA_DR_ZETA": "0.05", "GA_FPV": "1", "GA_HD_EK_G": "13",
              "GA_SM_ALT": "0.04"}
for _k in ("GA_CLB_MAX", "GA_GOVDE_FIRAR_OK"):
    os.environ.pop(_k, None)
os.environ.update(ORTAM_TT15)
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import yollar

AYAR_TT15 = {"OPERATOR": "modul", "SBX_ETA": 10.0, "MUT_ETA": 10.0, "MODUL_MUT": 0.2, "NIS_K": 5, "NIS_SIGMA": 0.8,
             "MUTASYON_K": 2.0, "GOC_ORAN": 0.0, "EPS_NABIZ": 0.046, "NABIZ_ARALIK": 5, "NABIZ_SURE": 2,
             "IDEA_PAY": 0.0, "ON_ELEME": True, "REZERV_ORAN": 0.3, "IZLE": False, "DURDURMA": False, "EPS_SON": None}
_V = {}


def _hazirla():
    import ga
    import vekil
    if "v" not in _V:
        _V["v"] = vekil.yukle_model(ga, os.path.join(vekil.CIKTI, os.environ.get("VEKIL_MODEL", "model_tt15.joblib")))
        ayar = json.load(open(yollar.dosya("temel_tarama_15", "_durum.json"), encoding="utf-8"))["ayar"]
        _V["kutu"] = ayar["aralik"]
    for i, k in enumerate(ga._AD):
        ga.LO[i], ga.HI[i] = _V["kutu"][k]
    return ga, vekil


class _Yurutucu:
    """ProcessPoolExecutor yerine: map(fn, (x, z) çiftleri) -> vekil sözlükleri (toplu tahmin)."""
    def __init__(self, *a, **k):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def map(self, fn, it):
        import vekil
        L = list(it)
        if not L:
            return iter([])
        X = np.array([x for x, _ in L], float); Z = np.array([z for _, z in L], int)
        D = _V["v"].sozluk(X, Z, vekil.ESIK_TT15)
        for d in D:
            _V["n"] += 1
            if d["gecerli"]:
                _V["arsiv"].append([d["t_dk"], d["menzil_km"], d["Vs"], d["Rmin"]])
        return iter(D)


def _yakinsama(ad):
    """ga.yakinsama_durumu'nun bellekteki arşivle eşdeğeri (CSV'yi her nesil yeniden okumaz)."""
    import ga
    import ga_izle as gi
    if not _V["arsiv"]:
        return 0.0, {}
    A = np.array(_V["arsiv"]); ref = gi.ref_degerler()
    A = A[gi.pareto(A * np.array([-1, -1, 1, 1]))]; _V["arsiv"] = A.tolist()   # HV ve en iyi PI yalnız cepheden
    Fn = np.c_[-A[:, 0] / ref["t_dk"], -A[:, 1] / ref["menzil_km"], A[:, 2] / ref["Vs"], A[:, 3] / ref["Rmin"]]
    R = [dict(t_dk=a[0], menzil_km=a[1], Vs=a[2], Rmin=a[3]) for a in A]
    pis = {s: float(max(gi.pi_hesap(r, ref, w) for r in R)) for s, w in gi.senaryolar().items()}
    return ga.hipervolum(Fn), pis


def siralama_hizli(F, V):
    """ga.siralama ile birebir aynı sonuç (aynı cephe sırası), baskınlık matrisi numpy ile. ga.baskin kuralı:
    ikisi uygun -> Pareto baskınlığı; biri uygun -> uygun olan; ikisi uygunsuz -> ihlali küçük olan."""
    F = np.asarray(F, float); V = np.asarray(V, float); n = len(F)
    u = V == 0
    with np.errstate(invalid="ignore"):
        le = np.all(F[:, None, :] <= F[None, :, :], axis=2)
        lt = np.any(F[:, None, :] < F[None, :, :], axis=2)
    M = np.where(u[:, None] & u[None, :], le & lt,
                 np.where(u[:, None] | u[None, :], u[:, None] & ~u[None, :], V[:, None] < V[None, :]))
    np.fill_diagonal(M, False)
    c = M.sum(0).astype(int)                                  # beni baskılayanların sayısı
    S = [np.flatnonzero(M[i]).tolist() for i in range(n)]
    cephe = [np.flatnonzero(c == 0).tolist()]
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


def kos(ad, deney, nufus=200, nesil=100, tohum=121, sessiz=False, **degisiklik):
    """Vekil üstünde bir GA koşusu. degisiklik: ga modül değişkenleri (ör. SBX_ETA=20, NIS_SIGMA=0.4, EPS_NABIZ=0)."""
    ga, vekil = _hazirla()
    for k, v in {**AYAR_TT15, **degisiklik}.items():
        setattr(ga, k, v)
    ga._OE.clear(); ga._eps.__dict__.clear()
    kl = os.path.join(yollar.GA, "deneyler", deney, ad)
    os.makedirs(kl, exist_ok=True)
    ga.KLASOR = kl
    ga.ProcessPoolExecutor = _Yurutucu
    ga.yakinsama_durumu = _yakinsama
    ga.siralama = siralama_hizli                              # yalnız hız: sonuç ga.siralama ile aynı (sınandı)
    _V["arsiv"], _V["n"] = [], 0
    t0 = time.time()
    if sessiz:
        import contextlib
        import io
        with contextlib.redirect_stdout(io.StringIO()) as f:
            ga.calistir(nufus, nesil, 1, tohum, ad)
        open(os.path.join(kl, ad + "_log.txt"), "w", encoding="utf-8").write(f.getvalue())
    else:
        ga.calistir(nufus, nesil, 1, tohum, ad)
    S = json.load(open(os.path.join(kl, ad + "_durum.json")))
    S["ayar"]["vekil"] = {"degisiklik": degisiklik, "sure_s": time.time() - t0, "degerlendirme": _V["n"]}
    json.dump(S, open(os.path.join(kl, ad + "_durum.json"), "w"))
    return S["ayar"]["gecmis"]


# --- AVL ile doğrulama (önbelleğe yazmadan: tt16'nın önbelleğine dokunulmaz) ---
def _ham_onbelleksiz(arg):
    import ga
    import performans_uk as pu
    x, z = arg
    pu.au.NCHORD, pu.au.SERIT_MM = ga.GA_NCHORD, ga.GA_SERIT
    P, K = ga.coz(x, z)
    klasor = os.path.join(pu.KLASOR, f"is_v{os.getpid()}")
    try:
        d = pu.degerlendir(P, K, klasor=klasor)
    except Exception as e:
        return {"gecerli": False, "neden": [f"hata: {e}"]}
    if "t_dk" in d:
        try:
            import dinamik
            d.update(dinamik.dr_kisit(d, P, K, klasor) or {})
        except Exception:
            pass
    return d


def gercek_degerlendir(arg):
    import ga
    ga._degerlendir_ham = _ham_onbelleksiz
    x, z, kutu = arg
    for i, k in enumerate(ga._AD):
        ga.LO[i], ga.HI[i] = kutu[k]
    d = ga._degerlendir((np.asarray(x, float), np.asarray(z, int)))
    d["ihlal"] = ga.ihlal(d)
    return d


def dogrula(ad, deney, n=60, isci=2, yol_ek=""):
    """Vekil koşusunun (vekile göre) geçerli Pareto cephesinden n tasarımı AVL + XFOIL ile değerlendirir."""
    from concurrent.futures import ProcessPoolExecutor
    ga, vekil = _hazirla()
    import ga_izle as gi
    kl = os.path.join(yollar.GA, "deneyler", deney, ad)
    R = [r for r in gi.oku(ad) if r["gecerli"] and isinstance(r.get("t_dk"), float)]
    tek = {}
    for r in R:
        tek.setdefault(gi._kimlik(r), r)
    R = list(tek.values())
    F = np.array([[-r["t_dk"], -r["menzil_km"], r["Vs"], r["Rmin"]] for r in R])
    P = gi.pareto(F)
    C = [R[i] for i in P]
    if len(C) > n:                                          # cephe boyunca yayılmış n tane (süreye göre eşit aralık)
        C = sorted(C, key=lambda r: r["t_dk"])
        C = [C[int(round(i))] for i in np.linspace(0, len(C) - 1, n)]
    X = [np.array([r[k] for k in ga._AD], float) for r in C]
    Z = [np.array([ga.KESIKLI[i][1].index(r[ga.KESIKLI[i][0]]) for i in range(4)]) for r in C]
    t0 = time.time()
    with ProcessPoolExecutor(isci) as ex:
        D = list(ex.map(gercek_degerlendir, [(x, z, _V["kutu"]) for x, z in zip(X, Z)]))
    print(f"{len(D)} tasarım AVL ile değerlendirildi, {time.time() - t0:.0f} s", flush=True)
    alan = list(dict.fromkeys(vekil.HEDEF + ["govde_hw", "govde_firar_ok"]))   # vekil eğitimine eklenebilsin diye hepsi
    yol = os.path.join(kl, ad + f"_avl_dogrulama{yol_ek}.csv")
    with open(yol, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["nesil"] + ga._AD + [k for k, _ in ga.KESIKLI] + [f"vekil_{k}" for k in alan] + ["vekil_belirsizlik_t"]
                   + [f"avl_{k}" for k in alan] + ["avl_gecerli", "avl_ihlal", "avl_neden"])
        for r, d in zip(C, D):
            w.writerow([int(r["nesil"])] + [r[k] for k in ga._AD] + [r[k] for k, _ in ga.KESIKLI]
                       + [r.get(k, "") for k in alan] + [r.get("belirsizlik_t", "")]
                       + [d.get(k, "") for k in alan] + [bool(d.get("gecerli")), round(d["ihlal"], 4), "; ".join(d.get("neden", []))])
    print("kayıt:", yol)
    return yol


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--ad", default="vekil_tt15")
    ap.add_argument("--deney", default="vekil_ga")
    ap.add_argument("--nufus", type=int, default=200)
    ap.add_argument("--nesil", type=int, default=100)
    ap.add_argument("--tohum", type=int, default=121)
    ap.add_argument("--dogrula")
    ap.add_argument("--n", type=int, default=60)
    ap.add_argument("--isci", type=int, default=2)
    a = ap.parse_args()
    if a.dogrula:
        dogrula(a.dogrula, a.deney, a.n, a.isci)
    else:
        kos(a.ad, a.deney, a.nufus, a.nesil, a.tohum)
