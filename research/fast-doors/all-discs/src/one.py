import sys,time,json,struct; sys.path.insert(0,'.')
from verify import *
import optstate
D=json.load(open('doors.json')); src,dst=sys.argv[1].split('>'); L=Lab()
q=next(bytes.fromhex(x['rec']) for x in D[next(k for k in D if k[:3]==src)] if x['to']==dst)
first=next(bytes.fromhex(y['rec']) for v in D.values() for y in v if y['to']==src)
L.key('tab',1)
for mode in ('ON','OFF'):
    L.tap('f1',after=2); L.open()
    if mode=='OFF':
        tab=L.read(optstate.T,18*12)
        for i in range(18):
            a,n,o=struct.unpack_from('<3I',tab,12*i); L.write(a,struct.pack('<I',o))
    L.detach(); run(L,first,30); L.detach(); time.sleep(1); L.open(); here=rooms(L)[0]; L.detach()
    ok=run(L,q,30); L.write(rec.HEAD+4,bytes(4)); fr=rec.fetch(L); now=rooms(L)[0]; L.detach()
    b=fr[0]['count']; end=next((f['count']-b for f in fr[8:] if not f['room']&0xff),None)
    print(mode,f'{here}>{now}','seconds',end and round(end/59.83,2),'finished',ok)
L.key('tab',0)
