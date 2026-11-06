"""Fusion köprüsüne iş gönderir ve sonucu bekler.

Kullanım:
    py -3.12 fusion_calistir.py betik.py
    py -3.12 fusion_calistir.py -c "print(app.activeProduct.name)"
Betikte hazır gelenler: adsk, app, ui, ortak (işler arasında kalıcı sözlük).
"""
import json
import os
import sys
import time
import uuid

KLASOR = os.path.join(os.path.expanduser('~'), 'fusion_kopru')
GELEN = os.path.join(KLASOR, 'gelen')
GIDEN = os.path.join(KLASOR, 'giden')


def calistir(kod, zaman_asimi=600):
    os.makedirs(GELEN, exist_ok=True)
    is_id = time.strftime('%H%M%S_') + uuid.uuid4().hex[:6]
    gecici = os.path.join(GELEN, is_id + '.tmp')
    with open(gecici, 'w', encoding='utf-8') as f:
        f.write(kod)
    for deneme in range(50):
        try:
            os.replace(gecici, os.path.join(GELEN, is_id + '.py'))
            break
        except PermissionError:
            time.sleep(0.1)
    hedef = os.path.join(GIDEN, is_id + '.json')
    t0 = time.time()
    while not os.path.exists(hedef):
        if time.time() - t0 > zaman_asimi:
            raise TimeoutError('Fusion yanıt vermedi; Fusion açık ve FusionKopru çalışıyor mu?')
        time.sleep(0.1)
    for deneme in range(50):                     # köprü dosyayı henüz yazıyor olabilir (PermissionError / yarım JSON)
        try:
            with open(hedef, encoding='utf-8') as f:
                sonuc = json.load(f)
            break
        except (PermissionError, ValueError):
            time.sleep(0.1)
    else:
        raise RuntimeError('köprü yanıtı okunamadı: ' + hedef)
    for deneme in range(50):
        try:
            os.remove(hedef)
            break
        except PermissionError:
            time.sleep(0.1)
    return sonuc


if __name__ == '__main__':
    if len(sys.argv) >= 3 and sys.argv[1] == '-c':
        kod = sys.argv[2]
    else:
        with open(sys.argv[1], encoding='utf-8') as f:
            kod = f.read()
    zaman = float(os.environ.get('KOPRU_ZAMAN', '600'))
    s = calistir(kod, zaman)
    sys.stdout.reconfigure(encoding='utf-8')
    print(s['cikti'], end='')
    if not s['ok']:
        print(s['hata'], file=sys.stderr)
    print(f"[{s['sure']} s]", file=sys.stderr)
    sys.exit(0 if s['ok'] else 1)
