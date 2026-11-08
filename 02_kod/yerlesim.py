"""İç yerleşim kontrolü: HD FPV sistemi (kamera + verici) burunda, batarya arkasında sığıyor mu.

Kutular eksenlere hizalı (x geriye, y açıklık, z yukarı), y = 0'a simetrik. Bir kutu x aralığında sığar <=>
ayak izindeki her noktada alt yüzey kutunun altında, üst yüzey üstünde kalacak bir z bulunur:
min(z_üst) − max(z_alt) ≥ H (ayak izi üzerinde).

HD FPV zarfı (2026 piyasası, en büyük olanlar; kaynaklar evrim notlarında):
  kamera  DJI O4 Pro 25.6 × 20 × 23.3 mm (O3 21.2 × 20 × 19.5, Walksnail Pro 24 × 19 × 19)
  verici  DJI O4 Pro 33.5 × 33.5 × 13 mm, O3 32.5 × 30.5 × 14.5, Walksnail 33.5 × 33.5 × 10.5
Her kenara PAY mm (köpük/kabuk duvarı, kablo) eklenir.
"""
import numpy as np

import avl_ucan_kanat as au
import kutle
import tasarim_3b as t3

PAY = 2.0
KAMERA = {"L": 25.6, "W": 20.0, "H": 23.3}
VERICI = {"L": 33.5, "W": 33.5, "H": 14.5}
KAMERA_ON_MAX = 30.0          # mm: kameranın ön yüzü burundan en çok bu kadar geride (lens dışarıyı görmeli)
VERICI_ARA_MAX = 40.0         # mm: verici kameranın arkasından en çok bu kadar geride başlar (kablo kısa)


def _yuzey(P, K, n_y=40):
    """Merkez bölge (|y| ≤ yk + d) için x'te ortak ızgarada alt ve üst yüzey: (xs, ys, z_alt, z_ust); dışında nan."""
    P = au.uc_duzelt(P, K)
    ys = np.linspace(0, P["yk"] + P["d"] + 20, n_y)
    X, _, Z = t3.kanat_yuzeyi(P, K, ys=ys)
    n = X.shape[1] // 2
    xs = np.linspace(0, P["c0"], 400)
    za, zu = np.full((len(ys), len(xs)), np.nan), np.full((len(ys), len(xs)), np.nan)
    for i in range(len(ys)):
        xu, zuu = X[i, :n + 1][::-1], Z[i, :n + 1][::-1]
        xl, zll = X[i, n:], Z[i, n:]
        ic = (xs >= max(xu.min(), xl.min())) & (xs <= min(xu.max(), xl.max()))
        zu[i, ic] = np.interp(xs[ic], xu, zuu)
        za[i, ic] = np.interp(xs[ic], xl, zll)
    return xs, ys, za, zu


def sigar(S, kutu, x0):
    """Kutu x0'dan başlayarak sığıyor mu; boşluk payı (mm, negatifse eksik) döner."""
    xs, ys, za, zu = S
    L, W, H = kutu["L"] + 2 * PAY, kutu["W"] + 2 * PAY, kutu["H"] + 2 * PAY
    jx = (xs >= x0) & (xs <= x0 + L)
    iy = ys <= W / 2
    if x0 + L > xs[-1] or not jx.any():
        return -np.inf
    a, u = za[np.ix_(iy, jx)], zu[np.ix_(iy, jx)]
    if np.isnan(a).any():                 # ayak izinin bir kısmı planform dışında
        return -np.inf
    return float(u.min() - a.max() - H)


def on_yerlesim(P, K):
    """HD FPV: kamera ön yüzü ≤ KAMERA_ON_MAX'ta, verici hemen arkasında. -> (sığıyor mu, ayrıntı)."""
    S = _yuzey(P, K)
    xs = S[0]
    en_iyi = None
    for xk in xs[xs <= KAMERA_ON_MAX]:
        bk = sigar(S, KAMERA, xk)
        if bk < 0:
            continue
        xv0 = xk + KAMERA["L"] + 2 * PAY
        for xv in xs[(xs >= xv0) & (xs <= xv0 + VERICI_ARA_MAX)]:
            bv = sigar(S, VERICI, xv)
            if bv >= 0:
                en_iyi = {"kamera_x": float(xk), "verici_x": float(xv), "kamera_bosluk": bk, "verici_bosluk": bv}
                break
        if en_iyi:
            break
    if en_iyi:
        return True, en_iyi
    # sığmıyorsa: kameranın sığdığı en öndeki x (ne kadar uzak kaldığını raporlamak için)
    xk_ilk = next((float(x) for x in xs if sigar(S, KAMERA, x) >= 0), None)
    return False, {"kamera_ilk_x": xk_ilk}


def batarya_yeri(P, K):
    """Bataryanın (kutle.BATARYA) sığdığı x aralığı uzunluğu, mm."""
    B = kutle.BATARYA
    S = _yuzey(P, K)
    kutu = {"L": 1.0, "W": B["en"], "H": B["yukseklik"]}
    ok = np.array([sigar(S, kutu, x) >= 0 for x in S[0]])
    m = c = 0
    for v in ok:
        c = c + 1 if v else 0
        m = max(m, c)
    return m * (S[0][1] - S[0][0])
