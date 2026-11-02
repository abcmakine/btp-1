"""Yeni belge acmadan temiz_kur.py'nin secilen asamalarini YALNIZ "peregrini 2" belgesinde yeniden kurar; eski grup
silinir. Etkin belge baskaysa "peregrini 2" gecici etkinlestirilir, sonra eski etkin belgeye donulur. "peregrini 2"
acik degilse hicbir sey yapmaz (2026-10-30: etkin belgede calisinca kullanicinin "peregrini v6"si bozuldu).
Kullanim: ASAMA_SEC'i duzenleyip  py -3.12 fusion_calistir.py belgede_asama.py"""
ASAMA_SEC = ["6 Birlesim"]
HEDEF_BELGE = "peregrini 2"
_onceki = app.activeDocument
_hedef = [app.documents.item(i) for i in range(app.documents.count)
          if app.documents.item(i).name.startswith(HEDEF_BELGE)]
if not _hedef:
    print(f'DURDU: "{HEDEF_BELGE}" acik degil; hicbir belgeye dokunulmadi')
else:
    if _hedef[0] != _onceki:
        _hedef[0].activate()
    try:
        if not app.activeDocument.name.startswith(HEDEF_BELGE):
            raise RuntimeError("hedef belge etkinlestirilemedi: " + app.activeDocument.name)
        exec(open(r"C:\Users\celeb\Desktop\btp1\02_kod\fusion\temiz_kur.py", encoding="utf-8").read())
    finally:
        if _hedef[0] != _onceki:
            _onceki.activate()
