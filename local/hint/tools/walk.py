# DISC=1|2 SCEN=0|1 BUILD=<build folder> python walk.py : new game, then every step of that run
# (run from this folder; needs a test emulator copy, see ../TECHNICAL.md)
import sys,time,struct,json,os; sys.path.insert(0,'.')
from go import *
from offscreen import hide
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT)); sys.path.insert(0,str(ROOT/'local'/'hint'))
import build as b
from fastdoors.disc import Track
DISC=int(os.environ.get('DISC','1')); BUILD=Path(os.environ['BUILD'])
serial='SLUS-00421' if DISC==1 else 'SLUS-00592'; g=b.GAME[serial]; space=b.clock.VARIANTS[serial]['space']
folder=BUILD/'usa'/('Disc %d - %s'%(DISC,serial))
cue=next(folder.glob('*.cue')).resolve()
up=0x238 if DISC==1 else 0
def u32(a):
    L.open(); v=L.u32(a); L.detach(); return v
L.stop(); L.start(cue); hide(); time.sleep(16); hide()
def tap(k,wait,hold=.12): L.tap(k,hold,after=wait)
tap('enter',4); tap('enter',9); tap('down',1.5,.08); tap('down',1.5,.08); tap('s',4); tap('down',2); tap('s',7)
tap('down',2.5,.08); tap('s',4); tap('s',12)
for i in range(8):
    tap('enter',8)
    s=u32(g['state']); print('state',hex(s),flush=True)
    if s&0x40000000 and not s&0x4000: break
shot('p0')
# straight to the main hall, before the zombies in the street get there
L.open(); st=L.u32(0x800c7ad0+up); L.write(0x8000c000,bytes.fromhex(json.load(open('recs.json'))['200'])+bytes(6))
L.write(0x800c6488+up,struct.pack('<I',0x8000c000)); L.write(0x800c7ad0+up,struct.pack('<I',st|0xff000000))
L.write(0x800d70f0+(0x240 if DISC==1 else 0),b'\x01'); L.detach(); time.sleep(9)
L.open(); print('character',L.read(g['character'],1).hex(),'flags',hex(L.u32(g['flags'])),'room',L.read(g['stage'],6).hex()); L.detach()
SCEN=int(os.environ.get('SCEN','0')); rows,first,total=b.steps_of(serial)
steps=rows[first:] if SCEN else rows[:first]
if SCEN: L.open(); L.write(g['flags'],struct.pack('<I',L.u32(g['flags'])|0x40000000)); L.detach(); time.sleep(1)
BASE={b.EVENT:g['events'],b.ITEM:g['taken'],b.DOOR:g['doors'],b.LATE:g['late_taken'],b.FLAG3:g['group3']}
INV=g['inventory']
def apply(kind,n):
    if kind in BASE:
        a=BASE[kind]+(n>>5)*4; L.write(a,struct.pack('<I',L.u32(a)|(0x80000000>>(n&31))))
    elif kind==b.GONE: L.write(INV+32,bytes(4))
    elif kind==b.HAVE: L.write(INV+36,bytes([n,1,0,0]))
    elif kind==b.STAGE: L.write(g['stage'],struct.pack('<H',n))
for f in Path('.').glob('s??.png'): f.unlink()
for i,(row,who) in enumerate(steps):
    done=row[0]
    if done[0]==b.GONE: L.open(); L.write(INV+32,bytes([done[1],1,0,0])); L.detach()
    time.sleep(.5); shot('s%02d'%i)
    L.open(); apply(*done); L.detach()
# what we put in memory must be as the disc has it
t=Track(next(folder.glob('*Track 1*.bin'))); exe=t.file(next(n for n in t.files if n.startswith('SLUS')))
L.open(); ram=L.read(space,b.RESERVE); L.detach()
want=exe[0x800+space-0x80010000:0x800+space-0x80010000+b.RESERVE]
for name,a,z in (('code',b.CODE_AT,b.TABLE_AT),('table',b.TABLE_AT,b.STRINGS_AT),('text',b.STRINGS_AT,b.CACHE_AT),('option',0x4500,0x4C00),('pictures',b.PICTURES_AT,b.RESERVE)):
    print(name,'changed bytes',sum(1 for i in range(a,z) if ram[i]!=want[i]))
print('steps walked',len(steps))
