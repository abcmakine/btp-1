"""İP-1: AVL'yi bir .avl dosyası için çalıştırır (Python'dan, grafik yok) ve sonuçları okur.

Seyir: verilen C_L için hücum açısı (a c CL); kararlılık türevleri ve nötr nokta (st); elevonla C_m = 0 trim (d1 pm 0).
Kullanım: py -3.12 avl_calistir.py [--cl 0.318]
"""
import argparse
import os
import re
import subprocess

from montaj import KOK

AVL = os.path.join(KOK, "04_araclar", "avl", "avl352.exe")
KLASOR = os.path.join(KOK, "03_cikti", "avl")
AVL_ZAMAN = 30     # s: normal bir AVL çağrısı birkaç saniye; bozuk geometride AVL hata istemine düşüp girdi bekler,
                   # uzun zaman aşımı (120–240 s) bir GA neslini saatlerce bekletti (temel_tarama_4, 9. nesil)


def oku(yol):
    t = open(yol, encoding="latin-1").read()
    def deger(ad):
        m = re.search(r"\b" + re.escape(ad) + r"\s*=\s*([-+0-9.Ee]+)", t)
        return float(m.group(1)) if m else None
    return t, deger


def calistir(ad="temiz", cl=0.318, trim=True, klasor=KLASOR):
    for f in ("st_serbest.txt", "ft_serbest.txt", "st_trim.txt", "ft_trim.txt"):
        p = os.path.join(klasor, f)
        if os.path.exists(p):
            os.remove(p)
    k = [f"LOAD {ad}.avl", "OPER", f"a c {cl}", "x", "st st_serbest.txt", "ft ft_serbest.txt"]
    if trim:
        k += ["d1 pm 0", "x", "st st_trim.txt", "ft ft_trim.txt"]
    k += ["", "QUIT"]
    r = subprocess.run([AVL], input="\n".join(k) + "\n", capture_output=True, text=True, cwd=klasor, timeout=AVL_ZAMAN)
    sonuc = {}
    for etiket in ("serbest", "trim") if trim else ("serbest",):
        p = os.path.join(klasor, f"st_{etiket}.txt")
        if not os.path.exists(p):
            sonuc[etiket] = {"hata": r.stdout[-600:]}
            continue
        t, d = oku(p)
        _, f = oku(os.path.join(klasor, f"ft_{etiket}.txt"))
        sonuc[etiket] = {"alfa": d("Alpha"), "CL": d("CLtot"), "CDi": d("CDind"), "Cm": d("Cmtot"),
                         "e": d("e"), "Xnp": d("Xnp"), "CLa": d("CLa"), "Cma": d("Cma"),
                         "Cnb": d("Cnb"), "Clb": d("Clb"), "elevon": f("elevon")}
    return sonuc


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--cl", type=float, default=0.318)
    a = ap.parse_args()
    import json
    print(json.dumps(calistir(cl=a.cl), indent=1))
