"""List every real door in every room file: room -> [record...]"""
import json, struct
from pathlib import Path
from disc import Track
from conf import PATCHED as P
if __name__=='__main__':
    t=Track(sorted(P.glob('*.bin'))[0]); out={}
    names=sorted(n for n in t.files if n.endswith('.RDT')); data={n.split('ROOM')[1][:4]:t.file(n) for n in names}
    cuts={k[:3]:d[1] for k,d in data.items()}
    for k,d in data.items():
        if k[0] not in "1234567": continue        # Dual Shock: rooms of the extra modes load as always
        found={}
        for i in range(0,len(d)-40,2):
            if d[i] not in (0x3b,0x68) or d[i+2]!=1 or d[i+3]!=0x31: continue
            o=i+(14 if d[i]==0x3b else 22); r=d[o:o+18]; x,y,z,di=struct.unpack('<4h',r[:8]); st,rm,cut,fl,tex=r[8:13]
            to=f'{st+1:X}{rm:02X}'
            if y%1800 or to not in cuts or cut>=cuts[to] or tex>=55: continue
            found.setdefault((to,cut,tex,bytes(r[:8])),dict(rec=r.hex(),op=d[i],to=to,cut=cut,type=tex,anim=r[13],knock=r[14],lock=r[15],key=r[16]))
        out[k]=list(found.values())
    json.dump(out,open('doors.json','w'),indent=0); print(len(out),'rooms',sum(map(len,out.values())),'doors')
    for k in sorted(out): print(k,' '.join(f"{x['to']}/c{x['cut']}/t{x['type']}{'L' if x['lock'] else ''}" for x in out[k]),end=' | ')
