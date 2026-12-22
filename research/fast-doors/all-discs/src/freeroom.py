"""freeroom.py i/n : original disc; walk from the start into every room; memory written above the door's own until the picture is read"""
import sys,time,struct; sys.path.insert(0,'.')
from survey import *
A0,A1=0x801b2000,0x801bd000; P=0x5AC3E17B; pat=struct.pack('<I',P)*((A1-A0)//4); S=struct.unpack
k,n=map(int,sys.argv[1].split('/')); R={}
for a,v in D.items():
    for x in v:
        if x['type'] not in (4,27): R.setdefault(x['to'],x)
t0=time.time()
for to in sorted(R)[k::n]:
    if time.time()-t0>105: print('time is up at',to); break
    r=bytes.fromhex(R[to]['rec'])
    for _ in range(5):
        L.tap('f1',after=.7); L.open(); here,c=rooms(L); ok=idle(L); L.detach()
        if here=='103' and ok: break
    L.open(); trigger(L,r); L.detach(); time.sleep(.1); L.open(); L.write(A0,pat); L.detach()
    t=time.time(); keep=None; L.key('tab',1); end='?'
    while time.time()-t<9:
        L.open(); s=L.u32(0x800c7ce4); d=L.read(0x800cd380,4)
        if d[2]==2 or (keep and not s&0x02000000): end='picture' if d[2]==2 else 'over'; L.detach(); break
        keep=L.read(A0,A1-A0); L.detach(); time.sleep(.02)
    L.key('tab',0)
    w=S(f'<{(A1-A0)//4}I',keep); runs=[]
    for i,v in enumerate(w):
        if v!=P:
            if runs and i-runs[-1][1]<64: runs[-1][1]=i
            else: runs.append([i,i])
    print(to,'type',R[to]['type'],R[to]['anim'],end,' '.join(f'{A0+4*x:08x}..{A0+4*y+4:08x}' for x,y in runs) or 'nothing',flush=True)
