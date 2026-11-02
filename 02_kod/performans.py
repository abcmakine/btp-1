"""İP-1: AVL (indüklenmiş) + XFOIL şerit (profil) + gövde/kuyruk parazit sürüklemesiyle trimli performans.

Her C_L için AVL'de trim (elevon ile C_m = 0) çözülür; kanat şeritlerinin yerel c_l ve veteri (fs) okunur.
Yerel Re = V c / nu (V, C_L'den: W = q S C_L). Profil c_d, XFOIL polarlarından (Re'de log, c_l'de doğrusal
enterpolasyon) alınır; c_l > c_l,max(Re) olan şerit "stall" sayılır (kritik kesit yöntemiyle C_L,max).
Gövde: form faktörlü turbülanslı sürtünme (Raymer), ıslak alan model kesitlerinden; kuyruklar: XFOIL NACA 0009
c_d0. Kanat şeritlerinin gövde içinde kalan veter kısmı profil sürüklemesine katılmaz (gövde ayrıca sayılır).
Sınırlamalar: elevon sapmasının profil sürüklemesi, girişim sürüklemesi ve pervane yok.

Kullanım: py -3.12 performans.py  -> 03_cikti/avl/performans.json + grafik
"""
import json
import os
import re
import subprocess

import numpy as np

from montaj import KOK
from xfoil_polar import RE_VARSAYILAN, polar_oku, polar_uret

AVL = os.path.join(KOK, "04_araclar", "avl", "avl352.exe")
KLASOR = os.path.join(KOK, "03_cikti", "avl")
RHO, NU, G = 1.225, 1.5e-5, 9.81


class Polar:
    """Bir profil için Re'ye bağlı polar tablosu: c_d(c_l, Re) ve c_l,max(Re)."""

    def __init__(self, profil, re_listesi, ncrit=9.0):
        self.re, self.tab = [], []
        for r in re_listesi:
            P = polar_oku(polar_uret(profil, r, ncrit))
            if len(P) < 8:
                continue
            i_max = int(np.argmax(P[:, 1]))
            i_min = int(np.argmin(P[:, 1]))
            dal = P[i_min:i_max + 1]                       # bağlı akış dalı (c_l artan)
            dal = dal[np.r_[True, np.diff(dal[:, 1]) > 0]]
            self.re.append(r)
            self.tab.append({"cl": dal[:, 1], "cd": dal[:, 2], "clmax": P[i_max, 1], "clmin": P[i_min, 1]})
        self.lre = np.log(self.re)

    def _re_agirlik(self, re):
        l = np.clip(np.log(re), self.lre[0], self.lre[-1])
        j = int(np.clip(np.searchsorted(self.lre, l) - 1, 0, len(self.re) - 2))
        t = (l - self.lre[j]) / (self.lre[j + 1] - self.lre[j])
        return j, t

    def clmax(self, re):
        j, t = self._re_agirlik(re)
        return (1 - t) * self.tab[j]["clmax"] + t * self.tab[j + 1]["clmax"]

    def cd(self, cl, re):
        j, t = self._re_agirlik(re)
        v = []
        for k in (j, j + 1):
            T = self.tab[k]
            v.append(float(np.interp(np.clip(cl, T["clmin"], T["clmax"]), T["cl"], T["cd"])))
        return (1 - t) * v[0] + t * v[1]


def serit_oku(yol, yuzey="Kanat"):
    """AVL fs çıktısından bir yüzeyin şeritleri: Yle, chord, area, cl (yalnız asıl yarı, YDUP hariç)."""
    t = open(yol, encoding="latin-1").read()
    bloklar = re.split(r"\n\s*Surface #", t)
    satir = []
    for b in bloklar:
        bas = b.splitlines()[0] if b.strip() else ""
        if yuzey not in bas or "YDUP" in bas:
            continue
        for L in b.splitlines():
            p = L.split()
            if len(p) >= 14 and p[0].isdigit():
                try:
                    v = [float(x) for x in p[:15]]
                except ValueError:
                    continue
                satir.append({"y": v[2], "c": v[4], "A": v[5], "cl": v[9]})
    return satir


