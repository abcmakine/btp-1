"""Orijinal STL gövde arka ucu: B-rep yüzeyleri renklendirilmiş (motor yuvası incelemesi).

  turuncu 47/53 kuyruk borusu yan yüzleri (daralan loft, uçta R18.5 çember)
  kırmızı 50/56 kanat firar – bor R26 fillet
  mavi    3/8/0/21/22/23 ve diğer küçük uç yüzleri (motor kulakları, R2/R1.3)
  yeşil   1/16/17/33 uç kenar yüzleri
  gri     diğer
Çıktı: 03_cikti/render/stl_arka/arka_*.png
"""
import os

import numpy as np
import trimesh

import oml_render
from montaj import KOK
from oml_render import aktor, ciz

BREP = os.path.join(KOK, "03_cikti", "brep")
oml_render.CIKTI = os.path.join(KOK, "03_cikti", "render", "stl_arka")
os.makedirs(oml_render.CIKTI, exist_ok=True)

RENK = {(1.0, 0.55, 0.10): (47, 53), (0.85, 0.10, 0.10): (50, 56),
        (0.15, 0.35, 0.90): (0, 2, 3, 8, 9, 11, 21, 22, 23, 24, 26, 37, 38),
        (0.10, 0.65, 0.25): (1, 16, 17, 33), (0.65, 0.20, 0.75): (48, 49, 54, 55)}

if __name__ == "__main__":
    m = trimesh.load(os.path.join(BREP, "parca_08_montajda.stl"))
    y = np.load(os.path.join(BREP, "yuz_08.npy"))
    kullanilan = np.concatenate([np.array(v) for v in RENK.values()])
    aktorler = [aktor(m.submesh([np.isin(y, v)], append=True), renk=r) for r, v in RENK.items()]
    aktorler.append(aktor(m.submesh([~np.isin(y, kullanilan)], append=True), renk=(0.80, 0.80, 0.78)))
    baslik = ("STL parca 08 arka uc | turuncu: bor yan yuzu (uc R18.5 cember)  kirmizi: R26  "
              "mavi: motor kulaklari R2  yesil: uc kenar  mor: kanat-bor R10")
    gorus = {
        "arka_iso": ((-1, 0.5, -1), (0, 1, 0), (742, 120, -130), 45),
        "arka_tam": ((0, 0, -1), (0, 1, 0), (742, 118, -148), 35),
        "arka_yan": ((-1, 0, 0), (0, 1, 0), (742, 120, -120), 50),
        "arka_ust": ((0, 1, 0), (0, 0, -1), (742, 120, -120), 50),
    }
    for ad, (yon, yuk, odak, olcek) in gorus.items():
        ciz(aktorler, f"{ad}.png", yon, yuk, odak, olcek, boyut=(1200, 950), baslik=baslik)
    print("tamam")
