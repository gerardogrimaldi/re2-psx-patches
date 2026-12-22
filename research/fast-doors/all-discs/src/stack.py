"""stack.py 'a>b,c>d..' ... : fill the unused part of the two task stacks, go through doors, tell how deep each stack was used"""
import sys,time,json,struct,random; sys.path.insert(0,'.')
from auto import *
D=json.load(open('doors.json')); L=Lab(); n=int(sys.argv[1]); rnd=random.Random(int(sys.argv[2])); PAT=b'\xa5\x5a\xc3\x3c'
AREAS={'door task (768)':(0x801fef00,0x801ff200,0x100),'main task (2048)':(0x801ff200,0x801ffa00,0x180),'scheduler':(0x801ffa00,0x80200000,0x140)}
def fill():
    for a,b,k in AREAS.values(): L.write(a,PAT*((b-a-k)//4))
def depth():
    out={}
    for t,(a,b,k) in AREAS.items():
        d=L.read(a,b-a-k); i=next((i for i in range(0,len(d),4) if d[i:i+4]!=PAT),len(d)); out[t]=b-a-i
    return out
L.tap('f1',after=1); L.open(); print('start',rooms(L)); fill(); L.detach(); worst={}; last=None; t0=time.time(); k=0
while k<n and time.time()-t0<80:
    L.open(); here,c=rooms(L); st=L.u32(0x800c7ce4); L.detach()
    if not st&0x40000000 or here=='100' or st&0x2000: L.tap('f1',after=1); L.open(); fill(); L.detach(); last=None; continue
    ways=[x for v in ('0','1') for x in D.get(here+v,[]) if x['to']!='11C']; ways=[x for x in ways if x['to']!=last] or ways; x=rnd.choice(ways); last=here; k+=1
    go(L,bytes.fromhex(x['rec'])); L.open(); d=depth(); now=rooms(L)[0]; fill(); L.detach()
    for t,v in d.items():
        if v>worst.get(t,(0,))[0]: worst[t]=(v,f"{here}>{x['to']} type {x['type']}",now)
print(k,'doors'); [print('  deepest',t,v) for t,v in worst.items()]
