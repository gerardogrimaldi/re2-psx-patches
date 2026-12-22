import sys,time,struct; sys.path.insert(0,'.')
from auto import *
L=Lab(); L.open()
print('frames',L.u32(T(0x800a5110)),'byte',L.read(T(0x800d7330),1)[0],'state',hex(L.u32(T(0x800c7ce4))),'stop',hex(L.u32(T(0x800c7d08))),'t1',hex(L.u32(T(0x800cf79c))&0xffff),'life',struct.unpack('<h',L.read(T(0x800cfbd8)+0x156,2))[0],'room',rooms(L)[0]); L.detach()
