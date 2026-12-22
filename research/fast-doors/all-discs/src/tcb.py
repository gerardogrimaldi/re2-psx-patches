"""tcb.py : the four BIOS thread slots and the game's three tasks"""
import sys,struct; sys.path.insert(0,'.')
from lab import Lab
def show(L,text=''):
    p=L.u32(0x80000108)|0x80000000; cur=L.u32(p); t=L.u32(0x80000110)|0x80000000; n=L.u32(0x80000114)//0xc0
    print(text,'current',hex(cur),'slots',n)
    for i in range(n):
        w=struct.unpack('<48I',L.read(t+0xc0*i,192)); print(f'  slot {i} {"*" if (t+0xc0*i)&0xffffff==cur&0xffffff else " "} state {w[0]:x} sr {w[37]:08x} epc {w[34]:08x} sp {w[31]:08x} ra {w[33]:08x} cause {w[38]:x}')
    for i in range(3):
        q=L.read(0x800cf71c+0x80*i,0x80); s,z,f,h=struct.unpack_from('<HHII',q); print(f'  task {i} status {s:x} sleep {z:x} func {f:08x} handle {h:x} stack {struct.unpack_from("<I",q,16)[0]:08x} ra {struct.unpack_from("<I",q,0x50)[0]:08x}')
if __name__=='__main__':
    L=Lab(); L.open(); show(L,sys.argv[1] if len(sys.argv)>1 else ''); L.detach()