def avl_tarama(cl_listesi, ad="temiz"):
    k = [f"LOAD {ad}.avl", "OPER"]
    for i, cl in enumerate(cl_listesi):
        for f in (f"fs_{i}.txt", f"ft_{i}.txt"):
            if os.path.exists(os.path.join(KLASOR, f)):
                os.remove(os.path.join(KLASOR, f))
        k += [f"a c {cl:.4f}", "d1 pm 0", "x", f"fs fs_{i}.txt", f"ft ft_{i}.txt"]
    k += ["", "QUIT"]
    subprocess.run([AVL], input="\n".join(k) + "\n", capture_output=True, text=True, cwd=KLASOR, timeout=300)
    sonuc = []
    for i, cl in enumerate(cl_listesi):
        ft = os.path.join(KLASOR, f"ft_{i}.txt")
        if not os.path.exists(ft):
            sonuc.append(None)
            continue
        t = open(ft, encoding="latin-1").read()
        d = lambda ad_: float(re.search(r"\b" + re.escape(ad_) + r"\s*=\s*([-+0-9.Ee]+)", t).group(1))
        sonuc.append({"CL": d("CLtot"), "CDi": d("CDind"), "alfa": d("Alpha"), "elevon": d("elevon"),
                      "Cm": d("Cmtot"), "seritler": serit_oku(os.path.join(KLASOR, f"fs_{i}.txt"))})
    return sonuc


def acik_oran(V):
    """Kanat şeridinin gövde dışında kalan veter oranı f(y): veter [z_TE, z_LE] boyunca gövde yarı genişliği a(z) < y
    olan kısım (üstten bakış). y mm alır."""
    K = np.array(V["govde"]["kontrol"])
    le = np.array(V["kanat"]["kontrol"]["le"]); le = le[np.argsort(le[:, 0])]
    fd = V["parametreler"]["kanat"]["firar_dogrusu"]

    def f(y):
        zl = float(np.interp(-y, le[:, 0], le[:, 1])); zt = fd["z0"] - fd["egim"] * y
        z = np.linspace(zt, zl, 200)
        return float(np.mean(np.interp(z, K[:, 0], K[:, 1]) < y))
    return f


def govde_parazit(V, Sref, hiz):
    """Gövde ıslak alanı (model kesitlerinden süper elips çevresi) ve form faktörlü sürtünme C_D katkısı."""
    K = np.array(V["govde"]["kontrol"])                  # z, a, b_ust, b_alt, yc, n_ust, n_alt
    z = K[:, 0] / 1000
    a, bu, ba = K[:, 1] / 1000, K[:, 2] / 1000, K[:, 3] / 1000
    # elips yaklaşık çevresi (Ramanujan), üst ve alt yarı ayrı
    cev = lambda A, B: np.pi * (3 * (A + B) - np.sqrt((3 * A + B) * (A + 3 * B))) / 2
    P = cev(a, bu) + cev(a, ba)
    Swet = float(np.trapezoid(P, z))
    L = float(z.max() - z.min())
    d_es = float(np.sqrt(4 * np.max(np.pi * a * (bu + ba) / 2) / np.pi))
    f = L / d_es
    FF = 1 + 60 / f ** 3 + f / 400
    Re = hiz * L / NU
    Cf = 0.455 / (np.log10(Re) ** 2.58)
    return Cf * FF * Swet / Sref, {"Swet_m2": Swet, "L_m": L, "f": f, "FF": FF}


def kuyruk_parazit(V, Sref, hiz, polar_k):
    top = 0.0
    for ad in ("ust_dengeleyici",):
        k = [np.array(x) for x in V[ad]["kesitler"]]
        c = [(q[:, 2].max() - q[:, 2].min()) / 1000 for q in k]
        h = abs(k[1][0, 1] - k[0][0, 1]) / 1000
        S = 0.5 * (c[0] + c[1]) * h
        cm = 0.5 * (c[0] + c[1])
        top += polar_k.cd(0.0, hiz * cm / NU) * S / Sref
    A = np.array(V["alt_dengeleyici"]["dis_hat"]) / 1000
    S_alt = float(np.trapezoid(A[:, 1].max() - A[:, 1], A[:, 2])) if len(A) > 2 else 0.0
    S_alt = abs(S_alt) * 0.6
    top += polar_k.cd(0.0, hiz * 0.12 / NU) * 1.2 * S_alt / Sref     # kalın plaka: +%20
    return top


