import sys,time,json; sys.path.insert(0,'.')
from auto import *
D=json.load(open('doors.json')); L=Lab()
def door(src,to):
    for v in ('0','1'):
        for x in D.get(src+v,[]):
            if x['to']==to: return bytes.fromhex(x['rec']), x['type']
def show(r,name):
    b=r[0]['count']; T=lambda f:(f['count']-b)/59.83
    json.dump(r,open(f'r_{name}.json','w'))
if __name__=='__main__':
    L.tap('f1',after=1.5); L.open(); print('where',rooms(L),'idle',idle(L)); L.detach()
    rec_,ty=door('103','200'); t=time.time(); r=go(L,rec_); print('took',round(time.time()-t,1),'frames',len(r)); show(r,'103_200')
    L.open(); print('where',rooms(L),'idle',idle(L)); L.detach(); print(L.shot()); changes(r)
