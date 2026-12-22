import sys,struct; sys.path.insert(0,'.')
from lab import Lab
L=Lab(); L.open(); m=L.read(0x80000000,0x200000); L.detach()
for ot in (0xc5398,0xc6398):
    a=ot; k=0; prev=None; shown=0; print('list',hex(ot))
    while k<4000 and shown<16:
        h=struct.unpack_from('<I',m,a&0x1ffffc)[0]
        inside=ot-0xffc<=a<=ot
        if not inside: print('   step',k,hex(a),'header',hex(h),'words',[hex(x) for x in struct.unpack_from('<5I',m,(a&0x1ffffc)+4)],'came from',hex(prev)); shown+=1
        prev=a; a=h&0xffffff; k+=1
        if a&0x800000: print('   end after',k); break
print('buffer number',m[0xc6750],'current list',hex(struct.unpack_from('<I',m,0xc639c)[0]),'state',hex(struct.unpack_from('<I',m,0xc7ce4)[0]),'fade',m[0xd7c04:0xd7c14].hex())
open(sys.argv[1],'wb').write(m)
