# Fusion köprüsü: ~/fusion_kopru/gelen klasörüne bırakılan .py dosyalarını Fusion içinde
# çalıştırır, çıktıyı ~/fusion_kopru/giden/<id>.json olarak yazar.
# İstemci: 02_kod/fusion/fusion_calistir.py
import adsk.core, adsk.fusion, traceback, threading, os, json, io, contextlib, time

KLASOR = os.path.join(os.path.expanduser('~'), 'fusion_kopru')
GELEN = os.path.join(KLASOR, 'gelen')
GIDEN = os.path.join(KLASOR, 'giden')
OLAY_ID = 'FusionKopru_Is'

app = None
ui = None
handlers = []
durdur = threading.Event()
bekleyen = set()
ortak = {}  # işler arasında kalıcı değişkenler


def isle(is_id):
    yol = os.path.join(GELEN, is_id + '.py')
    sonuc = {'id': is_id, 'ok': False, 'cikti': '', 'hata': ''}
    t0 = time.time()
    tampon = io.StringIO()
    try:
        with open(yol, encoding='utf-8') as f:
            kod = f.read()
        ns = {'adsk': adsk, 'app': app, 'ui': ui, 'ortak': ortak, '__name__': '__kopru__'}
        with contextlib.redirect_stdout(tampon):
            exec(compile(kod, is_id + '.py', 'exec'), ns)
        sonuc['ok'] = True
    except Exception:
        sonuc['hata'] = traceback.format_exc()
    sonuc['cikti'] = tampon.getvalue()
    sonuc['sure'] = round(time.time() - t0, 3)
    gecici = os.path.join(GIDEN, is_id + '.tmp')
    with open(gecici, 'w', encoding='utf-8') as f:
        json.dump(sonuc, f, ensure_ascii=False)
    os.replace(gecici, os.path.join(GIDEN, is_id + '.json'))
    try:
        os.remove(yol)
    except OSError:
        pass
    bekleyen.discard(is_id)


class IsHandler(adsk.core.CustomEventHandler):
    def notify(self, args):
        try:
            isle(args.additionalInfo)
        except Exception:
            app.log('FusionKopru: ' + traceback.format_exc())


def izle():
    while not durdur.wait(0.2):
        try:
            for ad in sorted(os.listdir(GELEN)):
                if not ad.endswith('.py'):
                    continue
                is_id = ad[:-3]
                if is_id in bekleyen:
                    continue
                bekleyen.add(is_id)
                app.fireCustomEvent(OLAY_ID, is_id)
        except Exception:
            pass


def run(context):
    global app, ui
    app = adsk.core.Application.get()
    ui = app.userInterface
    try:
        os.makedirs(GELEN, exist_ok=True)
        os.makedirs(GIDEN, exist_ok=True)
        olay = app.registerCustomEvent(OLAY_ID)
        h = IsHandler()
        olay.add(h)
        handlers.append(h)
        durdur.clear()
        threading.Thread(target=izle, daemon=True).start()
        app.log('FusionKopru çalışıyor: ' + KLASOR)
    except Exception:
        ui.messageBox('FusionKopru başlatılamadı:\n' + traceback.format_exc())


def stop(context):
    durdur.set()
    try:
        app.unregisterCustomEvent(OLAY_ID)
    except Exception:
        pass
    handlers.clear()
