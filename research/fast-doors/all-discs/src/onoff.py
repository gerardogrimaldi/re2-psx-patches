"""One door there and back with the switch ON, OFF and ON again, on the game loaded in the emulator"""
import sys,time,json,io,contextlib; sys.path.insert(0,'.')
from auto import *
D=json.load(open('doors.json')); L=Lab()
import optstate
def state(): return optstate.state(L)
def key(k,after=.6): L.tap(k,after=after)
def back():
    for k in ('down','down'): key(k)
    key('s',2.5); L.open(); ok=idle(L); L.detach()
    if not ok: print('MENU STILL OPEN',L.shot()); sys.exit(1)
def menu(*keys):
    key('select',2.5)
    for k in keys: key(k)
    s=state(); back(); return s
def door(a,b):
    x=next(v for c in '0123456789' for v in D.get(a+c,[]) if v['to']==b)
    f=go(L,bytes.fromhex(x['rec'])); r=summary(f); time.sleep(.5); L.open(); room=rooms(L)[0]; L.detach()
    print(f'  {a}>{b} {r["total"]} s, now in {room}', flush=True); return r['total']
L.open(); here=rooms(L)[0]; L.detach(); other=sys.argv[1]
print('switch as booted:',state())
print('ON'); door(here,other); door(other,here)
print('switched:',menu('down','down','down','down','right'))
door(here,other); door(other,here)
print('switched:',menu('down','down','down','down','left'))
door(here,other); door(other,here)
L.open(); print('end, room',rooms(L)[0]); L.detach(); print(L.shot())
