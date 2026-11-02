"""Kapaklari (01 -> 04, 06 -> 07) ray yuzeylerinden eslestirerek yerlestirir.

Kapagin iki rayi ile govdedeki iki kizak birlikte (1-2 mm toleransla es-duzlemli kabul
edilerek) 2B ICP ile eslestirilir. Iki ray paralel oldugu icin desen 180 derece
simetriktir; on-arka secimi geometriden yapilir: kapaklarin raydan tasan uclari
(01'deki dil, 06'daki uzanti) aciklik disina bakar -> 01 buruna, 06 kuyruga dogru.
Govde cercevesinde burun +z yonundedir.
"""
import os

import numpy as np
from scipy.spatial import cKDTree

from montaj import KOK, duzlem_cercevesi, icp_2b, yukle, yuzey_noktalari

MONTAJ = os.path.join(KOK, "03_cikti", "montaj")


def esle(kapak, n_k, p_k, govde, n_g, p_g, tol_k, tol_g):
    PA, _ = yuzey_noktalari(govde, n_g, p_g, aci_tol=0.01, mesafe_tol=tol_g, n=3000)
    QB, _ = yuzey_noktalari(kapak, n_k, p_k, aci_tol=0.01, mesafe_tol=tol_k, n=3000)
    FA, FB = duzlem_cercevesi(np.asarray(n_g, float)), duzlem_cercevesi(-np.asarray(n_k, float))
    p2, q2 = (PA - p_g) @ FA[:2].T, (QB - p_k) @ FB[:2].T
    _, R2, _ = icp_2b(p2, q2, adim_deg=4)
    agac = cKDTree(p2)
    cozumler = []
    for ek in (0.0, np.pi):  # en iyi cozum ve 180 derece dondurulmusu, ikisi de ICP ile iyilestirilir
        Re = np.array([[np.cos(ek), -np.sin(ek)], [np.sin(ek), np.cos(ek)]])
        R = Re @ R2
        t = p2.mean(0) - (q2 @ R.T).mean(0)
        for _ in range(60):
            d, i = agac.query(q2 @ R.T + t)
            A, B = q2, p2[i]
            ca, cb = A.mean(0), B.mean(0)
            U, _, Vt = np.linalg.svd((A - ca).T @ (B - cb))
            D = np.diag([1, np.sign(np.linalg.det(Vt.T @ U.T))])
            R = Vt.T @ D @ U.T
            t = cb - ca @ R.T
        d, _ = agac.query(q2 @ R.T + t)
        R3 = np.eye(3)
        R3[:2, :2] = R
        T = np.eye(4)
        T[:3, :3] = FA.T @ R3 @ FB
        T[:3, 3] = p_g + FA[:2].T @ t - T[:3, :3] @ p_k
        cozumler.append((d.mean(), T))
    return cozumler


if __name__ == "__main__":
    don = np.load(os.path.join(MONTAJ, "govde_donusumleri.npz"))
    # kapak, govde, kapak ray yuzeyi (normal, nokta), govde kizak yuzeyi (normal, nokta),
    # toleranslar, kapagin tasan ucunun (+z baski yonu) bakmasi gereken global yon
    isler = (
        (1, 4, ([0.707, -0.707, 0.01], [128.1, -485.9, 48.0]), ([0, -1, 0.01], [435.5, 98.85, 76.0]),
         1.0, 1.2, +1),   # 01'in dili buruna (+z)
        (6, 7, ([-0.707, 0.707, 0.0], [435.8, -486.3, 34.0]), ([0, 1, 0.0], [742.0, 152.3, 100.0]),
         1.6, 1.6, -1),   # 06'nin uzantisi kuyruga (-z)
    )
    for kapak_no, govde_no, (nk, pk), (ng, pg), tk, tg, yon in isler:
        kapak, govde = yukle(kapak_no), yukle(govde_no)
        Tg = don[str(govde_no)]
        cozumler = esle(kapak, np.array(nk), np.array(pk), govde, np.array(ng), np.array(pg), tk, tg)
        secim = None
        for hata, T in cozumler:
            z_global = (Tg @ T)[:3, :3] @ np.array([0, 0, 1.0])
            uygun = np.sign(z_global[2]) == yon
            print(f"kapak {kapak_no:02d}: ray hatasi {hata:.2f} mm, tasan uc global z={z_global[2]:+.2f}"
                  f" -> {'secildi' if uygun else 'elendi'}")
            if uygun:
                secim = T
        k = kapak.copy()
        k.apply_transform(Tg @ secim)
        k.export(os.path.join(MONTAJ, f"kapak_{kapak_no:02d}.stl"))
    print("tamam")
