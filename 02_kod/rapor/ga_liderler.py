"""Bir GA koşusunun senaryo liderlerini Chupito ile birlikte üstten ve önden çizer (rapor 5.9 görseli).

Kullanım: py -3.12 rapor/ga_liderler.py --ad temel_tarama_10  -> 03_cikti/ga/izleme_<ad>/liderler.png
Her senaryonun (genel, süre, menzil, irtifa, dönüş) en iyi geçerli tasarımı; aynı tasarım birden çok senaryonun
lideriyse bir kez çizilir.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import ga_izle as gi                  # noqa: E402
import nesil_raporu as nr             # noqa: E402
import performans_uk as pu            # noqa: E402
import tasarim_3b as t3               # noqa: E402

AD = {"genel": "genel", "sure": "süre", "menzil": "menzil", "irtifa": "irtifa", "donus": "dönüş"}


def liderler(ad):
    R = gi.oku(ad)
    ref = gi.ref_degerler(R)
    V = [nr._ek(r) for r in R if r["gecerli"] and isinstance(r.get("t_dk"), float)]
    sec = {}
    for s, w in gi.senaryolar().items():
        r = max(V, key=lambda r: gi.pi_hesap(r, ref, w))
        sec.setdefault(id(r), (r, []))[1].append(AD.get(s, s))
    return list(sec.values())


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--ad", required=True)
    a = ap.parse_args()
    T = [("Chupito", pu.au.chupito_param(), pu.au.KESIT_CHUPITO, "0.7")]
    for r, s in liderler(a.ad):
        T.append((f"{' / '.join(s)} lideri (nesil {int(r['nesil'])}): {r['t_dk']:.0f} dk, {r['menzil_km']:.0f} km, "
                  f"V_s {r['Vs']:.1f}, R_min {r['Rmin']:.1f}, {r['kutle_g']:.0f} g",) + t3.satirdan(r) + ("#2f6fb0",))
    yol = os.path.join(gi.KLASOR, f"izleme_{a.ad}", "liderler.png")
    t3.ciz(T, yol, f"{a.ad}: senaryo liderleri ve Chupito", ("üstten", "önden"))
    print(yol)
