"""profile.py SERIAL : every address and number the door code needs on that disc -> <SERIAL>/w/profile.json"""
import sys,json,struct; from pathlib import Path
H=Path(sys.argv[0]).resolve().parent
exec(open(H/'map2.py').read().rsplit("if __name__=='__main__':",1)[0])
n=sys.argv[1]; out=dict(serial=n,addr={},num={},doubt=[])
if n==NAMES[0]:
    code=lambda a:(a,1); data=lambda a:(a,(1,1,0)); T=R
else:
    code,data,*_=mapping(n); T=W[n]
for k,a in CODE.items():
    v,q=code(a)
    if k=='FlushCache':                      # a BIOS stub: li t2,0xa0 ; jr t2 ; li t1,0x44
        v=next(B+4*i for i in range(len(T)-3) if T[i:i+3]==(0x240a00a0,0x01400008,0x24090044)); q=1
    out['addr'][hex(a)]=v
    if q<.95: out['doubt'].append(f'code {k} {v and hex(v)} {q}')
for k,a in DATA.items():
    v,q=data(a); out['addr'][hex(a)]=v
    if v is None or q[0]<q[1]*.7: out['doubt'].append(f'data {k} {v and hex(v)} {q}')
def number(name,ref,pred):
    c=collections.Counter()
    for i,w in enumerate(R[:CODE_END]):
        if pred(w):
            b,q=code(B+4*i)
            if b: c[T[(b-B)//4]&0xffff]+=1
    out['num'][name]=c.most_common(1)[0][0]
    if len(c)>1: out['doubt'].append(f'num {name} {dict(c)}')
addiu=lambda imm: lambda w: w>>26==9 and w&0xffff==imm and w>>21&31!=29
number('view',469,addiu(0x10000-469)); number('ems',0x1b1,addiu(0x1b1)); number('snd',0x143,addiu(0x143)); number('font',0xc1,addiu(0xc1))
OVERRIDE={'SLUS-00592':{0x8008C908:0x8008E73C,0x8008296C:0x800825AC},'SLPS-01223':{0x8008C908:0x8008EB44,0x8008296C:0x800829B4}}      # other unused functions (not the same ones as on Leon)
for a,b in OVERRIDE.get(n,{}).items(): out['addr'][hex(a)]=b
if n in ('SLUS-00748','SLUS-00756'):      # Dual Shock: read by hand from the program
    out['addr'].update({hex(0x80012C5C):0x80012FB8, hex(0x80012C64):0x80012FC0, hex(0x8008C908):0x8008DE34 if n=='SLUS-00748' else 0x8008DDEC, hex(0x8008296C):0x80086E5C if n=='SLUS-00748' else 0x80086E14})
    out['reader']=dict(frame=56,reg='s5',off=36); out['h_size']=612
    out['num']['snd']=353
if n in ('SLPS-01510','SLPS-01511'):      # Japanese Dual Shock: the sound reader saves another register first
    g,h={'SLPS-01510':(0x8008E064,0x8008708C),'SLPS-01511':(0x8008E108,0x80087130)}[n]
    out['addr'].update({hex(0x80012C5C):0x80012FC0, hex(0x80012C64):0x80012FC8, hex(0x80012F10):0x800132B8, hex(0x80012F18):0x800132C0, hex(0x8008C908):g, hex(0x8008296C):h})
    out['reader']=dict(frame=56,reg='s5',off=36); out['vab']=dict(reg='s4',off=32); out['h_size']=612
    out['num']['snd']=353
w=H/('d'+n[-5:])/'w'; w.mkdir(parents=True,exist_ok=True); json.dump(out,open(w/'profile.json','w'),indent=0)
(w/'us1.exe').write_bytes((H/n.replace('_','')).read_bytes())
print(n,out['num'],'doubt:',out['doubt'])
