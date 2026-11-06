"""CST tabanlı profil GA'sı: kuyruksuz uçan kanadın merkez gövdesi / kırılması için kalın, momenti sıfıra yakın profiller.

Neden: iç hacim kısıtı (kökte kalınlık ≥ Chupito gövde yüksekliğinin %85'i ≈ 70 mm) mevcut merkez profillerinin en
kalını (goe683, %20) ile kök veterini ≥ 353 mm'ye zorluyor; kuyruksuz tasarımda merkez kesitin burun aşağı momenti
de trim/elevon payını yiyor. Kalın (%14–28) ve C_m ≈ 0 (refleksli) profiller daha kısa ve hafif gövdeye izin verir.

Genler: üst ve alt yüzey CST katsayıları (Bernstein derecesi 5 → 6 + 6), firar kalınlığı sabit (%0.2).
Değerlendirme: XFOIL (Re 400 000, Ncrit 5 — performans modeliyle aynı), α taraması; profil_tara.ozet ölçütleri.
Amaçlar (en küçükle): −t/c, c_d (c_l = 0.2'de, merkez kesit az yüklü), −c_l,max.
Kısıtlar: C_m(c_l = 0.2) ≥ CM_MIN, c_l,max ≥ 1.0, kalınlık konumu %20–45, kamburluk ≤ %4, kalınlık her yerde > 0,
polar yakınsamış. Kısıt yönetimi Deb kuralı, seçim NSGA-II (yığılma uzaklığı).
Sonda Pareto cephesinden t/c'ye yayılmış N_SEC profil seçilir, coord_seligFmt/cstNN.dat olarak yazılır.

Kullanım: py -3.12 cst_profil_ga.py [--nufus 64] [--nesil 40] [--isci 8]
Çıktı: 03_cikti/cst_profil/ (log, nesil csv'si, secilen.csv, secilen.png)
"""
import argparse
import csv
import json
import os
import shutil
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np

import profil_tara as pt
from cst import cst_y
from montaj import KOK

KLASOR = os.path.join(KOK, "03_cikti", "cst_profil")
ADAY = os.path.join(KLASOR, "_aday")
RE, NCRIT, CL_S = 400e3, 5.0, 0.2
CM_MIN = -0.01                 # merkez kesit: neredeyse momentsiz (kuyruksuz trim payı)
N_DER = 5                      # Bernstein derecesi
AU = (0.05, 0.70)              # üst katsayı aralığı
AL = (-0.70, 0.15)             # alt katsayı aralığı
TE = 0.002                     # firar kalınlığı (veter oranı, toplam)
N_SEC = 20
X = 0.5 * (1 - np.cos(np.linspace(0, np.pi, 81)))
LO = np.r_[[AU[0]] * (N_DER + 1), [AL[0]] * (N_DER + 1)]
HI = np.r_[[AU[1]] * (N_DER + 1), [AL[1]] * (N_DER + 1)]


def koordinat(g):
    yu = cst_y(X, g[:N_DER + 1], TE / 2)
    yl = cst_y(X, g[N_DER + 1:], -TE / 2)
    return yu, yl


def dat_yaz(g, yol, ad):
    yu, yl = koordinat(g)
    with open(yol, "w") as f:
        f.write(ad + "\n")
        for x, y in zip(X[::-1], yu[::-1]):
            f.write(f"{x:.6f} {y:.6f}\n")
        for x, y in zip(X[1:], yl[1:]):
            f.write(f"{x:.6f} {y:.6f}\n")


def geometri(g):
    yu, yl = koordinat(g)
    t, k = yu - yl, 0.5 * (yu + yl)
    return {"tc": float(t.max()), "x_tc": float(X[np.argmax(t)]), "kambur": float(k.max()), "t_min": float(t[1:-1].min())}


def degerlendir(arg):
    i, g = arg
    geo = geometri(g)
    if geo["t_min"] <= 0:
        return {**geo, "gecerli": False, "ihlal": 10.0}
    ad = f"a{i}"
    dat_yaz(g, os.path.join(ADAY, ad + ".dat"), ad)
    P = pt.xfoil_profil(ad, RE, ncrit=NCRIT, a0=-4.0, a1=14.0, da=0.5)
    pt.CL_SEYIR = CL_S
    o = pt.ozet(P) if len(P) else None
    try:
        os.remove(os.path.join(ADAY, ad + ".dat"))
    except OSError:
        pass
    if not o or not np.isfinite(o["cd_seyir"]) or not np.isfinite(o["cm_seyir"]):
        return {**geo, "gecerli": False, "ihlal": 5.0}
    v = (max(0.0, CM_MIN - o["cm_seyir"]) / 0.01 + max(0.0, 1.0 - o["cl_max"]) / 0.1
         + max(0.0, 0.20 - geo["x_tc"]) / 0.05 + max(0.0, geo["x_tc"] - 0.45) / 0.05 + max(0.0, geo["kambur"] - 0.04) / 0.01)
    return {**geo, **o, "gecerli": v == 0, "ihlal": float(v)}


