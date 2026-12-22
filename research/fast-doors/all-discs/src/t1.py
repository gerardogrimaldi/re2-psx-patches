import sys,time,json; sys.path.insert(0,'.')
from auto import *
L=Lab(); L.tap('f1',after=1.5)
L.open(); print('where',rooms(L),'idle',idle(L)); L.detach()
D=json.load(open('doors.json'))
# main hall doors to 103 is wrong name in list; front door record: 1030 -> 200
hall=[x for x in D['1130'] if x['to']=='200'][0]; print(hall)
t=time.time(); r=go(L,bytes.fromhex(hall['rec'])); print('took',round(time.time()-t,1),'frames',len(r)); json.dump(r,open('r_200.json','w'))
L.open(); print('where',rooms(L),'idle',idle(L)); L.detach(); print(L.shot())
s=summary(r); print({k:v for k,v in s.items() if k!='files'})
for f in s['files']: print(f"{f[0]:6.2f} - {f[1] or 0:6.2f}  {lba_name(f[2])} left {f[3]}")
