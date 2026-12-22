"""setup.py SERIAL : finish <disc>/w: the scripts, the disc's folders, its file list and table size"""
import sys,json,struct,shutil; from pathlib import Path
H=Path(sys.argv[0]).resolve().parent; n=sys.argv[1]; w=H/('d'+n[-5:])/'w'
for f in (H/'src').glob('*'):
    if f.suffix in('.py','.sh','.ps1') or f.name=='flags.json': shutil.copy(f,w)
P=H.parents[2]; sys.path.insert(0,str(P)); sys.path.insert(0,str(w))
import patch_re2_pause as base; from disc import Track
d=next(x for x in base.DISCS if x.serial==n); R=P/'dumped roms'; C=json.load(open(w/'profile.json'))
C['patched']=str(R/'Pause and Clock Patched'/d.game/f'Disc {d.number} - {n}')
C['orig']=str(R/{'usa':'Resident Evil 2 (USA)','japan':'Resident Evil 2 - Biohazard 2 (Japan)','dualshock':'Resident Evil 2 - Dual Shock Ver. (USA)','japan-dualshock':'BioHazard 2 – Dual Shock (Japan)'}[d.game])
C['orig_glob']=f'*(Disc {d.number})*(Track 1)*.bin' if list(Path(C['orig']).glob(f'*(Disc {d.number})*(Track 1)*.bin')) else f'*(Track 1)*(Disc {d.number})*.bin'
C['number']=d.number; C['root']=str(P); C['exe_lba']=d.exe_lba
t=Track(next(Path(C['patched']).glob('*Track 1*.bin'))); F={k:[l,(s+2047)//2048] for k,(l,s) in t.files.items()}
json.dump(F,open(w/'files.json','w'))
C['audio']=t.files['ZNULL.DAT'][0]-150; C['middle']=next(k for k in t.files if '/ZMOVIE/OPN1ST' in k)
C['exe_name']=next(k for k in t.files if k[:4] in('SLUS','SLPS'))
C['entries']={'SLUS-00748':859,'SLUS-00756':858,'SLPS-01510':859,'SLPS-01511':858}.get(n,0x277 if d.number==1 else 0x273)      # length of the game's file table
for k in t.files:
    if k.startswith('COMMON/BIN/'): (w/k.split('/')[-1]).write_bytes(t.file(k))
json.dump(C,open(w/'profile.json','w'),indent=0)
print(n,'entries',hex(C['entries']),'audio',C['audio'],C['middle'],C['orig_glob'],len(F),'files')
