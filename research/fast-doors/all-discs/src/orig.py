"""orig.py src>dst ... : same walk on the original disc (lab 1): does it work there?"""
import sys,time,json,struct; A=sys.argv[1:]; sys.argv=['x','y','0/1']; sys.path.insert(0,'.')
from verify import *
L=Lab('lab',19174); L.key('tab',1)
def first(src): return None if src=='103' else next((bytes.fromhex(y['rec']) for v in D.values() for y in v if y['to']==src),bytes(8)+bytes((int(src[0])-1,int(src[1:],16),0,0,13))+bytes(5))
try:
    for x in A:
        src,dst=x.split('>'); q=next(bytes.fromhex(y['rec']) for k,v in D.items() for y in v if k[:3]==src and y['to']==dst)
        for _ in range(6):
            L.tap('f1',after=.5); L.open(); here,c=rooms(L); ok=idle(L); L.detach()
            if here=='103' and ok: break
        s=''
        if first(src):
            ok=run(L,first(src),14); here=rooms(L)[0]; c=L.u32(0x800a5110); L.detach(); time.sleep(.3); L.open(); s=f'start in {here}, over {ok}, alive {L.u32(0x800a5110)-c}'; L.detach()
        ok=run(L,q,14); here=rooms(L)[0]; c=L.u32(0x800a5110); L.write(rec.HEAD+4,bytes(4)); fr=rec.fetch(L); L.detach(); time.sleep(.3); L.open(); a=L.u32(0x800a5110)-c; L.detach()
        end=next((f['count']-fr[0]['count'] for f in fr[8:] if not f['room']&0xff),None) if fr else None
        print('ORIGINAL',x,s,'| arrived',here,'over',ok,'alive',a,'time',end and round(end/59.83,2),flush=True)
finally: L.key('tab',0)
