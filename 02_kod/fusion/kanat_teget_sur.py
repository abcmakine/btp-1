"""Kanat hucum kenari referansi (kullanici: az nokta + teget yonu/agirligi): duz hucum dogrusu (x_bas .. x_uc) + kok
egrisi (2 noktali spline: x = 0'da teget -x, x_bas'ta dogruya teget) + uc egrisi (3 noktali spline: x_uc'ta dogruya
teget, ara nokta, uc). Tutamak uzunluklari (ve ucta yon / ara nokta) hedef hucum egrisine (kanat_le_hedef.json)
Fusion'da olculerek uydurulur (teget_uydur.py, degerlendirme basina tek gecici spline). Eskiz koordinati (x, z).
Cikti: 03_cikti/temiz/kanat_teget.json"""
import json, subprocess, sys, os
import numpy as np
from scipy.optimize import minimize
KOK = r"C:/Users/celeb/Desktop/btp1"
GIRDI = KOK + "/03_cikti/temiz/teget_girdi.json"
H = json.load(open(KOK + "/03_cikti/temiz/kanat_le_hedef.json")); TT = np.array(H["T"])
P = json.load(open(KOK + "/02_kod/temiz_parametre.json", encoding="utf-8"))["kanat"]
BURA = os.path.dirname(os.path.abspath(__file__))
R_MIN = 15.0
le = lambda x: float(np.interp(x, TT[:, 0], TT[:, 1]))
X_BAS, X_UC, X_SON = P["hucum_egri"]["x_bas"], P["x_uc"], float(TT[0, 0])
A_HAT = float(np.pi + np.arctan(P["hucum_dogrusu"]["egim"]))    # -x yonunde hareket: (-1, -egim), egim < 0

def olc(G):
    for _ in range(2):
        json.dump(G, open(GIRDI, "w"))
        r = subprocess.run([sys.executable, os.path.join(BURA, "fusion_calistir.py"), os.path.join(BURA, "teget_uydur.py")],
                           capture_output=True, text=True, timeout=60)
        if "{" in r.stdout:
            return np.array(json.loads(r.stdout[r.stdout.index("{"):])["egri"])
    return None

def uydur(G_of, p0, adim, T, nfev, bas_egrilik=0.0):
    def hata(p, bilgi=False):
        G = G_of(p)
        if G is None or min(G["uzunluk"]) < 3: return 1e6
        E = olc(G)
        if E is None: return 1e6
        d1 = ((T[:, None] - E[None]) ** 2).sum(2).min(1); d2 = ((E[:, None] - T[None]) ** 2).sum(2).min(1)
        g1 = np.gradient(E, axis=0); g2 = np.gradient(g1, axis=0)
        k = np.abs(g1[:, 0] * g2[:, 1] - g1[:, 1] * g2[:, 0]) / np.linalg.norm(g1, axis=1) ** 3
        if bilgi: return float(np.sqrt(max(d1.max(), d2.max()))), float(np.sqrt(d1.mean()))
        n0 = max(3, len(k) // 12)                                    # baslangic bolgesi: dogruya G2'ye yakin gecis
        return (d1.mean() + d2.mean() + 0.3 * max(d1.max(), d2.max()) + 1e4 * np.sum(np.clip(k - 1 / R_MIN, 0, None) ** 2)
                + bas_egrilik * np.mean(k[1:n0] ** 2))
    p0 = np.array(p0, float)
    r = minimize(hata, p0, method="Nelder-Mead",
                 options={"maxfev": nfev, "initial_simplex": [p0] + [p0 + np.eye(len(p0))[i] * s for i, s in enumerate(adim)]})
    G = G_of(r.x); G["sapma_maks"], G["sapma_rms"] = hata(r.x, True)
    return G

f = lambda v: [float(t) for t in v]
# kok egrisi: x = 0 -> x_bas
Tk = TT[TT[:, 0] >= X_BAS]
ESKI = json.load(open(KOK + "/03_cikti/temiz/kanat_teget.json")) if os.path.exists(KOK + "/03_cikti/temiz/kanat_teget.json") else None
kok = ESKI["kok"] if ESKI and "--yalniz-uc" in sys.argv else uydur(lambda p: {"noktalar": [[0.0, le(0.0)], [X_BAS, le(X_BAS)]], "aci": [np.pi, A_HAT], "uzunluk": f(p)},
            [30, 30], [15, 15], Tk, 80)
print("kok", kok, flush=True)
# uc egrisi: x_uc -> ara -> x_son
Tu = TT[TT[:, 0] <= X_UC]
def G_uc(p):
    xm, am, a3, L0, Lm, L3 = p
    if not (X_SON + 10 < xm < X_UC - 10): return None
    return {"noktalar": [[X_UC, le(X_UC)], [xm, le(xm)], [X_SON, le(X_SON)]], "aci": f([A_HAT, am, a3]), "uzunluk": f([L0, Lm, L3])}
a_son = float(np.arctan2(TT[0, 1] - TT[1, 1], TT[0, 0] - TT[1, 0]))
p_uc = [-365, np.pi + 0.6, a_son, 25, 20, 10]
if ESKI:
    u = ESKI["uc"]; p_uc = [u["noktalar"][1][0], u["aci"][1], u["aci"][2], u["uzunluk"][0], u["uzunluk"][1], u["uzunluk"][2]]
uc = uydur(G_uc, p_uc, [10, 0.2, 0.2, 10, 8, 5], Tu, 260, bas_egrilik=0.0)   # 2e6 denendi: x -320de 5 mm tasma, kullanilmadi
print("uc", uc, flush=True)
for G in (kok, uc):
    G.pop("egri", None)
json.dump({"x_bas": X_BAS, "x_uc": X_UC, "x_son": X_SON, "kok": kok, "uc": uc,
           "hat": [[X_BAS, le(X_BAS)], [X_UC, le(X_UC)]]}, open(KOK + "/03_cikti/temiz/kanat_teget.json", "w"), indent=1)
