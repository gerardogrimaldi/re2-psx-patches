"""pair the functions of SLUS-00421 with those of every other program, then read code and data addresses off the pairs"""
import sys,json,collections,difflib,bisect; from pathlib import Path
exec(open(Path(__file__).parent/'map.py').read().split("if __name__=='__main__':")[0].replace('Path(__file__).parent','Path(sys.argv[0]).parent'))
def starts(w):
    s={0x800}                                     # word index
    code_lo=(0x80012640-B)//4; s={code_lo}
    for i in range(code_lo,CODE_END):
        if w[i]>>26==3:
            t=((w[i]&0x3ffffff)<<2|0x80000000)
            if B+4*code_lo<=t<B+4*CODE_END: s.add((t-B)//4)
        if w[i]==0x03e00008:
            j=i+2
            while j<CODE_END and w[j]==0: j+=1
            s.add(j)
    return sorted(s)
def pair(n):
    T=W[n]; a=starts(R); b=starts(T)
    fa={p:q for p,q in zip(a,a[1:]+[CODE_END])}; fb={p:q for p,q in zip(b,b[1:]+[CODE_END])}
    key=lambda S_,p,q: tuple(S_[p:q])
    ka=collections.defaultdict(list); kb=collections.defaultdict(list)
    for p,q in fa.items(): ka[key(S[NAMES[0]],p,q)].append(p)
    for p,q in fb.items(): kb[key(S[n],p,q)].append(p)
    funcs={ka[k][0]:kb[k][0] for k in ka if len(ka[k])==1 and len(kb.get(k,()))==1 and len(k)>=6}
    ins={}; dv=collections.defaultdict(collections.Counter)
    def align(p,q):
        x=S[NAMES[0]][p:fa[p]]; y=S[n][q:fb[q]]
        m=difflib.SequenceMatcher(None,x,y,autojunk=False)
        out={}
        for tag,i1,i2,j1,j2 in m.get_opcodes():
            if tag=='equal' or (tag=='replace' and i2-i1==j2-j1):
                for k in range(i2-i1): out[p+i1+k]=q+j1+k
        return out,m.ratio()
    for _ in range(12):
        votes=collections.defaultdict(collections.Counter); dv.clear(); ins={}
        for p,q in funcs.items():
            m,_=align(p,q); ins.update(m)
            hi={}
            for i in sorted(m):
                x,y=R[i],T[m[i]]
                if x>>26 in(2,3) and y>>26==x>>26:
                    u=((x&0x3ffffff)<<2|0x80000000); v=((y&0x3ffffff)<<2|0x80000000); i1=(u-B)//4; j1=(v-B)//4
                    if i1 in fa and j1 in fb: votes[i1][j1]+=1
                if x>>26==15: hi[x>>16&31]=((x&0xffff)<<16,(y&0xffff)<<16); continue
                r=x>>21&31; op=x>>26
                if r in hi and op in(9,13,32,33,35,36,37,40,41,43) and y>>26==op:
                    f=(lambda w,h:(h|(w&0xffff)) if op==13 else (h+lo16(w&0xffff))&0xffffffff)
                    dv[f(x,hi[r][0])][f(y,hi[r][1])]+=1
                    if op in(9,13,35) and x>>16&31==r: del hi[r]
        # fill the gaps: neighbours of matched functions in the same order
        new=dict(funcs)
        for p,c in votes.items():
            q,k=c.most_common(1)[0]
            if k>=sum(c.values())*.7: new[p]=q
        ai=a; done=sorted(new)
        taken=set(new.values())
        for idx,p in enumerate(ai):
            if p in new: continue
            for d,base in ((1,idx-1),(-1,idx+1)):
                if 0<=base<len(ai) and ai[base] in new:
                    qi=bisect.bisect_left(b,new[ai[base]])+d
                    if 0<=qi<len(b) and b[qi] not in taken and align(p,b[qi])[1]>=.85: new[p]=b[qi]; taken.add(b[qi]); break
        if new==funcs: break
        funcs=new
    return funcs,ins,dv,fa,fb,align
def mapping(n):
    funcs,ins,dv,fa,fb,align=pair(n); fs=sorted(fa)
    def code(a):
        i=(a-B)//4; p=fs[bisect.bisect_right(fs,i)-1]
        if p in funcs:
            m,r=align(p,funcs[p])
            if i in m: return B+4*m[i],round(r,2)
        return None,0
    def data(a):
        for d in sorted(range(-64,65),key=abs):
            c=dv.get(a+d)
            if c:
                v,k=c.most_common(1)[0]; return v-d,(k,sum(c.values()),d)
        return None,None
    return code,data,len(funcs),len(fa)
if __name__=='__main__':
    res={}
    for n in NAMES[1:]:
        code,data,nf,na=mapping(n); r=res[n]={}; weak=[]
        for k,a in CODE.items():
            v,q=code(a); r[k]=v
            if q<.95: weak.append(f'{k} {v and hex(v)} {q}')
        for k,a in DATA.items():
            v,q=data(a); r[k]=v
            if v is None or q[0]<q[1]*.7 or abs(q[2])>16: weak.append(f'{k} {v and hex(v)} {q}')
        print(n,f'functions paired {nf}/{na}; unsure {len(weak)}:','; '.join(weak))
    json.dump(res,open(Path(sys.argv[0]).parent/'map.json','w'))
