"""Walk the room scripts and list the enemies in the order they are placed."""
import struct
LEN=[1,2,1,4,4,2,4,4,2,4,3,1,1,6,2,4, 2,4,2,4,6,2,2,6,2,2,2,6,1,4,1,1,
     1,4,4,6,4,3,6,4,1,2,1,6,20,38,3,4, 1,1,8,8,4,3,12,4,3,8,16,32,2,3,6,4,
     8,10,1,4,22,5,10,2,16,8,2,3,5,22,22,4, 4,6,6,6,22,6,4,8,4,4,2,2,3,2,2,2,
     14,4,2,1,16,2,1,28,40,30,6,4,1,4,6,2, 1,1,16,8,4,22,3,4,6,1,16,16,6,6,6,6,
     2,3,3,1,2,6,1,1,3,1,6,6,8,24,24]
def subs(d,o):
    n=struct.unpack_from('<H',d,o)[0]//2
    return [o+struct.unpack_from('<H',d,o+2*i)[0] for i in range(n)]
def walk(d,o,i,end,depth=0,stop=()):
    """yields (address, opcode) of a sub, following gosub"""
    s=subs(d,o)
    if i>=len(s): yield o,-1; return
    p=s[i]; lim=min([x for x in s if x>p]+[end])
    while p<lim:
        op=d[p]
        if op>=len(LEN): yield p,-1; return
        yield p,op
        if op==0x18 and depth<4: yield from walk(d,o,d[p+1],end,depth+1)
        p+=LEN[op]
def enemies(d):
    off=struct.unpack_from('<23I',d,8); out=[]; bad=0
    for k,i in ((16,0),(17,0)):
        if not off[k]: continue
        end=off[17] if k==16 else len(d)
        for p,op in walk(d,off[k],i,end):
            if op==-1: bad+=1; continue
            if op==0x44 and 0x10<=d[p+3]<0x5b and d[p+1]==0 and d[p+2]<34 or op==0x44 and d[p+2]==255: out.append((k,p,d[p+2],d[p+3],d[p+7],d[p+8],d[p+9]))
    return out,bad
def groups(d):
    """enemies of each script block: one block is normally one complete set"""
    off=struct.unpack_from('<23I',d,8); out=[]
    for k,i in ((16,0),(17,0)):
        if not off[k]: continue
        end=off[17] if k==16 else len(d); cur=None; last=None
        for p,op in walk(d,off[k],i,end):
            if op==-1: cur=None; continue
            if op==0x44 and d[p+1]==0 and 0x10<=d[p+3]<0x5b:
                if cur is None: cur=[]; out.append(cur)
                cur.append((d[p+3],d[p+7],d[p+9]))
            elif op in(1,6,7,8,0x13,0x14,0x15,0x16,0x18,0x19): cur=None
    res=[]
    for g in out:
        if g not in res: res.append(g)
    return res
if __name__=='__main__':
    import json; from doors import P; from disc import Track
    t=Track(sorted(P.glob('*.bin'))[0]); tot=0
    for n in sorted(x for x in t.files if x.endswith('.RDT')):
        d=t.file(n); e,b=enemies(d); tot+=len(e)
        # raw search as a cross check
        off=struct.unpack_from('<23I',d,8); raw=sum(1 for i in range(off[16],off[17] or len(d)) if d[i]==0x44 and d[i+1]==0 and 0x10<=d[i+3]<0x60 and d[i+2]<34)
        print(n[-11:-4],len(e),raw,'BAD' if b else '',' '.join(f'{x[3]:02x}{"!" if x[0]==17 else ""}{"f" if x[6]!=255 else ""}/{x[4]}' for x in e),end=' | ')
