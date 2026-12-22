"""diag.py src>dst [orig] : one door, then what was loaded, last states and - after a crash - where"""
import sys,struct; sys.argv,A=[sys.argv[0],'x','0/1'],sys.argv[1:]
import verify
from verify import *
src,dst=A[0].split('>'); L=Lab(); P=patches() if 'orig' not in A else []
q=next(bytes.fromhex(x['rec']) for k,v in D.items() for x in v if k[:3]==src and x['to']==dst)
L.key('tab',1)
for _ in range(6):
    L.tap('f1',after=.5); L.open(); here,c=rooms(L); ok=idle(L)
    if here=='103' and ok: break
    L.detach()
for a,b in P: L.write(a,b)
L.detach(); ok=run(L,next(bytes.fromhex(y['rec']) for v in D.values() for y in v if y['to']==src)); print('at',rooms(L),ok,'idle',idle(L)); L.detach(); time.sleep(.05)
ok=run(L,q); print('after',rooms(L),'over',ok,hex(L.u32(0x800c7ce4)),hex(L.u32(0x800c7d04)),hex(L.u32(0x800c7d08)),'mode',L.u32(verify.FAST and json.load(open('fast.json'))['sym']['DATA']))
m=L.u32(LOG); e=[struct.unpack('<4I',L.read(LOG+16+16*j,16)) for j in range(min(m,45))]; print('files',m)
for l,d,s,z in e: print('  ',name(l),'NORMAL' if not d else hex(d),z,'ok' if d and s==total(l,z) else '' if not d else 'WRONG')
k=json.load(open('fast.json'))['sym']; w=struct.unpack('<12I',L.read(k['DATA'],48)); print('vars',dict(zip('mode on state prod cons wptr rptr base dirok cur loc task'.split(),map(hex,w))))
L.write(rec.HEAD+4,bytes(4)); fr=rec.fetch(L); print('frames',len(fr))
if fr:
    b=fr[0]['count']; p=None; k_=0
    for f in fr:
        n=(hex(f['state']),hex(f['cd0']),hex(f['room']&0xffff),hex(f['dtask']),f['smode'],f['son'],f['sst'],hex(f['bgmfade']),hex(f['stop']),hex(f['where']),name(f['want']&0xffffff))
        if n!=p and k_<45: print('  ',f['count']-b,*n); k_+=1
        p=n
L.detach(); time.sleep(.4); L.open(); c=L.u32(0x800a5110); L.detach(); time.sleep(.3); L.open(); c2=L.u32(0x800a5110); print('frame counter',c,c2)
pcb=L.u32(0x80000108); tcb=0x80000000|L.u32(0x80000000|pcb&0x1fffffff)&0x1fffffff; w=struct.unpack('<48I',L.read(tcb,192)); N='zero at v0 v1 a0 a1 a2 a3 t0 t1 t2 t3 t4 t5 t6 t7 s0 s1 s2 s3 s4 s5 s6 s7 t8 t9 k0 k1 gp sp fp ra'.split()
print({n:hex(v) for n,v in zip(N,w[2:34])}); print('epc hi lo sr cause',[hex(v) for v in w[34:39]]); epc=w[34]
if 0x80010000<=epc<0x80200000: print('code',L.read((epc-16)&~3,48).hex())
sp=w[2+29]; 
if 0x80000000<=sp<0x80200000: print('stack',[hex(v) for v in struct.unpack('<48I',L.read(sp&~3,192)) if 0x80010000<=v<0x80120000])
L.detach(); L.key('tab',0); print(L.shot())
