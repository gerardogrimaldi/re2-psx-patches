# items and locked doors each room places, first (0) or second (1) scenario:  python scen.py DISC [all]
import sys,struct; sys.path.insert(0,'fastdoors')
from disc import Track; from pathlib import Path; import scd
DISC=int(sys.argv[1]); PL={1:'0',2:'1'}[DISC]
t=Track(sorted(Path('dumped roms/Resident Evil 2 (USA)').rglob('*Disc %d*Track 1*.bin'%DISC))[0])
def room(d,scen):
    off=struct.unpack_from('<23I',d,8); items=set(); doors=set()
    def run(blk,i,depth):
        s=scd.subs(d,off[blk])
        if i>=len(s): return
        end=off[17] if blk==16 else len(d); p=s[i]; lim=min([x for x in s if x>p]+[end]); skip=[]
        while p<lim:
            jump=[b for a,b in skip if a<=p<b]
            if jump: p=max(jump); continue
            op=d[p]
            if op>=len(scd.LEN): return
            if op==6:
                L=struct.unpack_from('<H',d,p+2)[0]; a,b=p+4,p+4+L; q=a; want=None
                while q<b and d[q]==0x21:
                    if d[q+1]==1 and d[q+2]==1: want=d[q+3]
                    q+=4
                other=None
                if b-4>=a and d[b-4]==7: other=(b,b-4+struct.unpack_from('<H',d,b-2)[0])
                if want is not None:
                    if want!=scen: skip.append((a,b-4 if other else b))
                    elif other: skip.append((b-4,other[1]))
            if op==0x18 and depth<5 and off[17]: run(17,d[p+1],depth+1)
            if op in (0x3b,0x68):
                o=p+(14 if op==0x3b else 22); doors.add(('%X%02X'%(d[o+8]+1,d[o+9]),d[o+15],d[o+16]))
            if op in (0x4e,0x69):
                o=p+(14 if op==0x4e else 22); iid,amt,flg=struct.unpack_from('<3H',d,o); items.add((iid,flg))
            p+=scd.LEN[op]
    for blk in (16,17):
        if off[blk]:
            for i in range(len(scd.subs(d,off[blk]))): run(blk,i,0) if blk==16 or i==0 else None
    return items,doors
rooms={f.split('ROOM')[1][:3]:t.file(f) for f in sorted(t.files) if f.endswith('.RDT') and f.startswith('PL%s/'%PL)}
# herbs, ammo, ink and the like are of no use to a route
DULL={0x14,0x15,0x16,0x1e,0x26,0x27,0x28,0x23}
A={k:room(d,0) for k,d in rooms.items()}; B={k:room(d,1) for k,d in rooms.items()}
fmt=lambda s:' '.join('%02X@%d'%x for x in sorted(s,key=lambda x:x[1]) if x[0] not in DULL)
if __name__=='__main__':
    for k in sorted(rooms):
        a,b=A[k][0],B[k][0]
        line=fmt(b)
        if line: print(k,'B:',line,'| only A: '+fmt(a-b) if fmt(a-b) else '')
    for name,S in (('A',A),('B',B)):
        print(name,'locks:',' '.join('%s>%s(%d,k%X)'%(k,to,l,key) for k in sorted(S) for to,l,key in sorted(S[k][1]) if key and key<0xfe))
