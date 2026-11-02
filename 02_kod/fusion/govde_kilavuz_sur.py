"""Govde referanslari az nokta: ust / alt (yan gorunus) ve sag (ust gorunus; sol aynasi) kilavuzlari, kesit
istasyonlarinda 4 fit noktali spline + her noktada teget tutamagi. Tutamak yon ve uzunluklari hedef egrilere
(super elips ailesinin ust / alt / yan cizgileri, temiz_verisi.json 'kontrol') Fusion'da olculerek uydurulur
(teget_uydur.py, degerlendirme basina tek gecici spline). Sag kilavuzun yuksekligi (yc) fit noktalarinda verilir,
uydurma planda (z, x). Cikti: 03_cikti/temiz/govde_kilavuz.json"""
import json, subprocess, sys, os, math
import numpy as np
from scipy.optimize import minimize
KOK = r"C:/Users/celeb/Desktop/btp1"
GIRDI = KOK + "/03_cikti/temiz/teget_girdi.json"
BURA = os.path.dirname(os.path.abspath(__file__))
G = json.load(open(KOK + "/03_cikti/temiz/temiz_verisi.json", encoding="utf-8"))["govde"]
K = np.array(G["kontrol"])                     # z, a, b_ust, b_alt, yc, n, n
zk = [k["z"] for k in G["kesitler"]]
Q = [k["q"] for k in G["kesitler"]]
hedef = {"ust": np.c_[K[:, 0], K[:, 4] + K[:, 2]], "alt": np.c_[K[:, 0], K[:, 4] - K[:, 3]], "sag": np.c_[K[:, 0], -K[:, 1]]}
nokta = {"ust": [[z, q[3] + q[1]] for z, q in zip(zk, Q)], "alt": [[z, q[3] - q[2]] for z, q in zip(zk, Q)],
         "sag": [[z, -q[0]] for z, q in zip(zk, Q)]}

def olc(T):
    for _ in range(2):
        json.dump(T, open(GIRDI, "w"))
        r = subprocess.run([sys.executable, os.path.join(BURA, "fusion_calistir.py"), os.path.join(BURA, "teget_uydur.py")],
                           capture_output=True, text=True, timeout=60)
        if "{" in r.stdout:
            return np.array(json.loads(r.stdout[r.stdout.index("{"):])["egri"])
    return None

sonuc = {}
for ad in ("ust", "alt", "sag"):
    H, N = hedef[ad], nokta[ad]
    eg = np.gradient(H[:, 1], H[:, 0])
    a0 = [float(math.atan(np.interp(z, H[:, 0], eg))) for z, _ in N]
    dz = np.diff([z for z, _ in N])
    L0 = [dz[0] / 3, (dz[0] + dz[1]) / 6, (dz[1] + dz[2]) / 6, dz[2] / 3]

    def T_of(p):
        return {"noktalar": N, "aci": [float(v) for v in p[:4]], "uzunluk": [float(v) for v in p[4:]]}

    def hata(p, bilgi=False):
        if min(p[4:]) < 2: return 1e6
        E = olc(T_of(p))
        if E is None: return 1e6
        d1 = ((H[:, None] - E[None]) ** 2).sum(2).min(1); d2 = ((E[:, None] - H[None]) ** 2).sum(2).min(1)
        if bilgi: return float(np.sqrt(max(d1.max(), d2.max()))), float(np.sqrt(d1.mean()))
        return d1.mean() + d2.mean() + 0.3 * max(d1.max(), d2.max())
    p0 = np.array(a0 + L0)
    adim = [0.1] * 4 + [0.25 * v for v in L0]
    r = minimize(hata, p0, method="Nelder-Mead",
                 options={"maxfev": 200, "initial_simplex": [p0] + [p0 + np.eye(8)[i] * s for i, s in enumerate(adim)]})
    mx, rms = hata(r.x, True)
    T = T_of(r.x); T.update({"sapma_maks": mx, "sapma_rms": rms})
    sonuc[ad] = T
    print(ad, "maks", round(mx, 2), "rms", round(rms, 2), np.round(r.x, 3).tolist(), flush=True)
sonuc["yc"] = [[z, q[3]] for z, q in zip(zk, Q)]
json.dump(sonuc, open(KOK + "/03_cikti/temiz/govde_kilavuz.json", "w"), indent=1)
