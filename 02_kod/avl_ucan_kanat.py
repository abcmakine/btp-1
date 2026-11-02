"""İP-1: parametrik uçan kanattan (ucan_kanat_param) AVL modeli: planform + kesit profili, burulma, dihedral.

Planform dışı değişkenler 4 kontrol istasyonunda tanımlanır: kök (y = 0), kırılma (yk), uç bölgesi başı (yt), uç (s).
  profil   : her kontrol istasyonunda bir profil adı (coord_seligFmt); aradaki istasyonlarda iki komşu profilin
             koordinatları y'ye göre doğrusal karıştırılır (AVL'ye karışık profil dosyası verilir)
  burulma  : kontrol istasyonlarında açı (kök 0° referans), arada doğrusal (AVL Ainc)
  dihedral : 3 panel (kök–kırılma, kırılma–uç başı, uç başı–uç), panel boyunca sabit açı (AVL Zle)
İç hacim: merkez gövdenin (0..yk) profil kesit alanlarından hacmi ve kökteki en büyük kalınlık; Chupito gövdesinden
türetilen gereksinimlerle karşılaştırılır (hacim_kontrol).
Elevon: dış kanatta, kırılmadan sonra ve uç bölgesinden önce; menteşe veterin ELEVON_MENTESE oranında.
İstasyonlar (yarım kanat 31): kök, kırılma geçişinin iki ucu, kırılma, elevon sınırları, uç başı ve uç sabit; merkez
gövdede birkaç, dış kanatta yarım kosinüs (uçta sık).
Ağırlık merkezi: nötr noktanın SM_HEDEF·MAC önüne konur (her tasarımda aynı statik marj).
Winglet (kuyruksuz tasarımda yön kararlılığı): uçta ayrı yüzey, NACA 0009; K["winglet"] = {h: yükseklik mm,
  egim: dikeyden dışa eğim derece, ok: hücum ok açısı derece, lam: sivrilme, toe: burun içe
  açı derece}. Kök veteri kanat ucunun veterine eşit (uçtaki veter ε ile belirlenir). h = 0 winglet yok demektir.

Kullanım: py -3.12 avl_ucan_kanat.py  -> Chupito parametreleriyle 03_cikti/avl/ucan_kanat.avl ve kontrol çıktısı
"""
import json
import os

import numpy as np

import ucan_kanat_param as uk
from avl_calistir import KLASOR, calistir
from profil_tara import VT, geometri, oku

KESIT_SAYISI = 31
NCHORD = 12                        # veter boyunca girdap sayısı
SERIT_MM = 5.0                     # açıklık boyunca girdap şeridi genişliği (mm)
ELEVON_MENTESE = 0.75              # menteşe/veter
ELEVON_PAY = 0.05                  # elevon, kırılmadan ve uç başından dış kanat açıklığının bu oranı kadar içeride
SM_HEDEF = 0.08                    # statik marj (MAC oranı)
HACIM_ORAN = 0.85                  # iç hacim kısıtı: merkez hacmi ve kök kalınlığı Chupito gövdesinin en az bu oranı
UK_DIR = "uk"                      # karışık profil dosyaları (AVL klasörüne göre)
KESIT_CHUPITO = {"profil": ["naca23018", "mh60", "mh60", "mh60"],  # kök: kalın merkez kesit (merkez_profil_tara)
                 "burulma": [0.0, 0.0, 0.0, 0.0], "dihedral": [0.0, 0.0, 3.0],
                 "winglet": {"h": 0.0, "egim": 0.0, "ok": 30.0, "lam": 0.6, "toe": 0.0}}
WINGLET_ARALIK = {"h": (0, 120), "egim": (0, 30), "ok": (0, 45), "lam": (0.3, 1.0), "toe": (-4, 2)}
CNB_MIN = 0.03                     # yön kararlılığı alt sınırı, 1/rad (geçici; kısıtlar konuşulunca kesinleşecek)


def kontrol_y(P):
    yt = P["yk"] + P["yt_f"] * (uk.S_YARI - P["yk"])
    return np.array([0.0, P["yk"], yt, uk.S_YARI])


