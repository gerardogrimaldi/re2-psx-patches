"""snd.py src>dst n : walks that door n times; when the door sound hangs, show where"""
import sys,struct; A=sys.argv[1:]; sys.argv=['x','y','0/1']; sys.path.insert(0,'.')
import verify
from verify import *
src,dst=A[0].split('>'); L=Lab(); P=patches()
q=next(bytes.fromhex(x['rec']) for k,v in D.items() for x in v if k[:3]==src and x['to']==dst)
L.key('tab',1)
def brk(a,t=3):
    L.ask(f'Z0,{a:x},4'); L.send('c')
    try: r=L.reply(t)
    except Exception: r=None
    if r is None: L.sock.sendall(b'\x03'); L.reply(5)
    L.ask(f'z0,{a:x},4'); return r
for n in range(int(A[1])):
    for _ in range(6):
        L.tap('f1',after=.5); L.open(); here,c=rooms(L); ok=idle(L)
        if here=='103' and ok: break
        L.detach()
    for a,b in P: L.write(a,b)
    L.detach()
    if src!='103': run(L,next(bytes.fromhex(y['rec']) for v in D.values() for y in v if y['to']==src)); L.detach(); time.sleep(.05)
    ok=run(L,q,6); f=L.u32(0x800c7d04); print(n,rooms(L),'over',ok,hex(f),flush=True)
    if not ok and f&0x20000:
        u8=lambda a:L.read(a,1)[0]
        print('vab id',u8(0x800cccc8),'used',L.read(0x800d4c78,17).hex(),'count',L.read(0x800e09f0,4).hex(),'inTransfer',L.u32(0x800a360c),'transMode',L.u32(0x800a35f4),'callback',hex(L.u32(0x800a3610)),'mode',L.u32(0x800a3648),'event',hex(L.u32(0x800a3640)))
        print('header',L.read(0x801faf00,64).hex()); ev=L.u32(0x800a3640)&0xffff; tab=L.u32(0x80000120); print('event',[hex(x) for x in struct.unpack('<7I',L.read(0x80000000|(tab&0x1fffffff)+ev*0x1c,28))])
        for a in (0x80014a68,0x80014b00,0x80014b64):
            print(hex(a),'reached' if brk(a,1.5) else 'not reached')
        L.detach(); break
    L.detach()
L.key('tab',0)
