"""Run the room start scripts with a given set of story flags; gives the enemies that are really placed."""
import struct,json
from scd import LEN,subs
class Flags:
    def __init__(self,banks): self.b=[bytearray(x) for x in banks]
    def get(self,bank,bit):
        if bank>=len(self.b): return 0
        o=(bit>>5)*4
        if o+4>len(self.b[bank]): return 0
        return 1 if struct.unpack_from('<I',self.b[bank],o)[0]&(0x80000000>>(bit&31)) else 0
    def set(self,bank,bit,v):
        if bank>=len(self.b): return
        o=(bit>>5)*4
        if o+4>len(self.b[bank]): return
        w=struct.unpack_from('<I',self.b[bank],o)[0]; m=0x80000000>>(bit&31); w={0:w&~m,1:w|m}.get(v,w^m); struct.pack_into('<I',self.b[bank],o,w&0xffffffff)
    def copy(self): return Flags(self.b)
def run(d,fl,var=None,kill=99):
    off=struct.unpack_from('<23I',d,8); placed=[]; steps=0
    for k in (16,17):
        if not off[k]: continue
        s=subs(d,off[k]); stack=[]; calls=[]; p=s[0]
        while steps<20000:
            steps+=1; op=d[p]
            if op>=len(LEN): break
            q=p+LEN[op]; ok=1
            if op==1:
                if not calls: break
                p=calls.pop(); continue
            if op==0x19:
                if not calls: break
                p=calls.pop(); continue
            if op in(2,9,10): break                       # waits: the rest runs after the door
            if op==6: stack.append(p+4+struct.unpack_from('<H',d,p+2)[0])
            elif op==7:
                if stack: stack.pop()
                p+=struct.unpack_from('<H',d,p+2)[0]; continue
            elif op==8:
                if stack: stack.pop()
            elif op==0x18:
                calls.append(q); p=s[d[p+1]]; continue
            elif op==0x21: ok=fl.get(d[p+1],d[p+2])==d[p+3]
            elif op==0x23:
                a=(var or {}).get(d[p+2],0); b=struct.unpack_from('<h',d,p+4)[0]; c=d[p+3]; ok=[a==b,a>b,a>=b,a<b,a<=b,a!=b,(a&b)!=0][c] if c<7 else 0
            elif op==0x22: fl.set(d[p+1],d[p+2],d[p+3])
            elif op==0x13:
                a=(var or {}).get(d[p+1],0); q=p+4
                while True:
                    if d[q]==0x15: q+=2; break
                    if d[q]==0x16: q+=2; break
                    if d[q]!=0x14: break
                    n,v=struct.unpack_from('<Hh',d,q+2); q+=6
                    if v==a: break
                    q+=n
            elif op==0x44:
                e=(d[p+3],d[p+7],d[p+9])
                if e[2]==255 or not fl.get(kill,e[2]): placed.append(e)
            if not ok:
                if stack: p=stack.pop(); continue
                break
            p=q
    return placed
if __name__=='__main__':
    import sys; sys.path.insert(0,'.')
    from lab import Lab
    L=Lab(); L.open(); ptr=struct.unpack('<40I',L.read(0x8009fd38,160)); print([hex(x) for x in ptr])
    ps=[x for x in ptr if 0x800b0000<=x<0x80200000]; banks=[L.read(x,32) if 0x800b0000<=x<0x80200000 else b'' for x in ptr]
    print('vars',struct.unpack('<32h',L.read(0x800cc918,64)),'room',struct.unpack('<3h',L.read(0x800cc948,6))); L.detach()
    for i,b in enumerate(banks[:12]): print(i,b.hex())
    json.dump([b.hex() for b in banks],open('flags.json','w'))