def calis(kutle=0.65, cl_listesi=None):
    from avl_model import VERI, dis_kok, yaz
    V = json.load(open(VERI, encoding="utf-8"))
    bilgi = yaz(V, 250.0, kutle)
    S = bilgi["Sref_m2"]
    W = kutle * G
    pk = Polar("mh60", RE_VARSAYILAN)
    pf = Polar("naca0009", [60e3, 100e3, 200e3, 300e3])
    cl_listesi = cl_listesi or list(np.round(np.arange(0.12, 0.96, 0.04), 3))
    f_acik = acik_oran(V)                                   # gövde içindeki veter kısmı profil sürüklemesine katılmaz
    y_dis = dis_kok() / 1000                                # m: merkez gövde (simetrik, sabit) / dış kanat sınırı
    sonuc = []
    for r in avl_tarama(cl_listesi):
        if r is None:
            continue
        V_ = float(np.sqrt(2 * W / (RHO * S * r["CL"])))
        CDp, kritik = 0.0, 0.0
        for s in r["seritler"]:
            re_ = V_ * s["c"] / NU
            merkez = abs(s["y"]) < y_dis                        # merkez gövde: gövde gibi sabit katkı, stall ölçütü dışı
            p_ = pf if merkez else pk
            if not merkez:
                kritik = max(kritik, s["cl"] / pk.clmax(re_))
            CDp += p_.cd(s["cl"], re_) * s["A"] * f_acik(abs(s["y"]) * 1000)
        CDp = 2 * CDp / S                                   # iki yarı
        CDf, gb = govde_parazit(V, S, V_)
        CDk = kuyruk_parazit(V, S, V_, pf)
        CD = r["CDi"] + CDp + CDf + CDk
        sonuc.append({"CL": r["CL"], "V": V_, "alfa": r["alfa"], "elevon": r["elevon"], "CDi": r["CDi"],
                      "CDp_kanat": CDp, "CD_govde": CDf, "CD_kuyruk": CDk, "CD": CD, "LD": r["CL"] / CD,
                      "E": r["CL"] ** 1.5 / CD, "kritik": kritik})
    # C_L,max: kritik oranın 1'e ulaştığı C_L (doğrusal enterpolasyon)
    cl = np.array([s["CL"] for s in sonuc]); kr = np.array([s["kritik"] for s in sonuc])
    CLmax = float(np.interp(1.0, kr, cl)) if kr.max() >= 1.0 else float(cl.max())
    gecerli = [s for s in sonuc if s["kritik"] < 1.0]
    en_ld = max(gecerli, key=lambda s: s["LD"])
    en_e = max(gecerli, key=lambda s: s["E"])
    ozet = {"geometri": bilgi, "kutle_kg": kutle, "CLmax": CLmax,
            "V_stall_ms": float(np.sqrt(2 * W / (RHO * S * CLmax))),
            "en_LD": en_ld, "en_E": en_e, "govde": gb}
    os.makedirs(KLASOR, exist_ok=True)
    json.dump({"ozet": ozet, "tarama": sonuc}, open(os.path.join(KLASOR, "performans.json"), "w"), indent=1)
    return ozet, sonuc


if __name__ == "__main__":
    oz, ta = calis()
    print(f"{'CL':>5} {'V':>5} {'alfa':>5} {'elev':>5} {'CDi':>7} {'CDp':>7} {'CDgov':>7} {'CDkuy':>7} {'CD':>7} {'L/D':>5} {'E':>5} {'krit':>5}")
    for s in ta:
        print(f"{s['CL']:5.2f} {s['V']:5.1f} {s['alfa']:5.1f} {s['elevon']:5.1f} {s['CDi']:7.4f} {s['CDp_kanat']:7.4f} "
              f"{s['CD_govde']:7.4f} {s['CD_kuyruk']:7.4f} {s['CD']:7.4f} {s['LD']:5.1f} {s['E']:5.1f} {s['kritik']:5.2f}")
    print(json.dumps({k: v for k, v in oz.items() if k != "geometri"}, indent=1, default=float))
