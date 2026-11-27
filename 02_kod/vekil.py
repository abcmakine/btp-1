"""ANN (MLP) vekil model: AVL + XFOIL değerlendirmesinin yerine geçen sinir ağı topluluğu (danışman madde 3).

Veri: temel_tarama_15 ve temel_tarama_16 kayıtları (aynı fizik: CST v2 kütüphanesi, HD FPV, +13 g; yalnız kısıt eşikleri
farklı). Girdi: 28 sürekli gen (koşu kutusunda 0–1) + 4 profil (one-hot, 16 + 3×30). İki parça:
  1) sınıflandırıcı: performans hesaplanabiliyor mu (CG/geometri/boy/işletme bölgesi elemesi değil mi)
  2) regresyon (çok çıkışlı): 4 amaç + kısıt büyüklükleri (SM, C_nβ, C_lβ, ζ_DR, hacim, kalınlık, elevon, ek ihlal,
     FPV açığı, boy) + fiziksel büyüklükler (kütle, S, AR, L/D, C_L, V, P seyir)
Kısıtlar regresyonla öğrenildiği için geçerlilik herhangi bir eşikle yeniden hesaplanır (ga.ihlal ile aynı formül).
Her parça 5 ağlık topluluk; topluluk yayılımı belirsizlik ölçüsü.

Kullanım: py -3.12 vekil.py --sina    (tt15'in %90'ında eğit; tt15 %10 ve tt16 üzerinde sına; rapor ve figürler)
          py -3.12 vekil.py --egit    (bütün veriyle son modeli eğit -> 03_cikti/vekil/model.joblib)
"""
import argparse
import csv
import json
import os
import sys
import time

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):   # CPU tt16 ile paylaşılıyor
    os.environ.setdefault(_k, "2")
os.environ.setdefault("GA_CST2", "1")                       # tt15/tt16 kütüphanesi (ga.KESIKLI)
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import yollar

KOSULAR = ["temel_tarama_15", "temel_tarama_16"]
HEDEF = ["t_dk", "menzil_km", "Vs", "Rmin", "SM", "Cnb", "Clb", "zeta_dr", "hacim_oran", "kalinlik_oran",
         "elevon_seyir", "ek_ihlal", "fpv_acik", "boy_mm", "kutle_g", "S_m2", "AR", "LD_seyir", "CL_seyir", "V_seyir",
         "P_seyir_W", "LDmax", "CLmax"]
CIKTI = os.path.join(yollar.KOK, "03_cikti", "vekil")
N_TOPLULUK = 5
IHLAL_TOL = 0.1      # sınıflandırıcı "geçerli" dese de regresyonla hesaplanan ihlal bunu aşarsa geçersiz (sömürü önlemi)
EGRI = False


def _ga():
    import ga
    ayar = json.load(open(yollar.dosya("temel_tarama_16", "_durum.json"), encoding="utf-8"))["ayar"]
    for i, k in enumerate(ga._AD):
        ga.LO[i], ga.HI[i] = ayar["aralik"][k]
    return ga


def oznitelik(X, Z, ga):
    """X: (n, 28) gerçek genler, Z: (n, 4) profil indeksleri -> (n, 28 + Σ profil sayısı)."""
    A = (np.asarray(X, float) - ga.LO) / (ga.HI - ga.LO)
    parca = [A]
    for i, (_, liste) in enumerate(ga.KESIKLI):
        oh = np.zeros((len(A), len(liste)))
        oh[np.arange(len(A)), np.asarray(Z)[:, i].astype(int)] = 1
        parca.append(oh)
    return np.hstack(parca)


