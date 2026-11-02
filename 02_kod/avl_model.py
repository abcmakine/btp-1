"""İP-1: temiz parametrik modelden AVL geometri dosyası (.avl) ve kütle girdisi üretir.

Kaynak: 03_cikti/temiz/temiz_verisi.json (temiz_veri.py <- temiz_parametre.json).
Eksen dönüşümü (temiz model, mm -> AVL, m):
  AVL X = (Z0 - z) / 1000   (geriye pozitif; Z0 = kök hücum z'si, kök hücumu X = 0)
  AVL Y = |x| / 1000        (açıklık, sağ yarı; YDUPLICATE 0 ile ayna)
  AVL Z = y / 1000          (yukarı)
Kanat: kökten (x = 0) uca (x = -395) sık kesitler; hücum kenarı modelin hücum eğrisinden (kontrol le), firar doğrusu
parametreden, uçta winglet kalkışı. Profil dış kanatta MH 60 (AFILE), merkez gövdede (y < 85) simetrik NACA 0009 (sabit). Elevon: Peregrine elevonu (açıklık 59-273 mm,
menteşe ~%75 veter). Dikey kuyruklar yanal kararlılık için (boyuna sonuçları etkilemez).

Kullanım: py -3.12 avl_model.py [--xcg_mm 250]  -> 03_cikti/avl/temiz.avl
"""
import argparse
import json
import os

import numpy as np

from montaj import KOK

VERI = os.path.join(KOK, "03_cikti", "temiz", "temiz_verisi.json")
CIKTI = os.path.join(KOK, "03_cikti", "avl")
PROFIL = os.path.join(KOK, "coord_seligFmt")
ELEVON_Y = (59.4, 273.1)        # mm, Peregrine elevonu (temiz çerçeve)
ELEVON_MENTESE = (0.3697, 68.805)   # düz menteşe doğrusu z = a*y + b (mm), Peregrine elevon STL'sinin ön kenarından
KESIT_KURGU = "planform31"      # planform31 | az | sik
KESIT_SAYISI = 31
DIS_DAGILIM = "yarim"           # dış kanat: kosinus (iki uç sık) | yarim (yalnız uç sık, sinüs)
AZ_TOL = 2.0                    # mm (az): hucum kenari dogrusal ara deger sapma siniri
TEGET = os.path.join(KOK, "03_cikti", "temiz", "kanat_teget.json")
KOK_PROFIL = "0009"             # merkez gövde (y < Y_DIS) kesitleri: simetrik NACA, tüm tasarımlarda sabit


def dis_kok(T=None):
    """Dış kanat kökü y_dis (mm): hücum eğrisinin kök eğrisini bitirdiği geçiş noktası (85)."""
    T = T or json.load(open(TEGET, encoding="utf-8"))
    return abs(T["kok"]["noktalar"][-1][0])


def govde_girisi(V, le):
    """Hücum eğrisinin gövdeye girdiği açıklık y (mm): y = a(z_LE(y)), a gövde yarı genişliği (üstten)."""
    K = np.array(V["govde"]["kontrol"])                     # z, a, ...
    y = np.linspace(0.0, 150.0, 3001)
    zl = np.interp(-y, le[::-1, 0], le[::-1, 1])
    return float(y[np.argmin(np.abs(y - np.interp(zl, K[:, 0], K[:, 1])))])


def planform_istasyonlari(V, le, x_uc, n=KESIT_SAYISI):
    """Merkez gövde (kök eğrisi, y 0..y_dis) sabit: 0, hücumun gövdeye girdiği y ve elevon başı istasyon.
    Dış kanat (y_dis..uç): yarım kosinüs (sinüs) dağılımı, yalnız uçta sık; uç eğrisi noktaları, elevon sonu ve uç
    sabit istasyon, her sabit aralık açıdaki payı kadar istasyon alır. Tam kosinüs y_dis'te de sıklaştırır; 5 mm'lik
    merkez şeritlerinin yanında 1 mm'lik şerit sahte bir c_l tepesi verdi (2.5 mm'lik referans modelde yok)."""
    T = json.load(open(TEGET, encoding="utf-8"))
    s = abs(x_uc)
    y_dis = dis_kok(T)                                       # kök eğrisinin bittiği geçiş noktası (85)
    merkez = sorted({0.0, round(govde_girisi(V, le), 1)} | {v for v in ELEVON_Y if v < y_dis})
    sab = {y_dis, s} | {v for v in ELEVON_Y if v > y_dis} | {abs(p[0]) for p in T["uc"]["noktalar"]}
    sab = np.array(sorted(sab))
    u = (sab - y_dis) / (s - y_dis)
    th = np.arccos(1 - 2 * u) if DIS_DAGILIM == "kosinus" else np.arcsin(u)
    d = np.diff(th)
    m_dis = n - len(merkez) - 1                               # dış kanattaki aralık sayısı
    pay = d / d.sum() * m_dis
    k = np.maximum(1, np.round(pay)).astype(int)
    while k.sum() != m_dis:
        if k.sum() < m_dis:
            k[np.argmax(pay - k)] += 1
        else:
            k[np.argmin(np.where(k > 1, pay - k, np.inf))] -= 1
    ys = [y_dis]
    for a, b, m in zip(th[:-1], th[1:], k):
        q = np.linspace(a, b, m + 1)[1:]
        ys += list(y_dis + (s - y_dis) * ((1 - np.cos(q)) / 2 if DIS_DAGILIM == "kosinus" else np.sin(q)))
    ys = np.array(ys)
    for v in sab:                                            # sabit noktalar tam değerinde
        ys[np.argmin(np.abs(ys - v))] = v
    return sorted((-np.r_[merkez, ys]).tolist(), reverse=True)


