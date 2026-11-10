"""İP-1: kütle modeli ve gerçekleşebilir ağırlık merkezi (bileşen yerleşimi).

CG tasarıma dayatılmaz; bileşenlerin yerinden hesaplanır. Ayarlanabilen tek bileşen bataryadır: batarya, merkez
gövdenin içinde sığdığı bölgede (yükseklik ve genişlik yeterli) ileri-geri kaydırılabilir. Bu, tasarımın
ulaşabileceği CG aralığını verir; istenen statik marj bu aralıkta değilse tasarım gerçekleşemez.

Kütle (Chupito sınıfı tipik değerler; Chupito'nun BATARYASIZ 650 g'ına uydurulur, batarya ayrı ve seyir odaklı):
  sabit bileşenler (konum kuralı x: burundan geriye):
    kamera + verici   burunda                         motor + pervane   kök firarının arkasında (itici)
    ESC               kök veterinin %80'inde          alıcı + kablolama kök veterinin %35'inde
    servolar (2)      elevon başında, menteşe önünde  batarya           batarya yuvasında, kaydırılabilir
  yapı: planform (+ winglet) alanıyla orantılı; Chupito'da kalan kütle / Chupito alanı = alan yoğunluğu.
  yapının CG'si: planform alanının ağırlık merkezi.
Batarya yuvası: kök kesitinde iç yükseklik ≥ batarya yüksekliği + pay ve planform genişliği ≥ batarya genişliği +
pay olan x aralığı (Chupito'nun resmi batarya yeri 50×50×150 mm).
"""
import os

import numpy as np

import ucan_kanat_param as uk
from profil_tara import VT, oku

SABIT = {                     # g
    "kamera_verici": 25.0, "alici_kablo": 28.0, "servo": 18.0,
    "motor_pervane": 70.0,    # 6S, ~1.2 kg: 2807/2808 sınıfı ~1300 kV motor + 7" pervane + montaj (itki/ağırlık ≥ 1)
    "esc": 30.0,              # 6S, 35–40 A, BEC'li
}
# Seyir (dayanıklılık) bataryası: 6S1P 21700 Li-ion, 5000 mAh hücre (~70 g/hücre) + kablo/kılıf/konnektör ~20 g.
# Yassı paket: 2 hücre boyuna (x) × 3 hücre yan yana -> 145 × 65 × 24 mm; uçan kanadın geniş ve alçak merkez
# gövdesine uygun. LiPo'ya göre ~1.5 kat enerji yoğunluğu.
# HD FPV ek kütlesi (g): kamera_verici 25 g (Chupito'nun analog sistemi) yapı yoğunluğu kalibrasyonunda kalır; HD sistem
# (DJI O3/O4 Pro, Walksnail; anten dahil ~36–40 g) farkı burunda AYRI nokta kütle olarak eklenir -> toplam kütle artar.
HD_EK = float(os.environ.get("GA_HD_EK_G", "0"))
BATARYA = {"boy": 145.0, "en": 65.0, "yukseklik": 24.0, "pay": 3.0,      # mm
           "kutle": 440.0, "enerji_Wh": 21.6 * 5.0, "kullanilabilir": 0.85}
# Paket yerleşimleri (aynı 6 hücre): boyuna 2 × 3 (145 × 65) ya da enine 3 × 2 (75 × 130; kısa, burna daha çok girer).
# Her tasarım için ağırlık merkezini en geniş aralıkta ayarlatan yerleşim kullanılır. Pay 5 → 3 mm (köpük gövdede sıkı
# yerleşim). Kullanıcı kararı: öne oklu tasarımlar CG yüzünden eleniyordu (temel_tarama_8: öne oklu %72).
YERLESIMLER = [(145.0, 65.0), (75.0, 130.0)]          # (boy, en) mm
# Güvenlik payları (kullanıcı kararı, "garanti olsun"): yapı Chupito kalibrasyonundan %10 ağır (kiriş/takviye,
# yapıştırıcı, kaplama; ağır bataryayı taşıyan yuva ve iniş darbesi), bağlantılar ayrıca 30 g (yüksek akım kabloları,
# XT60/XT90, vida/menteşe/montaj parçaları); bağlantı kütlesi merkez gövdede (kök veterinin %50'si).
YAPI_PAY = 1.10
BAGLANTI = 30.0                # g
KUTLE_CHUPITO = 650.0          # g, BATARYASIZ (boş) uçuşa hazır kütle: yapı + elektronik
MOTOR_ARKA = 15.0              # mm, motor+pervane CG'si kök firarının arkasında
RHO_EK = 300.0                 # g/m²: %9 kalın profilli hafif köpük kuyruk (EPP ~30 kg/m³ × 0.68·t + kaplama/takviye);
                               # kalınlık çarpanıyla ölçeklenir (0012 için 4/3); kanattan çok hafif (kiriş, servo, kablo yok)