def veri(ga, kosular=KOSULAR, ek=()):
    """Tekil tasarımlar: X, Z, hesaplandı (bool), Y (hesaplananlarda HEDEF; diğerlerinde NaN), koşu etiketi.
    ek: uyarlamalı örnekleme turlarının AVL doğrulama dosyaları (vekil_ga.dogrula; sütunlar avl_<büyüklük>), K = 'ek'."""
    X, Z, H, Y, K, G = [], [], [], [], [], []
    gor = set()
    for yol in ek:
        for r in csv.DictReader(open(yol, encoding="utf-8")):
            x = [float(r[k]) for k in ga._AD]
            z = [ga.KESIKLI[i][1].index(r[ga.KESIKLI[i][0]]) for i in range(4)]
            anahtar = (tuple(round(v, 3) for v in x), tuple(z))
            if anahtar in gor:
                continue
            gor.add(anahtar)
            h = r["avl_t_dk"] != ""
            y = [float(r[f"avl_{k}"]) if r.get(f"avl_{k}") not in (None, "") else np.nan for k in HEDEF] if h else [np.nan] * len(HEDEF)
            X.append(x); Z.append(z); H.append(h); Y.append(y); K.append("ek"); G.append(r["avl_gecerli"] == "True")
    for ad in kosular:
        for r in csv.DictReader(open(yollar.dosya(ad, ".csv"), encoding="utf-8")):
            try:
                x = [float(r[k]) for k in ga._AD]
                z = [ga.KESIKLI[i][1].index(r[ga.KESIKLI[i][0]]) for i in range(4)]
            except (ValueError, KeyError):
                continue
            anahtar = (tuple(round(v, 3) for v in x), tuple(z))
            if anahtar in gor:
                continue
            gor.add(anahtar)
            h = r["t_dk"] != ""
            y = [float(r[k]) if r.get(k) not in (None, "") else np.nan for k in HEDEF] if h else [np.nan] * len(HEDEF)
            X.append(x); Z.append(z); H.append(h); Y.append(y); K.append(ad); G.append(r["gecerli"] == "True")
    Y = np.array(Y)
    for j, k in enumerate(HEDEF):                     # seyrek eksikler (ζ hesaplanamadı vb.): hesaplananlarda 0 ile
        if k in ("ek_ihlal", "fpv_acik"):
            Y[np.array(H) & np.isnan(Y[:, j]), j] = 0.0
    return np.array(X), np.array(Z, int), np.array(H), Y, np.array(K), np.array(G)


def etiket(X, H, Y, ga, esik=None):
    """Gerçek (AVL) büyüklüklerden, verilen eşiklerle geçerlilik etiketi (koşunun kendi eşiklerinden bağımsız)."""
    esik = esik or ESIK_TT16
    Hch = _h_chupito()
    L = np.zeros(len(X), bool)
    for i in np.flatnonzero(H):
        v = dict(zip(HEDEF, Y[i]))
        if any(not np.isfinite(v[k]) for k in ("SM", "Cnb", "Clb", "zeta_dr", "elevon_seyir")) or v["SM"] < esik["sm_alt"]:
            continue
        x = X[i]
        yk, c0, xk, ck = (float(x[ga._AD.index(k)]) for k in ("yk", "c0", "xk", "ck"))
        uz = c0 - xk - ck
        d = dict(v, govde_hw=v["kalinlik_oran"] * Hch / (2 * yk), neden=["x"],
                 firar_acik=max(0.0, (uz - np.tan(np.radians(esik["firar"])) * yk) / c0) if esik.get("firar") else 0.0,
                 clb_acik=max(0.0, (v["Clb"] - esik["clb"]) / abs(esik["clb"])) if esik.get("clb") and v["Clb"] < 0 else 0.0)
        d["fpv_acik"] = d["fpv_acik"] if esik.get("fpv") else 0.0
        L[i] = ihlal(d, esik) == 0
    return L


