"""İP-1: parametrik uçan kanattan (ucan_kanat_param) AVL modeli: planform + kesit profili, burulma, dihedral.

Planform dışı değişkenler 4 kontrol istasyonunda tanımlanır: kök (y = 0), kırılma (yk), uç bölgesi başı (yt), uç (s).
  profil   : her kontrol istasyonunda bir profil adı (coord_seligFmt); aradaki istasyonlarda iki komşu profilin
             koordinatları y'ye göre doğrusal karıştırılır (AVL'ye karışık profil dosyası verilir)
  burulma  : kontrol istasyonlarında açı (kök 0° referans), arada doğrusal (AVL Ainc)
  dihedral : merkez, dış kanadın 3 paneli (kırılma–A–B–uç başı; A ve B'de ±20° değişebilir) ve uç kıvrımı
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
KESIT_CHUPITO = {"profil": ["naca0009", "mh60", "mh60", "mh60"],   # kök: simetrik NACA 0009 (Chupito'nun kanat kökü; gövde
                 # ayrı: Chupito'nun iç hacmi kanatta değil gövdede, hacim kısıtı ona uygulanmaz). 27.11: naca23018 düzeltildi
                 "burulma": [0.0, 0.0, 0.0, 0.0], "dihedral": [0.0, 0.0, 3.0],
                 "winglet": {"h": 0.0, "egim": 0.0, "ok": 30.0, "lam": 0.6, "toe": 0.0, "k": 1.0},
                 "kuyruk": {"ust": {"h": 114.0, "c": 0.25, "lam": 0.6, "ok": 30.0},
                            "alt": {"h": 47.0, "c": 0.25, "lam": 0.6, "ok": 30.0}}}
# Chupito'nun kuyrukları: üstü ince profilli, altı inişe dayanıklı kalın (yaklaşık 0012)
WINGLET_ARALIK = {"h": (0, 100), "egim": (0, 30), "ok": (0, 45), "lam": (0.3, 1.0), "toe": (-4, 2), "k": (0.6, 1.0)}
# dikey kuyruklar (merkez kesitin arkasında, y = 0): h yükseklik mm, c kök veteri / c0, lam sivrilme, ok hücum ok açısı
KUYRUK_ARALIK = {"ust": {"h": (0, 150), "c": (0.1, 0.4), "lam": (0.3, 1.0), "ok": (0, 50)},
                 "alt": {"h": (0, 60), "c": (0.1, 0.4), "lam": (0.3, 1.0), "ok": (0, 50)}}
# itici pervane: gövde ucundan sonra motor yuvası (Chupito 24 mm) ve pervane; 7" pervane
PERVANE_X = 35.0                   # mm: pervane düzlemi, merkez kesit firarının (x = c0) bu kadar gerisinde
PERVANE_R = 89.0                   # mm: pervane yarıçapı
PERVANE_PAY = 10.0                 # mm: pervane diskiyle kuyruk arasında radyal ve eksenel en az boşluk
KUYRUK_PROFIL = "naca0009"     # iki kuyrukta da tek simetrik profil: Re 40–80 bin'de c_d0 0012'den ~%30 düşük
H_YOK = 15.0                       # mm: bundan kısa winglet/kuyruk yok sayılır (yozlaşmış yüzey olmasın)
AR_EK_MAX = 2.0                    # winglet ve kuyrukların en büyük açıklık oranı (h / ortalama veter)
VETER_EK_MIN = 40.0                # mm: winglet ve kuyrukların en küçük ortalama veteri (Re ≳ 40 bin)
CNB_MIN = 0.03                     # yön kararlılığı alt sınırı, 1/rad (geçici; kısıtlar konuşulunca kesinleşecek)


def kontrol_y(P):
    yt = P["yk"] + P["yt_f"] * (uk.S_YARI - P["yk"])
    return np.array([0.0, P["yk"], yt, uk.S_YARI])


def elevon_y(P):
    yk, yt, s = kontrol_y(P)[1:]
    pay = ELEVON_PAY * (s - yk)
    return yk + max(pay, P["d"]), yt - pay


def istasyonlar(P, K=None, n=KESIT_SAYISI):
    """AVL kesitlerinin y'leri. AVL iki kesit arasını doğrusal birleştirir; girdap şeritleri kesitlerden bağımsızdır
    (SERIT_MM). Kesitlerin tek işi geometriyi tarif etmektir, bu yüzden KESIT_YONTEM = 'uyarlamali' iken kesitler
    geometrinin gerektirdiği yere konur (kesit_uyarlamali); 'kosinus' eski dağılımdır."""
    if KESIT_YONTEM == "uyarlamali" and K is not None:
        return kesit_uyarlamali(P, K)[0]
    return _istasyonlar_kosinus(P, n)


KESIT_YONTEM = "uyarlamali"        # "uyarlamali" (varsayılan; 200 tasarımla sınandı: kesit_testi.py) ya da "kosinus" (eski)
KESIT_TOL_MM = 1.0                 # uyarlamalı: kesitler arası doğrusal ara değerin gerçek geometriden en büyük sapması
KESIT_MIN_MM = 4.0                 # uyarlamalı: iki kesit arası en küçük aralık
KESIT_MAX = 60


def zorunlu_kesitler(P):
    """Geometrinin ya da modelin kırıldığı her yer kesittir: kök, kırılma ve Hermite geçişinin iki ucu, A ve B
    (dihedral geçişleri), elevonun iki ucu (AVL'de kumanda yüzeyi kesitte başlar/biter), uç bölgesi başı, uç
    kıvrımı rampasının sonu, uç. Profil karışımı ve burulma kontrol istasyonları (0, y_k, y_t, s) arasında
    doğrusal olduğundan bunlar ek kesit gerektirmez."""
    _, yk, yt, s = kontrol_y(P)
    d = min(P["d"], 0.9 * yk, 0.9 * (yt - yk))
    ya, yb = uk.ara_y(P)
    e0, e1 = elevon_y(P)
    yr = yt + KIVRIM_RAMPA * (s - yt)
    return np.array(sorted({0.0, yk - d, yk, yk + d, ya, yb, e0, e1, yt, yr, s}))


def kesit_uyarlamali(P, K, tol=None, n=2001):
    """Zorunlu kesitlerden başlayıp, kesitler arası doğrusal ara değerin hücum kenarı, firar kenarı ve dihedral
    yüksekliği (z) bakımından gerçek geometriden en çok saptığı yere kesit ekler; en büyük sapma tol mm'nin altına
    inene kadar. -> (kesit y'leri, en büyük sapma mm)."""
    tol = KESIT_TOL_MM if tol is None else tol
    g = np.linspace(0, uk.S_YARI, n)
    le, te = uk.planform(P, g)
    z = np.r_[0, np.cumsum(np.tan(np.radians(0.5 * (dihedral_aci(P, K, g[1:]) + dihedral_aci(P, K, g[:-1]))))
                           * np.diff(g))]
    ys = list(zorunlu_kesitler(P))
    while True:
        Y = np.array(ys)
        hata = np.max([np.abs(f - np.interp(g, Y, np.interp(Y, g, f))) for f in (le, te, z)], axis=0)
        # yalnız kesit eklenebilecek noktalar (komşu kesite en az KESIT_MIN_MM); yuvarlak ucun son milimetrelerinde
        # hücum kenarı dikleşir, oradaki küçük şerit sapması kesit eklenerek giderilemez ve alanı ihmal edilebilir
        aday = np.where(np.min(np.abs(g[:, None] - Y[None, :]), axis=1) >= KESIT_MIN_MM, hata, 0.0)
        i = int(np.argmax(aday))
        if aday[i] <= tol or len(ys) >= KESIT_MAX:
            return Y, float(aday.max())
        ys.append(float(g[i])); ys.sort()


def kesit_hatasi(P, K, ys, n=2001):
    """Verilen kesitlerle doğrusal ara değerin gerçek geometriden en büyük sapması (mm): hücum, firar, z."""
    g = np.linspace(0, uk.S_YARI, n)
    le, te = uk.planform(P, g)
    z = np.r_[0, np.cumsum(np.tan(np.radians(0.5 * (dihedral_aci(P, K, g[1:]) + dihedral_aci(P, K, g[:-1]))))
                           * np.diff(g))]
    Y = np.asarray(ys)
    return {k: float(np.max(np.abs(f - np.interp(g, Y, np.interp(Y, g, f))))) for k, f in (("hucum", le), ("firar", te),
                                                                                              ("z", z))}


def _istasyonlar_kosinus(P, n=KESIT_SAYISI):
    y0, yk, yt, s = kontrol_y(P)
    e0, e1 = elevon_y(P)
    d = min(P["d"], 0.9 * yk)
    merkez = [0.0, yk / 3, 2 * yk / 3, yk - d]                    # merkez gövde ve geçiş başı
    ya, yb = uk.ara_y(P)                                          # dış kanat geçiş noktaları da kesit olur
    sab = np.array(sorted({yk, yk + d, e0, e1, yt, s, ya, yb}))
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


KIVRIM_RAMPA = 0.5                 # uç paneli dihedralı panelin bu ilk oranında yumuşak artar (kırık köşe olmasın)


PANEL_DIHEDRAL = (-20.0, 20.0)     # dış kanat panellerinin dihedralı bu aralıkta tutulur (simetrik)


def panel_dihedral(K):
    """Dış kanadın üç panelinin dihedralı: ilk panel gen, sonrakiler bir öncekinden ΔΓ (dihedral_fark) kadar farklı."""
    G = K["dihedral"]; dG = K.get("dihedral_fark") or (0.0, 0.0)
    p1 = G[1]
    p2 = float(np.clip(p1 + dG[0], *PANEL_DIHEDRAL))
    p3 = float(np.clip(p2 + dG[1], *PANEL_DIHEDRAL))
    return p1, p2, p3


def dihedral_aci(P, K, y):
    """Yerel dihedral açısı (derece): merkezde ve dış kanadın üç panelinde sabit; uç panelinde (uç kıvrımı) son
    panelin açısından uç açısına, panelin ilk KIVRIM_RAMPA oranında doğrusal artar."""
    yc = kontrol_y(P); G = K["dihedral"]
    ya, yb = uk.ara_y(P)
    p1, p2, p3 = panel_dihedral(K)
    y = np.asarray(y, float)
    u = np.clip((y - yc[2]) / (KIVRIM_RAMPA * (yc[3] - yc[2])), 0, 1)
    return np.where(y < yc[1], G[0], np.where(y < ya, p1, np.where(y < yb, p2, np.where(y < yc[2], p3,
                    p3 + (G[2] - p3) * u))))


def dihedral_z(P, K, y, n=400):
    q = np.linspace(0, y, n)
    return float(np.trapezoid(np.tan(np.radians(dihedral_aci(P, K, q))), q))


def kesit_degeri(P, K, y):
    """y'de profil karışımı (ad1, ad2, w), burulma ve dihedral z'si."""
    yc = kontrol_y(P)
    j = int(np.clip(np.searchsorted(yc, y, side="right") - 1, 0, 2))
    w = float((y - yc[j]) / (yc[j + 1] - yc[j]))
    teta = float(np.interp(y, yc, K["burulma"]))
    return K["profil"][j], K["profil"][j + 1], w, teta, dihedral_z(P, K, y)


def kivrim_ek_alan(P, K, n=200):
    """Uç kıvrımının gerçek alanı ile izdüşüm alanı arasındaki fark (iki yarı, m²) ve alan merkezi x (mm)."""
    yt, s = kontrol_y(P)[2:]
    y = np.linspace(yt, s, n)
    le, te = uk.planform(P, y)
    f = 1 / np.cos(np.radians(np.clip(dihedral_aci(P, K, y), -85, 85))) - 1
    A = 2 * np.trapezoid((te - le) * f, y) / 1e6
    x = np.trapezoid((te - le) * f * (le + te) / 2, y) / max(np.trapezoid((te - le) * f, y), 1e-9)
    return A, x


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
    ys = istasyonlar(P, K)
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
        gen = (np.hypot(ys[i + 1] - y, kesit_degeri(P, K, ys[i + 1])[4] - z) if i + 1 < len(ys) else 5.0)
        ns = max(1, int(round(gen / SERIT_MM)))
        L += ["SECTION", f"{le[i]/1000:.6f}  {y/1000:.6f}  {z/1000:.6f}  {c/1000:.6f}  {teta:.4f}  {ns}  0.0",
              "AFILE", dosya]
        if e0 - 1e-6 <= y <= e1 + 1e-6:
            L += ["CONTROL", f"elevon  1.0  {ELEVON_MENTESE:.3f}  0.0 0.0 0.0  1.0"]
    L += ek_satirlari(P, K)
    open(os.path.join(klasor, ad + ".avl"), "w").write("\n".join(L) + "\n")
    m = ["Lunit = 1.0 m", "Munit = 1.0 kg", "Tunit = 1.0 s", "g = 9.81", "rho = 1.225",
         f"{kutle:.3f}  {xcg:.4f}  0.0  0.0  0.006  0.004  0.010"]
    open(os.path.join(klasor, ad + ".mass"), "w").write("\n".join(m) + "\n")
    return {"S_m2": S, "MAC_m": mac, "AR": o["AR"], "Xcg_m": xcg, "istasyon": len(ys)}


def uc_duzelt(P, K):
    """Winglet varsa kanat ucu yuvarlanmaz, winglet kök veterine kesilir: uçta kalan veter oranı ε, winglet kök
    veteri (k · uç bölgesi başı veteri) uçtaki doğrusal vetere eşit olacak şekilde ayarlanır."""
    W = K.get("winglet") or {}
    if W.get("h", 0) < H_YOK or "k" not in W:          # "k" yoksa eski (koşu 1) tanımı: yuvarlak uç korunur
        return P
    P = dict(P); P["eps"] = 1.0
    yt = kontrol_y(P)[2]
    le, te = uk.planform(P, np.array([yt, uk.S_YARI]))
    ct, c_lin = te[0] - le[0], te[1] - le[1]
    P["eps"] = float(np.clip(W.get("k", 1.0) * ct / c_lin, 0.2, 1.0))
    return P


def ek_yuzeyler(P, K):
    """Winglet ve dikey kuyrukların geometrisi: ad -> (kök: x, y, z, c; uç: x, y, z, c; çift mi). mm."""
    out = {}
    W = K.get("winglet") or {}
    if W.get("h", 0) >= H_YOK:
        s = uk.S_YARI
        le_s, te_s = uk.planform(P, np.array([s]))
        x0, c0, z0 = le_s[0], te_s[0] - le_s[0], kesit_degeri(P, K, s)[4]
        h, eg = W["h"], np.radians(W["egim"])
        out["Winglet"] = ((x0, s, z0, c0), (x0 + h * np.tan(np.radians(W["ok"])), s + h * np.sin(eg),
                                            z0 + h * np.cos(eg), W["lam"] * c0), True)
    for ad, isaret in (("ust", 1), ("alt", -1)):
        T = (K.get("kuyruk") or {}).get(ad) or {}
        if T.get("h", 0) >= H_YOK:
            c0 = T["c"] * P["c0"]
            x0 = P["c0"] - c0                                    # firar merkez kesit firarıyla hizalı
            # kök gövde yüzeyine oturur: kök veteri boyunca gövde yüzeyinin ortalama yüksekliği; h gövde dışındaki
            # (çalışan) yükseklik. AVL'de gövdenin içinde kalan kuyruk parçası olmaz.
            z0 = isaret * govde_yuzeyi(P, K, np.linspace(x0, P["c0"], 20), isaret).mean()
            out[ad.capitalize() + "_kuyruk"] = ((x0, 0.0, z0, c0), (x0 + T["h"] * np.tan(np.radians(T["ok"])), 0.0,
                                                z0 + isaret * T["h"], T["lam"] * c0), False)
    return out


def govde_yuzeyi(P, K, x, isaret=1):
    """Simetri düzleminde (y = 0) merkez kesitin üst (isaret 1) ya da alt (-1) yüzeyinin |z|'si (mm), x burundan."""
    xp, u, al = karisim(K["profil"][0], K["profil"][0], 0.0)
    le, te = uk.planform(P, np.array([0.0]))
    c = te[0] - le[0]
    s = np.clip((np.asarray(x) - le[0]) / c, 0, 1)
    return np.abs(np.interp(s, xp, u if isaret > 0 else al)) * c


def pervane_ihlali(P, K):
    """Kuyruğun pervane diskine yaklaşması: disk yarıçapı + pay içinde kalan kuyruk firarı, pervane düzleminin en az
    PERVANE_PAY önünde olmalı. Normalize aşım (0: sorun yok)."""
    x_lim = P["c0"] + PERVANE_X - PERVANE_PAY
    asim = 0.0
    for ad, ((x0, y0, z0, c0), (x1, y1, z1, c1), cift) in ek_yuzeyler(P, K).items():
        if cift:
            continue
        f = np.linspace(0, 1, 50)
        z = z0 + f * (z1 - z0); xte = (x0 + c0) + f * ((x1 + c1) - (x0 + c0))
        ic = np.abs(z) <= PERVANE_R + PERVANE_PAY
        if ic.any():
            asim = max(asim, float((xte[ic] - x_lim).max()))
    return max(0.0, asim) / PERVANE_PAY


def ek_ozellik(P, K):
    """Her ek yüzeyin alanı (m², çiftse iki yüz), alan merkezi x (mm), AR ve ortalama veteri (mm)."""
    out = {}
    for ad, ((x0, y0, z0, c0), (x1, y1, z1, c1), cift) in ek_yuzeyler(P, K).items():
        h = np.hypot(y1 - y0, z1 - z0); cm = 0.5 * (c0 + c1)
        A = h * cm / 1e6 * (2 if cift else 1)
        xm = 0.5 * ((x0 + 0.4 * c0) + (x1 + 0.4 * c1))
        out[ad] = {"alan_m2": A, "x_mm": xm, "AR": h / cm, "veter_mm": cm, "h_mm": h}
    return out


def ek_kisit(P, K):
    """Winglet/kuyruk gerçekçilik ihlalleri: [(ad, ölçüt, normalize aşım)]."""
    ih = []
    for ad, o in ek_ozellik(P, K).items():
        if o["AR"] > AR_EK_MAX:
            ih.append((ad, f"{ad} AR > {AR_EK_MAX}", (o["AR"] - AR_EK_MAX) / AR_EK_MAX))
        if o["veter_mm"] < VETER_EK_MIN:
            ih.append((ad, f"{ad} veteri < {VETER_EK_MIN:.0f} mm", (VETER_EK_MIN - o["veter_mm"]) / VETER_EK_MIN))
    p = pervane_ihlali(P, K)
    if p > 0:
        ih.append(("pervane", "kuyruk pervaneye çok yakın", p))
    return ih


BOY_ORAN = 1.2                    # uçağın boyu (burun -> en arka nokta: kanat firarı ya da kuyruk firarı) ≤ 1.2 × Chupito
_BOY_CH = []


def boy(P, K):
    """Uçağın boyu (mm): burundan en arka yapı noktasına (kanat ya da dikey kuyruk firarı; pervane hariç)."""
    y = np.linspace(0, uk.S_YARI, 600)
    le, te = uk.planform(P, y)
    L = te.max()
    for (x0, _, _, c0), (x1, _, _, c1), _ in ek_yuzeyler(P, K).values():
        L = max(L, x0 + c0, x1 + c1)
    return float(L - le.min())


def boy_max():
    if not _BOY_CH:
        _BOY_CH.append(BOY_ORAN * boy(chupito_param(), KESIT_CHUPITO))
    return _BOY_CH[0]


def kuyruk_profili(K, ad):
    """Ek yüzeyin profili: üst ve alt dikey kuyrukta aynı sabit profil (KUYRUK_PROFIL); gen değil."""
    return KUYRUK_PROFIL


def ek_satirlari(P, K):
    """Winglet ve dikey kuyruklar (AVL SURFACE, NACA 0009)."""
    L = []
    for ad, ((x0, y0, z0, c0), (x1, y1, z1, c1), cift) in ek_yuzeyler(P, K).items():
        toe = (K.get("winglet") or {}).get("toe", 0.0) if ad == "Winglet" else 0.0
        naca = kuyruk_profili(K, ad)[-4:]
        L += ["#", "SURFACE", ad, "8  1.0  8  1.0"] + (["YDUPLICATE", "0.0"] if cift else [])
        for x, y, z, c in ((x0, y0, z0, c0), (x1, y1, z1, c1)):
            L += ["SECTION", f"{x/1000:.6f}  {y/1000:.6f}  {z/1000:.6f}  {c/1000:.6f}  {toe:.3f}", "NACA", naca]
    return L


V_SEYIR = 15.3                     # m/s, Chupito seyir hızı (55 km/h); yalnız nötr nokta çözümü için başlangıç C_L'si
                                   # (performans_uk seyri tasarımın kendi (L/D)max noktasında alır)
_P_CH = None


def chupito_param():
    global _P_CH
    if _P_CH is None:
        _P_CH = json.load(open(os.path.join(uk.KLASOR, "chupito_param.json"), encoding="utf-8"))["parametreler"]
    return _P_CH


def ek_kutle(P, K):
    """Kütle modeli için ek yüzeyler: [(alan m², x mm, kanat yapısı mı)]: dikey kuyruklar (ince plaka) ve uç
    kıvrımının izdüşümde görünmeyen alanı (kanat yapısı)."""
    ek = [(o["alan_m2"], o["x_mm"], False, int(kuyruk_profili(K, ad)[-2:]) / 9.0)    # kalınlıkla orantılı kütle
          for ad, o in ek_ozellik(P, K).items()]
    A, x = kivrim_ek_alan(P, K)
    if A > 0:
        ek.append((A, x, True))
    return ek


_RHO = None


def rho_yapi():
    """Yapı alan yoğunluğu, kuyruklu Chupito'ya (gerçek uçak, 650 g) göre kalibre."""
    global _RHO
    if _RHO is None:
        import kutle
        _RHO = kutle.alan_yogunlugu(chupito_param(), ek_kutle(chupito_param(), KESIT_CHUPITO))
    return _RHO


def degerlendir(P, K, ad="ucan_kanat"):
    """Nötr noktayı bul; kütle modelinden ulaşılabilir CG aralığını hesapla, hedef statik marja en yakın CG'yi
    seç (batarya konumu), seyir C_L'sinde trimle. CG istenen SM aralığına giremiyorsa tasarım geçersizdir."""
    import kutle
    e0, _ = elevon_y(P)
    le0, te0 = uk.planform(P, np.array([e0]))
    elevon_x = le0[0] + ELEVON_MENTESE * (te0[0] - le0[0]) - 10.0
    Kt = kutle.kutle_ve_cg(P, K["profil"][0], elevon_x, ek_kutle(P, K), rho=rho_yapi())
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
