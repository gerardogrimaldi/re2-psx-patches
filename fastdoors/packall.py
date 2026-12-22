"""pack every piece once -> pieces.pickle {disc position: (size, packed bytes or None, gap)}"""
import sys,json,pickle; sys.path.insert(0,'.')
from concurrent.futures import ProcessPoolExecutor
from pack import pack,unpack
def job(a):
    k,d=a; c=pack(d); assert unpack(c,len(d))==d,k
    return k,len(d),c,0
if __name__=='__main__':
    import time; from plan import *
    D=json.load(open('doors.json')); need={}
    for k,v in D.items():
        for x in v:
            for nm,l,n in plan((int(k[0])-1,int(k[1:3],16)),bytes.fromhex(x['rec'])): need[l]=(nm,n)
    a=time.time(); jobs=[(l,t.read(l,n)) for l,(nm,n) in need.items()]; print(len(jobs),'pieces',sum(len(j[1]) for j in jobs)//1024,'KB')
    out={}; stat={}
    with ProcessPoolExecutor(12) as ex:
        for k,n,c,gap in ex.map(job,jobs,chunksize=4):
            A=(n+2047)//2048; B=(len(c)+2047)//2048; good=B<A and gap<=1020; out[k]=(n,c if good else None,gap); kind=need[k][0].rstrip('0123456789ABCDEFhb')[:3]; s=stat.setdefault(kind,[0,0,0]); s[0]+=A; s[1]+=B if good else A; s[2]=max(s[2],gap)
    pickle.dump(out,open('pieces.pickle','wb')); print(f'{time.time()-a:.1f}s',{k:(*v,round(v[1]/v[0],2)) for k,v in stat.items()})
    sec=lambda l,n:(n+2047)//2048 if out[l][1] is None else (len(out[l][1])+2047)//2048
    uniq={}; per=[]
    for k,v in D.items():
        for x in v:
            p=plan((int(k[0])-1,int(k[1:3],16)),bytes.fromhex(x['rec'])); n=1+sum(sec(l,s) for _,l,s in p); uniq[tuple(q[1] for q in p)]=n; per.append(n)
    print('bundles',len(uniq),'sectors',sum(uniq.values()),'average',sum(per)/len(per),'max',max(per))
