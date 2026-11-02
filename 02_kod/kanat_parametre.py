"""Referans kanadi parametrik temsile indirger: tek profil (CST) + planform eğrileri.

Adimlar
1. Sik istasyonlarda ham kesitten hucum kenari (LE), firar kenari (TE) ve LE yuksekligi.
2. Elevon kesintisi / kok bosluğu gibi aykiri TE degerlerini at, egrileri yumusat.
3. Temiz istasyonlarin normalize CST katsayilarini ortalayarak tek profil elde et.
4. Kontrol: parametrik kesitleri ham STL kesitleriyle karsilastir.
Cikti: 03_cikti/oml/kanat_parametre.json + kontrol grafikleri.
"""
import json
import os

import numpy as np
from scipy.signal import medfilt

from cst import cst_y, kesit_uydur
from kesitler import dis_kontur, montaj_parcasi
from montaj import KOK

CIKTI = os.path.join(KOK, "03_cikti", "oml")


def kesit_from_param(prof, le_z, le_y, veter, burulma_deg=0.0, n=80):
    """Parametrik kesit (u=z, v=y) noktalari: TE(ust) -> LE -> TE(alt)."""
    b = 0.5 * (1 - np.cos(np.linspace(0, np.pi, n)))
    yu = cst_y(b, np.array(prof["Au"]), prof["te_u"])
    yl = cst_y(b, np.array(prof["Al"]), prof["te_l"])
    x = np.r_[b[::-1], b[1:]]
    y = np.r_[yu[::-1], yl[1:]]
    a = np.radians(burulma_deg)
    eks = np.array([np.cos(a), np.sin(a)])   # TE -> LE
    dik = np.array([-eks[1], eks[0]])
    le = np.array([le_z, le_y])
    return le[None, :] - np.outer(x * veter, eks) + np.outer(y * veter, dik)


