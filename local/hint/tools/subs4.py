import sys,struct; sys.path.insert(0,'fastdoors')
from disc import Track; from pathlib import Path; import scd
import os; DISC=int(os.environ.get('DISC','2')); PL={1:'0',2:'1'}[DISC]
t=Track(sorted(Path('dumped roms/Resident Evil 2 (USA)').rglob('*Disc %d*Track 1*.bin'%DISC))[0])
def ops(d,p,lim):
    while p<lim and d[p]<len(scd.LEN):
        yield p,d[p]; p+=scd.LEN[d[p]]
def text(d,p,op):
    b=d[p+1:p+scd.LEN[op]]
    if op==0x21: return 'ck%d:%d=%d'%tuple(b[:3])
    if op==0x22: return 'SET%d:%d=%d'%tuple(b[:3])
    if op==0x62: return 'TAKEAWAY_%02X'%b[0]
    if op==0x5e: return 'HAS_%02X'%b[0]
    if op==0x76: return 'GIVE_%02X'%b[0]
    if op==0x18: return 'gosub%d'%b[0]
    if op==0x04: return 'exec%d'%b[2]
    if op in (0x3b,0x68):
        o=p+(14 if op==0x3b else 22); return 'door%X%02X(L%d,k%X)'%(d[o+8]+1,d[o+9],d[o+15],d[o+16])
    if op in (0x4e,0x69):
        o=p+(14 if op==0x4e else 22); return 'item%02X@%d'%(struct.unpack_from('<H',d,o)[0],struct.unpack_from('<H',d,o+4)[0])
    if op==6: return 'IF{'
    if op==7: return '}ELSE{'
    if op==8: return '}'
    return None
def load(room):
    return t.file([n for n in t.files if n.startswith('PL%s/RDT/ROOM'%PL+room) and n.endswith('.RDT')][0])
def dump(room,want=None):
    d=load(room); off=struct.unpack_from('<23I',d,8)
    for blk in (16,17):
        if not off[blk]: continue
        end=off[17] if blk==16 else len(d); s=scd.subs(d,off[blk])
        for i,p in enumerate(s):
            lim=min([x for x in s if x>p]+[end])
            out=[x for x in (text(d,a,o) for a,o in ops(d,p,lim)) if x]
            line=' '.join(out)
            if out and (want is None or any(w in line for w in want) or (blk==17 and i in ())): print('%s.%d.%d: %s'%(room,blk,i,line[:400]))
if __name__=='__main__':
    want=sys.argv[2].split(',') if len(sys.argv)>2 else None
    for r in sys.argv[1].split(','): dump(r,want)
