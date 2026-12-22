"""Test disc: patched USA Leon disc 1 + combined door files behind the last file."""
import sys,json,pickle,struct,time,shutil; sys.path.insert(0,'.')
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import fastcode, sector
OUT=Path('../fast'); BASE=263390          # first free sector, even
def parts():
    """-> (list of files to append as (sector, bytes)), door table, report"""
    from bundle import door_bundle,extras,D
    from plan import t,rdt
    from packall import job
    want={}; doors=[]; rooms={}
    for k,v in D.items():
        src=(int(k[0])-1,int(k[1:3],16))
        for x in v:
            rec=bytes.fromhex(x['rec']); h,sets,vw=door_bundle(src,rec); doors.append((src,rec,h,sets,vw))
            rooms.setdefault((rec[8],rec[9]),set()).update(y[1] for g in sets for y in g)
    ex={r:extras(*r,set(have)) for r,have in rooms.items()}
    for d in doors:
        for p in d[2]+d[4]+[y for g in d[3] for y in g]: want[p[1]]=p
    for g in ex.values():
        for q in g:
            for y in q: want[y[1]]=y
    want={l:p for l,p in want.items() if p[2]}
    pieces={}
    with ProcessPoolExecutor(12) as e:
        for l,n,c,gap in e.map(job,[(l,t.read(l,p[2])) for l,p in want.items()],chunksize=4):
            good=(len(c)+2047)//2048<(n+2047)//2048 and gap<=1020 and len(c)<1<<24
            g=(max(gap,0)+3)//4
            pieces[l]=(c,len(c)|g<<24) if good else (t.read(l,n),0)
    files=[]; pos=BASE; report={}
    def add(p):
        nonlocal pos
        d,how=pieces[p[1]]; at=pos; files.append((pos,d)); pos+=(len(d)+2047)//2048; return at,how
    # rare enemies, once per room
    rare={r:[(y,add(y)) for g in q for y in g] for r,q in ex.items()}
    table=[]; seen={}
    pos+=pos&1; first=pos
    for src,rec,h,sets,vw in doors:
        key=(src[0]<<5|src[1]|(rec[8]<<5|rec[9])<<8,rec[12]|rec[10]<<8)
        sig=tuple(y[1] for y in h)+tuple(y[1] for g in sets for y in g+vw)
        if key in seen:
            if seen[key]!=sig: report.setdefault('same key',[]).append((src,rec.hex()))
            continue
        seen[key]=sig; pos+=pos&1; base=pos; pos+=1; e=[]
        for y in h: e.append((y,add(y)))
        for g in sets:
            for y in g+vw:
                if y[2]: e.append((y,add(y)))
        e+=rare[(rec[8],rec[9])]
        assert len(e)<fastcode.SYM['DIRSIZE']//12,len(e)
        files.append((base,b''.join(struct.pack('<IiI',y[1],at-base,how) for y,(at,how) in e)+bytes(12)))
        table.append(key+((base-BASE)//2,)); assert (base-BASE)%2==0
    return files,table,report,pos
def exe_code(table):
    p,s=fastcode.build(BASE); tb=b''.join(struct.pack('<3H',*r) for r in table)+b'\xff'*2; assert len(tb)<=fastcode.TABLE_END-fastcode.TABLE,len(tb)
    return p+[(fastcode.TABLE,tb)],s
if __name__=='__main__':
    from doors import P
    a=time.time()
    if sys.argv[1:]==['code']:       # only new code for the tests, same disc
        code,s=exe_code(pickle.load(open('table.pickle','rb'))); json.dump(dict(code=[(x,y.hex()) for x,y in code],sym=s),open('fast.json','w')); raise SystemExit
    files,table,report,end=parts(); pickle.dump(table,open('table.pickle','wb')); print(f'{time.time()-a:.1f}s','doors',len(table),'end',end,'added',end-BASE,'report',report)
    code,s=exe_code(table); json.dump(dict(code=[(x,y.hex()) for x,y in code],sym=s),open('fast.json','w'))
    OUT.mkdir(exist_ok=True); src=sorted(P.glob('*.bin')); dst=OUT/src[0].name
    shutil.copyfile(src[0],dst); shutil.copyfile(src[1],OUT/src[1].name)
    files.sort(); pos=dst.stat().st_size//2352; blocks=[]; img=bytearray((end-BASE)*2048)
    for l,d in files: img[(l-BASE)*2048:(l-BASE)*2048+len(d)]=d
    with ProcessPoolExecutor(12) as e, open(dst,'r+b') as f:
        f.seek(0,2); f.write(sector.block((pos,bytes(2048*(BASE-pos)))))
        n=512*2048
        for r in e.map(sector.block,[(BASE+i//2048,bytes(img[i:i+n])) for i in range(0,len(img),n)]): f.write(r)
        # game program
        lba=262757
        for ad,data in code:
            o=ad-0x80010000+0x800
            while data:
                l=lba+o//2048; k=o%2048; m=min(len(data),2048-k); f.seek(l*2352); r=f.read(2352); d=bytearray(r[24:2072]); d[k:k+m]=data[:m]
                f.seek(l*2352); f.write(sector.make(l,bytes(d),r[16:20])); data=data[m:]; o+=m
    cue=next(P.glob('*.cue')); (OUT/cue.name).write_bytes(cue.read_bytes()); print(f'{time.time()-a:.1f}s',dst.stat().st_size//2352,'sectors in track 1; whole disc',(dst.stat().st_size+src[1].stat().st_size)//2352+150)
