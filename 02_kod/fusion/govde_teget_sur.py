"""Govde istasyonlari: her kesit 4 noktali kapali fitted spline (ust, yan, alt, yan) + teget tutamaklari (ust/alt
yatay, yanlar dusey); tutamak uzunluklari (ust, yan, alt) super elips kesite Fusion'da olculerek uydurulur
(teget_uydur.py, degerlendirme basina tek gecici spline). Kuyruk (z = 0) motor cemberi: tam cember, uydurma yok.
Cikti: 03_cikti/temiz/govde_teget.json"""
import json, subprocess, sys, os, math
import numpy as np
from scipy.optimize import minimize
KOK = r"C:/Users/celeb/Desktop/btp1"
GIRDI = KOK + "/03_cikti/temiz/teget_girdi.json"
BURA = os.path.dirname(os.path.abspath(__file__))
G = json.load(open(KOK + "/03_cikti/temiz/temiz_verisi.json", encoding="utf-8"))["govde"]

def olc(T):
    for _ in range(2):
        json.dump(T, open(GIRDI, "w"))
        r = subprocess.run([sys.executable, os.path.join(BURA, "fusion_calistir.py"), os.path.join(BURA, "teget_uydur.py")],
                           capture_output=True, text=True, timeout=60)
        if "{" in r.stdout:
            return np.array(json.loads(r.stdout[r.stdout.index("{"):])["egri"])
    return None

def kesit_T(q, L):
    a, bu, ba, yc = q[:4]
    return {"kapali": True, "noktalar": [[0.0, yc + bu], [-a, yc], [0.0, yc - ba], [a, yc]],
            "aci": [math.pi, -math.pi / 2, 0.0, math.pi / 2], "uzunluk": [float(L[0]), float(L[1]), float(L[2]), float(L[1])]}

sonuc = {}
for k in G["kesitler"]:
    q, Y = k["q"], np.array(k["yogun"])
    if abs(q[1] - q[0]) < 1e-6 and abs(q[2] - q[0]) < 1e-6 and abs(q[4] - 2) < 1e-6:
        sonuc[str(k["z"])] = {"cember": True, "R": q[0], "yc": q[3]}
        continue
    def hata(L, bilgi=False):
        if min(L) < 1: return 1e6
        E = olc(kesit_T(q, L))
        if E is None: return 1e6
        d1 = ((Y[:, None] - E[None]) ** 2).sum(2).min(1); d2 = ((E[:, None] - Y[None]) ** 2).sum(2).min(1)
        if bilgi: return float(np.sqrt(max(d1.max(), d2.max()))), float(np.sqrt(d1.mean()))
        return d1.mean() + d2.mean() + 0.3 * max(d1.max(), d2.max())
    a, bu, ba = q[:3]
    L0 = np.array([0.55 * a, 0.55 * (bu + ba) / 2, 0.55 * a])
    r = minimize(hata, L0, method="Nelder-Mead", options={"maxfev": 70, "initial_simplex": [L0] + [L0 + np.eye(3)[i] * 0.15 * L0[i] for i in range(3)]})
    mx, rms = hata(r.x, True)
    T = kesit_T(q, r.x); T.update({"sapma_maks": mx, "sapma_rms": rms})
    sonuc[str(k["z"])] = T
    print(k["z"], "maks", round(mx, 2), "rms", round(rms, 2), np.round(r.x, 2).tolist(), flush=True)
json.dump(sonuc, open(KOK + "/03_cikti/temiz/govde_teget.json", "w"), indent=1)
