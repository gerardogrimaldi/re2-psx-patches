"""What every door loads, in order: (label, disc position, size). Leon disc 1."""
import json,struct,sys; sys.path.insert(0,'.')
from scd import enemies,groups; from disc import Track; from doors import P; from conf import C,M
N=C['num']
from functools import lru_cache
raw=open('us1.exe','rb').read(); at=lambda a:a-0x80010000+0x800
u8=lambda a:raw[at(a)]; u16=lambda a:struct.unpack_from('<H',raw,at(a))[0]; u32=lambda a:struct.unpack_from('<I',raw,at(a))[0]
t=Track(sorted(P.glob('*.bin'))[0]); F=json.load(open('files.json'))
def entry(i): a=M(0x800917d0)+8*i; return u16(a+4)|u8(a+6)<<16,u32(a)          # lba,size
init=t.file('COMMON/DATA/INIT_TBL.DAT'); BGM=[init[0x22c:0x22c+0x120],init[0x918:0x918+0x120]]
rows=raw[at(M(0x800a04fc)):][:8]
def bgm(tab,s,r): i=2*(rows[s]+r); return BGM[tab][i],BGM[tab][i+1]
def rdt_index(s,r): return u16(u32(M(0x8009f6c8)+4*s)+2*r)
@lru_cache(None)
def rdt(s,r): l,n=entry(rdt_index(s,r)); return t.read(l,n)
STG={}
def views(s):
    if s not in STG:
        d=open(f'STAGE{s+1}.BIN','rb').read(); w=struct.unpack(f'<{len(d)//4}I',d[:len(d)//4*4]); lo=lambda x:((x&0xffff)^0x8000)-0x8000
        # the overlay stores the addresses of its two camera tables one after the other: lui, addiu, lui at, sw (twice)
        i=next(i for i in range(len(w)-8) if all(w[i+k]==0x3c028012 and w[i+k+1]>>16==0x2442 and w[i+k+2]>>16 in(0x3c01,) and w[i+k+3]>>16==0xac22 for k in(0,4)) and w[i+2]&0xffff!=0x8012)
        STG[s]=(d,0x80120000+lo(w[i+1])-0x8011a000,0x80120000+lo(w[i+5])-0x8011a000)
    return STG[s]
def view(s,r,cut):
    d,a,b=views(s); size=struct.unpack_from('<H',d,a+32*r+2*cut)[0]; l,_=entry(rdt_index(s,r)+N['view']-0x10000); return l+32*cut,size
def quad(px,pz,e):
    x,z=e[0:8:2],e[1:8:2]
    t4,t1=x[0],z[0]; t2=pz-t1; t3=x[1]-t4; a0=px-t4; a2=z[1]-t1; a3=x[3]-t4; t0=z[3]-t1
    if a2*a0<t3*t2 or a3*t2<t0*a0: return False
    v1=z[2]-t1; v0=x[2]-t4; t2-=v1; t3-=v0; a0-=v0; a2-=v1; a3-=v0; t0-=v1
    return not(t3*t2<a2*a0 or t0*a0<a3*t2)
def final_cut(s,r,rec):
    px,_,pz=struct.unpack('<3h',rec[:6]); cut,floor=rec[10],rec[11]; d=rdt(s,r); o=struct.unpack_from('<I',d,0x28)[0]
    while d[o+2]!=cut: o+=20
    o+=20
    while d[o+2]==cut:
        if d[o] and d[o+1] in(255,floor):
            if quad(px,pz,struct.unpack_from('<8h',d,o+4)): return d[o+3]
        o+=20
    return cut
def ems(i): l,_=entry(N['ems']); return l+u32(M(0x800935dc)+8*i),u32(M(0x800935dc)+4+8*i)
def motion(ty): return 0x10<=ty<0x40 and ty not in(0x32,0x35)
def sounds(pairs):
    s0=s1=0
    for v in pairs:
        if v==s0: continue
        if s0: s1=v
        else: s0=v
    if not s0: return None
    a=M(0x8009f8b8); i=0
    while u8(a)!=255:
        x,y=u8(a),u8(a+1)
        if x==s0 and (not s1 or s1==y) or y==s0 and (not s1 or s1==x): return i
        a+=2; i+=1
def enemy_sound(i):
    l,_=entry(N['snd']); a=M(0x8009ff7c)+16*i
    return [(f'snd{i}h',l+(u16(a+4)|u8(a+6)<<16),u32(a)),(f'snd{i}b',l+(u16(a+12)|u8(a+14)<<16),u32(a+8))]
def door_files(ty):
    l,_=entry(u16(M(0x80092c98)+2*ty)); a=M(0x80092d08)+12*ty
    return [(f'door{ty}m',l+u32(a+4),u16(a+2)),(f'door{ty}s',l,u16(a))]
def plan(src,rec,cuts=None):
    """src=(stage,room) starting at 0"""
    s,r=rec[8],rec[9]; ty=rec[12]; out=door_files(ty)
    if s!=src[0]: out.append((f'stage{s+1}',F[f'COMMON/BIN/STAGE{s+1}.BIN'][0],len(views(s)[0])))
    need=[set(),set()]
    for tab in (0,1):
        a,b=bgm(tab,*src),bgm(tab,s,r)
        if a[0]&63!=b[0]&63:
            if b[0]!=255: need[0].add(b[0]&63)
            if b[1]!=255: need[1].add(b[1]&63)
        elif a[1]&63!=b[1]&63 and b[1]!=255: need[1].add(b[1]&63)
    for k in (0,1):
        for i in sorted(need[k]): out.append((f'{"bgm" if not k else "sub"}{i}',)+entry(u16(M((0x800a05a4,0x800a0624)[k])+2*i)))
    if s!=src[0]: out.append((f'font{s+1}',)+entry(N['font']+s))
    out.append((f'rdt{s+1}{r:02X}',)+entry(rdt_index(s,r)))
    gs=groups(rdt(s,r)); cached={(0x10 if x[0]<0x20 else x[0]) for g in groups(rdt(*src)) for x in g}|{0x10}
    have=set()
    for g in gs:
        seen=[]; mots=[]; last=None; part=[]
        for x in g:
            ty=x[0]; m=0x10 if ty<0x20 else ty
            if motion(ty) and m not in cached and m not in mots: part.append((f'em{ty:02x}mot1',)+ems(4*(m-16)+1)); mots.append(m)
            if ty!=last and ty not in seen: part+=[(f'em{ty:02x}tex',)+ems(4*(ty-16)+2),(f'em{ty:02x}mod',)+ems(4*(ty-16)+3)]; seen.append(ty)
            last=ty
        i=sounds([x[1] for x in g])
        if i is not None: part+=enemy_sound(i)
        k=tuple(x[0] for x in part)
        if k not in have: have.add(k); out+=part
    c=final_cut(s,r,rec); out.append((f'view{c}',)+view(s,r,c))
    return out
if __name__=='__main__':
    base=json.load(open('base1.json')); D=json.load(open('doors.json'))
    for k,o in base.items():
        a,b=k.split('>'); x=next(x for v in '01' for x in D.get(a+v,[]) if x['to']==b); p=plan((int(a[0])-1,int(a[1:],16)),bytes.fromhex(x['rec']))
        got=[(f[2],(f[3]+2047)//2048) for f in o['files']]; plan_l=[(l,(n+2047)//2048,nm) for nm,l,n in p]
        print(k,'planned',' '.join(f'{nm}({n}){"" if any(l>=g and l<g+m for g,m in got) else "-"}' for l,n,nm in plan_l),'| MISSING',[g for g in got if not any(l<=g[0]<l+max(n,1) for l,n,_ in plan_l)])
