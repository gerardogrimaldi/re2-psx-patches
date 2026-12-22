import sys,time,json,os; A=sys.argv[1:]; sys.path.insert(0,'.')
from auto import *
import rec
D=json.load(open('doors.json')); L=Lab(); src,dst=A[0].split('>'); q=next(bytes.fromhex(x['rec']) for k,v in D.items() for x in v if k[:3]==src and x['to']==dst)
FF=sorted((l,l+c,n.split('/')[-1]) for n,(l,c) in json.load(open('files_fast.json')).items())
nm=lambda l:next((f'{n}+{l-a}' for a,b,n in FF if a<=l<b),f'bundle {l}')
L.tap('f1',after=1); L.open(); rec.install(L); 
if rooms(L)[0]!=src: L.detach(); go(L,next(bytes.fromhex(y['rec']) for v in D.values() for y in v if y['to']==src)); L.open()
L.detach(); log=str(L.dir/'duckstation.log'); size=os.path.getsize(log); r=go(L,q); b=r[0]['count']; p=None
for f in r:
    n=(f['smode'],f['sst'],f['cd0']&0xffff,nm(f['want']&0xffffff))
    if n!=p or (f['sst']==4): print(f['count']-b,*n,'prod',f['sprod'],'cons',f['scons'],'base',f['sbase'],'epc',hex(f['epc']))
    p=n
    if f['count']-b>230: break
g=open(log,'rb'); g.seek(size); t=g.read().decode('utf8','replace'); open('lost.log','w',encoding='utf8').write(t)
