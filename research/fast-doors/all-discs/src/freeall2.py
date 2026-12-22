"""freeall.py type type ... : memory written while a door of that type is on screen (original code), until the room picture is loaded"""
import sys,time,struct; sys.path.insert(0,'.')
from survey import *
A0,A1=0x80190000,0x801bd000; P=0x5AC3E17B; pat=struct.pack('<I',P)*((A1-A0)//4)
base=door('103','200')[0]
k,n=map(int,sys.argv[1].split('/')); PAIRS=sorted({(x['type'],x['anim']) for v in D.values() for x in v})[k::n]
for ty,an in PAIRS:
    for _ in range(5):
        L.tap('f1',after=.8); L.open(); here,c=rooms(L); ok=idle(L); L.detach()
        if here=='103' and ok: break
    rec_=bytearray(base); rec_[12]=ty; rec_[13]=an
    L.open(); trigger(L,bytes(rec_)); L.detach(); time.sleep(.1); L.open(); L.write(A0,pat); L.detach()
    t=time.time(); keep=None; L.key('tab',1)
    while time.time()-t<14:
        L.open(); s=L.u32(0x800c7ce4); d=L.read(0x800cd380,4)
        if d[2]==2 or (keep and not s&0x02000000): L.detach(); break
        keep=L.read(A0,A1-A0); L.detach(); time.sleep(.02)
    L.key('tab',0)
    w=struct.unpack(f'<{(A1-A0)//4}I',keep); runs=[]
    for i,v in enumerate(w):
        if v!=P:
            if runs and i-runs[-1][1]<256: runs[-1][1]=i
            else: runs.append([i,i])
    print(ty,an,' '.join(f'{A0+4*x:08x}..{A0+4*y+4:08x}' for x,y in runs),flush=True)
