import sys,time; sys.path.insert(0,'.')
from lab import Lab
from pathlib import Path
L=Lab(); L.stop(); P=Path(r'C:/path/to/your/patched disc folder')
print(L.start(sys.argv[1] if len(sys.argv)>1 else next(P.glob('*.cue')))); time.sleep(float(sys.argv[2]) if len(sys.argv)>2 else 12)
L.open(); a=L.read(0x80600000,16); b=L.read(0x80000000,16); print('extra ram' , a.hex(), 'base', b.hex(), 'separate' if a!=b else 'mirrored'); L.detach()
