"""Duzlemsel bir yuzeyin dis sinirini ve icindeki deliklerin merkez/capini bulur."""
import numpy as np
import trimesh

from montaj import duzlem_cercevesi


def yuzey_konturlari(m, normal, nokta, aci_tol=0.02, mesafe_tol=0.3):
    """(dis kontur 3B noktalari, [(delik_merkezi_3B, cap), ...]) dondurur."""
    normal = np.asarray(normal, float) / np.linalg.norm(normal)
    uygun = (m.face_normals @ normal > 1 - aci_tol) & \
            (np.abs((m.triangles_center - nokta) @ normal) < mesafe_tol)
    alt = m.submesh([np.where(uygun)[0]], append=True)
    alt.merge_vertices()
    F = duzlem_cercevesi(normal)
    halkalar = []
    for yol in alt.outline().discrete:
        p2 = (yol - nokta) @ F[:2].T
        x, y = p2[:, 0], p2[:, 1]
        alan = 0.5 * abs(np.dot(x, np.roll(y, 1)) - np.dot(y, np.roll(x, 1)))
        halkalar.append((alan, yol, p2))
    halkalar.sort(key=lambda h: -h[0])
    dis = halkalar[0][1]
    delikler = []
    for alan, yol, p2 in halkalar[1:]:
        merkez = yol.mean(0)
        cap = 2 * np.sqrt(alan / np.pi)
        delikler.append((merkez, cap))
    return dis, delikler


if __name__ == "__main__":
    import os
    from montaj import KOK, yukle

    sorgular = {
        "02 kok (alt)": (yukle(2), [0, 0, -1], None),
        "02 uc (ust)": (yukle(2), [0, 0, 1], None),
        "05 kok (alt)": (yukle(5), [0, 0, -1], None),
        "11 alt": (yukle(11), [0, 0, -1], None),
        "11 ust": (yukle(11), [0, 0, 1], None),
    }
    for ad, (m, n, _) in sorgular.items():
        z = m.bounds[1][2] if n[2] > 0 else m.bounds[0][2]
        dis, delikler = yuzey_konturlari(m, n, np.array([*m.bounds.mean(0)[:2], z]))
        print(ad, "dis kontur noktasi:", len(dis), "delik:",
              [(np.round(c, 1).tolist(), round(d, 1)) for c, d in delikler])

    for no in (7, 8):
        m = trimesh.load(os.path.join(KOK, "03_cikti", "montaj", f"govde_{no:02d}.stl"))
        for x in (m.bounds[0][0], m.bounds[1][0]):
            n = [1, 0, 0] if x > m.bounds.mean(0)[0] else [-1, 0, 0]
            dis, delikler = yuzey_konturlari(m, n, np.array([x, 121, 0]), mesafe_tol=0.5)
            print(f"{no:02d} yan x={x:.1f}", "delik:",
                  [(np.round(c, 1).tolist(), round(d, 1)) for c, d in delikler])
