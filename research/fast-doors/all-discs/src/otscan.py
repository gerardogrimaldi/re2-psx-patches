"""otscan.py room... : which addresses do the drawing lists of these rooms use (original disc)"""
import sys,time,json,struct; A=sys.argv[1:]; sys.argv=['x','y','0/1']; sys.path.insert(0,'.')
from verify import *
import os; L=Lab('lab',19174); L.key('tab',1)
def first(src): return next((bytes.fromhex(y['rec']) for v in D.values() for y in v if y['to']==src),None)
def nodes(m,a):
    out=[]; seen=set()
    while a not in seen and len(seen)<9000:
        seen.add(a); h=struct.unpack_from('<I',m,a&0x1ffffc)[0]
        if h>>24: out.append((a,h>>24))
        a=h&0xffffff
        if a&0x800000: return out,True
    return out,False
def ranges(o):
    r=[]
    for a,n in sorted(o):
        if r and a-r[-1][1]<4096: r[-1][1]=a+4+4*n; r[-1][2]+=1
        else: r.append([a,a+4+4*n,1])
    return [(hex(a),hex(b),n) for a,b,n in r]
try:
    for src in A:
        for _ in range(6):
            L.tap('f1',after=.5); L.open(); here,c=rooms(L); ok=idle(L)
            if here=='103' and ok: break
            L.detach()
        if src!='103': ok=run(L,first(src),14)
        L.detach(); time.sleep(.3); L.open(); m=L.read(0x80000000,0x200000); L.detach()
        print(src,'arrived',(m[0xCC948]+1,hex(m[0xCC94A])))
        for ot in (0xC5398,0xC6398):
            o,fine=nodes(m,ot); print('   list',hex(ot),len(o),'drawings','complete' if fine else 'BROKEN',ranges(o))
finally: L.key('tab',0)
