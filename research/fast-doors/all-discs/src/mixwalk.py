"""mixwalk.py n seed : tour2.py with the doors switch flipped every third door;  like tour.py, but a door is only opened when a player could open it (main state byte 0, no other screen); logs health and what was going on otherwise"""
import sys,time,json,struct,random; sys.path.insert(0,'.')
from auto import *
import rec
D=json.load(open('doors.json')); L=Lab(); n=int(sys.argv[1]); rnd=random.Random(int(sys.argv[2])); LIFE=0x800cfbd8+0x156
L.open(); rec.install(L); L.detach(); hist=[]; last=None; bad=0; stop=time.time()+float(__import__('os').environ.get('STOP','95'))
def look():
    L.open(); r=dict(room=rooms(L)[0],byte=L.read(0x800d7330,1)[0],state=L.u32(0x800c7ce4),flags=L.u32(0x800c7d04),stop=L.u32(0x800c7d08),life=struct.unpack('<h',L.read(LIFE,2))[0],t1=L.u32(0x800cf79c)&0xffff,f1=L.u32(0x800cf7a0),count=L.u32(0x800a5110)); L.detach(); return r
free=lambda r: r['byte']==0 and not r['state']&0x02004000 and r['stop']>>24==0 and r['t1']==0 and r['state']&0x40000000
text=lambda r: ' '.join(f'{k} {v if k in ("room","life","count") else hex(v)}' for k,v in r.items())
import optstate
def flip(off):
    L.open(); tab=L.read(optstate.T,18*12)
    for i in range(18):
        a,q,o=struct.unpack_from('<3I',tab,12*i); L.write(a,struct.pack('<I',o if off else q))
    L.detach()
for k in range(n):
    off=(k//3)%2; flip(off)
    r=look(); t=time.time(); first=r
    if not free(r):
        L.key('tab',1)
        while not free(r) and time.time()-t<12: time.sleep(.25); r=look()
        L.key('tab',0); print(f'   not free in {first["room"]}: {text(first)}\n   after {time.time()-t:.1f} s: {text(r)}',flush=True)
    if not free(r): print('gave up',L.shot()); break
    if time.time()>stop: break
    here=r['room']; ways=[x for v in ('0','1') for x in D.get(here+v,[]) if x['to']!='11C']; ways=[x for x in ways if x['to']!=last] or ways
    if not ways: print('no door out of',here); break
    x=rnd.choice(ways); last=here
    f=go(L,bytes.fromhex(x['rec'])); b=f[0]['count'] if f else 0; end=next((g['count']-b for g in f[8:] if not g['room']&0xff),None) if f else None
    r=look(); time.sleep(.12); r2=look(); good=r['room']==x['to'] and r2['count']>r['count'] and end is not None; bad+=not good; hist.append(end)
    print(f"{here}>{x['to']} type {x['type']}",'game' if off else 'quick','ok' if good else 'PROBLEM '+text(r2),end and round(end/59.83,2),'life',r2['life'],flush=True)
    if r2['count']<=r['count']: print('STOPPED',L.shot()); break
flip(0); v=[h for h in hist if h]; print(len(v),'doors, average',round(sum(v)/max(1,len(v))/59.83,2),'problems',bad)
