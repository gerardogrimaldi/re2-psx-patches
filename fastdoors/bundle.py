"""Contents of the combined file for every door: head + room + the enemies of scenario A, then of scenario B; rare groups once per room."""
import sys,json,pickle; sys.path.insert(0,'.')
from plan import *; from scd import groups; import scrun
PC=pickle.load(open('pieces.pickle','rb')); BANKS=[bytes.fromhex(x) for x in json.load(open('flags.json'))]
D=json.load(open('doors.json'))
def loads(es,slots):
    """files read for a list of placed enemies; slots = motions in memory {0:type,1:type}"""
    out=[]; last=None; used={0:0,1:0}; slots=dict(slots)
    for ty,_,_ in es:
        if motion(ty):
            m=0x10 if ty<0x20 else ty; hit=next((k for k in((1,0) if m==0x10 else (0,1)) if slots.get(k)==m),None)
            if hit is not None: used[hit]=1
            else:
                k=(1 if not used[1] else 0) if m==0x10 else (0 if not used[0] else 1)
                used[k]=1; slots[k]=m; out.append((f'em{m:02x}mot{1-k}',)+ems(4*(m-16)+1-k))
        if ty!=last: out+=[(f'em{ty:02x}tex',)+ems(4*(ty-16)+2),(f'em{ty:02x}mod',)+ems(4*(ty-16)+3)]; last=ty
    i=sounds([e[1] for e in es])
    if i is not None: out+=enemy_sound(i)
    return out,slots
def placed(s,r,src,cut,b):
    fl=scrun.Flags(BANKS); fl.set(1,6,b); fl.set(1,0,0)
    return scrun.run(rdt(s,r),fl,{24:s,25:r,26:cut,27:(src[0]+1)<<8|src[1]})
def door_bundle(src,rec):
    p=plan(src,rec); s,r=rec[8],rec[9]; i=next(k for k,x in enumerate(p) if x[0].startswith('rdt')); head=p[:i+1]; vw=[x for x in p if x[0].startswith('view')]
    sets=[]
    for b in (0,1):
        sl=loads(placed(*src,src,0,b),{1:0x10})[1]           # what the room we come from left in memory
        e=loads(placed(s,r,src,rec[10],b),sl)[0]
        if e not in sets: sets.append(e)
    return head,sets,vw
def extras(s,r,have):
    out=[]
    for g in groups(rdt(s,r)):
        l=loads(g,{1:0x10})[0]
        if any(x[1] not in have for x in l): out.append(l); have|={x[1] for x in l}
    return out
if __name__=='__main__':
    miss=set(); sec=lambda x:((x[2]+2047)//2048 if PC[x[1]][1] is None else (len(PC[x[1]][1])+2047)//2048) if x[1] in PC else (miss.add(x),(x[2]+2047)//2048)[1]
    tot=0; best=[]; rooms={}
    for k,v in D.items():
        for x in v:
            rec=bytes.fromhex(x['rec']); src=(int(k[0])-1,int(k[1:3],16)); h,sets,vw=door_bundle(src,rec)
            a=1+sum(map(sec,h)); n=[sum(map(sec,g)) for g in sets]; v_=sum(map(sec,vw)); tot+=a+sum(n)+v_*len(sets); best+= [a+m+v_ for m in n]
            rooms.setdefault((rec[8],rec[9]),set()).update(y[1] for g in sets for y in g)
    ex=0
    for (s,r),have in rooms.items(): ex+=sum(sec(x) for g in extras(s,r,set(have)) for x in g)
    print('door files',tot,'extras',ex,'total',tot+ex,'| one door reads on average',sum(best)/len(best),'sectors =',round(sum(best)/len(best)/150,2),'s, most',max(best),'| not packed yet',len(miss),[x[0] for x in miss][:20])
