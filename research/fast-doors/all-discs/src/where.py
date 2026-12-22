"""where.py : what is the game doing right now (three looks)"""
import sys,struct,time,json; sys.path.insert(0,'.')
from lab import Lab
S=json.load(open('fast.json'))['sym']; T=sorted((v,k) for k,v in S.items() if 0x80010000<=v<0x80200000 and k[0].islower())
def nm(a):
    c=[(v,k) for v,k in T if v<=a]; return f'{c[-1][1]}+{a-c[-1][0]:x}' if c and a-c[-1][0]<0x400 else ''
N='zero at v0 v1 a0 a1 a2 a3 t0 t1 t2 t3 t4 t5 t6 t7 s0 s1 s2 s3 s4 s5 s6 s7 t8 t9 k0 k1 gp sp fp ra sr lo hi bad cause pc'.split()
def look(L,stack=True):
    g=L.ask('g'); w=[struct.unpack('<I',bytes.fromhex(g[i:i+8]))[0] if 'x' not in g[i:i+8] else 0 for i in range(0,38*8,8)]; r=dict(zip(N,w))
    print('pc',hex(r['pc']),nm(r['pc']),'ra',hex(r['ra']),nm(r['ra']),'sp',hex(r['sp']),'sr',hex(r['sr']),'v0',hex(r['v0']),'v1',hex(r['v1']),'a0',hex(r['a0']),'a1',hex(r['a1']),'frames',L.u32(0x800a5110))
    if stack: print('  stack',[hex(v)+' '+nm(v) for v in struct.unpack('<96I',L.read(r['sp']&~3,384)) if 0x80010000<=v<0x800a0000])
    return r
if __name__=='__main__':
    L=Lab()
    for k in range(3): L.open(); look(L,k==2); L.detach(); time.sleep(.1)