def amac(d):
    if "cd_seyir" not in d:
        return np.array([np.inf] * 3)
    return np.array([-d["tc"], d["cd_seyir"], -d["cl_max"]])


def sirala(F, V):
    """Deb kuralı + baskınlık: önce ihlale, uygunlar arasında Pareto cephelerine göre sıra."""
    n = len(F); rank = np.zeros(n, int)
    uygun = np.where(V == 0)[0]
    kalan = list(uygun); r = 0
    while kalan:
        cep = [i for i in kalan if not any(np.all(F[j] <= F[i]) and np.any(F[j] < F[i]) for j in kalan)]
        rank[cep] = r; kalan = [i for i in kalan if i not in cep]; r += 1
    uygunsuz = np.where(V > 0)[0]
    rank[uygunsuz] = r + np.argsort(np.argsort(V[uygunsuz]))
    return rank


def kalabalik(F, idx):
    d = np.zeros(len(idx))
    if len(idx) < 3:
        return d + np.inf
    for m in range(F.shape[1]):
        o = np.argsort(F[idx, m]); f = F[idx, m][o]
        d[o[0]] = d[o[-1]] = np.inf
        if f[-1] > f[0]:
            d[o[1:-1]] += (f[2:] - f[:-2]) / (f[-1] - f[0])
    return d


def sec(F, V, n):
    rank = sirala(F, V); s = []
    for r in np.unique(rank):
        idx = np.where(rank == r)[0]
        if len(s) + len(idx) <= n:
            s += list(idx)
        else:
            kd = kalabalik(F, idx) if np.all(V[idx] == 0) else -V[idx]
            s += list(idx[np.argsort(-kd)][:n - len(s)])
            break
    return np.array(s), rank


def sbx_mut(a, b, rng, eta=10.0, pm=None):
    u = rng.random(len(a))
    beta = np.where(u <= 0.5, (2 * u) ** (1 / (eta + 1)), (1 / (2 * (1 - u))) ** (1 / (eta + 1)))
    c1 = 0.5 * ((1 + beta) * a + (1 - beta) * b); c2 = 0.5 * ((1 - beta) * a + (1 + beta) * b)
    pm = pm or 1.0 / len(a)
    for c in (c1, c2):
        m = rng.random(len(c)) < pm
        c[m] += rng.normal(0, 0.1, m.sum()) * (HI - LO)[m]
    return np.clip(c1, LO, HI), np.clip(c2, LO, HI)


def baslangic(n, rng):
    """Çeşitli kalınlıklarda başlangıç: her üye kalınlığı rastgele ölçeklenmiş, refleksli bir taban profilden."""
    taban_u = np.array([0.20, 0.20, 0.18, 0.14, 0.08, 0.08])
    taban_l = np.array([-0.20, -0.20, -0.18, -0.12, 0.02, 0.10])      # firarda alt yüzey yukarı: refleks (C_m ≈ 0)
    G = []
    for k in range(n):
        if k % 4 == 3:                                                 # çeşitlilik: dörtte biri tümden rastgele
            G.append(LO + rng.random(len(LO)) * (HI - LO))
            continue
        s = rng.uniform(0.6, 1.9)
        g = np.r_[taban_u * s, taban_l * s] + rng.normal(0, 0.03, 2 * (N_DER + 1))
        G.append(np.clip(g, LO, HI))
    return np.array(G)


def calistir(nufus, nesil, isci, tohum=1):
    os.makedirs(ADAY, exist_ok=True)
    pt.VT = ADAY                                    # xfoil_profil adayları buradan okur
    rng = np.random.default_rng(tohum)
    log = open(os.path.join(KLASOR, "log.txt"), "a", encoding="utf-8")
    yol = os.path.join(KLASOR, "nesiller.csv")
    yaz_baslik = not os.path.exists(yol)
    f = open(yol, "a", newline="", encoding="utf-8"); w = csv.writer(f)
    if yaz_baslik:
        w.writerow(["nesil", "tc", "x_tc", "kambur", "cm_seyir", "cd_seyir", "cl_max", "LD_max", "ihlal"]
                   + [f"g{i}" for i in range(len(LO))])
    sayac = [0]

    def degerle(Gs):
        ids = list(range(sayac[0], sayac[0] + len(Gs))); sayac[0] += len(Gs)
        with ThreadPoolExecutor(isci) as ex:
            return list(ex.map(degerlendir, zip(ids, Gs)))

    t0 = time.time()
    G = baslangic(nufus, rng); D = degerle(G)
    for g_ in range(nesil + 1):
        if g_ > 0:
            F = np.array([amac(d) for d in D]); V = np.array([d["ihlal"] for d in D])
            rank, _ = sirala(F, V), None
            C = []
            while len(C) < nufus:
                i, j = rng.integers(len(G), size=2); a = i if rank[i] <= rank[j] else j
                i, j = rng.integers(len(G), size=2); b = i if rank[i] <= rank[j] else j
                C += list(sbx_mut(G[a], G[b], rng))
            C = np.array(C[:nufus]); DC = degerle(C)
            GA_, DA = np.r_[G, C], D + DC
            FA = np.array([amac(d) for d in DA]); VA = np.array([d["ihlal"] for d in DA])
            s, _ = sec(FA, VA, nufus)
            G, D = GA_[s], [DA[i] for i in s]
        for gg, d in zip(G, D):
            w.writerow([g_] + [round(d.get(k, np.nan), 5) if isinstance(d.get(k), float) else d.get(k, "")
                               for k in ("tc", "x_tc", "kambur", "cm_seyir", "cd_seyir", "cl_max", "LD_max")]
                       + [round(d["ihlal"], 4)] + list(np.round(gg, 5)))
        f.flush()
        u = [d for d in D if d["gecerli"]]
        sat = (f"nesil {g_}/{nesil}: geçerli {len(u)}/{len(D)}"
               + (f", t/c {min(d['tc'] for d in u):.3f}–{max(d['tc'] for d in u):.3f}, c_d en az {min(d['cd_seyir'] for d in u):.5f},"
                  f" c_l,max en çok {max(d['cl_max'] for d in u):.2f}" if u else "") + f", {time.time() - t0:.0f} s")
        print(sat, flush=True); log.write(sat + "\n"); log.flush()
    json.dump({"G": G.tolist(), "D": D}, open(os.path.join(KLASOR, "son_nufus.json"), "w"), default=float)
    return G, D


