"""stay.py 'a>b' ... : walk these doors (first one from the loaded save), then stay in the last room and tell where the game goes by itself"""
import sys,time,json,struct; sys.path.insert(0,'.')
from auto import *
D=json.load(open('doors.json')); L=Lab(); L.tap('f1',after=1); L.open(); print('start',rooms(L)); L.detach()
def look():
    L.open(); r=(rooms(L),L.read(0x800d7330,1)[0],hex(L.u32(0x800c7ce4)),hex(L.u32(0x800c7d04)),hex(L.u32(0x800c7d08)),L.u32(0x800a5110)); L.detach(); return r
for w in sys.argv[1:]:
    a,b=w.split('>'); x=next(x for v in ('0','1') for x in D.get(a+v,[]) if x['to']==b); go(L,bytes.fromhex(x['rec'])); print(w,look(),flush=True)
L.key('tab',1); c0=look()[-1]; last=None
try:
    t=time.time()
    while time.time()-t<45:
        r=look()
        if r[:2]!=last: print('  after',round((r[-1]-c0)/59.83,1),'s of game time',r,flush=True); last=r[:2]
        if r[-1]-c0>6000: break
        time.sleep(.05)
finally: L.key('tab',0)
print('end',look())
