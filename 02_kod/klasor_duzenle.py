"""03_cikti klasör düzeni (danışman geri bildirimi, 14.11.2026, madde 1).

GA çıktılarını koşu bazında toplar:
  03_cikti/ga/kosular/<koşu>/   <koşu>.csv, _durum.json, _log.txt, _son_nufus.json, _sira.txt, yedek/, izleme/, dinamik.txt
  03_cikti/ga/deneyler/<deney>/<dal>/   aynı yapı (deney1, govde_bicimi)
  03_cikti/ga/iptal/<ad>/       iptal edilen / hatalı koşular
  03_cikti/figurler/            dağınık figürler
Dokunulmayanlar: onbellek/, evrim_notlari.md, chupito_ref*.json ve HARIC'teki çalışan koşu(lar).
İzlenen dosyalar `git mv`, izlenmeyenler os.rename ile taşınır; eşleme 03_cikti/tablolar/tasima_esleme.csv'ye yazılır.

Kullanım: py -3.12 klasor_duzenle.py [--uygula] [--haric temel_tarama_16]
"""
import argparse
import csv
import os
import re
import subprocess

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GA = os.path.join(KOK, "03_cikti", "ga")
CIKTI = os.path.join(KOK, "03_cikti")
SABIT = {"onbellek", "evrim_notlari.md", "chupito_ref.json", "chupito_ref_kuyruklu.json", "kosular", "deneyler", "iptal"}
IPTAL = {"temel_tarama_5"}
EKLER = ("_durum_g100.json", "_son_nufus.json", "_durum.json", "_log.txt", "_sira.txt", "_g100.csv", ".csv")


def kosu_hedefi(ad):
    """Koşu adından hedef klasör (03_cikti/ga'ya göre)."""
    m = re.match(r"deney1_(\w+_t\d+)$", ad)
    if m:
        return os.path.join("deneyler", "deney1", ad)
    if ad in ("govde_dengeli", "govde_yassi"):
        return os.path.join("deneyler", "govde_bicimi", ad)
    if ad in IPTAL:
        return os.path.join("iptal", ad)
    return os.path.join("kosular", ad)


def esleme(haric):
    E = []                                                     # (kaynak, hedef), 03_cikti'ye göre göreli
    for f in sorted(os.listdir(GA)):
        if f in SABIT or f.startswith("is_") or f.startswith("izleme_") and f.endswith("_izleyici.txt"):
            continue
        if any(f == h or f.startswith(h + "_") or f.startswith(h + ".") or f in (f"yedek_{h}", f"izleme_{h}",
                                                                                   f"dinamik_{h}.txt") for h in haric):
            continue
        k = os.path.join("ga", f)
        if f == "deney1_log.txt":
            E.append((k, os.path.join("ga", "deneyler", "deney1", f)))
        elif f == "hatali_66":
            E.append((k, os.path.join("ga", "iptal", "tt10_hatali_66")))
        elif f == "iptal_tt15_dal":
            E.append((k, os.path.join("ga", "iptal", "tt15_dal")))
        elif f.endswith(".png"):
            E.append((k, os.path.join("figurler", "ga", f)))
        elif f.startswith("yedek_"):
            ad = f[len("yedek_"):]
            E.append((k, os.path.join("ga", kosu_hedefi(ad), "yedek")))
        elif f.startswith("izleme_"):
            ad = f[len("izleme_"):]
            E.append((k, os.path.join("ga", kosu_hedefi(ad), "izleme")))
        elif f.startswith("dinamik_") and f.endswith(".txt"):
            ad = f[len("dinamik_"):-4]
            E.append((k, os.path.join("ga", kosu_hedefi(ad), "dinamik.txt")))
        elif f.startswith("kuyruksuz_") and f.endswith(".csv"):
            ad = f[len("kuyruksuz_"):-4]
            E.append((k, os.path.join("ga", kosu_hedefi(ad), f)))
        else:
            ek = next((e for e in EKLER if f.endswith(e)), None)
            if ek is None:
                print("EŞLENMEDİ (yerinde kalır):", k)
                continue
            ad = f[:-len(ek)]
            E.append((k, os.path.join("ga", kosu_hedefi(ad), f)))
    for f in ("kanat_kesitleri.png", "stl_parcalar_onizleme.png"):
        if os.path.exists(os.path.join(CIKTI, f)):
            E.append((f, os.path.join("figurler", "geometri", f)))
    if os.path.isdir(os.path.join(CIKTI, "rapor")):
        for f in sorted(os.listdir(os.path.join(CIKTI, "rapor"))):
            E.append((os.path.join("rapor", f), os.path.join("figurler", "rapor", f)))
    return E


def izlenen_mi(yol):
    r = subprocess.run(["git", "ls-files", "--error-unmatch", yol], cwd=KOK, capture_output=True)
    return r.returncode == 0


def tasi(kaynak, hedef):
    """Klasörde izlenen ve izlenmeyen dosyalar karışık olabilir: dosya dosya taşı."""
    ka, ha = os.path.join(CIKTI, kaynak), os.path.join(CIKTI, hedef)
    if os.path.isdir(ka):
        for kok, _, dosyalar in os.walk(ka):
            for d in dosyalar:
                g = os.path.relpath(os.path.join(kok, d), ka)
                tasi(os.path.join(kaynak, g), os.path.join(hedef, g))
        for kok, _, _ in sorted(os.walk(ka), reverse=True):
            if not os.listdir(kok):
                os.rmdir(kok)
        return
    os.makedirs(os.path.dirname(ha), exist_ok=True)
    if izlenen_mi(ka):
        subprocess.run(["git", "mv", ka, ha], cwd=KOK, check=True)
    else:
        os.rename(ka, ha)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--uygula", action="store_true")
    ap.add_argument("--haric", nargs="*", default=["temel_tarama_16"])
    a = ap.parse_args()
    E = esleme(a.haric)
    for k, h in E:
        print(f"{k}  ->  {h}")
    print(len(E), "öge")
    if a.uygula:
        for k, h in E:
            if os.path.exists(os.path.join(CIKTI, h)) and not os.path.isdir(os.path.join(CIKTI, k)):
                raise SystemExit(f"hedef var: {h}")
        for k, h in E:
            tasi(k, h)
        os.makedirs(os.path.join(CIKTI, "tablolar"), exist_ok=True)
        yol = os.path.join(CIKTI, "tablolar", "tasima_esleme.csv")
        eski = list(csv.reader(open(yol, encoding="utf-8")))[1:] if os.path.exists(yol) else []
        with open(yol, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["eski (03_cikti/)", "yeni (03_cikti/)"])
            w.writerows(eski + [list(e) for e in E])
        print("eşleme:", yol)
