# which rooms set event flag n (from the project folder):  DISC=1 python local/hint/tools/who.py 51 156
import sys,struct,os; sys.path.insert(0,'fastdoors')
from disc import Track; from pathlib import Path; import scd
D=int(os.environ.get('DISC','2')); PL={1:'0',2:'1'}[D]; G=int(os.environ.get('GROUP','4'))
t=Track(sorted(Path('dumped roms/Resident Evil 2 (USA)').rglob('*Disc %d*Track 1*.bin'%D))[0])
want={int(x):[] for x in sys.argv[1:]}
for n in sorted(t.files):
    if not (n.startswith('PL%s/RDT/ROOM'%PL) and n.endswith('.RDT')): continue
    d=t.file(n); off=struct.unpack_from('<23I',d,8)
    for blk in (16,17):
        if not off[blk]: continue
        end=off[17] if blk==16 else len(d); s=scd.subs(d,off[blk])
        for i,p in enumerate(s):
            lim=min([x for x in s if x>p]+[end])
            while p<lim and d[p]<len(scd.LEN):
                if d[p]==0x22 and d[p+1]==G and d[p+2] in want and d[p+3]==1: want[d[p+2]].append(n.split('ROOM')[1][:3])
                p+=scd.LEN[d[p]]
for k,v in want.items(): print(k,sorted(set(v)))
