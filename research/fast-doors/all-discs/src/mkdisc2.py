"""Write the new disc: the pictures of each room next to the combined files of the doors that leave it.
Run by patch_re2_doors.py from its work folder."""
import sys,json,pickle,struct,time,shutil,bisect; sys.path.insert(0,'.')
from concurrent.futures import ProcessPoolExecutor
import fastcode, sector
from pathlib import Path
from conf import C,M,ORIG
OUT=Path('../menu'); EXE=C['exe_lba']; TABLE,ENTRIES=M(0x800917D0)-0x80010000+0x800,C['entries']
sec=lambda n:(n+2047)//2048
def contents():
    """for every door: list of groups of pieces; packed pieces"""
    from bundle import door_bundle,extras,D
    from plan import t
    from packall import job
    doors=[]; rooms={}; want={}
    for k,v in D.items():
        src=(int(k[0])-1,int(k[1:3],16))
        for x in v:
            rec=bytes.fromhex(x['rec']); h,sets,vw=door_bundle(src,rec); rooms.setdefault((rec[8],rec[9]),set()).update(y[1] for g in sets for y in g)
            doors.append((src,rec,h,sets,vw))
    ex={r:[y for g in extras(*r,set(have)) for y in g] for r,have in rooms.items()}
    for d in doors:
        for p in d[2]+d[4]+[y for g in d[3] for y in g]: want[p[1]]=p
    for g in ex.values():
        for y in g: want[y[1]]=y
    pieces={}
    with ProcessPoolExecutor(12) as e:
        raw={l for l,p in want.items() if p[0].startswith('snd') and p[0].endswith('b')}      # go straight to the sound chip
        for l,n,c,gap in e.map(job,[(l,t.read(l,p[2])) for l,p in want.items() if p[2]],chunksize=4):
            good=l not in raw and sec(len(c))<sec(n); pieces[l]=(c,len(c)) if good else (t.read(l,n),0)
    return doors,ex,pieces
