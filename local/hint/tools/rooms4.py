import sys,struct,json; sys.path.insert(0,'fastdoors')
from disc import Track; from pathlib import Path; import scd
S=Path(sys.argv[1])
import os; DISC=int(os.environ.get('DISC','2')); PL={1:'0',2:'1'}[DISC]
t=Track(sorted(Path('dumped roms/Resident Evil 2 (USA)').rglob('*Disc %d*Track 1*.bin'%DISC))[0])
items={}; doors={}
data={n.split('ROOM')[1][:3]:t.file(n) for n in sorted(t.files) if n.endswith('.RDT') and n.startswith('PL%s/'%PL)}
for k,d in data.items():
    off=struct.unpack_from('<23I',d,8); found={}; dr={}
    for blk in (16,17):
        if not off[blk]: continue
        end=off[17] if blk==16 else len(d)
        for i in range(len(scd.subs(d,off[blk]))):
            for p,op in scd.walk(d,off[blk],i,end):
                if op in (0x4e,0x69):
                    o=p+(14 if op==0x4e else 22)
                    iid,amt,flg=struct.unpack_from('<3H',d,o)
                    found[(iid,flg)]=amt
                if op in (0x3b,0x68):
                    o=p+(14 if op==0x3b else 22); r=d[o:o+18]
                    dr['%X%02X'%(r[8]+1,r[9])]=(r[15],r[16])
    items[k]=sorted((i,f,a) for (i,f),a in found.items()); doors[k]=dr
json.dump({'items':items,'doors':doors},open(S/('rooms%d%s.json'%(DISC,PL)),'w'))
for k in sorted(data):
    if k[0] in '12':
        print(k,'items',' '.join('%02X@%d'%(i,f) for i,f,a in items[k]),'| doors',' '.join(to+('L%d'%l if l else '')+('k%X'%key if key else '') for to,(l,key) in doors[k].items()))