def elevon_y(P):
    yk, yt, s = kontrol_y(P)[1:]
    pay = ELEVON_PAY * (s - yk)
    return yk + max(pay, P["d"]), yt - pay


def istasyonlar(P, n=KESIT_SAYISI):
    y0, yk, yt, s = kontrol_y(P)
    e0, e1 = elevon_y(P)
    d = min(P["d"], 0.9 * yk)
    merkez = [0.0, yk / 3, 2 * yk / 3, yk - d]                    # merkez gövde ve geçiş başı
    sab = np.array(sorted({yk, yk + d, e0, e1, yt, s}))
    sab = sab[sab >= yk]
    u = (sab - yk) / (s - yk)
    th = np.arcsin(np.clip(u, 0, 1))                              # yarım kosinüs: uçta sık
    m = n - len(merkez) - 1
    pay = np.diff(th) / np.diff(th).sum() * m
    k = np.maximum(1, np.round(pay)).astype(int)
    while k.sum() != m:
        k[np.argmax(pay - k) if k.sum() < m else np.argmin(np.where(k > 1, pay - k, np.inf))] += 1 if k.sum() < m else -1
    ys = [yk]
    for a, b, q in zip(th[:-1], th[1:], k):
        ys += list(yk + (s - yk) * np.sin(np.linspace(a, b, q + 1)[1:]))
    ys = np.array(ys)
    for v in sab:
        ys[np.argmin(np.abs(ys - v))] = v
    return np.array(sorted(set(np.round(np.r_[merkez, ys], 3))))


def _profil(ad, n=61):
    """Profil koordinatları kosinüs aralıklı ortak x'te: (x, y_üst, y_alt), veter 1."""
    P, i = oku(os.path.join(VT, ad + ".dat"))
    ust, alt = P[:i + 1][::-1], P[i:]
    x = 0.5 * (1 - np.cos(np.linspace(0, np.pi, n)))
    return x, np.interp(x, ust[:, 0], ust[:, 1]), np.interp(x, alt[:, 0], alt[:, 1])


def karisim(ad1, ad2, w):
    x, u1, a1 = _profil(ad1)
    _, u2, a2 = _profil(ad2)
    return x, (1 - w) * u1 + w * u2, (1 - w) * a1 + w * a2


def tc(ad):
    return geometri(*oku(os.path.join(VT, ad + ".dat")))["tc"]


def kesit_degeri(P, K, y):
    """y'de profil karışımı (ad1, ad2, w), burulma ve dihedral z'si."""
    yc = kontrol_y(P)
    j = int(np.clip(np.searchsorted(yc, y, side="right") - 1, 0, 2))
    w = float((y - yc[j]) / (yc[j + 1] - yc[j]))
    teta = float(np.interp(y, yc, K["burulma"]))
    z = 0.0
    for i in range(3):                                            # panel dihedralları birikimli
        a, b = yc[i], yc[i + 1]
        z += max(0.0, min(y, b) - a) * np.tan(np.radians(K["dihedral"][i]))
    return K["profil"][j], K["profil"][j + 1], w, teta, z


def hacim_kontrol(P, K, n=200):
    """Merkez gövde iç hacmi (iki yarı, litre) ve kökte en büyük kalınlık (mm); profil kesit alanı ≈ 0.68·t·c²."""
    y = np.linspace(0, P["yk"], n)
    le, te = uk.planform(P, y)
    c = te - le
    t = np.array([(1 - w) * tc(a) + w * tc(b) for a, b, w, *_ in (kesit_degeri(P, K, q) for q in y)])
    V = 2 * np.trapezoid(0.68 * t * c**2, y) / 1e6
    return {"hacim_L": float(V), "h_kok_mm": float(t[0] * c[0])}


