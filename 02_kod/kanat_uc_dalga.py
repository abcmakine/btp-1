"""Kanat ucu dalgalanma denemesi: uc istasyon dizilimlerini Fusion B-rep'inde aciklik yonundeki egrilikle karsilastirir.
Her dizilim icin fusion_veri.py (KANAT_UC, KANAT_ARA) -> '3 Kanat' asamasi yeniden kurulur (ZORLA: govdeden sonraki elle
fillet'ler alt dengeleyicide, kanada bagli degil) -> kanat ana yuzunde parametre izgarasinda egrilik ornegi.
Olcut (x < -330): hucum kenari yakininda (veterin %2, %8, %25'i) aciklik yonu normal egriliginin toplam degisimi
ve isaret degistiren uc sayisi (dalga). Kullanim: py -3.12 kanat_uc_dalga.py [duzen ...]
Cikti: 03_cikti/fusion/kanat_uc_dalga.json
"""
import json
import os
import subprocess
import sys

import numpy as np

from kanat_istasyon_dene import GECICI, MODEL, VERI, kopru
from montaj import KOK

CIKTI = os.path.join(KOK, "03_cikti", "fusion", "kanat_uc_dalga.json")
DUZENLER = {
    "mevcut_4uc": ("1.66,6,20,50", 2),
    "7uc_kosinus": ("1.66,5.4,11.4,19.6,29.5,41,60", 2),
    "5uc_esit": ("1.66,8,20,36,60", 2),
    "4uc_genis": ("1.66,10,25,50", 2),
    "6uc": ("1.66,5,12,24,40,60", 2),
}
OLCUM = '''
import json as _j
_f = max(root.bRepBodies.itemByName("kanat_sag").faces, key=lambda f: f.area); _ev = _f.evaluator
_r = _ev.parametricRange(); u0, u1, v0, v1 = _r.minPoint.x, _r.maxPoint.x, _r.minPoint.y, _r.maxPoint.y
_prm = [adsk.core.Point2D.create(u0 + (u1-u0)*(i+0.5)/400, v0 + (v1-v0)*(j+0.5)/80) for i in range(400) for j in range(80)]
_a, _pts = _ev.getPointsAtParameters(_prm); _b, _nrm = _ev.getNormalsAtParameters(_prm); _c, _tm, _kx, _kn = _ev.getCurvatures(_prm)
_out = []
for p, n, t, a, c2 in zip(_pts, _nrm, _tm, _kx, _kn):
    d = n.x; e = adsk.core.Vector3D.create(1 - n.x*d, -n.y*d, -n.z*d); e.normalize(); t.normalize(); c = t.dotProduct(e)
    _out.append((p.x*10, p.y*10, p.z*10, (a*c*c + c2*(1-c*c))*0.1))
_j.dump(_out, open(r"{dosya}", "w"))
'''


def olc(dosya):
    with open(VERI, encoding="utf-8") as f:
        Y = {k: np.array(v) for k, v in json.load(f)["kanat"]["kilavuz_yogun"].items()}
    A = np.array(json.load(open(dosya)))
    x, y, z, k = A.T
    le = np.interp(x, Y["hucum"][:, 0], Y["hucum"][:, 2])
    te = np.interp(x, Y["firar"][:, 0], Y["firar"][:, 2])
    fr = (le - z) / np.maximum(le - te, 1e-6)
    ust = y > np.interp(x, Y["hucum"][:, 0], Y["hucum"][:, 1])
    sonuc = {}
    for f0 in (0.02, 0.08, 0.25):
        m = (np.abs(fr - f0) < 0.015) & ust & (x < -330) & (x > -417)
        o = np.argsort(x[m])
        xs, ks = x[m][o], k[m][o] * 1e3
        g = np.convolve(ks, np.ones(3) / 3, mode="valid")
        dg = np.diff(g)
        sonuc[f"%{int(f0*100)}"] = {"tv": float(np.abs(np.diff(ks)).sum()),
                                    "salinim": int((np.diff(np.sign(dg[np.abs(dg) > 0.5])) != 0).sum())}
    return sonuc


if __name__ == "__main__":
    os.makedirs(GECICI, exist_ok=True)
    sonuc = {}
    for ad in sys.argv[1:] or list(DUZENLER):
        uc, ara = DUZENLER[ad]
        r = subprocess.run([sys.executable, os.path.join(KOK, "02_kod", "fusion_veri.py")], capture_output=True,
                           text=True, encoding="utf-8", env={**os.environ, "KANAT_UC": uc, "KANAT_ARA": str(ara)})
        if r.returncode:
            print(ad, "veri HATA", r.stderr[-300:], flush=True)
            continue
        dosya = os.path.join(GECICI, f"egrilik_{ad}.json")
        betik = os.path.join(GECICI, "kur_dalga.py")
        with open(MODEL, encoding="utf-8") as f:
            govde = f.read()
        with open(betik, "w", encoding="utf-8") as f:
            f.write('ASAMALAR = ["3 Kanat"]\nZORLA = True\n' + govde + OLCUM.format(dosya=dosya))
        kod, cikti = kopru(betik)
        if kod or "3 Kanat: tamam" not in cikti:
            print(ad, "Fusion HATA", cikti[-300:], flush=True)
            continue
        o = olc(dosya)
        o["kilavuzsuz"] = "kilavuzsuz" in cikti
        sonuc[ad] = o
        print(f"{ad:12s} kilavuzsuz={o['kilavuzsuz']} | " + " | ".join(
            f"{k}: TV {v['tv']:6.1f} salinim {v['salinim']}" for k, v in o.items() if k.startswith("%")), flush=True)
    with open(CIKTI, "w", encoding="utf-8") as f:
        json.dump(sonuc, f, indent=1)
