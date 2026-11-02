"""STL'deki orijinal CAD (B-rep) yuz izlerini cikarir.

CAD programi STL'yi yuz yuz yazar: dosya sirasinda her yuz ardisik bir bloktur. k'yi kesen komsuluk sayisi
c(k)'nin keskin yerel minimumlari blok sinirlaridir; bloklar bagli bilesenlere ayrilarak yuzler elde edilir.
Her yuz icin: dis yuzey mi (normal yonunde isin montajdan kacar mi), asal egrilikler (yerel ikinci derece
yuzey uydurma) ve sinif (duzlem / sabit yaricapli fillet / degisken yaricapli fillet / serbest form).
"""
import os
import sys

import numpy as np
import trimesh
from scipy.signal import find_peaks
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

from montaj import KOK, yukle


def yuzlere_ayir(m, belirginlik=0.12):
    n = len(m.faces)
    A = np.sort(m.face_adjacency, axis=1)
    d = np.zeros(n + 1)
    np.add.at(d, A[:, 0] + 1, 1)
    np.add.at(d, A[:, 1] + 1, -1)
    L = np.log1p(np.cumsum(d)[:n])
    dip, _ = find_peaks(-L, prominence=belirginlik)
    blok = np.zeros(n, int)
    for i, (a, b) in enumerate(zip(np.r_[0, dip], np.r_[dip, n])):
        blok[a:b] = i
    ayni = blok[m.face_adjacency[:, 0]] == blok[m.face_adjacency[:, 1]]
    k = m.face_adjacency[ayni]
    G = coo_matrix((np.ones(len(k)), (k[:, 0], k[:, 1])), shape=(n, n))
    return connected_components(G, directed=False)[1]


def asal_egrilikler(m, ucgenler, r=(0.8, 4.0), n_ornek=150, rng=np.random.default_rng(0)):
    """Normal farkindan egrilik: nokta ciftleri icin k = (n_i - n_j).(p_i - p_j) / |p_i - p_j|^2 (o yondeki
    normal egrilik). Normaller yalnizca yuzun kendi ucgenlerinden (komsu yuzlerin etkisi yok). Ucgen sekline
    duyarsiz. Her ornek noktada yonlere gore en buyuk ve en kucuk |k| -> (|k|buyuk, |k|kucuk) dizileri."""
    F = m.faces[ucgenler]
    kose, ters = np.unique(F, return_inverse=True)
    N = np.zeros((len(kose), 3))
    np.add.at(N, ters.reshape(-1, 3), (m.face_normals[ucgenler] * m.area_faces[ucgenler, None])[:, None, :])
    N /= np.linalg.norm(N, axis=1, keepdims=True)
    P = m.vertices[kose]
    agac = cKDTree(P)
    secim = rng.choice(len(kose), min(n_ornek, len(kose)), replace=False)
    K = []
    for i in secim:
        j = np.array(agac.query_ball_point(P[i], r[1]))
        D = P[j] - P[i]
        L2 = np.einsum("ij,ij->i", D, D)
        s = L2 > r[0] ** 2
        if s.sum() < 6:
            continue
        D, L2, Nj = D[s], L2[s], N[j[s]]
        D_t = D - np.outer(D @ N[i], N[i])                      # teget duzleme izdusum (yon)
        k = np.einsum("ij,ij->i", Nj - N[i], D) / L2
        yon = np.arctan2(D_t @ np.cross(N[i], D_t[0] / np.linalg.norm(D_t[0])), D_t @ (D_t[0] / np.linalg.norm(D_t[0])))
        # yonleri 0-180 derecede 12 kutuya topla, her kutuda medyan
        kutu = ((yon % np.pi) / np.pi * 12).astype(int)
        kk = [np.median(np.abs(k[kutu == b])) for b in range(12) if np.any(kutu == b)]
        if len(kk) >= 4:
            K.append([max(kk), min(kk)])
    return np.array(K).reshape(-1, 2)


def dis_yuzey_orani(m, ucgenler, engel, n_ornek=60, rng=np.random.default_rng(1)):
    s = rng.choice(ucgenler, min(n_ornek, len(ucgenler)), replace=False)
    o = m.triangles_center[s] + m.face_normals[s] * 0.3
    return 1.0 - engel.ray.intersects_any(o, m.face_normals[s]).mean()


