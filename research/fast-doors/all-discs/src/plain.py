"""plain.py n seed fast|normal : random walk with nothing added to the game; the door's data lie in an empty corner of my own door table"""
import sys,time,json,struct,random,os; sys.path.insert(0,'.')
from auto import *
D=json.load(open('doors.json')); L=Lab(); n=int(sys.argv[1]); rnd=random.Random(int(sys.argv[2])); fast=sys.argv[3]=='fast'; stop=time.time()+float(os.environ.get('STOP','95')); SPOT=int(os.environ.get('SPOT','80048560'),16)
def look():
    L.open(); a=L.read(0x800c7ce4,0x28); r=dict(room=rooms(L)[0],byte=L.read(0x800d7330,1)[0],state=struct.unpack_from('<I',a,0)[0],flags=struct.unpack_from('<I',a,0x20)[0],stop=struct.unpack_from('<I',a,0x24)[0],t1=L.u32(0x800cf79c)&0xffff,count=L.u32(0x800a5110)); L.detach(); return r
free=lambda r: r['byte']==0 and not r['state']&0x02004000 and r['stop']>>24==0 and r['t1']==0 and r['state']&0x40000000
text=lambda r: ' '.join(f'{k} {v if k in ("room","count") else hex(v)}' for k,v in r.items())
dead=lambda r: not r['state']&0x40000000 or r['state']&0x2000 or r['room']=='100'
def load():
    for _ in range(8):
        L.key('tab',0); L.tap('f1',after=.8); r=look()
        if r['room']=='200' and free(r): return r
    raise SystemExit('cannot load')
r=load(); last=None; good=bad=died=0; times=[]; seen=set(); k=0
try:
    while k<n and time.time()<stop:
        t=time.time()
        while not free(r) and not dead(r) and time.time()-t<15: L.key('tab',1); time.sleep(.2); r=look()
        if not free(r) or dead(r):
            if not dead(r): bad+=1; print('NOT FREE',text(r),L.shot(),flush=True)
            died+=1; r=load(); last=None; continue
        L.key('tab',1 if fast else 0); here=r['room']; ways=[x for v in ('0','1') for x in D.get(here+v,[]) if x['to']!='11C']; ways=[x for x in ways if x['to']!=last] or ways
        x=rnd.choice(ways); last=here; k+=1; seen.add((here,x['to']))
        L.open(); st=L.u32(0x800c7d08); L.write(SPOT,bytes.fromhex(x['rec'])[:18]); L.write(0x800c66c0,struct.pack('<I',SPOT)); L.write(0x800c7d08,struct.pack('<I',st|0xff000000)); L.write(0x800d7330,b'\x01'); c0=L.u32(0x800a5110); L.detach()
        t=time.time(); time.sleep(.05)
        while True:
            r=look()
            if r['byte']==0 and not r['state']&0x02000000 or time.time()-t>14: break
            time.sleep(.02)
        time.sleep(.1); r2=look(); ok=r['room']==x['to'] and r['byte']==0 and r2['count']>r['count']
        if ok: good+=1; times.append((r['count']-c0)/59.83)
        elif x['to']==here and r2['count']>r['count']: print(f"  {here}>{x['to']} story: now in {r['room']}")
        elif dead(r2) and r2['count']>r['count']: print(f"  {here}>{x['to']}: died",text(r2))
        else: bad+=1; print(f"PROBLEM {here}>{x['to']} type {x['type']}",text(r2),L.shot(),flush=True)
        if r2['count']<=r['count']: print('STOPPED'); break
        r=r2
finally: L.key('tab',0)
times.sort(); print(f"doors {good} good, {bad} bad, loaded again {died}, different doors {len(seen)}; time average {sum(times)/max(1,len(times)):.2f} median {times[len(times)//2]:.2f} longest {times[-1]:.2f}")