def sik_kesitler(V, adim=1.0):
    """Gerçek planform: 1 mm aralıklı kesitler (alan ve MAC için)."""
    P = V["parametreler"]["kanat"]
    le = np.array(V["kanat"]["kontrol"]["le"]); le = le[np.argsort(-le[:, 0])]
    kalk = np.array(V["kanat"]["kontrol"].get("kalkis") or [[0.0, 0.0]])
    xs = np.r_[np.arange(0.0, le[:, 0].min(), -adim), le[:, 0].min()]
    return [_kesit(x, le, P["firar_dogrusu"], kalk, P["y"]) for x in xs]


def kanat_kesitleri(V):
    P = V["parametreler"]["kanat"]
    fd, y0 = P["firar_dogrusu"], P["y"]
    le = np.array(V["kanat"]["kontrol"]["le"])           # (x, z_le), x -395 .. 0
    le = le[np.argsort(-le[:, 0])]                          # x = 0 -> -395
    kalk = np.array(V["kanat"]["kontrol"].get("kalkis") or [[0.0, 0.0]])
    x_uc = float(le[:, 0].min())
    if KESIT_KURGU == "planform31":
        return [_kesit(x, le, fd, kalk, y0) for x in planform_istasyonlari(V, le, x_uc)]
    if KESIT_KURGU == "az":
        # az kesit (kullanıcı: 31 kesit fazla): CAD profil istasyonları + elevon sınırları; hücum kenarının doğrusal
        # ara değeri modelden en fazla AZ_TOL mm sapana kadar en kötü noktaya kesit eklenir (açgözlü)
        xs = sorted(set([0.0, x_uc, -ELEVON_Y[0], -ELEVON_Y[1]] + [float(v) for v in V["kanat"]["x"]]), reverse=True)
        yogun = np.linspace(0.0, x_uc, 400)
        hedef = np.interp(yogun, le[::-1, 0], le[::-1, 1])
        while True:
            q = np.array(sorted(xs))
            ara = np.interp(yogun, q, np.interp(q, le[::-1, 0], le[::-1, 1]))
            h = np.abs(ara - hedef)
            if h.max() <= AZ_TOL:
                break
            xs = sorted(set(xs + [round(float(yogun[int(np.argmax(h))]), 2)]), reverse=True)
        return [_kesit(x, le, fd, kalk, y0) for x in xs]
    # açıklık istasyonları: kök eğrisi (0..-85) ve uç (-290..-395) 10 mm, düz bölge 25 mm, + elevon sınırları
    xs = np.r_[np.arange(0.0, -85.0, -10.0), np.arange(-85.0, -290.0, -25.0), np.arange(-290.0, x_uc, -10.0), [x_uc],
               [-ELEVON_Y[0], -ELEVON_Y[1]]]
    sinir = [-ELEVON_Y[0], -ELEVON_Y[1]]
    xs = [x for x in xs if x in sinir or all(abs(x - q) > 3.0 for q in sinir)]   # elevon sinirina cok yakin kesit olmasin
    xs = sorted(set(np.round(xs, 3)), reverse=True)
    return [_kesit(x, le, fd, kalk, y0) for x in xs]


def _kesit(x, le, fd, kalk, y0):
    zle = float(np.interp(x, le[::-1, 0], le[::-1, 1]))
    zte = fd["z0"] + fd["egim"] * x
    dy = float(np.interp(x, kalk[:, 0], kalk[:, 1])) if len(kalk) > 1 else 0.0
    return {"x": x, "zle": zle, "c": zle - zte, "y": y0 + dy}


def alan_mac(sec):
    """Yarım kanat planform alanı ve ortalama aerodinamik veter (trapez entegrasyonu), mm."""
    b = np.array([abs(s["x"]) for s in sec]); c = np.array([s["c"] for s in sec])
    o = np.argsort(b); b, c = b[o], c[o]
    S2 = np.trapezoid(c, b)
    mac = np.trapezoid(c ** 2, b) / S2
    # MAC hücum konumu (X ekseninde)
    zle = np.array([s["zle"] for s in sec])[o]
    xle_mac = np.trapezoid(c * zle, b) / S2
    return 2 * S2, mac, xle_mac, 2 * b.max()


