import sys,io,contextlib,json
exec(open('map.py').read().rsplit("if __name__=='__main__':",1)[0].replace('Path(__file__).parent',"Path('.')"))
SZ=dict(A=0x6FC,E=0x2EC,G=0x150,H=0x134,F=0x290,APPLY=0x124,TABLE=0x6BC)
for n in sys.argv[1:]:
    A=json.load(open(f'd{n[-5:]}/w/profile.json'))['addr']
    # does anything in the program itself refer into the space? (calls, jumps, constants, stored pointers)
    T=W[n]; u=uses(T)
    for k,sz in SZ.items():
        a=CODE[k]; b=A[hex(a)]
        if b is None: print(n,k,"not found"); continue
        i,j=(a-B)//4,(b-B)//4
        same=sum(x==y for x,y in zip(S[NAMES[0]][i:i+sz//4],S[n][j:j+sz//4]))/(sz//4)
        inside=lambda v:b<=v<b+sz
        refs=[hex(B+4*p) for p,w in enumerate(T[:CODE_END]) if w>>26 in(2,3) and inside(0x80000000|(w&0x3ffffff)<<2) and not inside(B+4*p)]
        refs+=[hex(v) for v in u if inside(v)]+[hex(w) for w in T if inside(w)]
        print(n,k,hex(b),f'same as Leon {same:.2f}, program refers into it {len(refs)} {refs[:3]}')
if True:
    for n in sys.argv[1:]:
        for k in ('G','H'):
            a=CODE[k]; i=(a-B)//4; m=SZ[k]//4; pat=S[NAMES[0]][i:i+m]; T=S[n]
            best=sorted(((sum(x==y for x,y in zip(pat,T[p:p+m]))/m,p) for p in range(0,CODE_END-m)),reverse=True)[:3]
            print(n,k,[(hex(B+4*p),round(s,2)) for s,p in best])
