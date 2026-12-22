"""survey.py out.json src>dst ...  : load my test point, walk to src, then time the door src>dst."""
import sys,time,json,struct; sys.path.insert(0,'.')
from auto import *
D=json.load(open('doors.json')); L=Lab()
def door(src,to):
    for v in ('0','1'):
        for x in D.get(src+v,[]):
            if x['to']==to: return bytes.fromhex(x['rec']), x['type']
    raise SystemExit(f'no door {src}>{to}')
def anyrec(to):
    for v in D.values():
        for x in v:
            if x['to']==to: return bytes.fromhex(x['rec'])
def measure(r):
    """frames relative to the trigger"""
    b=r[0]['count']; n=lambda f:f['count']-b; o={}
    end=next((f for f in r[8:] if not f['room']&0xff),None); o['total']=n(end) if end else None
    run=[f for f in r if f['state']&0x02000000]; o['anim_end']=n(run[-1])+1 if run else None
    o['doorf']=max((f['doorf'] for f in run if f['doorf']<2000),default=None)
    files=[]; p=None
    for f in r:
        if end and n(f)>o['total']: break
        busy=f['cd0']&0xffff
        if busy and (p is None or not p['cd0']&0xffff): files.append([n(f),None,f['cdlba']&0xffffff,f['left']])
        elif busy and files and f['left']>p['left']: files[-1][1]=n(f); files.append([n(f),None,f['cdlba']&0xffffff,f['left']])
        if not busy and p is not None and p['cd0']&0xffff and files: files[-1][1]=n(f)
        p=f
    o['files']=files; o['load_end']=max((x[1] or 0 for x in files if 'BSS' not in lba_name(x[2])),default=None)
    return o
def show(name,o):
    s=lambda v:'-' if v is None else f'{v/59.83:.2f}'
    print(f"{name}: total {s(o['total'])}s | last room file read {s(o['load_end'])}s | animation ends {s(o['anim_end'])}s ({o['doorf']} steps) | "+' '.join(f"{lba_name(f[2])}:{s(f[0])}-{s(f[1])}({(f[3]+2047)//2048})" for f in o['files']),flush=True)
if __name__=='__main__':
    out={}; mod=None
    if sys.argv[2].startswith('@'):
        import importlib; name,*kv=sys.argv.pop(2)[1:].split(','); mod=importlib.import_module(name).patches(**{k:int(v,0) for k,v in (x.split('=') for x in kv)})[0]
    for a in sys.argv[2:]:
        src,dst=a.split('>'); L.tap('f1',after=.9)
        L.open(); here=rooms(L)[0]; L.detach()
        if mod: L.poke(*mod)
        if here!=src: go(L,anyrec(src))
        L.open(); here=rooms(L)[0]; ok=idle(L); L.detach()
        rec_,ty=door(src,dst); r=go(L,rec_); o=measure(r); o['type']=ty; out[a]=o; show(f"{a}{'' if here==src and ok else ' (start '+here+('' if ok else ', busy')+')'} type {ty}",o)
    json.dump(out,open(sys.argv[1],'w'))
