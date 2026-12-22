import sys,struct; sys.path.insert(0,'.')
from lab import Lab
L=Lab(); L.open(); pcb=L.u32(0x80000108); tcb=0x80000000|L.u32(0x80000000|pcb&0x1fffffff)&0x1fffffff; w=struct.unpack('<48I',L.read(tcb,192)); N='zero at v0 v1 a0 a1 a2 a3 t0 t1 t2 t3 t4 t5 t6 t7 s0 s1 s2 s3 s4 s5 s6 s7 t8 t9 k0 k1 gp sp fp ra'.split()
print({n:hex(v) for n,v in zip(N,w[2:34])}); print('epc hi lo sr cause',[hex(v) for v in w[34:39]]); epc=w[34]
if 0x80010000<=epc<0x80200000: print('code',L.read((epc-16)&~3,48).hex())
sp=w[31]
if 0x80000000<=sp<0x80200000: print('stack',[hex(v) for v in struct.unpack('<64I',L.read(sp&~3,256)) if 0x80010000<=v<0x80120000])
print('state',hex(L.u32(0x800c7ce4)),'flags',hex(L.u32(0x800c7d04)),'player',L.read(0x800cfbd8,0x200).hex()[:420]); L.detach()
