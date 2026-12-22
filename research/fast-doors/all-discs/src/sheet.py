import subprocess
def sheet(files,out='sheet.png',cols=3):
    from pathlib import Path
    Path(out+'.txt').write_text('\n'.join(map(str,files)),encoding='utf-8-sig'); o=str(Path(out).resolve())
    r=subprocess.run(['powershell','-NoProfile','-ExecutionPolicy','Bypass','-File','sheet.ps1','-Out',o,'-Cols',str(cols),'-List',str(Path(out+'.txt').resolve())],capture_output=True,text=True); print(o,r.stderr[:300])
