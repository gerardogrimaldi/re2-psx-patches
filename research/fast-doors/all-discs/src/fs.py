"""fs.py out.json [@module,opts] src>dst ... : time doors with the fast code; one line per door, more with -v"""
import sys,time,json,struct; sys.path.insert(0,'.')
from survey import *
FF=sorted((l,l+c,n.split('/')[-1]) for n,(l,c) in json.load(open('files_fast.json')).items())
def lba_name(l):
    for a,b,n in FF:
        if a<=l<b: return f'{n}+{l-a}'
    return f'?{l}'
def look(r):
    b=r[0]['count']; n=lambda f:f['count']-b; o={}
    end=next((f for f in r[8:] if not f['room']&0xff),None); o['total']=n(end) if end else None
    run=[f for f in r if f['state']&0x02000000]; o['anim_end']=n(run[-1])+1 if run else None
    o['load_end']=next((n(f) for f in r if f['smode']==2),None)
    files=[]; p=None; starts=[]; full=[]
    for f in r:
        if end and n(f)>o['total']: break
        busy=f['cd0']&0xff
        if busy and (p is None or not p['cd0']&0xff or f['want']!=p['want']):
            files.append([n(f),None,f['want']&0xffffff,'s' if f['son'] and f['sst'] else 'n'])
        if not busy and p is not None and p['cd0']&0xff and files: files[-1][1]=n(f)
        if p is not None and f['son'] and f['sst']!=p['sst']:
            if f['sst']==4 or (f['sst']==1 and p['sst']not in(4,1)): starts.append((n(f),f['scons']-f['sbase']))
            if f['sst']==2: full.append((n(f),f['sprod']-f['sbase'],f['sprod']-f['scons']))
        p=f
    o['files']=files; o['starts']=starts; o['full']=full; return o
def line(name,o,verbose):
    s=lambda v:'-' if v is None else f'{v/59.83:.2f}'
    print(f"{name}: total {s(o['total'])}s | loaded {s(o['load_end'])} | animation ends {s(o['anim_end'])} | starts {[(s(a),b) for a,b in o['starts']]} full {[(s(a),b,c) for a,b,c in o['full']]} | normal reads {[lba_name(f[2]) for f in o['files'] if f[3]=='n']}",flush=True)
    if verbose: print('    '+' '.join(f"{lba_name(f[2])}{'' if f[3]=='s' else '(N)'}:{s(f[0])}-{s(f[1])}" for f in o['files']))
if __name__=='__main__':
    a=sys.argv[1:]; v='-v' in a; a=[x for x in a if x!='-v']; out={}; mod=None; res=a.pop(0)
    if a[0].startswith('@'):
        import importlib; name,*kv=a.pop(0)[1:].split(','); mod=importlib.import_module(name).patches(**{k:int(q,0) for k,q in (x.split('=') for x in kv)})[0]
    L=Lab(); D=json.load(open('doors.json'))
    for x in a:
        src,dst=x.split('>')
        for _ in range(4):
            L.tap('f1',after=.8); L.open(); here,c=rooms(L); ok=idle(L); L.detach()
            if here=='103' and ok: break
        if mod: L.poke(*mod)
        if here!=src: go(L,anyrec(src))
        L.open(); here=rooms(L)[0]; ok=idle(L); L.detach()
        rec_,ty=door(src,dst); r=go(L,rec_); o=look(r); o['type']=ty; L.open(); o['arrived']=rooms(L)[0]; L.detach(); out[x]=o
        line(f"{x}{'' if here==src and ok else ' (start '+here+')'}{'' if o['arrived']==dst else ' ARRIVED IN '+o['arrived']} t{ty}",o,v)
        json.dump(r,open(f'r_{src}_{dst}.json','w'))
    json.dump(out,open(res,'w'))
