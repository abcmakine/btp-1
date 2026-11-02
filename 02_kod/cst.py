"""CST (Class-Shape Transformation, Kulfan) profil parametrizasyonu ve dis-zarf uydurma.

y(x) = C(x) * S(x) + x * dy_te,   C(x) = sqrt(x) * (1 - x),   S(x) = sum A_i * B_i,n(x)
Ust ve alt yuzey ayri katsayi setleriyle temsil edilir; x veterle normalize [0, 1].
"""
import numpy as np
from math import comb


def bernstein(x, n):
    return np.stack([comb(n, i) * x ** i * (1 - x) ** (n - i) for i in range(n + 1)], axis=1)


def cst_y(x, A, dy_te):
    return np.sqrt(x) * (1 - x) * (bernstein(x, len(A) - 1) @ A) + x * dy_te


def _uydur(x, y, n, dy_te, agirlik):
    M = (np.sqrt(x) * (1 - x))[:, None] * bernstein(x, n)
    hedef = y - x * dy_te
    W = np.sqrt(agirlik)[:, None]
    A, *_ = np.linalg.lstsq(M * W, hedef * W[:, 0], rcond=None)
    return A


def zarf_uydur(x, y, n=8, ust=True, dy_te=0.0, tol=0.002, iterasyon=15):
    """Dis zarfa CST uydurur: profil disina dogru sapan noktalar korunur, iceri
    giren noktalar (cep, centik) agirliksizlastirilir. tol: veterle normalize."""
    w = np.ones_like(x)
    w[(x < 1e-4)] = 0.2
    for _ in range(iterasyon):
        A = _uydur(x, y, n, dy_te, w)
        r = y - cst_y(x, A, dy_te)
        iceri = -r if ust else r  # pozitif = profilin icine dogru
        yeni = np.where(iceri > tol, 1e-4, 1.0)
        if np.array_equal(yeni, w):
            break
        w = yeni
    return A


def profil_ayir(uv):
    """Kapali 2B kontur (u: veter yonu, burun +u; v: kalinlik) -> normalize ust/alt noktalar
    ve kesit geometrisi (hucum kenari, firar kenari, veter, burulma)."""
    uv = np.asarray(uv)[:-1] if np.allclose(uv[0], uv[-1]) else np.asarray(uv)
    i_le = np.argmax(uv[:, 0])
    le = uv[i_le]
    # firar kenari: en arkadaki noktalarin orta noktasi
    arka = uv[uv[:, 0] < uv[:, 0].min() + 0.3]
    te = arka.mean(0)
    veter = np.linalg.norm(le - te)
    eks = (le - te) / veter                       # TE -> LE birim vektor
    dik = np.array([-eks[1], eks[0]])             # +90 derece: kalinlik yonu (ust)
    if dik[1] < 0:
        dik = -dik
    yerel = np.c_[(le - uv) @ eks, (uv - le) @ dik] / veter   # x: LE'den TE'ye [0,1], y: ust +
    # konturu LE'den iki yone ayir
    n = len(uv)
    yol1 = np.r_[np.arange(i_le, n), np.arange(0, i_le)]
    i_te = np.argmax(yerel[yol1, 0])
    a, b = yol1[: i_te + 1], yol1[i_te:]
    if yerel[a, 1].mean() < yerel[b, 1].mean():
        a, b = b, a
    burulma = np.degrees(np.arctan2(eks[1], eks[0]))  # veter cizgisinin u eksenine acisi
    return yerel[a], yerel[b], dict(le=le, te=te, veter=veter, eks=eks, dik=dik, burulma=burulma)


def kesit_uydur(uv, n=8):
    ust, alt, geo = profil_ayir(uv)
    xu, yu = np.clip(ust[:, 0], 0, 1), ust[:, 1]
    xl, yl = np.clip(alt[:, 0], 0, 1), alt[:, 1]
    # firar kenari kalinligi: son %1'deki noktalardan
    te_u = np.median(yu[xu > 0.99]) if np.any(xu > 0.99) else 0.0
    te_l = np.median(yl[xl > 0.99]) if np.any(xl > 0.99) else 0.0
    Au = zarf_uydur(xu, yu, n, True, te_u)
    Al = zarf_uydur(xl, yl, n, False, te_l)
    geo.update(Au=Au, Al=Al, te_u=te_u, te_l=te_l)
    return geo


def kesit_noktalari(geo, n_nokta=80):
    """Uydurulmus kesitin 2B (u, v) noktalari: TE(ust) -> LE -> TE(alt), kosinus dagilimi."""
    b = 0.5 * (1 - np.cos(np.linspace(0, np.pi, n_nokta)))
    yu = cst_y(b, geo["Au"], geo["te_u"])
    yl = cst_y(b, geo["Al"], geo["te_l"])
    x = np.r_[b[::-1], b[1:]]
    y = np.r_[yu[::-1], yl[1:]]
    c, le, eks, dik = geo["veter"], geo["le"], geo["eks"], geo["dik"]
    return le[None, :] - np.outer(x * c, eks) + np.outer(y * c, dik)
