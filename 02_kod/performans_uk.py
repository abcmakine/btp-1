"""İP-1: parametrik kuyruksuz uçan kanadın tam değerlendirmesi: kütle/CG, AVL taraması, şerit sürüklemesi,
dört senaryo değeri, kısıtlar ve performans endeksi (PI).

Akış (bir tasarım, ayrı bir çalışma klasöründe; GA işçileri paralel çalışabilir):
  1. kütle modeli -> toplam kütle, ulaşılabilir CG aralığı (kutle.py)
  2. AVL seyirde nötr nokta -> hedef SM'ye en yakın ulaşılabilir CG (batarya konumu)
  3. AVL taraması: her C_L'de elevonla trim (C_m = 0), şerit kuvvetleri (fs); seyirde kararlılık türevleri (st)
  4. şerit profil sürüklemesi: her kanat şeridinde iki komşu kontrol profilinin polarları, AVL'deki kamburluk karışımıyla
     aynı oranla karıştırılır (c_d ve c_l,max, yerel Re'de); winglet şeritleri NACA 0009; C_D = C_Di + C_Dp + ΔC_D0
  5. işletme bölgesi: kritik oran (en yüklü şerit c_l / c_l,max) ≤ KRITIK_ISLETME ve |elevon| ≤ ELEVON_MAX
     C_L,max: kritik oranın 1'e ulaştığı C_L (kritik kesit yöntemi)
Senaryo değerleri (EK-2 PI terimlerinin kütle ve alan düzeltilmiş karşılıkları):
  elektrik gücü P(V) = D(V)·V / η + P_av   (itki verimi η, sürekli elektronik yükü P_av: FC, GPS, alıcı, kamera+VTX)
  t   = E / min_V P(V)                                                uçuş süresi, dk       (w1)
  R   = E · max_V [V / P(V)]                                          menzil, km            (w2)
        (sabit yük yüzünden en iyi menzil hızı (L/D)max hızının biraz üstündedir; seyir noktası bu hızdır)
  V_s = √(2W / (ρ S C_L,max))                                         stall hızı, m/s       (w3, irtifa)
  R_min = 2 n (W/S) / (ρ g C_L,max √(n²-1)), n = N_YUK                dönüş yarıçapı, m     (w4)
PI = w1 t/t_ref + w2 R/R_ref + w3 V_s,ref/V_s - w4 R_min/R_min,ref  (ref: Chupito karşılığı)
"""
import json
import os
import re
import subprocess

import numpy as np

import avl_ucan_kanat as au
import kutle
import ucan_kanat_param as uk
from avl_calistir import AVL, AVL_ZAMAN, KLASOR, oku
from performans import Polar, serit_oku
from xfoil_polar import RE_VARSAYILAN

RHO, NU, G = 1.225, 1.5e-5, 9.81
CL_TARAMA = (0.15, 0.25, 0.35, 0.45, 0.55, 0.65, 0.75, 0.85, 0.95)
KRITIK_ISLETME = 0.9           # işletme noktalarında en yüklü şeridin c_l / c_l,max sınırı (stall payı)
ELEVON_MAX = 8.0               # derece, trim elevonu sınırı
CNB_MIN = au.CNB_MIN           # 1/rad
CLB_MIN = -0.15                # 1/rad: aşırı yatış kararlılığı sınırı (Chupito −0.017'nin ~10 katı); güçlü uç kıvrımı ve
                               # polihedral C_nβ'yi sağlarken C_lβ'yi aşırı büyütür: yatışta sert, Dutch roll'a yatkın
N_YUK = 3.0                    # dönüş yük faktörü
E_BATARYA = kutle.BATARYA["enerji_Wh"] * kutle.BATARYA["kullanilabilir"]   # Wh, 6S1P 21700 Li-ion seyir bataryası
# Kalibrasyon (gerçek uçuş verisine göre; ideal model süre/menzili ~2–2.5 kat iyimser veriyordu):
ETA = 0.4                      # toplam itki verimi: ~1 kW'a boyutlu motor + 7" pervane seyirde düşük gazda (0.35–0.45)
P_AVIONIK = 6.0                # W, sürekli elektronik: FC + GPS + alıcı ~2, kamera + VTX ~3, servolar ~1
NCRIT = 5.0                    # XFOIL geçiş ölçütü: köpük yüzey, rüzgâr ve pervane akışında erken geçiş (temiz: 9)
P_TIRMANMA = 150.0             # W, sürdürülebilir tırmanma elektrik gücü (~1/3 gaz). Tam gazda (~450 W) 1.2 kg'lık kanat
                               # neredeyse dikine tırmanır ve fark yalnız ağırlıktan gelir; sabit, ılımlı güçte tasarımın
                               # aerodinamik verimi belirleyici olur (irtifa görevi: verimli tırmanma)