def secim(G, D, n=N_SEC):
    """Uygun Pareto üyelerinden t/c boyunca yayılmış n profil: t/c bantlarında c_d en düşük olan."""
    F = np.array([amac(d) for d in D]); V = np.array([d["ihlal"] for d in D])
    rank = sirala(F, V)
    aday = [i for i in range(len(D)) if V[i] == 0]
    aday.sort(key=lambda i: D[i]["tc"])
    if len(aday) <= n:
        return aday
    tc = np.array([D[i]["tc"] for i in aday])
    bant = np.linspace(tc.min(), tc.max() + 1e-9, n + 1)
    s = []
    for a, b in zip(bant[:-1], bant[1:]):
        k = [aday[j] for j in range(len(aday)) if a <= tc[j] < b and aday[j] not in s]
        if k:
            s.append(min(k, key=lambda i: (rank[i], D[i]["cd_seyir"])))
    kalan = [i for i in aday if i not in s]
    kalan.sort(key=lambda i: (rank[i], D[i]["cd_seyir"]))
    return (s + kalan)[:n]


def yaz_secim(G, D, s):
    rows = []
    for k, i in enumerate(sorted(s, key=lambda i: D[i]["tc"])):
        ad = f"cst{k + 1:02d}"
        dat_yaz(G[i], os.path.join(pt.VT_ASIL, ad + ".dat"), ad)
        rows.append({"profil": ad, **{x: round(D[i][x], 5) for x in ("tc", "x_tc", "kambur", "cm_seyir", "cd_seyir",
                                                                      "cl_max", "LD_max")},
                     "katsayilar": " ".join(f"{v:.5f}" for v in G[i])})
    with open(os.path.join(KLASOR, "secilen.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, rows[0].keys()); w.writeheader(); w.writerows(rows)
    try:
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
        fig, ax = plt.subplots(5, 4, figsize=(14, 9))
        for a_, r, i in zip(ax.flat, rows, sorted(s, key=lambda i: D[i]["tc"])):
            yu, yl = koordinat(G[i]); a_.fill_between(X, yl, yu, color="#4a78b5", alpha=0.8); a_.set_aspect("equal")
            a_.set_title(f"{r['profil']}  t/c {r['tc']:.3f}  C_m {r['cm_seyir']:+.3f}", fontsize=8); a_.axis("off")
        fig.tight_layout(); fig.savefig(os.path.join(KLASOR, "secilen.png"), dpi=110); plt.close(fig)
    except Exception as e:
        print("çizim:", e)
    return rows


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--nufus", type=int, default=64)
    ap.add_argument("--nesil", type=int, default=40)
    ap.add_argument("--isci", type=int, default=8)
    ap.add_argument("--tohum", type=int, default=1)
    ap.add_argument("--yalniz_sec", action="store_true", help="son_nufus.json'dan yalnız seçim ve yazma")
    a = ap.parse_args()
    os.makedirs(KLASOR, exist_ok=True)
    pt.VT_ASIL = pt.VT
    if a.yalniz_sec:
        S = json.load(open(os.path.join(KLASOR, "son_nufus.json")))
        G, D = np.array(S["G"]), S["D"]
    else:
        G, D = calistir(a.nufus, a.nesil, a.isci, a.tohum)
    pt.VT = pt.VT_ASIL
    rows = yaz_secim(G, D, secim(G, D))
    for r in rows:
        print(r["profil"], r["tc"], r["cm_seyir"], r["cd_seyir"], r["cl_max"])
