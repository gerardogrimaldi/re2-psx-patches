import sys,collections; sys.path.insert(0,'.')
from doors import P
from pathlib import Path
a=sorted((P.parents[2]/'Resident Evil 2 (USA)').rglob('*(Disc 1)*(Track 1)*.bin'))[0]; b=sorted(P.glob('*Track 1*.bin'))[0]
S=2352; diff=[]
with open(a,'rb') as f,open(b,'rb') as g:
    i=0
    while True:
        x=f.read(S*4096); y=g.read(S*4096)
        assert len(x)==len(y)
        if not x: break
        if x!=y: diff+=[i+k for k in range(len(x)//S) if x[k*S:(k+1)*S]!=y[k*S:(k+1)*S]]
        i+=len(x)//S
runs=[]
for d in diff:
    if runs and d==runs[-1][1]+1: runs[-1][1]=d
    else: runs.append([d,d])
print(len(diff),'sectors differ:',runs)