def yaz(V, xcg_mm=None, kutle_kg=0.65, ad="temiz"):
    sec = kanat_kesitleri(V)
    Z0 = sec[0]["zle"]
    S, mac, zle_mac, bspan = alan_mac(sik_kesitler(V))      # referanslar gerçek planformdan (istasyon düzeninden bağımsız)
    X = lambda z: (Z0 - z) / 1000.0
    xcg = X(xcg_mm) if xcg_mm is not None else X(zle_mac) + 0.25 * mac / 1000.0
    os.makedirs(CIKTI, exist_ok=True)
    import shutil
    shutil.copy(os.path.join(PROFIL, "mh60.dat"), os.path.join(CIKTI, "mh60.dat"))
    prof = "mh60.dat"                                        # AVL ayni klasorde calisir (kisa yol)
    L = [f"{ad} - Chupito sinifi ucan kanat (temiz parametrik model)",
         "0.0                      ! Mach",
         "0  0  0.0                ! iYsym iZsym Zsym",
         f"{S/1e6:.6f}  {mac/1000:.6f}  {bspan/1000:.6f}   ! Sref Cref Bref",
         f"{xcg:.6f}  0.0  0.0     ! Xref Yref Zref (CG)",
         "0.0                      ! CDp (profil suruklemesi ayri, XFOIL)",
         "#", "SURFACE", "Kanat", "12  1.0                ! Nchord Cspace (Nspan kesit bazinda)",
         "YDUPLICATE", "0.0", "ANGLE", "0.0"]
    y_dis = dis_kok()
    for i, s in enumerate(sec):
        yb = abs(s["x"])
        gen = abs(sec[i + 1]["x"] - s["x"]) if i + 1 < len(sec) else 5.0
        ns = max(1, int(round(gen / 5.0)))                   # bu kesitten sonrakine kadar girdap sayisi (~5 mm)
        L += ["SECTION", f"{X(s['zle']):.6f}  {yb/1000:.6f}  {s['y']/1000:.6f}  {s['c']/1000:.6f}  0.0  {ns}  0.0"]
        L += ["NACA", KOK_PROFIL] if yb < y_dis - 1e-6 else ["AFILE", prof]    # merkez gövde simetrik ve sabit
        if ELEVON_Y[0] - 1e-6 <= yb <= ELEVON_Y[1] + 1e-6:
            xh = (s["zle"] - (ELEVON_MENTESE[0] * yb + ELEVON_MENTESE[1])) / s["c"]   # kesitte menteşe/veter
            L += ["CONTROL", f"elevon  1.0  {xh:.4f}  0.0 0.0 0.0  1.0"]
    # üst dikey kuyruk (simetri düzleminde, düşey yüzey)
    U = V["ust_dengeleyici"]
    L += ["#", "SURFACE", "Ust_dengeleyici", "8  1.0  10  1.0"]
    for k in U["kesitler"]:
        k = np.array(k); zl, zt = k[:, 2].max(), k[:, 2].min()
        L += ["SECTION", f"{X(zl):.6f}  0.0  {k[0,1]/1000:.6f}  {(zl-zt)/1000:.6f}  0.0", "NACA", "0009"]
    # alt dengeleyici (düz plaka, kaba: dış hattan kök ve alt kesit)
    A = V["alt_dengeleyici"]
    d = np.array(A["dis_hat"])
    yb_ = d[:, 1].min(); zf = d[np.argmin(d[:, 1]), 2]
    alt = d[d[:, 1] <= yb_ + 1.0]
    L += ["#", "SURFACE", "Alt_dengeleyici", "6  1.0  6  1.0",
          "SECTION", f"{X(alt[:,2].max()):.6f}  0.0  {yb_/1000:.6f}  {(alt[:,2].max()-alt[:,2].min())/1000:.6f}  0.0",
          "SECTION", f"{X(d[:,2].max()):.6f}  0.0  {A['y_ic']/1000:.6f}  {(d[:,2].max()-d[:,2].min())/1000:.6f}  0.0"]
    yol = os.path.join(CIKTI, ad + ".avl")
    open(yol, "w", encoding="ascii", errors="replace").write("\n".join(L) + "\n")
    # kütle dosyası (AVL .mass): yalnız toplam kütle ve CG (atalet kabaca)
    m = [f"Lunit = 1.0 m", "Munit = 1.0 kg", "Tunit = 1.0 s", "g = 9.81", "rho = 1.225",
         "# m  x  y  z  Ixx Iyy Izz", f"{kutle_kg:.3f}  {xcg:.4f}  0.0  0.0  0.006  0.004  0.010"]
    open(os.path.join(CIKTI, ad + ".mass"), "w").write("\n".join(m) + "\n")
    return {"avl": yol, "Sref_m2": S / 1e6, "Cref_m": mac / 1000, "Bref_m": bspan / 1000, "Xcg_m": xcg,
            "Xle_mac_m": X(zle_mac), "kesit_sayisi": len(sec)}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--xcg_mm", type=float, default=250.0, help="CG z konumu (temiz model, mm); Chupito CG isareti ~250")
    a = ap.parse_args()
    V = json.load(open(VERI, encoding="utf-8"))
    print(json.dumps(yaz(V, a.xcg_mm), indent=1))
