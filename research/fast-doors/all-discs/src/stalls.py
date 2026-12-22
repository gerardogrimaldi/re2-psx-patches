"""stalls.py n seed : random walk; per door: time, sectors, time lost in restarts of the reader"""
import sys,time,json,random; sys.path.insert(0,'.')
from auto import *
import rec
D=json.load(open('doors.json')); L=Lab(); n=int(sys.argv[1]); rnd=random.Random(int(sys.argv[2])); last=None; out=[]
L.tap('f1',after=1)
P=json.load(open('fast.json'))['code'] if 'poke' in sys.argv else []
L.open(); rec.install(L); [L.write(a,bytes.fromhex(h)) for a,h in P]; L.detach()
for k in range(n):
    L.open(); here,c=rooms(L); L.detach()
    ways=[x for v in ('0','1') for x in D.get(here+v,[]) if x['to']!='11C']; ways=[x for x in ways if x['to']!=last] or ways; x=rnd.choice(ways); last=here
    r=go(L,bytes.fromhex(x['rec'])); b=r[0]['count']; end=next((f['count']-b for f in r[8:] if not f['room']&0xff),None)
    if end is None: print(here,x['to'],'no end'); continue
    run=[f for f in r if f['count']-b<=end]; first=next((i for i,f in enumerate(run) if f['sst']==4),None)
    if first is None: continue
    got=next((i for i,f in enumerate(run) if i>first and f['sst']==1),first); lost=0; n4=0; p=run[got]
    last1=max((i for i,f in enumerate(run) if f['sst'] in (1,2,4)),default=got); why=[]
    for i in range(got+1,last1+1):
        f=run[i]
        if f['sst']!=1: lost+=1
        if f['sst']==4 and run[i-1]['sst']!=4: n4+=1; why.append(f['cd1c']&0xffff)
    sec=run[last1]['sprod']-run[got]['sbase']; o=dict(door=f"{here}>{x['to']}",frames=end,begin=got,sectors=sec,restarts=n4,lost=lost,tail=end-last1); out.append(o)
json.dump(out,open(f'stalls_{sys.argv[2]}.json','w')); s=lambda k:round(sum(o[k] for o in out)/len(out),1); print(len(out),{k:s(k) for k in ('frames','begin','sectors','restarts','lost','tail')})