SM_ARALIK = (0.05, 0.15)       # kabul edilen statik marj aralığı (MAC oranı). Alt sınır %5 → %4 → %5 (10 Kasım): tt15'te GA
# SM'yi 0.04'e dayadı; kısa periyot ωn ~5 rad/s'ye iniyor ve MAC ≈ 250 mm'de 5 mm CG yapım hatası 0.02 MAC ediyor.
# tt15 arşivinde 0.05 sınırının bedeli genel PI'da %1.7.
SM_HEDEF = 0.08


def _kalinlik_dagilimi(ad, n=200):
    P, i = oku(os.path.join(VT, ad + ".dat"))
    ust, alt = P[:i + 1][::-1], P[i:]
    x = np.linspace(0, 1, n)
    return x, np.interp(x, ust[:, 0], ust[:, 1]) - np.interp(x, alt[:, 0], alt[:, 1])


def yari_genislik(P, x, n=1500):
    """Planformun x istasyonundaki yarı genişliği: le(y) ≤ x ≤ te(y) olan en büyük y."""
    y = np.linspace(0, uk.S_YARI, n)
    le, te = uk.planform(P, y)
    ic = (le[None, :] <= x[:, None]) & (te[None, :] >= x[:, None])
    return np.where(ic.any(1), np.max(np.where(ic, y[None, :], 0), 1), 0.0)


def batarya_yuvasi(P, kok_profil):
    """Batarya merkezinin gidebileceği x aralığı (mm): yerleşimlerden en öne ve en arkaya uzananın birleşimi; hiçbiri
    sığmıyorsa None."""
    A = [a for a in (_yuva(P, kok_profil, boy, en) for boy, en in YERLESIMLER) if a]
    return (min(a[0] for a in A), max(a[1] for a in A)) if A else None


def _yuva(P, kok_profil, boy, en):
    c0 = P["c0"]
    xs, t = _kalinlik_dagilimi(kok_profil)
    x = xs * c0
    h_ic = t * c0
    w = 2 * yari_genislik(P, x)
    b = {**BATARYA, "boy": boy, "en": en}
    uygun = (h_ic >= b["yukseklik"] + b["pay"]) & (w >= b["en"] + b["pay"])
    if not uygun.any():
        return None
    # en uzun kesintisiz uygun bölge
    i = np.flatnonzero(np.diff(np.r_[0, uygun.astype(int), 0]))
    bolge = max(zip(i[::2], i[1::2] - 1), key=lambda q: q[1] - q[0])
    x0, x1 = x[bolge[0]], x[bolge[1]]
    if x1 - x0 < b["boy"]:
        return None
    return x0 + b["boy"] / 2, x1 - b["boy"] / 2


def _alan_merkezi(P, n=2000):
    y = np.linspace(0, uk.S_YARI, n)
    le, te = uk.planform(P, y)
    c = te - le
    S2 = np.trapezoid(c, y)
    return 2 * S2 / 1e6, np.trapezoid(c * (le + te) / 2, y) / S2       # m², mm


def alan_yogunlugu(P_ch, ek_ch=()):
    """Yapının alan yoğunluğu (g/m²): Chupito'nun bataryasız 650 g'ından sabit bileşenler çıkarılır, kalan Chupito'nun kanat
    alanına ve (varsa) dikey kuyruk/winglet alanlarına bölünür."""
    S, _ = _alan_merkezi(P_ch)
    ince = sum(e[0] * (e[3] if len(e) > 3 else 1.0) for e in ek_ch if not (len(e) > 2 and e[2]))
    kanat = sum(e[0] for e in ek_ch if len(e) > 2 and e[2])
    return YAPI_PAY * (KUTLE_CHUPITO - sum(SABIT.values()) - RHO_EK * ince) / (S + kanat)