class Vekil:
    def __init__(self, ga):
        self.ga = ga

    def egit(self, X, Z, H, Y, tohum=0, L=None, esik_L=None):
        from sklearn.neural_network import MLPClassifier, MLPRegressor
        A = oznitelik(X, Z, self.ga)
        m = H & ~np.isnan(Y).any(1)
        self.mu, self.sd = Y[m].mean(0), Y[m].std(0) + 1e-9
        Yn = (Y[m] - self.mu) / self.sd
        self.reg, self.sin, self.gec = [], [], []
        self.gec_esik = dict(esik_L or ESIK_TT15)
        for s in range(N_TOPLULUK):
            t = time.time()
            r = MLPRegressor(hidden_layer_sizes=(256, 256, 128), activation="relu", alpha=1e-4, batch_size=256, learning_rate_init=1e-3,
                             max_iter=400, early_stopping=True, validation_fraction=0.1, n_iter_no_change=20,
                             random_state=tohum + s).fit(A[m], Yn)
            c = MLPClassifier(hidden_layer_sizes=(128, 128), alpha=1e-4, batch_size=256, max_iter=300, early_stopping=True,
                              n_iter_no_change=15, random_state=tohum + s).fit(A, H)
            self.reg.append(r); self.sin.append(c)
            if L is not None:                             # doğrudan geçerlilik (tt16 eşikleri) sınıflandırıcısı
                self.gec.append(MLPClassifier(hidden_layer_sizes=(256, 128), alpha=1e-4, batch_size=256, max_iter=300,
                                              early_stopping=True, n_iter_no_change=15, random_state=tohum + s).fit(A, L))
            print(f"  ağ {s + 1}/{N_TOPLULUK}: regresyon {r.n_iter_} dönem, sınıflandırıcı {c.n_iter_} dönem, "
                  f"{time.time() - t:.0f} s", flush=True)
        return self

    def tahmin(self, X, Z):
        """-> (p_hesaplandı (n,), Y ortalama (n, len(HEDEF)), Y topluluk std)."""
        A = oznitelik(X, Z, self.ga)
        p = np.mean([c.predict_proba(A)[:, 1] for c in self.sin], 0)
        T = np.array([r.predict(A) * self.sd + self.mu for r in self.reg])
        self._pg = np.mean([c.predict_proba(A)[:, 1] for c in self.gec], 0) if getattr(self, "gec", None) else None
        return p, T.mean(0), T.std(0)

    def sozluk(self, X, Z, esik):
        """GA'nın _degerlendir çıktısı biçiminde sözlükler. esik: {'sm_alt', 'hw', 'zeta', 'firar', 'clb', 'fpv'}."""
        ga = self.ga
        p, Ym, Ys = self.tahmin(X, Z)
        PG = self._pg if (self._pg is not None and esik == getattr(self, "gec_esik", None)) else [None] * len(p)
        Hch = _h_chupito()
        D = []
        for x, ph, y, ys, pg in zip(np.asarray(X), p, Ym, Ys, PG):
            v = dict(zip(HEDEF, map(float, y)))
            v["belirsizlik_t"] = float(ys[0])
            if ph < 0.5 or v["SM"] < esik["sm_alt"]:            # CG/geometri elemesi (ga.ihlal'in performanssız dalı)
                d = {"gecerli": False, "neden": ["vekil: performans yok" if ph < 0.5 else "vekil: SM düşük"],
                     "SM": v["SM"], "boy_mm": v["boy_mm"], "kutle_g": v["kutle_g"], "S_m2": v["S_m2"], "AR": v["AR"]}
                D.append(d); continue
            d = dict(v)
            yk, c0, xk, ck = (float(x[ga._AD.index(k)]) for k in ("yk", "c0", "xk", "ck"))
            d["govde_hw"] = d["kalinlik_oran"] * Hch / (2 * yk)
            uz = c0 - xk - ck
            d["govde_firar_ok"] = float(np.degrees(np.arctan2(uz, yk)))
            d["firar_acik"] = max(0.0, (uz - np.tan(np.radians(esik["firar"])) * yk) / c0) if esik.get("firar") else 0.0
            d["clb_acik"] = max(0.0, (d["Clb"] - esik["clb"]) / abs(esik["clb"])) if esik.get("clb") and d["Clb"] < 0 else 0.0
            d["fpv_acik"] = max(0.0, d["fpv_acik"]) if esik.get("fpv") else 0.0
            d["ek_ihlal"] = max(0.0, d["ek_ihlal"])
            d["neden"] = ["vekil"]
            vi = ihlal(d, esik)
            if pg is not None:                                 # geçerlilik sınıflandırıcısı karar verir; ihlal derecesi
                if pg >= 0.5 and vi <= IHLAL_TOL:              # (seçimde uygunsuzların sıralanması) regresyondan;
                    vi = 0.0                                   # regresyon belirgin ihlal görüyorsa geçerli sayılmaz
                elif vi == 0:
                    d["ek_ihlal"] += 0.01 * (1 - pg)
                    vi = ihlal(d, esik)
                d["p_gecerli"] = float(pg)
            d["neden"] = ["vekil: kısıt"] if vi > 0 else []
            d["gecerli"] = vi == 0
            D.append(d)
        return D


