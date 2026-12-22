"""cold2.py : at the title: load the first game of the memory card at normal speed, save a state"""
import sys,time; sys.path.insert(0,'.')
from auto import *
L=Lab()
for i in range(3): L.tap('enter',after=1.2)
time.sleep(9); print(L.shot()); L.tap('enter',after=1); time.sleep(12)
L.open(); print('room',rooms(L),'idle',idle(L)); L.detach(); print(L.shot())
