import sys,struct; sys.path.insert(0,'.')
from lab import Lab
from mips import *
L=Lab(); L.open(); g=L.ask('g'); g=g.decode() if isinstance(g,bytes) else g
w=[]
for i in range(0,len(g),8):
    p=g[i:i+8]; w.append(struct.unpack('<I',bytes.fromhex(p))[0] if 'x' not in p and len(p)==8 else None)
N='zero at v0 v1 a0 a1 a2 a3 t0 t1 t2 t3 t4 t5 t6 t7 s0 s1 s2 s3 s4 s5 s6 s7 t8 t9 k0 k1 gp sp fp ra sr lo hi bad cause pc'.split()
r=dict(zip(N,w)); print({n:hex(v) for n,v in r.items() if v is not None})
pc=r['pc']; print('code', L.read(pc-16,48).hex())
sp=r['sp']; print('stack',[hex(v) for v in struct.unpack('<48I',L.read(sp,192))]); L.detach()
