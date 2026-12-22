"""Unused functions of the exe, checked against every file on the disc that could hold code (all but films, voices and pictures)."""
import sys,io,contextlib,struct,time,json; sys.path.insert(0,'.')
from concurrent.futures import ProcessPoolExecutor
from conf import C
def scan(a):
    name,lba,size,lo,hi=a
    from plan import t
    d=t.read(lba,size); n=len(d)//4; w=struct.unpack(f'<{n}I',d[:n*4]); out=[]
    jl,jh=(lo&0xfffffff)>>2,(hi&0xfffffff)>>2
    for i,x in enumerate(w):
        o=x>>26
        if o==3 or o==2:
            if jl<=x&0x3ffffff<jh: out.append((name,i*4,'jal' if o==3 else 'j',0x80000000|(x&0x3ffffff)<<2))
        elif o==15 and not x&0x03e00000 and 0x8001<=x&0xffff<=0x8009:
            r=x>>16&31
            for k in range(1,10):
                if i+k>=n: break
                y=w[i+k]; q=y>>26
                if (y>>21&31)==r and q in(9,13,32,33,35,36,37,40,41,43):
                    s=y&0xffff; v=((x&0xffff)<<16)+(s-65536 if s&0x8000 and q!=13 else s)
                    if lo<=v<hi: out.append((name,i*4,'addr' if q in(9,13) else 'mem',v&~3)); 
                    if (y>>16&31)==r: break
        elif lo<=x<hi and not x&3: out.append((name,i*4,'word',x))
    return out
if __name__=='__main__':
    a=time.time()
    with contextlib.redirect_stdout(io.StringIO()): import dead
    F=json.load(open('files.json')); todo=[]
    for n,(l,s) in F.items():
        if n.endswith(('.STR','.XAS','.BSS','ZNULL.DAT',C['exe_name'])): continue
        for i in range(0,s,512): todo.append((n+f'@{i:X}',l+i,min(512,s-i)*2048,0x80012000,0x80091100))
    refs=[]
    with ProcessPoolExecutor(12) as e:
        for r in e.map(scan,todo,chunksize=2): refs+=r
    json.dump(refs,open('ovrefs.json','w')); print(len(refs),'references from other files',f'{time.time()-a:.1f}s')
    import collections; print(collections.Counter((r[0].split('@')[0].split('/')[-1].rstrip('0123456789ABCDEF'),r[2]) for r in refs).most_common(30))
    J={r[3] for r in refs if r[2] in('jal','j','word','addr')}; J=sorted(J); import bisect
    used=lambda s,e:(k:=bisect.bisect_left(J,s))<len(J) and J[k]<e
    print('of the unused functions, called from other files:',[(f'{s:08x}',e-s,[r[0]+'+%x'%r[1]+r[2] for r in refs if s<=r[3]<e][:2]) for s,e in dead.out if used(s,e)])
    good=[(s,e) for s,e in dead.out if not used(s,e)]; m=[]
    for s,e in good:
        if m and m[-1][1]==s: m[-1][1]=e; m[-1][2]+=1
        else: m.append([s,e,1])
    m.sort(key=lambda x:x[0]-x[1]); print('free total',sum(e-s for s,e in good)); json.dump(m,open('free.json','w'))
    for s,e,n in m[:34]: print(f'{s:08x}-{e:08x} {e-s:5d} bytes, {n} functions')