if __name__ == "__main__":
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    kanat = [montaj_parcasi(a) for a in ("kanat_ic_sag", "kanat_uc_sag", "elevon_sag")]
    x_uc = min(m.bounds[0][0] for m in kanat)
    x_kok = max(m.bounds[1][0] for m in kanat)

    # 1) planform: sik istasyonlar (uca dogru daha sik)
    xs = np.unique(np.r_[np.arange(x_kok - 0.5, x_uc + 40, -3.0),
                         x_uc + 0.3 + 40 * (1 - np.cos(np.linspace(0, np.pi / 2, 30)))])[::-1]
    LE, TE, Y = [], [], []
    for x in xs:
        uv = dis_kontur(kanat, "x", x, kapama=1.2)
        if uv is None:
            LE.append(np.nan); TE.append(np.nan); Y.append(np.nan)
            continue
        i = np.argmax(uv[:, 0])
        LE.append(uv[i, 0]); TE.append(uv[:, 0].min()); Y.append(uv[i, 1])
    LE, TE, Y = map(np.array, (LE, TE, Y))

    # 2) aykiri TE: medyan filtreden 2 mm'den fazla one sapan noktalar (eksik elevon parcasi)
    TEf = medfilt(TE, 9)
    aykiri = TE - TEf > 2.0
    # kokte elevonun basladigi yerden iceride kalan bosluk: son 3 mm'yi komsudan dogrusal uzat
    kok_bolge = xs > x_kok - 3.0
    gecerli = ~aykiri & ~kok_bolge & np.isfinite(TE)
    TEd = np.interp(xs, xs[gecerli][::-1], TE[gecerli][::-1])
    print(f"aykiri TE istasyonu: {aykiri.sum()}, kok duzeltmesi: {kok_bolge.sum()}")

    # 3) profil: temiz bolgede CST katsayilari (elevonlu, cep olmayan istasyonlar)
    temiz = [x for x in np.arange(560, 380, -10.0)]
    katsayi = []
    for x in temiz:
        geo = kesit_uydur(dis_kontur(kanat, "x", x, kapama=1.2))
        katsayi.append(np.r_[geo["Au"], geo["Al"], geo["te_u"], geo["te_l"], geo["burulma"]])
    K = np.array(katsayi)
    ort = K.mean(0)
    n = (K.shape[1] - 3) // 2
    prof = dict(Au=ort[:n].tolist(), Al=ort[n:2 * n].tolist(), te_u=float(ort[-3]), te_l=float(ort[-2]))
    burulma = float(ort[-1])
    b = np.linspace(0, 1, 400)
    kal = cst_y(b, np.array(prof["Au"]), prof["te_u"]) - cst_y(b, np.array(prof["Al"]), prof["te_l"])
    kamb = 0.5 * (cst_y(b, np.array(prof["Au"]), prof["te_u"]) + cst_y(b, np.array(prof["Al"]), prof["te_l"]))
    print(f"profil: t/c = %{100 * kal.max():.2f} (x/c={b[kal.argmax()]:.2f}), "
          f"max kamburluk = %{100 * kamb.max():.2f} (x/c={b[kamb.argmax()]:.2f}), "
          f"firar kalinligi = %{100 * kal[-1]:.2f}, ortalama burulma = {burulma:.2f} deg, "
          f"istasyonlar arasi katsayi std (max) = {K[:, :2 * n].std(0).max():.4f}")

    # LE yuksekligi: dogrusal (dihedral) uydur
    ok = np.isfinite(Y) & (xs < x_kok - 3) & (TEd < LE - 30)
    dih = np.polyfit(xs[ok], Y[ok], 1)
    print(f"LE yuksekligi: y = {dih[0]:.4f} x + {dih[1]:.2f}  -> dihedral = {np.degrees(np.arctan(-dih[0])):.2f} deg")

    sonuc = dict(
        aciklama="Referans sag kanat: govde cercevesi (burun +z, ust +y, sag kanat -x). Birim mm.",
        x_kok=float(x_kok), x_uc=float(x_uc),
        istasyon_x=xs.tolist(), le_z=LE.tolist(), te_z=TEd.tolist(),
        le_y_egim=float(dih[0]), le_y_sabit=float(dih[1]),
        burulma_deg=burulma, profil=prof)
    os.makedirs(CIKTI, exist_ok=True)
    with open(os.path.join(CIKTI, "kanat_parametre.json"), "w", encoding="utf-8") as f:
        json.dump(sonuc, f, indent=1, ensure_ascii=False)

    # 4) kontrol grafikleri
    fig, ax = plt.subplots(1, 2, figsize=(15, 5))
    ax[0].plot(xs, LE, "-", label="hucum kenari (LE)")
    ax[0].plot(xs, TE, ".", ms=3, color="#bbb", label="ham firar kenari")
    ax[0].plot(xs, TEd, "-", label="duzeltilmis firar kenari (TE)")
    ax[0].plot(xs[aykiri], TE[aykiri], "x", color="r", label="aykiri (elevon kesintisi)")
    ax[0].set_aspect("equal"); ax[0].set_xlabel("x (aciklik) mm"); ax[0].set_ylabel("z (burun +) mm")
    ax[0].set_title("Sag kanat planformu (ustten)"); ax[0].legend(fontsize=8)
    yu = cst_y(b, np.array(prof["Au"]), prof["te_u"]); yl = cst_y(b, np.array(prof["Al"]), prof["te_l"])
    ax[1].plot(b, yu, "-", b, yl, "-", color="#c8551f")
    ax[1].plot(b, kamb, "--", color="#888", lw=1)
    ax[1].set_aspect("equal"); ax[1].set_title("Ortalama profil (CST, normalize)")
    fig.tight_layout()
    fig.savefig(os.path.join(CIKTI, "kanat_planform_profil.png"), dpi=100)

    # parametrik kesit - ham kesit karsilastirmasi
    sapmalar = []
    for x in np.arange(670, 340, -10.0):
        uv = dis_kontur(kanat, "x", x, kapama=1.2)
        if uv is None:
            continue
        le_z = np.interp(x, xs[::-1], LE[::-1]); te_z = np.interp(x, xs[::-1], TEd[::-1])
        p = kesit_from_param(prof, le_z, np.polyval(dih, x), le_z - te_z, burulma)
        d = np.linalg.norm(uv[:, None, :] - p[None, :, :], axis=2).min(1)
        sapmalar.append((x, np.median(d), np.percentile(d, 90)))
    print("parametrik kesit - STL sapmasi (medyan / %90) mm:")
    for x, m, p90 in sapmalar:
        print(f"  x={x:6.1f}  {m:5.2f} / {p90:5.2f}")
    print("tamam")
