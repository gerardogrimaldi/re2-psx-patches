"""walk.py ROOM... : from the test point go door by door (shortest way) to each room; says where it stops"""
import sys,time,json,collections; sys.path.insert(0,'.')
from verify import *
D=json.load(open('doors.json')); G={k[:3]:[(x['to'],bytes.fromhex(x['rec'])) for x in v] for k,v in D.items()}
def path(a,b,avoid):
    prev={a:None}; q=collections.deque([a])
    while q:
        u=q.popleft()
        for v,r in G.get(u,()):
            if v not in prev and v!='11C' and (u,v) not in avoid: prev[v]=(u,r); q.append(v)
    if b not in prev: return None
    out=[]
    while b!=a: u,r=prev[b]; out.append((u,b,r)); b=u
    return out[::-1]
L=Lab(); P=patches(); L.key('tab',1); L.tap('f1',after=2); L.open()
for a,c in P: L.write(a,c)
here=rooms(L)[0]; L.detach(); avoid=set()
for target in sys.argv[1:]:
    while here!=target:
        p=path(here,target,avoid)
        if not p: print('no way from',here,'to',target); break
        u,v,r=p[0]; ok=run(L,r,20); now=rooms(L)[0]; L.detach(); time.sleep(.3)
        if ok and now==v: print(f'{u}>{v} ok'); here=now
        else:
            print(f'{u}>{v} STUCK, in {now}, finished {ok}'); avoid.add((u,v)); L.tap('f1',after=2); L.open()
            for a,c in P: L.write(a,c)
            here=rooms(L)[0]; L.detach()
            if len(avoid)>6: print('giving up'); L.key('tab',0); sys.exit()
L.key('tab',0); print(L.shot().split('screenshots')[1][1:])
