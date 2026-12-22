import sys,json; from pathlib import Path
exec(open(Path(sys.argv[0]).parent/'map2.py').read().rsplit("if __name__=='__main__':",1)[0])
want={}
for i,w in enumerate(R[:CODE_END]):
    op=w>>26; imm=w&0xffff; a=B+4*i
    if op==9 and w>>21&31!=29 and imm in(0x10000-469,0x1b1,0x143,0xc1) : want.setdefault(imm,[]).append(a)
    if op==9 and w>>21&31==0 and imm==0x277: want.setdefault(imm,[]).append(a)
    if op==15 and imm==0x8019: want.setdefault(imm,[]).append(a)
for n in ['SLUS-00592','SLPS-01222','SLPS-01223']:
    code,data,*_=mapping(n)
    for v,al in want.items():
        out=[]
        for a in al[:8]:
            b,q=code(a)
            if b: out.append(W[n][(b-B)//4]&0xffff)
        print(n,v if v<0x8000 else v-0x10000,[hex(a) for a in al[:4]],'->',[x if x<0x8000 else x-0x10000 for x in out])
