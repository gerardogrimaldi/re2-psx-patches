# every key item and key door a scenario places, against what its route mentions
import sys; from pathlib import Path
src=Path(__file__).with_name('scen.py').read_text().split("if __name__")[0]
sys.path.insert(0,'local/hint'); import routes as r
KEY={0x2F,0x30,0x32,0x33,0x34,0x35,0x36,0x38,0x39,0x3A,0x3B,0x3C,0x3D,0x3E,0x3F,0x40,0x41,0x43,0x47,0x48,0x49,0x4A,0x4B,0x4C,0x4D,0x4E,0x51,
     0x58,0x59,0x5A,0x5B,0x5C,0x5D,0x5E,0x5F,0x60,0x61,0x62,0x63,0x54,0x55,0x07,0x09,0x05,0x11}
for disc,names in ((1,('LEON_A','LEON_B')),(2,('CLAIRE_A','CLAIRE_B'))):
    g={}; sys.argv=['x',str(disc)]; exec(src,g)
    for scen,name in enumerate(names):
        route=getattr(r,name)
        used={(c[0],c[1]) for row in route for c in row[:3]}
        missing={}
        for k,d in g['rooms'].items():
            for i,f in g['room'](d,scen)[0]:
                kind=r.ITEM if k[0] in '1234' else r.LATE
                if i in KEY and (kind,f) not in used: missing.setdefault((i,f),[]).append(k)
        print(name,len(route),'steps; key items with no step:',' '.join('%02X@%d(room %s)'%(i,f,'/'.join(v)) for (i,f),v in sorted(missing.items())) or 'none')
