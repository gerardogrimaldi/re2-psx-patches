"""restate.py lab cue : let the saved test point of that emulator copy use another disc"""
import sys,struct
from pathlib import Path
lab,cue=sys.argv[1:]; f=Path('..')/lab/'savestates'/'SLUS-00421_1.sav'; d=bytearray(Path('../lab/savestates/SLUS-00421_1.sav').read_bytes())
n,o=struct.unpack_from('<2I',d,168); p=str(Path(cue).resolve()).encode(); assert d[o:o+2]==b'C:' and len(p)<=n; d[o:o+n]=p.ljust(n,b'\0'); struct.pack_into('<I',d,168,len(p)); f.write_bytes(d); print(lab,'->',p.decode())
