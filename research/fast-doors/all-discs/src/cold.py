"""cold.py : (copy just started) load the first game of the memory card, save a state"""
import sys,time; sys.path.insert(0,'.')
from auto import *
L=Lab(); L.key('tab',1); time.sleep(6); L.key('tab',0)
for i in range(3): L.tap('enter',after=.8)
L.key('tab',1); time.sleep(3); L.key('tab',0); L.tap('enter',after=1); L.key('tab',1); time.sleep(3); L.key('tab',0)
L.open(); print('room',rooms(L),'idle',idle(L)); L.detach(); L.tap('f2',after=1.5)