def ihlal(d, esik):
    """ga.ihlal ile aynı formül; eşikler ortam değişkeni yerine argümanla (GOVDE_HW, DR_ZETA dahil)."""
    import performans_uk as pu
    if not d.get("neden"):
        return 0.0
    if "t_dk" not in d:
        sm = d.get("SM")
        return 10.0 if sm is None or not np.isfinite(sm) else 2.0 + abs(sm - 0.08) * 10
    v = max(0.0, (pu.CNB_MIN - d["Cnb"]) / pu.CNB_MIN)
    v += 1.0 if d["Clb"] >= 0 else max(0.0, (pu.CLB_MIN - d["Clb"]) / abs(pu.CLB_MIN))
    v += max(0.0, (abs(d["elevon_seyir"]) - pu.ELEVON_MAX) / pu.ELEVON_MAX)
    v += max(0.0, (0.85 - min(d["hacim_oran"], d["kalinlik_oran"])) / 0.85)
    v += d["ek_ihlal"]
    if esik.get("hw"):
        v += max(0.0, (d["govde_hw"] - esik["hw"]) / esik["hw"])
    if esik.get("zeta"):
        v += max(0.0, (esik["zeta"] - d["zeta_dr"]) / esik["zeta"])
    v += d["fpv_acik"] + d["firar_acik"] + d["clb_acik"]
    v += 5 * max(0.0, (d["boy_mm"] - pu.au.boy_max()) / pu.au.boy_max())
    return v


ESIK_TT16 = {"sm_alt": 0.05, "hw": 0.9, "zeta": 0.05, "firar": 45.0, "clb": -0.015, "fpv": True}
ESIK_TT15 = {"sm_alt": 0.04, "hw": 0.9, "zeta": 0.05, "firar": None, "clb": None, "fpv": True}
_HCH = []


def _h_chupito():
    if not _HCH:
        import performans_uk as pu
        _HCH.append(pu.au.chupito_gereksinim()["h_mm"])
    return _HCH[0]


def kaydet_model(v, yol=None):
    import joblib
    os.makedirs(CIKTI, exist_ok=True)
    joblib.dump({"reg": v.reg, "sin": v.sin, "gec": v.gec, "gec_esik": v.gec_esik, "mu": v.mu, "sd": v.sd}, yol or os.path.join(CIKTI, "model.joblib"))


def yukle_model(ga=None, yol=None):
    import joblib
    ga = ga or _ga()
    v = Vekil(ga)
    M = joblib.load(yol or os.path.join(CIKTI, "model.joblib"))
    v.reg, v.sin, v.mu, v.sd, v.gec = M["reg"], M["sin"], M["mu"], M["sd"], M.get("gec", [])
    v.gec_esik = M.get("gec_esik")
    return v


