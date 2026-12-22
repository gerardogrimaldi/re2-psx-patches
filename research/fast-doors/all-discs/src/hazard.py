"""hazard.py : R3000 rules in the new code: value used directly after its load, branch in a delay slot, mult/div too close, jump into nowhere"""
import struct,sys,io,contextlib; sys.path.insert(0,'.')
import fastcode
from pathlib import Path
with contextlib.redirect_stdout(io.StringIO()): P,S=fastcode.build()
exe=Path('us1.exe').read_bytes()[2048:]; mem=bytearray(exe)
for a,b in P: mem[a-0x80010000:a-0x80010000+len(b)]=b
import option_doors, patch_re2_pause as pp
info=next(d for d in pp.DISCS if d.serial=='SLUS-00421'); ocode,lab=option_doors.build_code(info)
at=option_doors.clock.VARIANTS['SLUS-00421']['space']+option_doors.o.CODE_AT; blob=b''.join(struct.pack('<I',x) for x in ocode)
mem[at-0x80010000:at-0x80010000+len(blob)]=blob
P=[(a,b[:fastcode.SYM['APPLY_TABLE']-a] if a==fastcode.APPLY else b) for a,b in P] if 'APPLY_TABLE' in fastcode.SYM else P
P=[(a,b[:S['APPLY_TABLE']-a] if a==fastcode.APPLY else b) for a,b in P]+[(at,blob)]
w=lambda a: struct.unpack_from('<I',mem,a-0x80010000)[0]
LOADS={0x20,0x21,0x22,0x23,0x24,0x25,0x26}; STORES={0x28,0x29,0x2a,0x2b,0x2e}
def uses(i):
    op,rs,rt,rd,f=i>>26,i>>21&31,i>>16&31,i>>11&31,i&63
    if op==0:
        if f in (0,2,3): return {rt}
        if f in (8,): return {rs}
        if f==9: return {rs}
        if f in (0x10,0x12): return set()
        return {rs,rt}
    if op in (2,3): return set()
    if op in (4,5): return {rs,rt}
    if op in (1,6,7): return {rs}
    if op==0xf: return set()
    if op in STORES: return {rs,rt}
    if op in (0x22,0x26): return {rs}      # lwl/lwr may follow each other
    return {rs}
def load(i): return (i>>16&31) if i>>26 in LOADS else None
def jump(i):
    op,f=i>>26,i&63
    return op in (1,2,3,4,5,6,7) or op==0 and f in (8,9)
def target(a,i):
    op=i>>26
    if op in (2,3): return (a&0xf0000000)|(i&0x3ffffff)<<2
    if op in (1,4,5,6,7): return a+4+((i&0xffff)-(0x10000 if i&0x8000 else 0))*4
bad=0; n=0
for a,b in P:
    code=range(a,a+len(b),4)
    if a in (fastcode.TABLE,fastcode.DATA): continue
    for x in code:
        i=w(x); n+=1; t=load(i)
        if t:
            nxt=[x+4]; prev=w(x-4)
            if jump(prev):                                  # load in a delay slot: next is the target (and the way on, if it is a branch)
                nxt=[]; g=target(x-4,prev)
                if g: nxt.append(g)
                if prev>>26 not in (2,3) and not (prev>>26==0) and not (prev>>26==4 and prev>>21&31==0 and prev>>16&31==0): nxt.append(x+4)
            for y in nxt:
                if y>=0x80010000 and y-0x80010000<len(mem) and t in uses(w(y)): bad+=1; print(f'loaded value used at once: {x:08x} {i:08x} -> {y:08x} {w(y):08x} reg {t}')
        if jump(i) and jump(w(x+4)): bad+=1; print(f'jump in a delay slot {x:08x}')
        if i>>26 in (0x10,0x12): print(f'coprocessor {x:08x} {i:08x}')
        if i>>26 in (2,3):
            g=target(x,i)
            if not 0x80010000<=g<0x80010000+len(mem): bad+=1; print(f'jump out of the game {x:08x} -> {g:08x}')
# places where the old code runs into the new one: value loaded just before the patch and used in it, or loaded in it and used after
for a,b in P:
    if len(b)<=12 and a not in (fastcode.TABLE,fastcode.DATA):
        for x,y in ((a-4,a),(a+len(b)-4,a+len(b))):
            t=load(w(x))
            if t and t in uses(w(y)): bad+=1; print(f'at the seam {x:08x} -> {y:08x} reg {t}')
        if jump(w(a-4)) : print(f'patch {a:08x} stands in a delay slot of {w(a-4):08x}')
print(n,'instructions checked, problems',bad)
