"""Kanat istasyon duzeni denemesi: her duzen icin fusion_veri.py -> Fusion'da '3 Kanat' asamasi yeniden kurulur,
kanat STL'i alinir ve olculur. Fusion acik, FusionKopru calisiyor olmali; aktif belgede calisir.

Olcutler (govde disi, x < -62):
  - STL'ye yuzey uzakligi (medyan, %90)
  - kalinlik ve veterin parametrik hedeften sapmasi, 2 mm aralikli kesitlerde (maks, rms): uca dogru
    istasyonlar arasi 'garipleşme' burada gorunur
Kullanim: py -3.12 kanat_istasyon_dene.py   (DUZENLER asagida)
Cikti: 03_cikti/fusion/istasyon_denemesi.json
"""
import json
import os
import subprocess
import sys

import numpy as np
import trimesh

from montaj import KOK

KOPRU = os.path.join(KOK, "02_kod", "fusion", "fusion_calistir.py")
MODEL = os.path.join(KOK, "02_kod", "fusion", "model_kur.py")
VERI = os.path.join(KOK, "03_cikti", "fusion", "model_verisi.json")
CIKTI = os.path.join(KOK, "03_cikti", "fusion", "istasyon_denemesi.json")
GECICI = os.path.join(os.environ.get("TEMP", "."), "kanat_dene")

DUZENLER = {
    "mevcut_7uc_3ara": ("1.66,5.4,11.4,19.6,29.5,41,60", 3),
    "4uc_3ara": ("1.66,8,25,60", 3),
    "3uc_2ara": ("1.66,12,45", 2),
    "4uc_2ara": ("1.66,6,20,50", 2),
    "3uc_1ara": ("1.66,10,40", 1),
    "4uc_1ara": ("1.66,6,20,50", 1),
    "4uc_2ara_b": ("1.66,5,16,45", 2),
    "4uc_2ara_c": ("1.66,7,24,60", 2),
    "3uc_2ara_b": ("1.66,8,35", 2),
}


def kopru(kod_dosyasi, zaman=300):
    r = subprocess.run([sys.executable, KOPRU, kod_dosyasi], capture_output=True, text=True, encoding="utf-8",
                       env={**os.environ, "KOPRU_ZAMAN": str(zaman)})
    return r.returncode, r.stdout + r.stderr


def hedef(kesit):
    """Istasyon verisinden degil, yogun kilavuzlardan: x'te hedef veter (hucum-firar) ve kalinlik (ust-alt)."""
    with open(VERI, encoding="utf-8") as f:
        K = json.load(f)["kanat"]["kilavuz_yogun"]
    h, fi, u, a = (np.array(K[k]) for k in ("hucum", "firar", "ust", "alt"))
    return (lambda x: np.interp(x, h[:, 0], h[:, 2] - fi[:, 2]),
            lambda x: np.interp(x, u[:, 0], u[:, 1]) - np.interp(x, a[:, 0], a[:, 1]))


def olc(stl, ref_pq, veter_f, kalin_f, x_uc):
    m = trimesh.load(stl)
    p, _ = trimesh.sample.sample_surface_even(m, 3000, seed=1)
    p = p[(p[:, 0] < -62) & (p[:, 0] > x_uc + 2)]
    _, d, _ = ref_pq.on_surface(p)
    xs = np.arange(x_uc + 3, -62, 2.0)
    dk, dv = [], []
    for x in xs:
        s = m.section(plane_origin=[x, 0, 0], plane_normal=[1, 0, 0])
        if s is None:
            continue
        v = s.vertices
        dk.append(np.ptp(v[:, 1]) - kalin_f(x))
        dv.append(np.ptp(v[:, 2]) - veter_f(x))
    dk, dv = np.abs(dk), np.abs(dv)
    uc = xs[: len(dk)] < x_uc + 60
    return {"stl_medyan": float(np.median(d)), "stl_p90": float(np.percentile(d, 90)),
            "kalinlik_maks": float(dk.max()), "kalinlik_rms": float(np.sqrt(np.mean(dk ** 2))),
            "kalinlik_uc_maks": float(dk[uc].max()), "veter_maks": float(dv.max()), "hacim": float(m.volume / 1e3)}


if __name__ == "__main__":
    os.makedirs(GECICI, exist_ok=True)
    ref = trimesh.util.concatenate([trimesh.load(os.path.join(KOK, "03_cikti", "fusion", "stl", a + ".stl"))
                                    for a in ("kanat_ic_sag", "kanat_uc_sag", "elevon_sag")])
    pq = trimesh.proximity.ProximityQuery(ref)
    x_uc = float(ref.bounds[0][0])
    secim = sys.argv[1:] or list(DUZENLER)
    sonuc = {}
    for ad in secim:
        uc, ara = DUZENLER[ad]
        r = subprocess.run([sys.executable, os.path.join(KOK, "02_kod", "fusion_veri.py")], capture_output=True,
                           text=True, encoding="utf-8", env={**os.environ, "KANAT_UC": uc, "KANAT_ARA": str(ara)})
        if r.returncode:
            print(ad, "veri HATA", r.stderr[-300:], flush=True)
            continue
        stl = os.path.join(GECICI, ad + ".stl")
        betik = os.path.join(GECICI, "kur.py")
        with open(MODEL, encoding="utf-8") as f:
            govde = f.read()
        with open(betik, "w", encoding="utf-8") as f:
            f.write('ASAMALAR = ["3 Kanat"]\n' + govde + f'''
_b = root.bRepBodies.itemByName("kanat_sag")
_o = des.exportManager.createSTLExportOptions(_b, r"{stl}")
_o.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementHigh
des.exportManager.execute(_o)
''')
        kod, cikti = kopru(betik)
        kilavuzsuz = "kilavuzsuz" in cikti
        if kod or "3 Kanat: tamam" not in cikti:
            print(ad, "Fusion HATA", cikti[-400:], flush=True)
            sonuc[ad] = {"hata": cikti[-400:]}
            continue
        with open(VERI, encoding="utf-8") as f:
            K = json.load(f)["kanat"]
        veter_f, kalin_f = hedef(K)
        o = olc(stl, pq, veter_f, kalin_f, x_uc)
        o.update({"istasyon": len(K["kesitler"]), "kilavuz_nokta": {k: len(v) for k, v in K["kilavuzlar"].items()},
                  "kilavuz_sapma": K["kilavuz_sapma_mm"], "kilavuzsuz_loft": kilavuzsuz})
        sonuc[ad] = o
        print(f"{ad:18s} ist={o['istasyon']:2d} kilavuzsuz={kilavuzsuz} | STL medyan {o['stl_medyan']:.2f} %90 {o['stl_p90']:.2f}"
              f" | kalinlik maks {o['kalinlik_maks']:.2f} rms {o['kalinlik_rms']:.2f} uc {o['kalinlik_uc_maks']:.2f}"
              f" | veter maks {o['veter_maks']:.2f} | kilavuz {o['kilavuz_nokta']}", flush=True)
    with open(CIKTI, "w", encoding="utf-8") as f:
        json.dump(sonuc, f, indent=1, ensure_ascii=False)
