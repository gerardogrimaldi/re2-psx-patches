"""verify.py out.json i/n [@opts] : every n-th door starting with i; the game itself sums up every file it got, compare with the disc"""
import sys,time,json,struct; sys.path.insert(0,'.')
from itertools import accumulate
from pathlib import Path
from auto import *
import rec
from conf import T,M,C
from asm import assemble
from disc import Track
D=json.load(open('doors.json')); CODE=0x80608000; LOG=0x80700000
FAST=Track(next(Path('../menu').glob('*Track 1*.bin')))
FF=sorted((l,l+c,n.split('/')[-1]) for n,(l,c) in json.load(open('files_fast.json')).items())
def name(l):
    for a,b,n in FF:
        if a<=l<b: return f'{n}+{l-a}'
    return f'?{l}'
MASK32=0xffffffff; sums={}
def total(lba,size):
    if (lba,size) not in sums:
        d=FAST.read(lba,size); w=struct.unpack(f'<{size//4}I',d[:size&~3])+tuple(d[size&~3:]); sums[lba,size]=sum(accumulate(w))&MASK32
    return sums[lba,size]
TEXT='''
log_done:
    la t0,LOG
    lw t1,0(t0)
    lw t3,0x14(s3)
    sll t2,t1,4
    addu t2,t2,t0
    lw t4,8(s3)
    sw t3,16(t2)
    sw s1,20(t2)
    sw t4,28(t2)
    addiu t1,t1,1
    sw t1,0(t0)
    srl t5,t4,2
    move a1,zero
    move v1,zero
    move t6,s1
    andi t7,s1,3
    bnez t7,ld_bad
    nop
ld_word:
    beqz t5,ld_tail
    andi t5,t4,3
    srl t5,t4,2
ld_loop:
    lw t7,0(t6)
    addiu t6,t6,4
    addu a1,a1,t7
    addiu t5,t5,-1
    bnez t5,ld_loop
    addu v1,v1,a1
    andi t5,t4,3
ld_tail:
    beqz t5,ld_end
    nop
ld_byte:
    lbu t7,0(t6)
    addiu t6,t6,1
    addu a1,a1,t7
    addiu t5,t5,-1
    bnez t5,ld_byte
    addu v1,v1,a1
ld_end:
    sw v1,24(t2)
    j file_done
    nop
ld_bad:
    b ld_end
    li v1,0xbad
log_part:                       # a0 data, a1 bytes
    la t0,LOG
    lw t1,4(t0)
    lw t2,8(t0)
    move t3,a0
    srl t4,a1,2
lp_loop:
    lw t5,0(t3)
    addiu t3,t3,4
    addu t1,t1,t5
    addiu t4,t4,-1
    bnez t4,lp_loop
    addu t2,t2,t1
    sw t1,4(t0)
    j SpuPart
    sw t2,8(t0)
log_vab:
    la t0,LOG
    lw t1,0(t0)
    la t9,CD
    sll t2,t1,4
    addu t2,t2,t0
    lw t3,0x14(t9)
    lw t4,8(t9)
    lw t5,8(t0)
    sw t3,16(t2)
    sw t4,28(t2)
    sw t5,24(t2)
    li t6,1
    sw t6,20(t2)
    addiu t1,t1,1
    sw t1,0(t0)
    sw zero,4(t0)
    j file_done
    sw zero,8(t0)
log_none:
    la t0,LOG
    lw t1,0(t0)
    la t9,CD
    sll t2,t1,4
    addu t2,t2,t0
    lw t3,0x14(t9)
    lw t4,8(t9)
    sw t3,16(t2)
    sw t4,28(t2)
    sw zero,20(t2)
    addiu t1,t1,1
    j stream_stop
    sw t1,0(t0)
'''
def patches():
    f=json.load(open('fast.json')); s=f['sym']; code,k=assemble(TEXT,CODE,dict(s,LOG=LOG)); out=[(CODE,code)]; J=lambda a:0x0c000000|(a>>2&0x3ffffff)
    for a,h in f['code']:
        b=bytearray.fromhex(h); w=struct.unpack(f'<{len(b)//4}I',b[:len(b)//4*4])
        if 0x80010000<=a<0x80091000 and a!=M(0x80047EE0):
            for i,x in enumerate(w):
                at=a+4*i; new=None
                if x==J(s['file_done']): new=k['log_done'] if s['read_hook']<=at<s['read_hook']+400 else k['log_vab']
                if x==J(s['SpuPart']): new=k['log_part']
                if x==J(s['stream_stop']) and (s['read_hook']<=at<s['stream_end'] or s['vab_hook']<=at<s['vab_hook']+400): new=k['log_none']
                if new: struct.pack_into('<I',b,4*i,J(new))
        out.append((a,bytes(b)))
    return out
def over(L): return not L.u32(T(0x800c7ce4))&0x02000000 and L.read(T(0x800d7330),1)[0]==0
def run(L,r,limit=9):
    """through one door; -> frames, finished"""
    L.open(); L.write(LOG,bytes(16)); c0=L.u32(T(0x800a5110)); rec.install(L); rec.arm(L,1100); trigger(L,r); L.detach(); t=time.time()
    while True:
        time.sleep(.12); L.open(); ok=over(L); c=L.u32(T(0x800a5110))
        if ok or time.time()-t>limit: return ok
        L.detach()
if __name__=='__main__':
    out,part=sys.argv[1:3]; i,n=map(int,part.split('/')); L=Lab(); P=patches(); res=[]
    doors=[(k[:3],x) for k,v in D.items() for x in v]; seen=set(); todo=[]
    for src,x in doors:
        q=bytes.fromhex(x['rec']); key=(src,q[8],q[9],q[10],q[12])
        if key not in seen: seen.add(key); todo.append((src,x))
    only=sys.argv[3:]; todo=[d for j,d in enumerate(todo) if (f"{d[0]}>{d[1]['to']}" in only if only else j%n==i)]
    L.key('tab',1); t0=time.time(); stop=float(__import__('os').environ.get('STOP','85'))
    HOME=None
    try:
        for src,x in todo:
            if time.time()-t0>stop: print('out of time, left',len(todo)-len(res)); break
            q=bytes.fromhex(x['rec'])
            for _ in range(6):
                L.tap('f1',after=.35); L.open(); here,c=rooms(L); ok=idle(L)
                if HOME is None and ok: HOME=here
                if here==HOME and ok: break
                L.detach()
            for a,b in P: L.write(a,b)
            L.detach(); first=None if src==HOME else next((bytes.fromhex(y['rec']) for v in D.values() for y in v if y['to']==src),bytes(8)+bytes((int(src[0])-1,int(src[1:],16),0,0,13))+bytes(5))
            if first:
                ok=run(L,first); L.detach()
                L.open(); here=rooms(L)[0]; L.detach()
                if not ok or here!=src: res.append(dict(door=f"{src}>{x['to']}",rec=x['rec'],problem=f'cannot start in {src}: in {here}, over {ok}')); print(res[-1],flush=True); continue
                time.sleep(.05)
            ok=run(L,q); here,cut=rooms(L); m=L.u32(LOG); e=[struct.unpack('<4I',L.read(LOG+16+16*j,16)) for j in range(min(m,40))]; L.write(rec.HEAD+4,bytes(4)); fr=rec.fetch(L); c1=L.u32(T(0x800a5110)); L.detach()
            time.sleep(.3); L.open(); c2=L.u32(T(0x800a5110)); st=L.u32(T(0x800c7ce4)); L.detach()
            if not fr: res.append(dict(door=f"{src}>{x['to']}",rec=x['rec'],problem=f'nothing recorded, in {here}, over {ok}, alive {c2-c1}')); print(res[-1],flush=True); continue
            b=fr[0]['count']; end=next((f['count']-b for f in fr[8:] if not f['room']&0xff),None)
            bad=[(name(l),hex(d),hex(s),hex(total(l,z))) for l,d,s,z in e if d and s!=total(l,z)]; none=[(name(l),z) for l,d,s,z in e if not d]
            o=dict(door=f"{src}>{x['to']}",rec=x['rec'],type=x['type'],frames=end,files=len(e),bad=bad,normal=none,arrived=here,cut=cut,over=ok,alive=c2-c1,loads=[name(l) for l,d,s,z in e])
            res.append(o)
            if bad or here!=x['to'] or not ok or c2-c1<5: print('PROBLEM',{k:v for k,v in o.items() if k!='loads'},flush=True)
    finally: L.key('tab',0); json.dump(res,open(out,'w'))
    good=[r['frames'] for r in res if r.get('frames')]; print(part,len(res),'doors',f'{time.time()-t0:.0f}s','average',round(sum(good)/max(1,len(good))/59.83,2),'s')
