"""Kanat parcalarini (02 ic panel, 05 uc, 11 elevon) govdeye yerlestirir ve aynalar.

02 -> govde ve 05 -> 02: oturma yuzeylerindeki delik merkezleri (capa gore eslesmis)
ve yuzey normalleriyle Kabsch donusumu.
11 -> 05: 05 kok yuzeyinde 02'nin kaplamadigi bolgeye tek yonlu yuzey ICP.
"""
import os

import numpy as np
import trimesh
from scipy.spatial import cKDTree

from delik_bul import yuzey_konturlari
from montaj import KOK, yukle, yuzey_noktalari, yuzeyleri_esle

MONTAJ = os.path.join(KOK, "03_cikti", "montaj")


def kabsch(A, B):
    """R @ A_i + t ~ B_i olan kati donusum (4x4)."""
    ca, cb = A.mean(0), B.mean(0)
    U, _, Vt = np.linalg.svd((A - ca).T @ (B - cb))
    D = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))])
    R = Vt.T @ D @ U.T
    T = np.eye(4)
    T[:3, :3] = R
    T[:3, 3] = cb - R @ ca
    return T


def delikler(m, normal, nokta, mesafe_tol=0.3):
    _, d = yuzey_konturlari(m, normal, nokta, mesafe_tol=mesafe_tol)
    return d


def delik_esle(kaynak, hedef, n_kaynak_ic, n_hedef_dis, cap_tol=0.4):
    """Capa ve sira duzenine gore delikleri eslestirip donusumu bulur.
    n_kaynak_ic: kaynak parcanin icine dogru birim normal;
    n_hedef_dis: hedef yuzeyin disa dogru normali (kaynak oraya dogru uzanir)."""
    A, B = [], []
    kullanilan = set()
    # ayni capta birden fazla delik varsa en yakin cap + en buyuk delige uzakliga gore esle
    ref_k = max(kaynak, key=lambda d: d[1])[0]
    ref_h = max(hedef, key=lambda d: d[1])[0]
    for ck, dk in kaynak:
        adaylar = [(j, ch) for j, (ch, dh) in enumerate(hedef)
                   if abs(dh - dk) < cap_tol and j not in kullanilan]
        if not adaylar:
            continue
        rk = np.linalg.norm(ck - ref_k)
        j, ch = min(adaylar, key=lambda a: abs(np.linalg.norm(a[1] - ref_h) - rk))
        kullanilan.add(j)
        A.append(ck)
        B.append(ch)
    A, B = np.array(A), np.array(B)
    # normal yonunu sabitlemek icin yapay nokta cifti
    A = np.vstack([A, A.mean(0) + 100 * np.asarray(n_kaynak_ic)])
    B = np.vstack([B, B.mean(0) + 100 * np.asarray(n_hedef_dis)])
    T = kabsch(A, B)
    artik = np.linalg.norm((A @ T[:3, :3].T + T[:3, 3]) - B, axis=1)[:-1]
    return T, artik


def z_noktasi(m, ust):
    return np.array([*m.bounds.mean(0)[:2], m.bounds[1][2] if ust else m.bounds[0][2]])


