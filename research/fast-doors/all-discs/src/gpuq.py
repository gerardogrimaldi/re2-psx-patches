import sys,struct,json; sys.path.insert(0,'.')
from lab import Lab
L=Lab(); L.open(); rd=L.u32(0x800aac7c); wr=L.u32(0x800aac78); print('queue read',rd,'write',wr,'flags',[hex(L.u32(a)) for a in (0x800aac84,0x800aab8c)])
for k in range(rd-7,wr+2):
    e=0x800de848+(k&63)*96; w=struct.unpack('<24I',L.read(e,96)); print(k,[hex(x) for x in w[:9]])
for n,a in (('gp1',0x800aac58),('d2 chcr',0x800aac64)): print(n,hex(L.u32(a)))
print('madr/bcr/chcr ptrs',[hex(L.u32(0x800aac50+4*i)) for i in range(16)])
S=json.load(open('fast.json'))['sym']; w=struct.unpack('<12I',L.read(S['DATA'],48)); print('vars',dict(zip('mode on state prod cons wptr rptr base dirok cur loc task'.split(),map(hex,w))))
print('model',L.read(0x801a1000,64).hex()); t=L.u32(0x801a1000); print('tim',hex(t),L.read(t,32).hex() if 0x80000000<t<0x80200000 else '')
L.detach()
