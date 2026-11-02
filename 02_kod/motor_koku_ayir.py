"""STL gövde arka bölgesi: önden süpürülen gövde ile arkadan öne süpürülen dairesel motor kökünü ayırma.
Merkez (742.4, 117.1) etrafında dış kontur yarıçapı r(θ, z). Motor kökü sabit/yavaş değişen yarıçaplı bir
çember ise r o açılarda z boyunca düz kalır, gövde dışarı çıktığı yerde büyür.
Çıktı: 03_cikti/render/stl_arka/motor_koku_r_z.png, r_tablo.npy"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from shapely.geometry import LineString

from govde_cad import GOVDE, en_buyuk, poligon_birlesimi
from kesitler import montaj_parcasi
from montaj import KOK

C = np.array([742.4, 117.1])
ACI = np.arange(0, 181, 2.0)      # 0 = yukarı, 90 = yan (-x, sağ kanat), 180 = aşağı
ZLER = np.arange(-147.0, 81.0, 2.0)
CIKTI = os.path.join(KOK, "03_cikti", "render", "stl_arka")

def r_profili(meshler, z):
    g = poligon_birlesimi(meshler, "z", z, [0, 1])
    g = en_buyuk(g.buffer(0.5, join_style=1).buffer(-0.5, join_style=1))
    ext = g.exterior
    r = []
    for a in np.radians(ACI):
        u = np.array([-np.sin(a), np.cos(a)])
        k = ext.intersection(LineString([C, C + 400 * u]))
        P = np.array([p.coords[0] for p in getattr(k, "geoms", [k])]) if not k.is_empty else np.empty((0, 2))
        d = np.linalg.norm(P - C, axis=1) if len(P) else [np.nan]
        r.append(np.min(d))   # ilk kesişim: merkezden dışarı ilk duvar (kanat/dengeleyici yerine gövde)
    return np.array(r)

if __name__ == "__main__":
    meshler = [montaj_parcasi(a) for a in GOVDE]
    R = np.array([r_profili(meshler, z) for z in ZLER])
    np.save(os.path.join(CIKTI, "r_tablo.npy"), np.c_[ZLER, R])
    fig, ax = plt.subplots(1, 2, figsize=(17, 7))
    for a in (20, 30, 40, 50, 60, 70, 80, 90, 100, 110, 120, 130, 140, 150, 160):
        i = list(ACI).index(a)
        ax[0].plot(ZLER, R[:, i], label=f"{a}°")
    ax[0].set_xlabel("z (mm, + burun)"); ax[0].set_ylabel("r (mm)"); ax[0].set_ylim(15, 60)
    ax[0].grid(alpha=.3); ax[0].legend(ncol=3, fontsize=8)
    ax[0].set_title("merkezden dış kontur yarıçapı (0° yukarı, 90° yan, 180° aşağı)")
    im = ax[1].pcolormesh(ACI, ZLER, R - 18.5, cmap="viridis", vmin=0, vmax=15, shading="auto")
    ax[1].contour(ACI, ZLER, R - 18.5, levels=[0.3, 1, 2], colors=["w", "orange", "r"], linewidths=1)
    ax[1].set_xlabel("açı (°)"); ax[1].set_ylabel("z"); fig.colorbar(im, ax=ax[1], label="r - 18.5")
    ax[1].set_title("r - 18.5 (beyaz 0.3, turuncu 1, kırmızı 2 mm)")
    fig.tight_layout(); fig.savefig(os.path.join(CIKTI, "motor_koku_r_z.png"), dpi=80)
    np.set_printoptions(linewidth=250, precision=1, suppress=True)
    sec = [list(ACI).index(a) for a in (30, 45 - 1, 60, 90, 120, 136, 150)]
    print("aci:", ACI[sec])
    for z, r in zip(ZLER, R):
        if z < 20: print(f"{z:6.0f}", r[sec])
