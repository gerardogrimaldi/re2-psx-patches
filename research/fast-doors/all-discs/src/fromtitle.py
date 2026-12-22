"""title screen with LOAD GAME highlighted: load the first game of the memory card"""
import sys,time; sys.path.insert(0,'.')
from auto import *
L=Lab(); L.tap('enter',after=.8); L.key('tab',1); time.sleep(3); L.key('tab',0); L.tap('enter',after=1); L.key('tab',1); time.sleep(3); L.key('tab',0)
L.open(); print('room',rooms(L),'idle',idle(L)); L.detach(); print(L.shot())
