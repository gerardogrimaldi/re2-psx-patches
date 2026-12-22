"""title screen -> New Game, Normal -> go to the main hall and keep a save state there"""
import sys,time,json; sys.path.insert(0,'.')
from auto import *
D=json.load(open('doors.json')); L=Lab(); time.sleep(3); L.tap('down',after=1.5); L.tap('s',after=3); L.tap('s',after=2); L.key('tab',1)
for wait in (4,5,8): time.sleep(wait); L.tap('enter',after=.2)
time.sleep(6); L.key('tab',0); time.sleep(2); L.open(); here=rooms(L)[0]; ok=idle(L); L.detach(); print(ok, L.shot())
print('in game, room',here)
into=next(x for v in D.values() for x in v if x['to']=='200'); go(L,bytes.fromhex(into['rec'])); time.sleep(1.5)
L.open(); print('now',rooms(L)[0],'idle',idle(L)); L.detach(); L.tap('f2',after=1.5); print(L.shot())
