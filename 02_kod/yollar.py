"""GA çıktı yolları (03_cikti/ga düzeni; klasor_duzenle.py).

Yeni düzen: 03_cikti/ga/kosular/<ad>/, deneyler/<deney>/<ad>/, iptal/<ad>/ — her birinde <ad>.csv, <ad>_durum.json,
<ad>_log.txt, <ad>_son_nufus.json, yedek/, izleme/, dinamik.txt. Eski düz düzen (03_cikti/ga/<ad>.csv, izleme_<ad>/,
yedek_<ad>/) hâlâ desteklenir: koşunun klasörü yoksa (ör. çalışan ya da yeni başlayan koşu) düz yol döner.
"""
import glob
import os

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GA = os.path.join(KOK, "03_cikti", "ga")
FIGURLER = os.path.join(KOK, "03_cikti", "figurler")
TABLOLAR = os.path.join(KOK, "03_cikti", "tablolar")


def kosu_klasoru(ad):
    """Koşunun yeni düzendeki klasörü; yoksa None. Aynı ad birden çok deneyde varsa (ör. yarım kalmış eski deney
    klasörü) kaydı (<ad>.csv) olan klasör seçilir."""
    aday = [k for k in [os.path.join(GA, "kosular", ad), os.path.join(GA, "iptal", ad)] +
            sorted(glob.glob(os.path.join(GA, "deneyler", "*", ad))) if os.path.isdir(k)]
    for k in aday:
        if os.path.exists(os.path.join(k, ad + ".csv")):
            return k
    return aday[0] if aday else None


def dosya(ad, ek):
    """<ad><ek> (ör. ".csv", "_durum.json", "_log.txt", "_son_nufus.json") için yol."""
    k = kosu_klasoru(ad)
    return os.path.join(k, ad + ek) if k else os.path.join(GA, ad + ek)


def izleme(ad):
    k = kosu_klasoru(ad)
    return os.path.join(k, "izleme") if k else os.path.join(GA, f"izleme_{ad}")


def yedek(ad):
    k = kosu_klasoru(ad)
    return os.path.join(k, "yedek") if k else os.path.join(GA, f"yedek_{ad}")


def kosular():
    """Bütün koşu adları (her iki düzen; iptal hariç)."""
    adlar = {os.path.basename(os.path.dirname(p)) for p in
             glob.glob(os.path.join(GA, "kosular", "*", "*.csv")) + glob.glob(os.path.join(GA, "deneyler", "*", "*", "*.csv"))
             if os.path.basename(p) == os.path.basename(os.path.dirname(p)) + ".csv"}
    adlar |= {f[:-4] for f in os.listdir(GA) if f.endswith(".csv") and os.path.exists(os.path.join(GA, f[:-4] + "_durum.json"))}
    return sorted(adlar)
