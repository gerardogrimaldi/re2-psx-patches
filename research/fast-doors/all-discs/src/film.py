"""film.py src>dst n step : pictures of a door every step seconds (normal speed)"""
import sys,time,json; A=sys.argv[1:]; sys.path.insert(0,'.')
from auto import *
from sheet import sheet
import glob,os
D=json.load(open('doors.json')); L=Lab(); src,dst=A[0].split('>'); n=int(A[1]); step=float(A[2]); steps=int(A[3]) if len(A)>3 else 0; P=[]
if steps:
    import fastcode; P=[]
q=next(bytes.fromhex(x['rec']) for k,v in D.items() for x in v if k[:3]==src and x['to']==dst)
L.open(); print(rooms(L)); L.detach(); L.shot()
had=set(glob.glob(str(L.dir/'screenshots'/'*.png'))); shots=[]
for k in range(n):       # each picture from its own run: reload, trigger, wait k*step
    L.tap('f1',after=.7); L.open(); 
    if rooms(L)[0]!=src: L.detach(); go(L,next(bytes.fromhex(y['rec']) for v in D.values() for y in v if y['to']==src)); L.open()
    [L.write(a,b) for a,b in P]; trigger(L,q); L.detach(); time.sleep(max(0,k*step-.05)); shots.append(L.shot())
sheet(shots,A[4] if len(A)>4 else 'film.png',4)
