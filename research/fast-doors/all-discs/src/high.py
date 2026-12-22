"""high.py room... : original disc; which data does a room keep above 0x801A0000, and who points there"""
import sys,time,json,struct; A=sys.argv[1:]; sys.argv=['x','y','0/1']; sys.path.insert(0,'.')
from verify import *
L=Lab('lab',19174); L.key('tab',1)
def first(src): return next((bytes.fromhex(y['rec']) for v in D.values() for y in v if y['to']==src),None)
try:
    for src in A:
        for _ in range(6):
            L.tap('f1',after=.5); L.open(); here,c=rooms(L); ok=idle(L)
            if here=='103' and ok: break
            L.detach()
        L.write(0x801B0000,b'\xA5'*0xD000); ok=run(L,first(src),14); L.detach(); time.sleep(.2); L.open(); m=L.read(0x80000000,0x200000); L.detach()
        # changed areas
        r=[]; a=0x1B0000
        while a<0x1BD000:
            if m[a:a+64]!=b'\xA5'*64:
                b=a
                while b<0x1BD000 and m[b:b+64]!=b'\xA5'*64: b+=64
                r.append((hex(a),hex(b))); a=b
            a+=64
        w=struct.unpack('<524288I',m); refs={}
        for i,v in enumerate(w):
            if 0x801B0000<=v<0x801BD000 and i*4<0x1A0000: refs.setdefault(hex(0x80000000+i*4),hex(v))
        print(src,'arrived',rooms_ if 0 else (m[0xCC948],m[0xCC94A]),'areas',r); print('   pointers',len(refs),list(refs.items())[:24])
finally: L.key('tab',0)
