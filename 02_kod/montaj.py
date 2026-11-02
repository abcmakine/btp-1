"""Referans STL parcalarini kesim yuzeylerinden eslestirerek monte eder.

Yontem: Eslesen iki duzlemsel yuzeyden B'ninki A'nin uzerine, normaller zit yonde
olacak sekilde getirilir; duzlem icindeki donme ve kayma, yuzeylerden ornekenen
nokta bulutlarinin 2B ICP ile eslestirilmesiyle bulunur.
"""
import os

import numpy as np
import trimesh
from scipy.spatial import cKDTree

KOK = os.path.join(os.path.dirname(__file__), "..")
PARCA_KLASORU = os.path.join(KOK, "01_referans", "peregrine", "stl_parcalar")


def yukle(no):
    m = trimesh.load(os.path.join(PARCA_KLASORU, f"parca_{no:02d}.stl"), force="mesh")
    m.merge_vertices()
    return m


def duzlem_cercevesi(normal):
    """Normali z ekseni yapan ortonormal cerceve (satirlar: x, y, z)."""
    z = normal / np.linalg.norm(normal)
    yardimci = np.array([0, 0, 1.0]) if abs(z[2]) < 0.9 else np.array([1.0, 0, 0])
    x = np.cross(yardimci, z)
    x /= np.linalg.norm(x)
    return np.array([x, np.cross(z, x), z])


def yuzey_noktalari(m, normal, nokta, aci_tol=0.02, mesafe_tol=0.3, n=4000, seed=0):
    """Verilen duzlemde yatan ucgenlerden duzgun dagilimli nokta ornekler."""
    normal = np.asarray(normal, float) / np.linalg.norm(normal)
    uygun = (m.face_normals @ normal > 1 - aci_tol) & \
            (np.abs((m.triangles_center - nokta) @ normal) < mesafe_tol)
    alt = m.submesh([np.where(uygun)[0]], append=True)
    noktalar, _ = trimesh.sample.sample_surface_even(alt, n, seed=seed)
    if len(noktalar) < n // 2:
        noktalar, _ = trimesh.sample.sample_surface(alt, n, seed=seed)
    return noktalar, alt.area


def icp_2b(P, Q, tek_yonlu=False, adim_deg=3, iterasyon=60, baslangiclar=None):
    """Q'yu P'ye esleyen 2B kati donusum (R, t). tek_yonlu: Q, P'nin bir alt kumesi;
    baslangiclar: Q'nun merkezinin yerlestirilecegi aday noktalar (P cercevesinde)."""
    agac = cKDTree(P)
    if baslangiclar is None:
        baslangiclar = [P.mean(0) - Q.mean(0)]
    en_iyi = (np.inf, None, None)
    for teta in np.deg2rad(np.arange(0, 360, adim_deg)):
        R0 = np.array([[np.cos(teta), -np.sin(teta)], [np.sin(teta), np.cos(teta)]])
        for merkez in baslangiclar:
            R, t = R0, (merkez if tek_yonlu else P.mean(0)) - (Q @ R0.T).mean(0)
            for _ in range(iterasyon):
                Qt = Q @ R.T + t
                d, i = agac.query(Qt)
                maske = d < np.percentile(d, 95) + 1e-9
                A, B = Q[maske], P[i[maske]]
                ca, cb = A.mean(0), B.mean(0)
                U, _, Vt = np.linalg.svd((A - ca).T @ (B - cb))
                D = np.diag([1, np.sign(np.linalg.det(Vt.T @ U.T))])
                R = Vt.T @ D @ U.T
                t = cb - ca @ R.T
            d, _ = agac.query(Q @ R.T + t)
            hata = d.mean()
            if not tek_yonlu:
                d2, _ = cKDTree(Q @ R.T + t).query(P)
                hata = 0.5 * (hata + d2.mean())
            if hata < en_iyi[0]:
                en_iyi = (hata, R, t)
    return en_iyi


def yuzeyleri_esle(mA, nA, pA, mB, nB, pB, tek_yonlu=False, baslangiclar=None, n=3000):
    """B parcasini, B'nin (nB,pB) yuzeyi A'nin (nA,pA) yuzeyine oturacak sekilde
    A'nin cercevesine tasiyan 4x4 matrisi dondurur."""
    PA, _ = yuzey_noktalari(mA, nA, pA, n=n)
    QB, _ = yuzey_noktalari(mB, nB, pB, n=n)
    FA = duzlem_cercevesi(np.asarray(nA, float))
    FB = duzlem_cercevesi(-np.asarray(nB, float))  # B'nin normali A'ya zit olacak
    p2 = (PA - pA) @ FA[:2].T
    q2 = (QB - pB) @ FB[:2].T
    hata, R2, t2 = icp_2b(p2, q2, tek_yonlu=tek_yonlu, baslangiclar=baslangiclar)
    # 3B: B -> (FB cercevesi) -> 2B donusum -> (FA cercevesi) -> A
    R3 = np.eye(3)
    R3[:2, :2] = R2
    T = np.eye(4)
    T[:3, :3] = FA.T @ R3 @ FB
    T[:3, 3] = pA + FA[:2].T @ t2 - T[:3, :3] @ pB
    return T, hata


def z_yuzeyi(m, ust):
    z = m.bounds[1][2] if ust else m.bounds[0][2]
    return np.array([0, 0, 1.0 if ust else -1.0]), np.array([*m.bounds.mean(0)[:2], z])


if __name__ == "__main__":
    cikti = os.path.join(KOK, "03_cikti", "montaj")
    os.makedirs(cikti, exist_ok=True)
    p = {no: yukle(no) for no in (3, 4, 7, 8)}

    donusum = {7: np.eye(4)}
    # 04 ust <-> 07 ust
    T, h = yuzeyleri_esle(p[7], *z_yuzeyi(p[7], True), p[4], *z_yuzeyi(p[4], True))
    donusum[4] = T
    print(f"04 -> 07  ortalama hata {h:.2f} mm")
    # 03 alt <-> 04 alt  (04 cercevesinde bulunup 07'ye zincirlenir)
    T, h = yuzeyleri_esle(p[4], *z_yuzeyi(p[4], False), p[3], *z_yuzeyi(p[3], False))
    donusum[3] = donusum[4] @ T
    print(f"03 -> 04  ortalama hata {h:.2f} mm")
    # 08 alt <-> 07 alt
    T, h = yuzeyleri_esle(p[7], *z_yuzeyi(p[7], False), p[8], *z_yuzeyi(p[8], False))
    donusum[8] = T
    print(f"08 -> 07  ortalama hata {h:.2f} mm")

    for no, T in donusum.items():
        m = p[no].copy()
        m.apply_transform(T)
        m.export(os.path.join(cikti, f"govde_{no:02d}.stl"))
    np.savez(os.path.join(cikti, "govde_donusumleri.npz"), **{str(k): v for k, v in donusum.items()})
    print("tamam")