def chupito_gereksinim():
    """Chupito gövdesinin hacmi (litre) ve yüksekliği (mm): merkez gövdenin taşıması gereken iç hacim için referans."""
    V = json.load(open(uk.VERI, encoding="utf-8"))
    K = np.array(V["govde"]["kontrol"])                           # z, a, b_ust, b_alt
    A = np.pi * K[:, 1] * (K[:, 2] + K[:, 3]) / 2
    return {"hacim_L": float(np.trapezoid(A, K[:, 0]) / 1e6), "h_mm": float((K[:, 2] + K[:, 3]).max())}


def hacim_kisit(P, K, G=None):
    """İç hacim kısıtı: merkez gövde hacmi ve kök kalınlığı Chupito gövdesinin HACIM_ORAN katından az olmamalı."""
    G = G or chupito_gereksinim()
    h = hacim_kontrol(P, K)
    o_V, o_h = h["hacim_L"] / G["hacim_L"], h["h_kok_mm"] / G["h_mm"]
    return {**h, "hacim_oran": o_V, "kalinlik_oran": o_h, "saglar": bool(min(o_V, o_h) >= HACIM_ORAN)}


def yaz(P, K, ad="ucan_kanat", xcg=None, kutle=0.65, klasor=KLASOR):
    os.makedirs(os.path.join(klasor, UK_DIR), exist_ok=True)
    o = uk.ozellik(P)
    S, mac, b = o["S_m2"], o["MAC_mm"] / 1000, 2 * uk.S_YARI / 1000
    ys = istasyonlar(P)
    le, te = uk.planform(P, ys)
    e0, e1 = elevon_y(P)
    if xcg is None:                                               # ilk tahmin: MAC'in %25'i
        yy = np.linspace(0, uk.S_YARI, 2000); l2, t2 = uk.planform(P, yy); c2 = t2 - l2
        xcg = (np.trapezoid(c2 * (l2 + 0.25 * c2), yy) / np.trapezoid(c2, yy)) / 1000
    L = [f"{ad} - parametrik ucan kanat", "0.0", "0  0  0.0", f"{S:.6f}  {mac:.6f}  {b:.6f}",
         f"{xcg:.6f}  0.0  0.0", "0.0", "#", "SURFACE", "Kanat", f"{NCHORD}  1.0", "YDUPLICATE", "0.0", "ANGLE", "0.0"]
    for i, y in enumerate(ys):
        a1, a2, w, teta, z = kesit_degeri(P, K, y)
        x, u, al = karisim(a1, a2, w)
        dosya = f"{UK_DIR}/k{i:02d}.dat"
        with open(os.path.join(klasor, dosya), "w") as f:
            f.write(f"k{i:02d} {a1}/{a2} {w:.2f}\n")
            for xi, yi in zip(np.r_[x[::-1], x[1:]], np.r_[u[::-1], al[1:]]):
                f.write(f"{xi:.6f} {yi:.6f}\n")
        c = te[i] - le[i]
        gen = ys[i + 1] - y if i + 1 < len(ys) else 5.0
        ns = max(1, int(round(gen / SERIT_MM)))
        L += ["SECTION", f"{le[i]/1000:.6f}  {y/1000:.6f}  {z/1000:.6f}  {c/1000:.6f}  {teta:.4f}  {ns}  0.0",
              "AFILE", dosya]
        if e0 - 1e-6 <= y <= e1 + 1e-6:
            L += ["CONTROL", f"elevon  1.0  {ELEVON_MENTESE:.3f}  0.0 0.0 0.0  1.0"]
    L += winglet_satirlari(P, K)
    open(os.path.join(klasor, ad + ".avl"), "w").write("\n".join(L) + "\n")
    m = ["Lunit = 1.0 m", "Munit = 1.0 kg", "Tunit = 1.0 s", "g = 9.81", "rho = 1.225",
         f"{kutle:.3f}  {xcg:.4f}  0.0  0.0  0.006  0.004  0.010"]
    open(os.path.join(klasor, ad + ".mass"), "w").write("\n".join(m) + "\n")
    return {"S_m2": S, "MAC_m": mac, "AR": o["AR"], "Xcg_m": xcg, "istasyon": len(ys)}