ETA_TIRMANMA = 0.45            # tırmanma gazında toplam itki verimi (seyirdekinden biraz yüksek yükte)
H_TIRMANMA = 1000.0            # m, tırmanma süresi ve enerjisi için hedef yükseklik farkı
DCD0 = 0.008                   # bileşen parazit sürüklemesi: FPV kamera/burun, anten + GPS, motor yatağı ve pervane
                               # göbeği, menteşe aralıkları ve servo kolları (küçük İHA'larda toplam C_D0 0.02–0.035)
SENARYO = {                    # w1 (süre/tırmanma), w2 (menzil), w3 (C_L,max/irtifa), w4 (dönüş)
    "sure": (0.6, 0.2, 0.1, 0.1), "menzil": (0.2, 0.6, 0.1, 0.1),
    "irtifa": (0.4, 0.1, 0.4, 0.1), "donus": (0.1, 0.1, 0.2, 0.6)}
_POLAR = {}


def polar(ad):
    if ad not in _POLAR:
        _POLAR[ad] = Polar(ad, RE_VARSAYILAN, NCRIT)
    return _POLAR[ad]


def avl_tarama(ad, klasor, cls):
    k = [f"LOAD {ad}.avl", "OPER"]
    for i, cl in enumerate(cls):
        for f in (f"fs_{i}.txt", f"ft_{i}.txt", f"st_{i}.txt"):
            if os.path.exists(os.path.join(klasor, f)):
                os.remove(os.path.join(klasor, f))
        k += [f"a c {cl:.4f}", "d1 pm 0", "x", f"fs fs_{i}.txt", f"ft ft_{i}.txt", f"st st_{i}.txt"]
    k += ["", "QUIT"]
    try:
        subprocess.run([AVL], input="\n".join(k) + "\n", capture_output=True, text=True, cwd=klasor, timeout=AVL_ZAMAN)
    except subprocess.TimeoutExpired:
        pass
    sonuc = []
    for i in range(len(cls)):
        ft = os.path.join(klasor, f"ft_{i}.txt")
        if not os.path.exists(ft):
            sonuc.append(None)
            continue
        _, d = oku(ft)
        t, ds = oku(os.path.join(klasor, f"st_{i}.txt"))
        clb, cnb, clr, cnr = ds("Clb"), ds("Cnb"), ds("Clr"), ds("Cnr")
        # spiral kararlılığı: Clb·Cnr / (Clr·Cnb) > 1 (AVL'nin ekrana yazdığı ölçüt; dosyada yok, türevlerden)
        spiral = clb * cnr / (clr * cnb) if None not in (clb, cnb, clr, cnr) and clr * cnb != 0 else None
        sonuc.append({"CL": d("CLtot"), "CDi": d("CDind"), "alfa": d("Alpha"), "elevon": d("elevon"),
                      "Cnb": cnb, "Clb": clb, "spiral": spiral,
                      "kanat": serit_oku(os.path.join(klasor, f"fs_{i}.txt"), "Kanat"),
                      "winglet": serit_oku(os.path.join(klasor, f"fs_{i}.txt"), "Winglet"),
                      "Ust_kuyruk": serit_oku(os.path.join(klasor, f"fs_{i}.txt"), "Ust_kuyruk"),
                      "Alt_kuyruk": serit_oku(os.path.join(klasor, f"fs_{i}.txt"), "Alt_kuyruk")})
    return sonuc


def nokta(P, K, r, W, S):
    """Bir trim noktasında toplam C_D ve kritik oran."""
    V = np.sqrt(2 * W / (RHO * S * r["CL"]))
    CDp, kritik = 0.0, 0.0
    for s in r["kanat"]:
        a1, a2, w, *_ = au.kesit_degeri(P, K, abs(s["y"]) * 1000)
        re_ = V * s["c"] / NU
        p1, p2 = polar(a1), polar(a2)
        cd = (1 - w) * p1.cd(s["cl"], re_) + w * p2.cd(s["cl"], re_)
        clmax = (1 - w) * p1.clmax(re_) + w * p2.clmax(re_)
        kritik = max(kritik, s["cl"] / clmax)
        CDp += cd * s["A"]
    for s in r["winglet"]:
        CDp += polar("naca0009").cd(s["cl"], V * s["c"] / NU) * s["A"]
    CDp = 2 * CDp / S                                       # kanat ve winglet: iki yarı
    for ad in ("Ust_kuyruk", "Alt_kuyruk"):                 # dikey kuyruklar simetri düzleminde, tek yüzey
        pk_ = polar(au.kuyruk_profili(K, ad))
        for s in r.get(ad, []):
            CDp += pk_.cd(s["cl"], V * s["c"] / NU) * s["A"] / S
    return {"CL": r["CL"], "V": V, "CDi": r["CDi"], "CDp": CDp, "CD": r["CDi"] + CDp + DCD0, "kritik": kritik,
            "elevon": r["elevon"], "alfa": r["alfa"]}