def siniflandir(K):
    if len(K) < 5:
        return "?", np.nan
    k1, k2 = np.median(K[:, 0]), np.median(K[:, 1])
    p25, p75 = np.percentile(K[:, 0], [25, 75])
    if k1 < 0.004:
        return "duzlem", np.inf
    if k2 < 0.25 * k1:
        return ("fillet_sabit" if p75 / max(p25, 1e-9) < 1.35 else "fillet_degisken"), 1 / k1
    return "serbest", 1 / k1


MONTAJ_ADI = {1: "kapak_01", 2: "kanat_ic_sag", 3: "govde_03", 4: "govde_04", 6: "kapak_06", 7: "govde_07",
              8: "govde_08", 9: "kanat_uc_sag", 11: "elevon_sag"}


def montaja_tasi(no):
    """Ham parcayi montaj konumuna tasir. Montaj STL'leri ucgen sirasini korudugu icin ayni sirali ucgen
    merkezleri uzerinden Kabsch ile donusum bulunur. Donus: (mesh, rms artik mm, det)."""
    m = yukle(no)
    hedef = trimesh.load(os.path.join(KOK, "03_cikti", "montaj", MONTAJ_ADI[no] + ".stl"))
    if len(hedef.faces) != len(m.faces):
        raise ValueError(f"parca {no}: ucgen sayisi farkli ({len(m.faces)} / {len(hedef.faces)})")
    P, Q = m.triangles_center, hedef.triangles_center
    p0, q0 = P.mean(0), Q.mean(0)
    U, _, Vt = np.linalg.svd((P - p0).T @ (Q - q0))
    det = np.linalg.det(Vt.T @ U.T)
    D = np.diag([1, 1, np.sign(det)])
    Rm = Vt.T @ D @ U.T
    T = np.eye(4)
    T[:3, :3] = Rm
    T[:3, 3] = q0 - Rm @ p0
    m.apply_transform(T)
    return m, np.sqrt(np.mean(np.sum((m.triangles_center - Q) ** 2, axis=1))), det


if __name__ == "__main__":
    no = int(sys.argv[1])
    m, rms, det = montaja_tasi(no)
    print(f"parca {no:02d} -> {MONTAJ_ADI[no]}: eslesme rms {rms:.4f} mm, det {det:+.0f}, ucgen {len(m.faces)}")
    yuz = yuzlere_ayir(m)
    montaj = [trimesh.load(os.path.join(KOK, "03_cikti", "montaj", f + ".stl")) for f in
              ("govde_03", "govde_04", "govde_07", "govde_08", "kapak_01", "kapak_06",
               "kanat_ic_sag", "kanat_ic_sol", "elevon_sag", "elevon_sol")]
    engel = trimesh.util.concatenate(montaj)
    alan = np.bincount(yuz, weights=m.area_faces)
    sonuc = []
    for i in np.argsort(-alan):
        if alan[i] < 20:
            continue
        u = np.where(yuz == i)[0]
        dis = dis_yuzey_orani(m, u, engel)
        K = asal_egrilikler(m, u)
        sinif, R = siniflandir(K)
        c = (m.triangles_center[u] * m.area_faces[u, None]).sum(0) / alan[i]
        k1s = np.percentile(K[:, 0], [25, 75]) if len(K) else [np.nan, np.nan]
        sonuc.append((i, alan[i], dis, sinif, R, *(1 / np.maximum(k1s[::-1], 1e-9)), *c))
        print(f"yuz {i:3d} alan {alan[i] / 100:7.2f} cm2  dis {dis:4.2f}  {sinif:15s} R {R:7.1f} "
              f"({1 / max(k1s[1], 1e-9):6.1f}-{1 / max(k1s[0], 1e-9):6.1f})  merkez ({c[0]:.0f},{c[1]:.0f},{c[2]:.0f})")
    os.makedirs(os.path.join(KOK, "03_cikti", "brep"), exist_ok=True)
    np.save(os.path.join(KOK, "03_cikti", "brep", f"yuz_{no:02d}.npy"), yuz)
    np.save(os.path.join(KOK, "03_cikti", "brep", f"yuz_{no:02d}_tablo.npy"),
            np.array([(s[0], s[1], s[2], ["duzlem", "fillet_sabit", "fillet_degisken", "serbest", "?"].index(s[3]),
                       s[4], s[5], s[6], s[7], s[8], s[9]) for s in sonuc]))
    m.export(os.path.join(KOK, "03_cikti", "brep", f"parca_{no:02d}_montajda.stl"))
