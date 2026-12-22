"""Helpers: record a door from button press to control, print every change per frame."""
import sys, time, struct, json
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent))
from lab import Lab
import rec
FILES=None
def lba_name(lba):
    global FILES
    if FILES is None:
        t = json.load(open(str(__import__('pathlib').Path(__file__).parent / 'files.json'))); FILES = sorted((v[0], v[1], k) for k, v in t.items())
    lba &= 0xffffff
    for a, n, k in FILES:
        if a <= lba < a + n: return f'{k.split("/")[-1]}+{lba-a}'
    return hex(lba)
def record(L, frames=900, press='s', hold=.12):
    L.open(); rec.install(L); rec.arm(L, frames); L.detach()
    time.sleep(.1)
    if press: L.tap(press, hold, 0)
    t = time.time(); L.key('tab', 1)
    try:
        while True:
            time.sleep(.35); L.open(); left = L.u32(rec.HEAD + 4)
            if not left or time.time() - t > frames / 55 + 6:
                r = rec.fetch(L); L.detach(); return r
            L.detach()
    finally: L.key('tab', 0)
def changes(r, skip=('count', 'epc', 'ra')):
    b = r[0]['count']; p = None
    for f in r:
        if p:
            d = [f'{k}={f[k]:08x}' for k in f if k not in skip and f[k] != p[k] and k not in ('doorf', 'left', 'cd1c', 'cd18', 'cdlba')]
            if d: print(f"{f['count']-b:5d} {(f['count']-b)/59.83:6.2f}s  " + ' '.join(d) + f"   [doorf {f['doorf']} lba {lba_name(f['cdlba'])} left {f['left']}]")
        p = f
