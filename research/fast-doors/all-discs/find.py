exec(open('map.py').read().rsplit("if __name__=='__main__':",1)[0].replace('Path(__file__).parent',"Path('.')"))
for a,sz in ((0x8008E73C,0x150),(0x800825AC,0x134)):
    i=(a-B)//4; m=sz//4; pat=S['SLUS-00592'][i:i+m]; T=S['SLPS-01223']
    s,p=max((sum(x==y for x,y in zip(pat,T[p:p+m]))/m,p) for p in range(0,CODE_END-m))
    b=B+4*p; u=uses(W['SLPS-01223']); inside=lambda v:b<=v<b+sz
    refs=[w for w in W['SLPS-01223'] if inside(w)]+[v for v in u if inside(v)]+[1 for q,w in enumerate(W['SLPS-01223'][:CODE_END]) if w>>26 in(2,3) and inside(0x80000000|(w&0x3ffffff)<<2) and not inside(B+4*q)]
    print(hex(a),'->',hex(b),round(s,2),'refs',len(refs))
