"""tour.py n [seed] : from the loaded save, walk through n real doors one after the other like a player (nothing poked but the trigger);
after each door compare the room with what belongs there: room number, music, vab state, frame counter alive, picture shown"""
import sys,time,json,struct,random; sys.path.insert(0,'.')
from auto import *
import rec
D=json.load(open('doors.json')); L=Lab(); n=int(sys.argv[1]); rnd=random.Random(int(sys.argv[2]) if len(sys.argv)>2 else 1)
L.open(); rec.install(L); L.detach(); hist=[]; last=None; bad=0
for k in range(n):
    L.open(); here,c=rooms(L); ok=idle(L); L.detach()
    ways=[x for v in ('0','1') for x in D.get(here+v,[]) if x['to']!='11C']
    ways=[x for x in ways if x['to']!=last] or ways
    if not ways: print('no door out of',here); break
    x=rnd.choice(ways); last=here; t=time.time()
    r=go(L,bytes.fromhex(x['rec'])); b=r[0]['count'] if r else 0
    end=next((f['count']-b for f in r[8:] if not f['room']&0xff),None) if r else None
    L.open(); now,c2=rooms(L); a1=L.u32(0x800a5110); L.detach(); time.sleep(.15); L.open(); a2=L.u32(0x800a5110); st=L.u32(0x800c7ce4); mus=L.read(0x800cf8cc,4).hex(); fl=L.u32(0x800c7d04); L.detach()
    good=now==x['to'] and a2>a1 and end is not None; bad+=not good; hist.append(end)
    print(f"{here}>{x['to']} type {x['type']}",'ok' if good else f'PROBLEM in {now} alive {a2-a1} state {st:x} flags {fl:x}',end and round(end/59.83,2),'music',mus,flush=True)
    if a2<=a1: break
v=[h for h in hist if h]; print(len(v),'doors, average',round(sum(v)/len(v)/59.83,2),'problems',bad); print(L.shot())
