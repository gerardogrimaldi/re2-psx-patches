import json,sys,struct
exec(open('map.py').read().rsplit("if __name__=='__main__':",1)[0].replace('Path(__file__).parent',"Path('.')"))
names={v:k for k,v in CODE.items()}
for n in sys.argv[1:]:
    A=json.load(open(f'd{n[-5:]}/w/profile.json'))['addr']; T=W[n]; inv={A[hex(v)]:k for k,v in CODE.items()}
    for k,a in CODE.items():
        if not (k.startswith('h_') or k in('read_hook','vab_hook')): continue
        for d in (0,1):
            x=R[(a-B)//4+d]; y=T[(A[hex(a)]-B)//4+d]
            tx=names.get(0x80000000|(x&0x3ffffff)<<2) if x>>26 in(2,3) else None; ty=inv.get(0x80000000|(y&0x3ffffff)<<2) if y>>26 in(2,3) else None
            bad = shape(x)!=shape(y) or (x>>26 in(2,3) and tx!=ty)
            if bad or k in('h_tick','h_music_end'): print(n,k,d,f'{x:08x}',tx,'|',f'{y:08x}',ty,'DIFF' if bad else '')
