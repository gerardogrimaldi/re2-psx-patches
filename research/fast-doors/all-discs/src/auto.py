"""Automatic doors: forge/choose a door record, trigger it, record it, summarise it."""
import sys, time, struct, json
from lab import Lab
from door import record, changes, lba_name
import rec
from conf import T
REC = 0x805F0000
def rooms(L):
    s, r, c = struct.unpack('<3H', L.read(T(0x800cc948), 6)); return f'{s+1:X}{r:02X}', c
def idle(L):
    d = L.read(T(0x800d7330), 1)[0]; s = L.u32(T(0x800c7ce4)); st = L.u32(T(0x800c7d08))
    return d == 0 and not s & 0x02000000 and st >> 24 == 0
def trigger(L, record_bytes):
    st = L.u32(T(0x800c7d08))
    L.write(REC, record_bytes + bytes(4)); L.write(T(0x800c66c0), struct.pack('<I', REC))
    L.write(T(0x800c7d08), struct.pack('<I', st | 0xff000000)); L.write(T(0x800d7330), b'\x01')
def go(L, record_bytes, limit=1200):
    """returns the frames from the trigger until the player is back in control (+20)"""
    L.open(); rec.install(L); rec.arm(L, limit); trigger(L, record_bytes); L.detach()
    L.key('tab', 1); t = time.time()
    try:
        while True:
            time.sleep(.3); L.open()
            if idle(L) or L.u32(rec.HEAD+4) == 0 or time.time() - t > 14:
                time.sleep(0); L.detach(); time.sleep(.15); L.open(); L.write(rec.HEAD+4, bytes(4)); r = rec.fetch(L); L.detach(); return r
            L.detach()
    finally: L.key('tab', 0)
def summary(r, verbose=False):
    b = r[0]['count']; T = lambda f: (f['count'] - b) / 59.83
    run = [f for f in r if f['state'] & 0x02000000]
    req = r[0]; end = next((f for f in r[5:] if f['room'] & 0xff == 0 and f['stop'] >> 24 == 0), None)
    anim0 = next((f for f in run if f['doorf']), None)
    out = dict(total=round(T(end), 2) if end else None, door_on=round(T(run[0]), 2) if run else None, door_off=round(T(run[-1]), 2) if run else None)
    # files: a new read starts when the state byte turns non zero
    files = []; prev = None
    for f in r:
        busy = f['cd0'] & 0xffff
        if busy and (prev is None or not prev['cd0'] & 0xffff or (f['cdlba'] & 0xffffff) < (prev['cdlba'] & 0xffffff) - 0): files.append([T(f), None, f['cdlba'] & 0xffffff, f['left']])
        if not busy and prev is not None and prev['cd0'] & 0xffff and files: files[-1][1] = T(f)
        prev = f
    out['files'] = files
    return out
