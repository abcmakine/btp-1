"""Fusion disindan yavas surus: her degerlendirmede teget_uydur.py tek bir gecici spline kurup olcer (Fusion'i yormaz).
Degiskenler: tutamak uzunluklari (4) + ara nokta teget acilari (2); nokta konumlari Hermite on-uydurmasindan sabit.
Kullanim: py -3.12 teget_sur.py  -> 03_cikti/temiz/alt_teget.json"""
import json, subprocess, sys, os
import numpy as np
from scipy.optimize import minimize
SP = r"C:/Users/celeb/AppData/Local/Temp/claude/C--Users-celeb-Desktop-btp1/1c6b6537-7606-46ad-91a6-3790065daffe/scratchpad"
GIRDI = r"C:/Users/celeb/Desktop/btp1/03_cikti/temiz/teget_girdi.json"
H = json.load(open(SP + "/alt_hedef.json")); T = np.array(H["T"]); gz, gy = np.array(H["gz"]), np.array(H["gy"])
galt = lambda z: np.interp(z, gz, gy)
R_MIN = 15.0                                                   # en kucuk egrilik yaricapi, mm
G0 = json.load(open(GIRDI))
BURA = os.path.dirname(os.path.abspath(__file__))
say = [0]

def olc(G):
    for _ in range(2):                                   # gecici aksaklikta bir kez daha dene
        json.dump(G, open(GIRDI, "w"))
        r = subprocess.run([sys.executable, os.path.join(BURA, "fusion_calistir.py"), os.path.join(BURA, "teget_uydur.py")],
                           capture_output=True, text=True, timeout=60)
        s = r.stdout
        if "{" in s:
            return np.array(json.loads(s[s.index("{"):])["egri"])
    print("olcum olmadi:", (r.stdout + r.stderr)[-200:], flush=True)
    return None

def G_of(p):
    G = json.loads(json.dumps(G0)); G["uzunluk"] = [float(v) for v in p[:4]]; G["aci"][1], G["aci"][2] = float(p[4]), float(p[5])
    return G

def hata(p, bilgi=False):
    if min(p[:4]) < 5: return 1e6
    E = olc(G_of(p)); say[0] += 1
    if E is None: return 1e6
    d = ((T[:, None] - E[None]) ** 2).sum(2).min(1)
    z3 = G0["noktalar"][3][0]
    m = (E[:, 0] > H["z_bit"]) & (E[:, 0] < z3 - 0.5)
    ceza = np.sum(np.clip(E[m, 1] - (galt(E[m, 0]) + 1), 0, None) ** 2) + 10 * np.sum(np.clip(-np.diff(E[:, 0]), 0, None) ** 2)
    d1 = np.gradient(E, axis=0); d2 = np.gradient(d1, axis=0)
    k = np.abs(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]) / np.linalg.norm(d1, axis=1) ** 3
    ceza += 1e4 * np.sum(np.clip(k - 1.0 / R_MIN, 0, None) ** 2)      # kanca / kose olmasin, fillet sigsin
    f = d.mean() + 0.3 * d.max() + ceza
    if bilgi: return np.sqrt(d.max()), np.sqrt(d.mean())
    if say[0] % 20 == 0: print(say[0], round(f, 3), np.round(p, 3).tolist(), flush=True)
    return f

p0 = np.r_[G0["uzunluk"], G0["aci"][1], G0["aci"][2]]
r = minimize(hata, p0, method="Nelder-Mead", options={"maxfev": 260, "initial_simplex": [p0] + [p0 + np.eye(6)[i] * s for i, s in enumerate([10, 10, 10, 10, 0.15, 0.15])]})
mx, rms = hata(r.x, True)
G = G_of(r.x); G.update({"sapma_maks": float(mx), "sapma_rms": float(rms)})
json.dump(G, open(GIRDI, "w")); json.dump(G, open(r"C:/Users/celeb/Desktop/btp1/03_cikti/temiz/alt_teget.json", "w"), indent=1)
print("sonuc maks", round(mx, 2), "rms", round(rms, 2), G)