if __name__ == "__main__":
    g07 = trimesh.load(os.path.join(MONTAJ, "govde_07.stl"))
    g08 = trimesh.load(os.path.join(MONTAJ, "govde_08.stl"))
    p02, p05, p11 = yukle(2), yukle(5), yukle(11)

    # --- 02 -> govde: iki yan da denenir, delik artigi kucuk olan dogru taraftir
    kaynak = delikler(p02, [0, 0, -1], z_noktasi(p02, False))
    secenekler = []
    for isaret in (1, -1):
        i = 1 if isaret > 0 else 0
        hedef = delikler(g07, [isaret, 0, 0], np.array([g07.bounds[i][0], 121, 60]), 0.5) + \
            delikler(g08, [isaret, 0, 0], np.array([g08.bounds[i][0], 121, -50]), 0.5)
        T, artik = delik_esle(kaynak, hedef, [0, 0, 1], [isaret, 0, 0])
        print(f"02 -> govde ({'+' if isaret > 0 else '-'}x yani) delik artiklari (mm):", np.round(artik, 2))
        secenekler.append((np.abs(artik).max(), T, isaret))
    _, T02, yan = min(secenekler, key=lambda s: s[0])

    # --- uc paneli: 05 ve aynasi 09 denenir (02 cercevesinde)
    hedef = delikler(p02, [0, 0, 1], z_noktasi(p02, True))
    secenekler = []
    for no in (5, 9):
        p = yukle(no)
        kaynak = delikler(p, [0, 0, -1], z_noktasi(p, False))
        T, artik = delik_esle(kaynak, hedef, [0, 0, 1], [0, 0, 1])
        print(f"{no:02d} -> 02     delik artiklari (mm):", np.round(artik, 2))
        secenekler.append((np.abs(artik).max(), T, no, p))
    _, T05_02, uc_no, p05 = min(secenekler, key=lambda s: s[0])
    T05 = T02 @ T05_02

    # --- 11 elevon -> 05 kok yuzeyinin 02 disinda kalan kismi
    P05, _ = yuzey_noktalari(p05, [0, 0, -1], z_noktasi(p05, False), n=6000)
    P02, _ = yuzey_noktalari(p02, [0, 0, 1], z_noktasi(p02, True), n=6000)
    P02_05 = (P02 - T05_02[:3, 3]) @ T05_02[:3, :3]  # 02 uc noktalari 05 cercevesinde
    d, _ = cKDTree(P02_05).query(P05)
    bos = P05[d > 1.5]
    print(f"05 kokunde elevon icin kalan bolge: {len(bos)} nokta")
    # tek yonlu: elevon ust yuzeyi (Q) bos bolgenin (P) alt kumesi
    from montaj import duzlem_cercevesi, icp_2b
    n05 = np.array([0, 0, -1.0])
    c05 = z_noktasi(p05, False)
    FA, FB = duzlem_cercevesi(n05), duzlem_cercevesi(-np.array([0, 0, 1.0]))
    p2 = (bos - c05) @ FA[:2].T
    adaylar = [p2.mean(0) + np.array([dx, dy]) for dx in (-15, 0, 15) for dy in (-15, 0, 15)]
    secenekler = []
    for no in (11, 12):  # elevon ve aynasi
        p = yukle(no)
        Q, _ = yuzey_noktalari(p, [0, 0, 1], z_noktasi(p, True), n=3000)
        c = z_noktasi(p, True)
        q2 = (Q - c) @ FB[:2].T
        hata, R2, t2 = icp_2b(p2, q2, tek_yonlu=True, adim_deg=5, baslangiclar=adaylar)
        R3 = np.eye(3)
        R3[:2, :2] = R2
        T = np.eye(4)
        T[:3, :3] = FA.T @ R3 @ FB
        T[:3, 3] = c05 + FA[:2].T @ t2 - T[:3, :3] @ c
        # dogru elevon kanat paneline girmez ve menteşe boyunca ona yakin durur
        el = p.copy()
        el.apply_transform(T05_02 @ T)  # 02 cercevesine
        ornek, _ = trimesh.sample.sample_surface(el, 4000, seed=1)
        sd = trimesh.proximity.signed_distance(p02, ornek)  # + : 02'nin icinde
        giris = (sd > 0.3).mean()
        yakin = np.sort(np.abs(sd))[:400].mean()
        print(f"{no:02d} -> {uc_no:02d}     yuzey hatasi {hata:.2f} mm, "
              f"02'ye giren yuzey %{100 * giris:.1f}, en yakin %10 ortalama aralik {yakin:.2f} mm")
        secenekler.append((giris + yakin / 10, T, no, p))
    _, T11_05, elevon_no, p11 = min(secenekler, key=lambda s: s[0])
    T11 = T05 @ T11_05

    # --- yerlestir, simetri duzleminde aynala, kaydet
    # govde cercevesi: burun +z, ust +y  ->  sag kanat -x tarafinda
    x_sim = 0.5 * (g07.bounds[0][0] + g07.bounds[1][0])
    ayna = np.eye(4)
    ayna[0, 0] = -1
    ayna[0, 3] = 2 * x_sim
    bu_taraf, diger = ("sol", "sag") if yan > 0 else ("sag", "sol")
    print(f"secilen: 02 + {uc_no:02d} + {elevon_no:02d} -> {bu_taraf} kanat; diger taraf aynalanarak")
    for ad, m, T in (("kanat_ic", p02, T02), ("kanat_uc", p05, T05), ("elevon", p11, T11)):
        a = m.copy()
        a.apply_transform(T)
        a.export(os.path.join(MONTAJ, f"{ad}_{bu_taraf}.stl"))
        b = a.copy()
        b.apply_transform(ayna)
        b.invert()
        b.export(os.path.join(MONTAJ, f"{ad}_{diger}.stl"))
    np.savez(os.path.join(MONTAJ, "kanat_donusumleri.npz"), T02=T02, T05=T05, T11=T11, ayna=ayna)
    print("tamam")
