"""Fill memory areas with a pattern when a door starts; list what the game wrote before the room picture is decoded."""
import sys, time, struct, json; sys.path.insert(0, '.')
from survey import *
AREAS = [(0x80190000, 0x801a1000), (0x801aa800, 0x801bd000), (0x801bd000, 0x801bf214), (0x8018a000, 0x80190000)]
L = Lab(); L.tap('f1', after=.9)
src, dst = sys.argv[1].split('>')
L.open(); here = rooms(L)[0]; L.detach()
if here != src: go(L, anyrec(src))
rec_, ty = door(src, dst)
L.open(); trigger(L, rec_); L.detach(); time.sleep(.12)
pat = struct.pack('<I', 0x5AC3E17B)
L.open(); snap = {a: L.read(a, 64) for a, b in AREAS}
for a, b in AREAS: L.write(a, pat * ((b - a) // 4))
L.detach()
# stop when the picture loader is about to run: file state 0x800CD382 = 2 is the view read
t = time.time(); L.key('tab', 1)
while time.time() - t < 12:
    L.open(); s = L.u32(0x800c7ce4); d = L.read(0x800cd380, 4); m = {a: L.read(a, b - a) for a, b in AREAS} if not s & 0x02000000 or d[2] == 2 else None
    if m: break
    keep = {a: L.read(a, b - a) for a, b in AREAS}; L.detach(); time.sleep(.05)
L.detach(); L.key('tab', 0)
for name, mem in (('last look while the door was running', keep), ('door finished', m)):
    print(name)
    for a, b in AREAS:
        w = struct.unpack(f'<{(b-a)//4}I', mem[a]); runs = []; 
        for i, v in enumerate(w):
            if v != 0x5AC3E17B:
                if runs and i - runs[-1][1] < 64: runs[-1][1] = i
                else: runs.append([i, i])
        print(f'  {a:08x}-{b:08x}', ' '.join(f'{a+4*x:08x}..{a+4*y+4:08x}' for x, y in runs[:12]) or 'untouched', '...' if len(runs) > 12 else '')