def degerlendir(P, K, ad="uk", klasor=None):
    """Tam değerlendirme: senaryo değerleri, kısıtlar ve izlenen büyüklükler (sözlük)."""
    klasor = klasor or KLASOR
    os.makedirs(klasor, exist_ok=True)
    out = {"gecerli": False, "neden": []}
    P = au.uc_duzelt(P, K)                                  # winglet varsa kesik uç
    out["eps_uc"] = P["eps"]
    for ad_, o_ in au.ek_ozellik(P, K).items():
        out[f"{ad_}_alan_m2"], out[f"{ad_}_AR"], out[f"{ad_}_veter_mm"] = o_["alan_m2"], o_["AR"], o_["veter_mm"]
    # geometri ve iç hacim
    if not uk.gecerli(P):
        out["neden"].append("geometri")
        return out
    out["boy_mm"] = au.boy(P, K)
    if out["boy_mm"] > au.boy_max():
        out["neden"].append(f"boy > {au.BOY_ORAN} × Chupito")
    hac = au.hacim_kisit(P, K)
    out["hacim_oran"], out["kalinlik_oran"] = hac["hacim_oran"], hac["kalinlik_oran"]
    # kütle, nötr nokta, ulaşılabilir CG
    e0, _ = au.elevon_y(P)
    le0, te0 = uk.planform(P, np.array([e0]))
    Kt = kutle.kutle_ve_cg(P, K["profil"][0], le0[0] + au.ELEVON_MENTESE * (te0[0] - le0[0]) - 10.0,
                           au.ek_kutle(P, K), rho=au.rho_yapi())
    o = uk.ozellik(P)
    S, W = o["S_m2"], Kt["kutle_g"] / 1000 * G
    cl_seyir = 2 * W / (RHO * au.V_SEYIR**2 * S)
    b = au.yaz(P, K, ad, kutle=W / G, klasor=klasor)
    r0 = avl_tarama(ad, klasor, [cl_seyir])[0]
    if r0 is None:
        out["neden"].append("AVL")
        return out
    _, d0 = oku(os.path.join(klasor, "st_0.txt"))
    xnp = d0("Xnp")
    cg = kutle.cg_sec(Kt, xnp * 1000, b["MAC_m"] * 1000, c0=P["c0"])
    if cg.get("balast_g", 0) > 0:                           # burun ağırlığı: toplam kütle ve seyir C_L'si artar
        W += cg["balast_g"] / 1000 * G
        cl_seyir = 2 * W / (RHO * au.V_SEYIR**2 * S)
    out.update({"kutle_g": W / G * 1000, "S_m2": S, "AR": o["AR"], "MAC_mm": o["MAC_mm"], "Xnp_mm": xnp * 1000,
                "SM": cg.get("SM", np.nan), "CL_seyir": cl_seyir, "balast_g": cg.get("balast_g", 0.0)})
    if not cg["gecerli"]:
        out["neden"].append("CG: " + cg["neden"])
        return out
    au.yaz(P, K, ad, xcg=cg["x_cg_mm"] / 1000, kutle=W / G, klasor=klasor)
    cls = sorted(set([round(cl_seyir, 4)] + list(CL_TARAMA)))
    R = avl_tarama(ad, klasor, cls)
    N = [nokta(P, K, r, W, S) if r else None for r in R]
    if any(n is None for n in N):
        out["neden"].append("AVL tarama")
        return out
    cl = np.array([n["CL"] for n in N]); cd = np.array([n["CD"] for n in N])
    kr = np.array([n["kritik"] for n in N]); el = np.array([n["elevon"] for n in N])
    # C_L,max: kritik oran 1 (taramanın ötesindeyse son iki noktadan doğrusal uzatma, en fazla 1.5)
    if kr.max() >= 1.0:
        clmax = float(np.interp(1.0, kr, cl))
    else:
        clmax = float(min(1.5, cl[-1] + (1.0 - kr[-1]) * (cl[-1] - cl[-2]) / max(kr[-1] - kr[-2], 1e-6)))
    islet = (kr <= KRITIK_ISLETME) & (np.abs(el) <= ELEVON_MAX)
    if islet.sum() < 3:
        out["neden"].append("işletme bölgesi dar (stall payı / elevon)")
        return out
    # polar: işletme noktalarına C_D = a + b C_L + c C_L² uydurulur, maksimumlar işletme aralığında aranır
    c2 = np.polyfit(cl[islet], cd[islet], 2)
    q = np.linspace(cl[islet].min(), cl[islet].max(), 300)
    cdq = np.polyval(c2, q)
    E, LD = q**1.5 / cdq, q / cdq
    Emax, LDmax = float(E.max()), float(LD.max())
    Vq = np.sqrt(2 * W / (RHO * S * q))
    Pel = W * cdq / q * Vq / ETA + P_AVIONIK                 # elektrik gücü, W
    t = E_BATARYA / Pel.min() * 60
    # tırmanma: fazla güç / ağırlık (deniz seviyesi); tavan: ρ/ρ0 = σ iken mevcut güç ≈ σ ile, gereken güç 1/√σ ile ölçeklenir
    Paero = W * cdq / q * Vq
    RC = (ETA_TIRMANMA * (P_TIRMANMA - P_AVIONIK) - Paero) / W      # fazla güç / ağırlık (küçük açı)
    i_c = int(np.argmax(RC)); RC_max = float(RC[i_c]); gamma = float(np.degrees(np.arcsin(np.clip(RC_max / Vq[i_c], -1, 1))))
    t_h = H_TIRMANMA / RC_max if RC_max > 0 else np.inf          # s
    E_h = P_TIRMANMA * t_h / 3600                                  # Wh
    i_r = int(np.argmax(Vq / Pel))
    Rng = E_BATARYA * 3600 * Vq[i_r] / Pel[i_r] / 1000
    Vs = float(np.sqrt(2 * W / (RHO * S * clmax)))
    Rmin = 2 * N_YUK * (W / S) / (RHO * G * clmax * np.sqrt(N_YUK**2 - 1))
    out.update({"t_dk": t, "menzil_km": Rng, "Vs": Vs, "Rmin": Rmin, "CLmax": clmax, "Emax": Emax, "LDmax": LDmax,
                "CL_Emax": float(q[Pel.argmin()]), "CL_LDmax": float(q[LD.argmax()]),
                "P_seyir_W": float(Pel[i_r]), "P_min_W": float(Pel.min()),
                "RC_max": RC_max, "gamma_max": gamma, "t_1000_s": float(t_h), "E_1000_Wh": float(E_h),
                "elevon_aralik": [float(el[islet].min()), float(el[islet].max())]})
    # seyir noktası = tasarımın kendi en iyi menzil noktası (V / P(V) en büyük); hız kanat yükünden çıkar. Sabit bir
    # seyir hızı (Chupito'nun 650 g'daki 15.3 m/s'i) ağır tasarımları yüksek C_L'de, aşırı elevonla uçurur.
    cs = float(q[i_r])
    def ara(k):
        v = [r.get(k) for r in R]
        return None if any(x is None for x in v) else float(np.interp(cs, cl, v))
    rs = {"Cnb": ara("Cnb"), "Clb": ara("Clb"), "elevon": float(np.interp(cs, cl, el))}
    out.update({"CL_seyir": cs, "V_seyir": float(np.sqrt(2 * W / (RHO * S * cs))), "Cnb": rs["Cnb"],
                "Clb": rs["Clb"], "spiral": ara("spiral"), "elevon_seyir": rs["elevon"], "LD_seyir": float(LD[i_r]),
                "e_seyir": None})
    # kısıtlar
    if rs["Cnb"] is None or rs["Cnb"] < CNB_MIN:
        out["neden"].append(f"C_nβ < {CNB_MIN}")
    if rs["Clb"] is None or rs["Clb"] >= 0:
        out["neden"].append("C_lβ ≥ 0")
    elif rs["Clb"] < CLB_MIN:
        out["neden"].append(f"C_lβ < {CLB_MIN} (aşırı yatış kararlılığı)")
    # spiral modu kısıt değil, izlenir: AVL viskoz sapma sönümlemesini (profil sürüklemesinin C_nr katkısı) içermez,
    # kuyruksuz kanatta C_nr'yi küçük bulur ve ölçütü kararsız yöne kaydırır
    if abs(rs["elevon"]) > ELEVON_MAX:
        out["neden"].append("seyirde elevon sınırı")
    if not hac["saglar"]:
        out["neden"].append("iç hacim < %85")
    ek = au.ek_kisit(P, K)                                  # winglet/kuyruk gerçekçiliği (AR, en küçük veter)
    out["ek_ihlal"] = float(sum(v for *_, v in ek))
    out["neden"] += [m for _, m, _ in ek]
    out["gecerli"] = not out["neden"]
    return out


def pi(d, ref, w):
    return (w[0] * d["t_dk"] / ref["t_dk"] + w[1] * d["menzil_km"] / ref["menzil_km"]
            + w[2] * ref["Vs"] / d["Vs"] - w[3] * d["Rmin"] / ref["Rmin"])


if __name__ == "__main__":
    import time
    t0 = time.time()
    ch = au.chupito_param()
    d = degerlendir(ch, au.KESIT_CHUPITO, klasor=os.path.join(KLASOR, "is_test"))
    print(json.dumps(d, indent=1, default=float, ensure_ascii=False))
    print(f"{time.time() - t0:.1f} s")
