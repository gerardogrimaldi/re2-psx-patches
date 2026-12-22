import sys,struct; sys.path.insert(0,'.')
from lab import Lab
L=Lab(); L.open(); ram=L.read(0x80000000,0x200000) if len(sys.argv)>1 and sys.argv[1]=='all' else None
def walk(a,limit=3000):
    n=0; empty=0; out=[]
    while n<limit:
        h=L.u32(0x80000000|a&0x1ffffc); c=h>>24
        if c:
            w=struct.unpack(f'<{c}I',L.read(0x80000000|(a&0x1ffffc)+4,c*4)); out.append((hex(a),c,[hex(x) for x in w[:9]]))
        else: empty+=1
        n+=1; a=h&0xffffff
        if a&0x800000: break
    return n,empty,out,hex(a)
for a in (0x800c6398,0x800c4394):
    n,e,o,end=walk(a); print(hex(a),'nodes',n,'empty',e,'end',end)
    for x in o[:60]: print('   ',*x)
print('madr',hex(L.u32(0x1f8010a0)) if 0 else '')
L.detach()
