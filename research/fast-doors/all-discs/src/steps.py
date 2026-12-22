"""steps.py i/n : original disc: length of every door animation in steps, and when its own fade out begins"""
import sys,time,json; sys.path.insert(0,'.')
from survey import *
k,n=map(int,sys.argv[1].split('/')); PAIRS=sorted({(x['type'],x['anim']) for v in D.values() for x in v})[k::n]; base=door('103','200')[0]; out={}
for ty,an in PAIRS:
    for _ in range(6):
        L.tap('f1',after=.7); L.open(); here,c=rooms(L); ok=idle(L); L.detach()
        if here=='103' and ok: break
    q=bytearray(base); q[12]=ty; q[13]=an; r=go(L,bytes(q)); b=r[0]['count']
    run=[f for f in r if 0<f['doorf']<2000]
    if not run: print(ty,an,'nothing'); continue
    st=run[0]['count']-b; steps=max(f['doorf'] for f in run); fd=[f for f in run if f['doorf']>steps//2 and (f['fade']>>16)&0xffff and not (f['fade']>>31)]
    off=next((f['doorf'] for f in run if not f['dtask']>>8&0xff and f['doorf']>20),None)
    out[f'{ty},{an}']=dict(start=st,steps=steps,fade=fd[0]['doorf'] if fd else None,frames=run[-1]['count']-run[0]['count'],off=off); print(ty,an,out[f'{ty},{an}'],flush=True)
json.dump(out,open(f'steps_{k}.json','w'))
