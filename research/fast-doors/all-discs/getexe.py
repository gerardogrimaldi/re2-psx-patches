"""getexe.py : copy each disc's program out of the dumps, next to this file (map.py reads them from there)"""
import sys; from pathlib import Path
H=Path(__file__).resolve().parent; P=H.parents[2]; sys.path.insert(0,str(P)); sys.path.insert(0,str(H/'src'))
import patch_re2_pause as base
from disc import Track
F={'usa':'Resident Evil 2 (USA)','japan':'Resident Evil 2 - Biohazard 2 (Japan)','dualshock':'Resident Evil 2 - Dual Shock Ver. (USA)','japan-dualshock':'BioHazard 2 – Dual Shock (Japan)'}
for d in base.DISCS:
    where=P/'dumped roms'/F[d.game]
    track=next(iter(list(where.glob(f'*(Disc {d.number})*(Track 1)*.bin'))+list(where.glob(f'*(Track 1)*(Disc {d.number})*.bin'))))
    t=Track(track); (H/d.serial).write_bytes(t.file(next(k for k in t.files if k[:4] in('SLUS','SLPS'))))
    print(d.serial,'ok')