def winglet_satirlari(P, K):
    """Uçta winglet yüzeyi (AVL SURFACE). Kök veteri kanat ucunun veterine eşit ve onunla hizalı (winglet uçtan
    taşmaz); büyük winglet kökü için uçta daha fazla veter (ε) gerekir."""
    W = K.get("winglet") or {}
    if W.get("h", 0) <= 0:
        return []
    s = uk.S_YARI
    le_s, te_s = uk.planform(P, np.array([s]))
    x0, c0, z0 = le_s[0], te_s[0] - le_s[0], kesit_degeri(P, K, s)[4]
    h, eg = W["h"], np.radians(W["egim"])
    x1 = x0 + h * np.tan(np.radians(W["ok"]))
    return ["#", "SURFACE", "Winglet", "8  1.0  8  1.0", "YDUPLICATE", "0.0",
            "SECTION", f"{x0/1000:.6f}  {s/1000:.6f}  {z0/1000:.6f}  {c0/1000:.6f}  {W['toe']:.3f}", "NACA", "0009",
            "SECTION", f"{x1/1000:.6f}  {(s + h*np.sin(eg))/1000:.6f}  {(z0 + h*np.cos(eg))/1000:.6f}  "
            f"{W['lam']*c0/1000:.6f}  {W['toe']:.3f}", "NACA", "0009"]


V_SEYIR = 15.3                     # m/s, Chupito seyir hızı (55 km/h)
_P_CH = None


def chupito_param():
    global _P_CH
    if _P_CH is None:
        _P_CH = json.load(open(os.path.join(uk.KLASOR, "chupito_param.json"), encoding="utf-8"))["parametreler"]
    return _P_CH


def winglet_alani(P, K):
    W = K.get("winglet") or {}
    if W.get("h", 0) <= 0:
        return 0.0
    le_s, te_s = uk.planform(P, np.array([uk.S_YARI]))
    return 2 * 0.5 * (1 + W["lam"]) * (te_s[0] - le_s[0]) * W["h"] / 1e6     # iki winglet, m²


def degerlendir(P, K, ad="ucan_kanat"):
    """Nötr noktayı bul; kütle modelinden ulaşılabilir CG aralığını hesapla, hedef statik marja en yakın CG'yi
    seç (batarya konumu), seyir C_L'sinde trimle. CG istenen SM aralığına giremiyorsa tasarım geçersizdir."""
    import kutle
    e0, _ = elevon_y(P)
    le0, te0 = uk.planform(P, np.array([e0]))
    elevon_x = le0[0] + ELEVON_MENTESE * (te0[0] - le0[0]) - 10.0
    Kt = kutle.kutle_ve_cg(P, K["profil"][0], elevon_x, winglet_alani(P, K), P_ch=chupito_param())
    S = uk.ozellik(P)["S_m2"]
    cl = 2 * Kt["kutle_g"] / 1000 * 9.81 / (1.225 * V_SEYIR**2 * S)
    b = yaz(P, K, ad, kutle=Kt["kutle_g"] / 1000)
    r = calistir(ad, cl, trim=False)["serbest"]
    if r.get("Xnp") is None:
        return {"hata": r}
    cg = kutle.cg_sec(Kt, r["Xnp"] * 1000, b["MAC_m"] * 1000)
    xcg = cg.get("x_cg_mm", r["Xnp"] * 1000 - SM_HEDEF * b["MAC_m"] * 1000) / 1000
    b = yaz(P, K, ad, xcg=xcg, kutle=Kt["kutle_g"] / 1000)
    s = calistir(ad, cl)
    kt = {k: v for k, v in Kt.items() if not k.startswith("_")}
    return {"geometri": b, "hacim": hacim_kisit(P, K), "kutle": kt, "cg": cg, "CL_seyir": cl, **s}


if __name__ == "__main__":
    ch = json.load(open(os.path.join(uk.KLASOR, "chupito_param.json"), encoding="utf-8"))["parametreler"]
    print("istasyonlar", np.round(istasyonlar(ch), 1).tolist())
    print("Chupito gövde gereksinimi", chupito_gereksinim())
    print(json.dumps(degerlendir(ch, KESIT_CHUPITO), indent=1, default=float))
