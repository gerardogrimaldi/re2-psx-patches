import sys,time; sys.path.insert(0,'.')
from auto import *
L=Lab()
if len(sys.argv)>1: L.key('tab',1); time.sleep(float(sys.argv[1])); L.key('tab',0); time.sleep(1)
L.open(); a=L.u32(T(0x800a5110)); L.detach(); time.sleep(1); L.open(); print('frames',a,L.u32(T(0x800a5110)),'byte',L.read(T(0x800d7330),1)[0],'state',hex(L.u32(T(0x800c7ce4))),'room',rooms(L)[0]); L.detach(); print(L.shot().split('screenshots')[1][1:])
