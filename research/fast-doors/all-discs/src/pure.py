"""pure.py SRC>DST [keep] : the door with every code change of ours taken out of memory (keep = leave them in)"""
import sys,time,json,struct,io,contextlib; sys.path.insert(0,'.')
from verify import *
with contextlib.redirect_stdout(io.StringIO()):
    import fastcode as f
    P,S=f.build()
D=json.load(open('doors.json')); src,dst=sys.argv[1].split('>'); L=Lab(); exe=Path('us1.exe').read_bytes()
q=next(bytes.fromhex(x['rec']) for x in D[next(k for k in D if k[:3]==src)] if x['to']==dst)
first=next((bytes.fromhex(y['rec']) for v in D.values() for y in v if y['to']==src),None)
L.key('tab',1); L.tap('f1',after=2); L.open()
if 'keep' not in sys.argv:
    for a,c in P: L.write(a,exe[a-0x80010000+0x800:][:len(c)])
L.detach()
if src!='101':
    ok=run(L,first,40); L.detach(); L.open(); print('to start room: in',rooms(L)[0],'finished',ok); L.detach(); time.sleep(1)
ok=run(L,q,40); L.write(rec.HEAD+4,bytes(4)); fr=rec.fetch(L); now=rooms(L)[0]; L.detach()
b=fr[0]['count']; end=next((x['count']-b for x in fr[8:] if not x['room']&0xff),None)
print(sys.argv[1:],'now in',now,'finished',ok,'seconds',end and round(end/59.83,2)); print(L.shot().split('screenshots')[1][1:]); L.key('tab',0)
