import sys,time,json,io,contextlib; sys.path.insert(0,'.')
from auto import *
with contextlib.redirect_stdout(io.StringIO()):
    import fastcode as f
L=Lab(); L.key('tab',1); time.sleep(6); L.key('tab',0); time.sleep(3)
L.open()
if 'off' in sys.argv:
    import struct,optstate
    tab=L.read(optstate.T,18*12)
    for i in range(18):
        a,q,o=struct.unpack_from('<3I',tab,12*i); L.write(a,struct.pack('<I',o))
L.detach()
L.tap('down',after=1.5); K='w' if 'SLPS' in open('profile.json').read(4000) else 's'; L.tap(K,after=3); L.tap(K,after=2); L.key('tab',1)
for wait in (4,5,8): time.sleep(wait); L.tap('enter',after=.2)
time.sleep(6); L.key('tab',0); time.sleep(2)
L.open(); a=L.u32(T(0x800a5110)); L.detach(); time.sleep(2); L.open(); b=L.u32(T(0x800a5110)); print(sys.argv[1:],('PLAYING' if L.u32(T(0x800c7ce4))&0x40000000 else 'not in game') if b>a else 'CRASH','state',hex(L.u32(T(0x800c7ce4))),'byte',L.read(T(0x800d7330),1)[0]); L.detach()

print(sys.argv[1:],L.shot())