def sina():
    """Doğruluk: tt15 %10 (aynı koşudan, rastgele) ve tt16 (başka koşu, başka tohum ve kısıtlar)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from sklearn.metrics import r2_score, roc_auc_score
    ga = _ga()
    X, Z, H, Y, K, G = veri(ga)
    rng = np.random.default_rng(0)
    t15 = K == "temel_tarama_15"
    test15 = t15 & (rng.random(len(K)) < 0.1)
    egit = t15 & ~test15
    test16 = K == "temel_tarama_16"
    print(f"veri: {len(K)} tekil tasarım ({H.sum()} hesaplanan); eğitim {egit.sum()}, test tt15 {test15.sum()}, "
          f"test tt16 {test16.sum()}", flush=True)
    t0 = time.time()
    L = etiket(X, H, Y, ga, ESIK_TT15)                    # tutarlılık sınaması tt15 probleminde (veri orada yoğun)
    print(f"etiket (tt15 eşikleri) ile tt15'in kendi geçerliliği uyumu: %{100 * np.mean(L[t15] == G[t15]):.2f}; "
          f"tt16 tasarımlarının tt15 eşikleriyle geçerli oranı %{100 * L[test16].mean():.1f}", flush=True)
    v = Vekil(ga).egit(X[egit], Z[egit], H[egit], Y[egit], L=L[egit], esik_L=ESIK_TT15)
    t_egit = time.time() - t0
    kaydet_model(v, os.path.join(CIKTI, "model_tt15.joblib"))
    satir = []
    tahminler = {}
    for etk, m in (("tt15 %10 (aynı koşu)", test15), ("tt16 (başka koşu)", test16)):
        t0 = time.time()
        p, Ym, Ys = v.tahmin(X[m], Z[m])
        t_tah = (time.time() - t0) / m.sum()
        tahminler[etk] = (m, p, Ym, Ys)
        Hm = H[m]
        satir.append({"küme": etk, "büyüklük": "performans hesaplanabilir (sınıflandırma)", "n": int(m.sum()),
                      "R2 / AUC": round(roc_auc_score(Hm, p), 4), "doğruluk / MAPE %": round(np.mean((p > 0.5) == Hm) * 100, 2),
                      "MAE": "", "tahmin süresi (ms/tasarım)": round(t_tah * 1000, 3)})
        q = Hm & ~np.isnan(Y[m]).any(1)
        for j, k in enumerate(HEDEF):
            yt, yp = Y[m][q, j], Ym[q, j]
            mape = np.mean(np.abs(yp - yt) / np.maximum(np.abs(yt), 1e-9)) * 100 if k in (
                "t_dk", "menzil_km", "Vs", "Rmin", "kutle_g", "S_m2", "AR", "LD_seyir", "V_seyir", "P_seyir_W", "LDmax") else np.nan
            satir.append({"küme": etk, "büyüklük": k, "n": int(q.sum()), "R2 / AUC": round(r2_score(yt, yp), 4),
                          "doğruluk / MAPE %": "" if np.isnan(mape) else round(mape, 2),
                          "MAE": round(float(np.mean(np.abs(yp - yt))), 5), "tahmin süresi (ms/tasarım)": ""})
        # geçerlilik: koşunun kendi eşikleriyle (tt15: SM 0.04; tt16: + C_lβ payı, firar oku, SM 0.05)
        D = v.sozluk(X[m], Z[m], ESIK_TT15)               # geçerlilik tt15 eşikleriyle (etiket L)
        gp = np.array([d["gecerli"] for d in D]); gt = L[m]
        tp, fp, fn = int((gp & gt).sum()), int((gp & ~gt).sum()), int((~gp & gt).sum())
        satir.append({"küme": etk, "büyüklük": "geçerli, tt15 eşikleri (sınıflandırıcı)", "n": int(m.sum()),
                      "R2 / AUC": f"AUC {roc_auc_score(gt, v._pg):.3f}, kesinlik {tp / max(tp + fp, 1):.3f}, duyarlılık {tp / max(tp + fn, 1):.3f}",
                      "doğruluk / MAPE %": round(np.mean(gp == gt) * 100, 2), "MAE": "", "tahmin süresi (ms/tasarım)": ""})
    os.makedirs(yollar.TABLOLAR, exist_ok=True)
    yol = os.path.join(yollar.TABLOLAR, "vekil_dogruluk.csv")
    with open(yol, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(satir[0])); w.writeheader(); w.writerows(satir)
    for s in satir:
        print(s)
    print(f"eğitim süresi {t_egit:.0f} s", flush=True)

    # parite grafikleri (tt16: koşu dışı)
    fd = os.path.join(yollar.FIGURLER, "vekil"); os.makedirs(fd, exist_ok=True)
    gos = ["t_dk", "menzil_km", "Vs", "Rmin", "SM", "Cnb", "Clb", "zeta_dr", "hacim_oran", "fpv_acik", "kutle_g", "LD_seyir"]
    fig, ax = plt.subplots(3, 4, figsize=(16, 12))
    for a, k in zip(ax.flat, gos):
        j = HEDEF.index(k)
        for etk, renk in (("tt15 %10 (aynı koşu)", "tab:blue"), ("tt16 (başka koşu)", "tab:orange")):
            m, p, Ym, Ys = tahminler[etk]
            q = H[m] & ~np.isnan(Y[m]).any(1)
            a.scatter(Y[m][q, j], Ym[q, j], s=3, alpha=0.4, c=renk, label=f"{etk}, R² {r2_score(Y[m][q, j], Ym[q, j]):.3f}")
        lim = [np.nanpercentile(Y[H, j], 0.5), np.nanpercentile(Y[H, j], 99.5)]
        a.plot(lim, lim, "k-", lw=0.8); a.set_xlim(lim); a.set_ylim(lim)
        a.set_title(k); a.set_xlabel("AVL + XFOIL"); a.set_ylabel("ANN"); a.legend(fontsize=7); a.grid(alpha=0.3)
    fig.suptitle(f"ANN vekil: tahmin – gerçek (eğitim: tt15'in %90'ı, {egit.sum()} tasarım; 5 ağlık MLP topluluğu)")
    fig.tight_layout(); fig.savefig(os.path.join(fd, "parite.png"), dpi=110); plt.close(fig)
    if not EGRI:
        return
    # öğrenme eğrisi: eğitim büyüklüğüne göre süre R² (tt16'da), tek ağ
    from sklearn.neural_network import MLPRegressor
    A = oznitelik(X, Z, ga)
    m16 = test16 & H & ~np.isnan(Y).any(1)
    idx = np.flatnonzero(egit & H & ~np.isnan(Y).any(1))
    egri = []
    for n in (1000, 2000, 5000, 10000, len(idx)):
        s = rng.choice(idx, min(n, len(idx)), replace=False)
        r = MLPRegressor(hidden_layer_sizes=(256, 256, 128), alpha=1e-4, batch_size=256, max_iter=400, early_stopping=True,
                         n_iter_no_change=20, random_state=0).fit(A[s], (Y[s] - v.mu) / v.sd)
        P = r.predict(A[m16]) * v.sd + v.mu
        egri.append((len(s), *(r2_score(Y[m16, j], P[:, j]) for j in range(4))))
        print("öğrenme eğrisi", egri[-1], flush=True)
    E = np.array(egri)
    fig, a = plt.subplots(figsize=(6.5, 4.5))
    for j, k in enumerate(HEDEF[:4]):
        a.semilogx(E[:, 0], E[:, j + 1], "o-", label=k)
    a.set_xlabel("eğitim tasarımı sayısı (performansı hesaplanan)"); a.set_ylabel("R² (tt16, koşu dışı)")
    a.grid(alpha=0.3, which="both"); a.legend(); a.set_title("Öğrenme eğrisi (tek MLP)")
    fig.tight_layout(); fig.savefig(os.path.join(fd, "ogrenme_egrisi.png"), dpi=110); plt.close(fig)
    with open(os.path.join(yollar.TABLOLAR, "vekil_ogrenme_egrisi.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["n_egitim"] + [f"R2_{k}" for k in HEDEF[:4]]); w.writerows(E.round(4).tolist())


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--sina", action="store_true")
    ap.add_argument("--egit", action="store_true")
    ap.add_argument("--egri", action="store_true", help="öğrenme eğrisini de çiz")
    a = ap.parse_args()
    EGRI = a.egri
    if a.sina:
        sina()
    if a.egit:
        ga = _ga()
        X, Z, H, Y, K, G = veri(ga)
        print(f"son model: {len(K)} tekil tasarım ({H.sum()} hesaplanan)", flush=True)
        kaydet_model(Vekil(ga).egit(X, Z, H, Y, L=etiket(X, H, Y, ga, ESIK_TT15), esik_L=ESIK_TT15))
        print("kaydedildi:", os.path.join(CIKTI, "model.joblib"))
