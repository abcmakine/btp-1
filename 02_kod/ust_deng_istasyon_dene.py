"""Ust dengeleyici istasyon duzeni denemesi (kanat_istasyon_dene.py ile ayni akis): her duzen icin fusion_veri.py
(UST_Y) -> Fusion'da '4 Ust dengeleyici' yeniden kurulur, STL alinir ve olculur.

Olcutler (govde disi, y 180 .. tepe - 2):
  - STL'ye (govde_08: dengeleyici bu parcada) yuzey uzakligi (medyan, %90)
  - kalinlik ve veterin yogun kilavuzlardaki hedeften sapmasi, 2 mm aralikli y kesitlerinde
Kullanim: py -3.12 ust_deng_istasyon_dene.py [duzen ...]
Cikti: 03_cikti/fusion/ust_deng_istasyon_denemesi.json
"""
import json
import os
import subprocess
import sys

import numpy as np
import trimesh

from kanat_istasyon_dene import GECICI, MODEL, VERI, kopru
from montaj import KOK

CIKTI = os.path.join(KOK, "03_cikti", "fusion", "ust_deng_istasyon_denemesi.json")
DUZENLER = {
    "4ist": "114,160,200,243",
    "3ist": "114,178,243",
    "3ist_b": "114,160,243",
    "5ist": "114,150,190,225,243",
    "5ist_b": "114,140,178,212,243",
}


def olc(stl, pq, U):
    K = {k: np.array(v) for k, v in U["kilavuz_yogun"].items()}
    veter = lambda y: np.interp(y, K["hucum"][:, 1], K["hucum"][:, 2] - K["firar"][:, 2])
    kalin = lambda y: np.interp(y, K["ust"][:, 1], K["ust"][:, 0] - K["alt"][:, 0])
    y_ust = float(K["hucum"][-1, 1])
    m = trimesh.load(stl)
    p, _ = trimesh.sample.sample_surface_even(m, 3000, seed=1)
    z_te = float(K["firar"][0, 2]) + 12.0          # uzatmasiz firar kenari (STL'de dengeleyici burada biter)
    p = p[(p[:, 1] > 180) & (p[:, 1] < y_ust - 2) & (p[:, 2] > z_te + 0.5)]
    _, d, _ = pq.on_surface(p)
    dk, dv = [], []
    for y in np.arange(180.0, y_ust - 2, 2.0):
        s = m.section(plane_origin=[0, y, 0], plane_normal=[0, 1, 0])
        if s is None:
            continue
        v = s.vertices
        b = v[v[:, 2] > z_te + 5]                   # kalinlik: uzatma disi
        dk.append(np.ptp(b[:, 0]) - kalin(y))
        dv.append(np.ptp(v[:, 2]) - veter(y))
    dk, dv = np.abs(dk), np.abs(dv)
    return {"stl_medyan": float(np.median(d)), "stl_p90": float(np.percentile(d, 90)),
            "kalinlik_maks": float(dk.max()), "kalinlik_rms": float(np.sqrt(np.mean(dk ** 2))),
            "veter_maks": float(dv.max()), "hacim": float(m.volume / 1e3)}


if __name__ == "__main__":
    os.makedirs(GECICI, exist_ok=True)
    ref = trimesh.load(os.path.join(KOK, "03_cikti", "fusion", "stl", "govde_08.stl"))
    pq = trimesh.proximity.ProximityQuery(ref)
    sonuc = {}
    for ad in sys.argv[1:] or list(DUZENLER):
        r = subprocess.run([sys.executable, os.path.join(KOK, "02_kod", "fusion_veri.py")], capture_output=True,
                           text=True, encoding="utf-8", env={**os.environ, "UST_Y": DUZENLER[ad]})
        if r.returncode:
            print(ad, "veri HATA", r.stderr[-300:], flush=True)
            continue
        stl = os.path.join(GECICI, "ust_" + ad + ".stl")
        betik = os.path.join(GECICI, "kur_ust.py")
        with open(MODEL, encoding="utf-8") as f:
            govde = f.read()
        with open(betik, "w", encoding="utf-8") as f:
            f.write('ASAMALAR = ["4 Ust dengeleyici"]\n' + govde + f'''
_b = root.bRepBodies.itemByName("ust_dengeleyici")
_o = des.exportManager.createSTLExportOptions(_b, r"{stl}")
_o.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementHigh
des.exportManager.execute(_o)
''')
        kod, cikti = kopru(betik)
        if kod or "4 Ust dengeleyici: tamam" not in cikti:
            print(ad, "Fusion HATA", cikti[-400:], flush=True)
            continue
        with open(VERI, encoding="utf-8") as f:
            U = json.load(f)["ust_dengeleyici"]
        o = olc(stl, pq, U)
        o.update({"istasyon": len(U["kesitler"]), "kilavuz_nokta": {k: len(v) for k, v in U["kilavuzlar"].items()},
                  "kilavuzsuz_loft": "kilavuzsuz" in cikti})
        sonuc[ad] = o
        print(f"{ad:8s} ist={o['istasyon']} kilavuzsuz={o['kilavuzsuz_loft']} | STL medyan {o['stl_medyan']:.2f} "
              f"%90 {o['stl_p90']:.2f} | kalinlik maks {o['kalinlik_maks']:.2f} rms {o['kalinlik_rms']:.2f} | "
              f"veter maks {o['veter_maks']:.2f} | hacim {o['hacim']:.1f}", flush=True)
    with open(CIKTI, "w", encoding="utf-8") as f:
        json.dump(sonuc, f, indent=1, ensure_ascii=False)
