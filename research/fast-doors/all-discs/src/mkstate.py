"""after newrun.py: wait for gameplay, go to the main hall, save the test point"""
import sys,time,json; sys.path.insert(0,'.')
from auto import *
D=json.load(open('doors.json')); L=Lab()
def free():
    L.open(); r=(L.read(T(0x800d7330),1)[0]==0 and not L.u32(T(0x800c7ce4))&0x02004000 and L.u32(T(0x800c7d08))>>24==0 and L.u32(T(0x800cf79c))&0xffff==0 and L.u32(T(0x800c7ce4))&0x40000000!=0); L.detach(); return r
good=0
for i in range(150):
    good=good+1 if free() else 0
    if good>=6: break
    L.open(); L.write(T(0x800cfbd8)+0x156,b'\xc8\x00') if L.u32(T(0x800c7ce4))&0x40000000 else None; playing=L.u32(T(0x800c7ce4))&0x40000000; L.detach()
    if playing: time.sleep(.3)
    else: L.key('tab',1); time.sleep(.8); L.key('tab',0); time.sleep(.3)
    L.open(); s=L.u32(T(0x800c7ce4)); b=L.read(T(0x800d7330),1)[0]; L.detach()
    if b==2 and s&0x40000000 and i%8==7: L.tap('q',after=1)
if good<6: print('never had control',L.shot()); sys.exit(1)
into=next(x for v in D.values() for x in v if x['to']=='200'); go(L,bytes.fromhex(into['rec'])); time.sleep(4); L.open(); L.write(T(0x800cfbd8)+0x156,b'\xc8\x00'); L.detach()
L.open(); print('room',rooms(L)[0],'idle',idle(L),'state',hex(L.u32(T(0x800c7ce4)))); L.detach(); L.tap('f2',after=2); print(L.shot())