def kutle_ve_cg(P, kok_profil, elevon_x, ek=(), P_ch=None, rho=None):
    """Toplam kütle (g), bataryasız moment ve batarya konum aralığı -> ulaşılabilir CG aralığı (mm).
    ek: kanat dışı yüzeyler [(alan m², alan merkezi x mm)] (winglet, dikey kuyruklar); RHO_EK ile, kendi yerlerinde."""
    rho = rho or alan_yogunlugu(P_ch)
    S, x_yapi = _alan_merkezi(P)
    m_yapi = rho * S
    c0 = P["c0"]
    parca = [(SABIT["kamera_verici"], 0.06 * c0), (SABIT["motor_pervane"], c0 + MOTOR_ARKA),
             (SABIT["esc"], 0.80 * c0), (SABIT["alici_kablo"], 0.35 * c0), (SABIT["servo"], elevon_x),
             (BAGLANTI, 0.50 * c0), (m_yapi, x_yapi)]
    if HD_EK:
        parca.append((HD_EK, 0.06 * c0))
    for e in ek:                                         # (alan, x[, kanat yapısı mı[, kalınlık çarpanı]])
        m_e = (rho if len(e) > 2 and e[2] else YAPI_PAY * RHO_EK * (e[3] if len(e) > 3 else 1.0)) * e[0]
        parca.append((m_e, e[1])); m_yapi += m_e
    m0 = sum(m for m, _ in parca); M0 = sum(m * x for m, x in parca)
    m = m0 + BATARYA["kutle"]
    yuva = batarya_yuvasi(P, kok_profil)
    if yuva is None:
        return {"kutle_g": m, "yuva": None, "cg_aralik": None}
    cg = [(M0 + BATARYA["kutle"] * xb) / m for xb in yuva]
    return {"kutle_g": m, "m_yapi_g": m_yapi, "yuva": yuva, "cg_aralik": cg, "_M0": M0, "_m": m}


BALAST_MAX = 0.0              # g: ölü ağırlık (burun balastı) YOK (kullanıcı kararı); denge yalnız batarya konumuyla
BALAST_X = 0.03               # balastın yeri (kök veterinin oranı, burunda)


def cg_sec(K, xnp_mm, mac_mm, c0=None):
    """Hedef statik marja en yakın ulaşılabilir CG (batarya konumu). Batarya en öndeyken bile SM, SM_ARALIK alt
    sınırının altında kalıyorsa burna o sınıra ulaşacak kadar balast eklenir (en fazla BALAST_MAX); balast toplam
    kütleye girer. SM_ARALIK dışında kalıyorsa gerçekleşemez."""
    if K["cg_aralik"] is None:
        return {"gecerli": False, "neden": "batarya sığmıyor", "balast_g": 0.0}
    lo, hi = K["cg_aralik"]
    m, M0 = K["_m"], K["_M0"]
    hedef = xnp_mm - SM_HEDEF * mac_mm
    balast, xbal = 0.0, BALAST_X * (c0 if c0 else 0.0)
    x_alt = xnp_mm - SM_ARALIK[0] * mac_mm                  # kabul edilen en düşük statik marjın CG'si
    if x_alt < lo and c0:
        # batarya en önde (lo) iken bile SM alt sınırın altında: alt sınıra ulaşacak kadar balast (gerçek uçakta da
        # burun ağırlığı yalnız gerektiği kadar konur; %5–8 arası balastsız kabul edilir, Chupito %5.4 ile uçar)
        b = m * (lo - x_alt) / max(x_alt - xbal, 1e-6)
        if 0 < b <= BALAST_MAX:
            balast = b
        if balast:
            lo_b = (lo * m + balast * xbal) / (m + balast)
            x = max(lo_b, min(hedef, lo_b))
            sm = (xnp_mm - x) / mac_mm
            xb = (x * (m + balast) - M0 - balast * xbal) / BATARYA["kutle"]
            ok = SM_ARALIK[0] - 1e-9 <= sm <= SM_ARALIK[1] + 1e-9
            return {"gecerli": ok, "x_cg_mm": x, "SM": sm, "batarya_x_mm": xb, "balast_g": balast,
                    "neden": "" if ok else "CG çok geride (SM düşük)"}
    x = float(np.clip(hedef, lo, hi))
    sm = (xnp_mm - x) / mac_mm
    ok = SM_ARALIK[0] - 1e-9 <= sm <= SM_ARALIK[1] + 1e-9
    xb = (x * m - M0) / BATARYA["kutle"]
    return {"gecerli": ok, "x_cg_mm": x, "SM": sm, "batarya_x_mm": xb, "balast_g": 0.0,
            "neden": "" if ok else ("CG çok geride (SM düşük)" if sm < SM_ARALIK[0] else "CG çok önde (SM yüksek)")}
