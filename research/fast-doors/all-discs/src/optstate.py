"""where the Option screen's highlight is, what is switched and which set of instructions is in memory"""
import sys,struct,io,contextlib; sys.path.insert(0,'.')
import fastcode
with contextlib.redirect_stdout(io.StringIO()): P,sym=fastcode.build()
T=sym['APPLY_TABLE']; S=0x800E0AB0
def state(L):
    L.open(); cur=L.read(0x801c2aa8,1)[0]; f=L.read(S+0x5f0,16); tab=L.read(T,18*12); words=[struct.unpack_from('<3I',tab,12*i) for i in range(18)]
    now=[L.u32(a) for a,_,_ in words]; L.detach()
    code='quick' if all(n==q for n,(a,q,o) in zip(now,words)) else 'game' if all(n==o for n,(a,q,o) in zip(now,words)) else 'MIXED'
    return f'cursor {cur} our row {f[1]} clock {"off" if f[0] else "on"} doors {"off" if f[8] else "on"} code {code}'