def layout(doors,ex,pieces,F):
    """-> segments (('old',first,count)|('new',[(place,data)],count)), door table, function old place -> new place"""
    seg=[]; pos=0; moves=[]
    def old(a,b):
        nonlocal pos
        seg.append(('old',a,b-a)); moves.append((a,b,pos)); pos+=b-a
    stages={}; by={}
    for d in doors: by.setdefault(d[0],[]).append(d)
    news=[]; dirs=[]; table=[]; seen={}; speeds=[]
    def new(d):
        nonlocal pos
        p=pos; news.append((p,d)); pos+=sec(len(d)); return p
    def room(s,r):
        nonlocal pos
        n=f'COMMON/BSS/ROOM{s+1}{r:02X}.BSS'; start=pos
        if n in F: old(F[n][0],F[n][0]+F[n][1])
        start=pos
        for y in ex.get((s,r),[]): rare[(s,r)].append((y,new(pieces[y[1]][0])))
        for src,rec,h,sets,vw in by.get((s,r),[]):
            key=(s<<5|r|(rec[8]<<5|rec[9])<<8,rec[12]|rec[10]<<8); sig=[y[1] for y in h]+[[y[1] for y in g+vw] for g in sets]
            if key in seen: assert seen[key]==sig,key; continue
            seen[key]=sig; pos+=-pos%4; base=pos; pos+=1; e=[]
            for y in h+[y for g in sets for y in g+vw]:
                if y[2]: e.append((y,new(pieces[y[1]][0])))
            n=lambda ys: sum(sec(len(pieces[y[1]][0])) for y in ys if y[2])
            ready=max(20,.4*(1+n(h)+sum(map(n,sets))/len(sets)+n(vw))-11)       # pictures from the start of the animation until the room is there
            speed=max(16,min(64,round(16*(155 if rec[12] in (14,15,18) else 270)/ready))); speeds.append(speed)
            dirs.append((base,e,(rec[8],rec[9]),speed)); table.append(key+(base//4,))
        if pos>start: seg.append(('new',start,pos-start))
    from collections import defaultdict
    rare=defaultdict(list); rooms=sorted({(int(n[15])-1,int(n[16:18],16)) for n in F if n.startswith('COMMON/BSS/')}|set(by))
    bss=[F[n] for n in F if n.startswith('COMMON/BSS/')]; a=min(l for l,_ in bss); b=max(l+c for l,c in bss); middle=F[C['middle']][0]-1
    old(0,a)
    for r in rooms:
        if r[0]<3: room(*r)
    old(b,middle)
    for r in rooms:
        if r[0]>=3: room(*r)
    old(middle,C['audio'])
    m=sorted(moves); st=[x[0] for x in m]
    def to(l):
        if l>=C['audio']: return l-C['audio']+pos
        i=bisect.bisect_right(st,l)-1; assert m[i][0]<=l<m[i][1],l; return l-m[i][0]+m[i][2]
    out=list(news)
    print('door speed: average',round(sum(speeds)/len(speeds)/16,2),'steps, slowest',min(speeds)/16,'full speed',speeds.count(64),'of',len(speeds))
    for base,e,dst,speed in dirs:
        e=e+rare[dst]; assert 12*len(e)+12<=fastcode.SYM['SPEED_AT']
        out.append((base,b''.join(struct.pack('<IiI',to(y[1]),at-base,pieces[y[1]][1]) for y,at in e).ljust(fastcode.SYM['SPEED_AT'],b'\0')+struct.pack('<I',speed)))
    return seg,sorted(out),table,to,pos
def code_for(table):
    p,s=fastcode.build(); tb=b''.join(struct.pack('<3H',*r) for r in table)+b'\xff'*2; assert len(tb)<=fastcode.TABLE_END-fastcode.TABLE,len(tb)
    return p+[(fastcode.TABLE,tb)],s
def fields(d,off,to):
    l=struct.unpack_from('<I',d,off)[0]; n=to(l); struct.pack_into('<I',d,off,n); return n
def iso(t,to):
    """changed sectors of the file system: old place -> data"""
    ch={}; pvd=bytearray(t.read(16,2048)); size,l1,l2,m1,m2=struct.unpack_from('<I',pvd,132)[0],*struct.unpack_from('<2I',pvd,140),*struct.unpack_from('>2I',pvd,148)
    struct.pack_into('<I',pvd,80,to(struct.unpack_from('<I',pvd,80)[0])); struct.pack_into('>I',pvd,84,struct.unpack_from('<I',pvd,80)[0]); ch[16]=pvd
    for l,f in ((l1,'<I'),(l2,'<I'),(m1,'>I'),(m2,'>I')):
        if l:
            d=bytearray(t.read(l,2048)); i=0
            while i<size: struct.pack_into(f,d,i+2,to(struct.unpack_from(f,d,i+2)[0])); i+=8+d[i]+(d[i]&1)
            ch[l]=d
    def walk(l,n):
        d=bytearray(t.read(l,n)); i=0; sub=[]
        while i<n:
            k=d[i]
            if not k: i=(i//2048+1)*2048; continue
            a=struct.unpack_from('<I',d,i+2)[0]
            if d[i+25]&2 and not(d[i+32]==1 and d[i+33]<2): sub.append((a,struct.unpack_from('<I',d,i+10)[0]))
            struct.pack_into('<I',d,i+2,to(a)); struct.pack_into('>I',d,i+6,to(a)); i+=k
        for j in range(0,n,2048): ch[l+j//2048]=d[j:j+2048]
        for x in sub: walk(*x)
    walk(struct.unpack_from('<I',pvd,158)[0],struct.unpack_from('<I',pvd,166)[0]); return ch
if __name__=='__main__':
    a=time.time()
    if sys.argv[1:]==['code']:
        code,s=code_for(pickle.load(open('table.pickle','rb'))); json.dump(dict(code=[(x,y.hex()) for x,y in code]+json.load(open('fast.json'))['files'],sym=s,files=json.load(open('fast.json'))['files']),open('fast.json','w')); raise SystemExit
    from doors import P
    from disc import Track
    F=json.load(open('files.json')); src=sorted(P.glob('*.bin')); t=Track(src[0])
    doors,ex,pieces=contents(); seg,news,table,to,end=layout(doors,ex,pieces,F); pickle.dump(table,open('table.pickle','wb')); print(f'{time.time()-a:.1f}s doors {len(table)}, track 1 ends at {end}, whole disc {end+src[1].stat().st_size//2352+150} sectors')
    json.dump({n:[to(l),c] for n,(l,c) in F.items()},open('files_fast.json','w'))
    code,s=code_for(table)
    # the game's own table of files
    import option_doors as menu, patch_re2_pause as pp
    info=next(d for d in pp.DISCS if d.serial==C['serial'])
    exe=bytearray(menu.patch_executable(Path('us1.exe').read_bytes(),info))      # the clock patch with both menu rows
    orig=Track(sorted(ORIG.glob(C['orig_glob']))[0])
    screen=orig.read(25,12*2048); screen=menu.patch_screen(screen[:22748],info)+screen[22748:]
    tb=bytearray(exe[TABLE:TABLE+8*ENTRIES])
    for i in range(ENTRIES):
        l=tb[8*i+4]|tb[8*i+5]<<8|tb[8*i+6]<<16; n=to(l); tb[8*i+4:8*i+7]=n.to_bytes(3,'little')
    files=[(TABLE-0x800+0x80010000,bytes(tb).hex())]
    json.dump(dict(code=[(x,y.hex()) for x,y in code]+files,sym=s,files=files),open('fast.json','w'))
    ch=iso(t,to); done={}
    for ad,data in code+[(ad,bytes.fromhex(h)) for ad,h in files]:
        o=ad-0x80010000+0x800; exe[o:o+len(data)]=data
    for i in range(482):
        if exe[i*2048:i*2048+2048]!=t.read(EXE+i,2048): ch[EXE+i]=exe[i*2048:i*2048+2048]
    for i in range(12):
        if screen[i*2048:i*2048+2048]!=t.read(25+i,2048): ch[25+i]=screen[i*2048:i*2048+2048]
    N=end; bcd=bytes(sector.bcd(i) for i in range(100)); MM=bytes(bcd[(i+150)//4500] for i in range(N)); SS=bytes(bcd[(i+150)//75%60] for i in range(N)); FF=bytes(bcd[(i+150)%75] for i in range(N))
    OUT.mkdir(exist_ok=True); dst=OUT/src[0].name; shutil.copyfile(src[1],OUT/src[1].name)
    with ProcessPoolExecutor(12) as e, open(dst,'wb') as f:
        jobs=[]; img={}
        for l,d in news: jobs+=[(l+i//2048,d[i:i+(256<<11)]) for i in range(0,len(d),256<<11)]
        for (l,d),r in zip(jobs,e.map(sector.block,[(l,d+bytes(-len(d)%2048)) for l,d in jobs],chunksize=8)): img[l]=r
        pos=0
        for kind,first,n in seg:
            if kind=='old':
                for i in range(0,n,4096):
                    k=min(4096,n-i); b=bytearray(t.raw(first+i,k)); p=pos+i; b[12::2352]=MM[p:p+k]; b[13::2352]=SS[p:p+k]; b[14::2352]=FF[p:p+k]
                    f.write(b)
            else:
                assert first==pos; p=pos
                while p<pos+n:
                    r=img.pop(p,None)
                    if r is None: r=sector.block((p,bytes(2048)))
                    f.write(r); p+=len(r)//2352
            pos+=n
        assert pos==end and not img,(pos,end,len(img))
        for l,d in ch.items(): p=to(l); f.seek(p*2352); f.write(sector.make(p,bytes(d),t.raw(l)[16:20]))
    cue=next(P.glob('*.cue')); (OUT/cue.name).write_bytes(cue.read_bytes()); print(f'{time.time()-a:.1f}s',dst.stat().st_size//2352)
