"""Find functions in the exe that nothing refers to (jal/j/branch, lui+lo pairs, data words), also not from the overlays."""
import struct, glob, sys
sys.path.insert(0,'.')
raw=open('us1.exe','rb').read()[2048:]; B=0x80010000; N=len(raw)//4; W=struct.unpack(f'<{N}I',raw[:N*4])
TEXT_END=0x80091000
ov=[]
for f in glob.glob('*.BIN'):
    d=open(f,'rb').read(); ov.append((f,struct.unpack(f'<{len(d)//4}I',d[:len(d)//4*4])))
targets=set(); hi={}
def scan(words,base):
    regs={}
    for i,w in enumerate(words):
        op=w>>26; pc=base+4*i
        if op in(2,3): targets.add(0x80000000|((w&0x3ffffff)<<2))
        if op in(1,4,5,6,7):
            off=(w&0xffff); off=off-65536 if off&0x8000 else off
            if base==B: targets_b.add((pc,pc+4+4*off))
        rs,rt=(w>>21)&31,(w>>16)&31; imm=w&0xffff; s=imm-65536 if imm&0x8000 else imm
        if op==15: regs[rt]=imm<<16
        elif op in(9,13) and rs in regs:
            v=(regs[rs]+s)&0xffffffff if op==9 else regs[rs]|imm
            targets.add(v)
        if 0x80010000<=w<0x80100000 and not w&3: targets.add(w)
targets_b=set()
scan(W,B)
for f,w in ov: scan(w,0x8011a000)
# function starts: after jr ra + delay slot
starts=[]; i=0
code_lo=(0x80012640-B)//4; code_hi=(0x80091100-B)//4
starts.append(code_lo)
for i in range(code_lo,code_hi):
    if W[i]==0x03e00008:
        j=i+2
        while j<code_hi and W[j]==0: j+=1
        starts.append(j)
starts=sorted(set(starts)); res=[]
for a,b in zip(starts,starts[1:]):
    s=B+4*a; e=B+4*b
    if any(s<=t<e for t in ()): pass
    res.append((s,e))
T=sorted(targets); import bisect
def ref(s,e): 
    k=bisect.bisect_left(T,s); return k<len(T) and T[k]<e
dead=[(s,e) for s,e in res if not ref(s,e)]
# branches from another function into it
bt={}
for p,t in targets_b:
    bt.setdefault(t,[]).append(p)
out=[]
for s,e in dead:
    if any(t>=s and t<e and any(not(s<=p<e) for p in ps) for t,ps in bt.items() if s<=t<e): continue
    out.append((s,e))
# merge neighbours
m=[]
for s,e in out:
    if m and m[-1][1]==s: m[-1][1]=e; m[-1][2]+=1
    else: m.append([s,e,1])
m.sort(key=lambda x:x[0]-x[1])
print('dead total',sum(e-s for s,e in out)); 
for s,e,n in m[:28]: print(f'{s:08x}-{e:08x} {e-s:5d} bytes, {n} functions')
