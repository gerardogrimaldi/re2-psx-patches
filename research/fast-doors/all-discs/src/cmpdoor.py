"""cmpdoor.py src>dst [@fast]: walk through one door, then look at the state for some seconds"""
import sys,time,json,struct; sys.path.insert(0,'.')
from fs import *
x=sys.argv[1]; src,dst=x.split('>'); L=Lab()
for _ in range(4):
    L.tap('f1',after=.8); L.open(); here,c=rooms(L); ok=idle(L); L.detach()
    if here=='103' and ok: break
if len(sys.argv)>2:
    import importlib; L.poke(*importlib.import_module(sys.argv[2][1:]).patches()[0])
if here!=src: go(L,anyrec(src))
time.sleep(1); print(L.dir.name,'before',L.shot())
L.open(); print(L.dir.name,rooms(L),idle(L)); L.detach()
r=go(L,door(src,dst)[0],600); json.dump(r,open(f'c_{L.dir.name}.json','w'))
def st():
    L.open(); print(L.dir.name,rooms(L),[hex(L.u32(a)) for a in (0x800c7ce4,0x800c7d04,0x800c7d08,0x800d7330,0x800d7c00,0x800d7c04,0x800a5110)],len(r)); L.detach()
st(); time.sleep(.7); st(); time.sleep(2); st(); print(L.dir.name,'after',L.shot())
