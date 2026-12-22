"""orig_door.py SRC>DST : on the untouched disc, with the program in memory put back to the untouched one, force the door"""
import sys,time,json,struct; sys.path.insert(0,'.')
from pathlib import Path
from auto import *
from disc import Track
from conf import C,T
D=json.load(open('doors.json')); src,dst=sys.argv[1].split('>'); L=Lab()
q=next(bytes.fromhex(x['rec']) for x in D[next(k for k in D if k[:3]==src)] if x['to']==dst)
first=next((bytes.fromhex(y['rec']) for v in D.values() for y in v if y['to']==src),None)
ex=Track(next(Path(C['orig']).glob(C['orig_glob']))).file(C['exe_name'])
L.key('tab',1); L.tap('f1',after=2); L.open()
for a in range(0x80012640,0x80091000,4096):
    n=min(4096,0x80091000-a); L.write(a,ex[a-0x80010000+0x800:][:n])
def door(r):
    trigger(L,r); L.detach(); t=time.time()
    while time.time()-t<30:
        time.sleep(1); L.open(); done=L.read(T(0x800d7330),1)[0]==0 and not L.u32(T(0x800c7ce4))&0x02000000
        if done: break
        L.detach()
    L.open(); return done
for r,name in ((first,'to start room'),(q,'the door')):
    ok=door(r); print(name,'-> room',rooms(L)[0],'finished',bool(ok))
    time.sleep(1); L.open()
L.detach(); L.key('tab',0); print(L.shot().split('screenshots')[1][1:])
