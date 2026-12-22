"""map.py : find SLUS-00421 addresses in the other programs (code by shape, data through the code that uses it)"""
import struct,sys,collections
from pathlib import Path
H=Path(__file__).parent
NAMES=['SLUS-00421','SLUS-00592','SLUS-00748','SLUS-00756','SLPS-01222','SLPS-01223','SLPS-01510','SLPS-01511']
def load(n): b=(H/n).read_bytes()[2048:]; return struct.unpack(f'<{len(b)//4}I',b)
W={n:load(n) for n in NAMES}; R=W[NAMES[0]]; B=0x80010000
def shape(w):
    op=w>>26
    if op in(2,3): return op<<26
    if op==0: return w
    if op in(4,5,6,7,1): return w&0xffff0000
    rs=w>>21&31
    if op==15 or rs!=29: return w&0xffff0000      # any constant or offset may move
    return w
S={n:[shape(w) for w in W[n]] for n in NAMES}
CODE_END=(0x80091100-B)//4
def find(n,a,before=8,after=24):
    """-> (address or None, score, second)"""
    i=(a-B)//4; lo=max(0,i-before); pat=S[NAMES[0]][lo:i+after]; k=i-lo; T=S[n]
    # candidates by any 3 words in a row of the pattern
    idx=INDEX.get(n)
    if idx is None:
        idx=INDEX[n]=collections.defaultdict(list)
        for p in range(CODE_END): idx[tuple(T[p:p+3])].append(p)
    votes=collections.Counter()
    for o in range(len(pat)-2):
        c=idx.get(tuple(pat[o:o+3]),())
        if len(c)>200: continue
        for p in c: votes[p-o]+=1
    scored=sorted(((sum(x==y for x,y in zip(pat,T[s:s+len(pat)]))/len(pat),s) for s,_ in votes.most_common(40) if s>=0),reverse=True)
    if not scored: return None,0,0
    best,s=scored[0]; second=scored[1][0] if len(scored)>1 else 0
    return B+4*(s+k),best,second
INDEX={}
def lo16(x): return x-65536 if x&0x8000 else x
def uses(words):
    """address -> [(index of the lui, index of the user)]"""
    out=collections.defaultdict(list)
    for i,w in enumerate(words[:CODE_END]):
        if w>>26!=15: continue
        r=w>>16&31; hi=(w&0xffff)<<16
        for k in range(1,12):
            y=words[i+k]; q=y>>26
            if y>>21&31==r and q in(9,13,32,33,35,36,37,40,41,43):
                v=(hi+(y&0xffff if q==13 else lo16(y&0xffff)))&0xffffffff; out[v].append((i,i+k))
                if y>>16&31==r: break
    return out
U=uses(R); UT={}
def data(n,a,spread=64):
    """data address: through every use of it (or of a neighbour) in the reference code -> (address, votes, all votes)"""
    votes=collections.Counter()
    for d in sorted(range(-spread,spread+1),key=abs):
        for i,j in U.get(a+d,())[:12]:
            at,score,sec=find(n,B+4*i,10,(j-i)+14)
            if at is None or score<.75: continue
            p=(at-B)//4; x,y=W[n][p],W[n][p+j-i]
            if x>>26!=15 or y>>26!=R[j]>>26: continue
            v=(((x&0xffff)<<16)+(y&0xffff if y>>26==13 else lo16(y&0xffff)))&0xffffffff
            votes[v-d]+=1
        if sum(votes.values())>=3: break
    if not votes: return None,0,0
    v,c=votes.most_common(1)[0]; return v,c,sum(votes.values())
CODE=dict(DsCommand=0x80085C60,DsFlush=0x8008641C,DsIntToPos=0x800877D4,DsPosToInt=0x800878D8,DsSyncCallback=0x80088634,DsReadyCallback=0x80088648,
 DsGetSector=0x80087774,GameSync=0x80013288,Sleep=0x8003143C,VSync=0x800818B4,SpuPart=0x800815E4,SpuDone=0x800817D4,ReadBack=0x80012C64,VabBack=0x80012F18,
 BlackBars=0x8002B22C,MusicFade=0x800564AC,MusicTick=0x80056FF0,DrawSync=0x8008BC70,MusicOut=0x80057314,EchoOff=0x8007AAF4,LoadRoom=0x80046964,
 FlushCache=0x80090EB0,PickCut=0x8002BACC,FadeTo=0x8002B5E4,DoorStep=0x80013BD4,
 read_hook=0x80012C5C,vab_hook=0x80012F10,h_door_begin=0x80026118,h_nop=0x800262A8,h_load_room=0x800262C0,h_steps=0x80013AE8,h_fade1=0x8005652C,
 h_fade2=0x8005659C,h_fade3=0x800565E8,h_jump=0x800565F4,h_jumpto=0x8005660C,h_tick=0x8002A8AC,h_music_end=0x800572E8,h_black=0x8002A834,
 vbl=0x80082204,A=0x80045EBC,E=0x800285BC,G=0x8008C908,H=0x8008296C,APPLY=0x8002900C,F=0x8005A3F4,TABLE=0x80047EE0)
DATA=dict(GameMode=0x80092C11,FILES=0x800917D0,CD=0x800CD380,STAGE=0x800CC948,GSTATE=0x800C7CE4,FADEV=0x800D7C04,ANIMON=0x800D0761,RECORD=0x800C66C0,
 CUT=0x800C7D1E,FADECOUNT=0x800D7AC7,VSIZES=0x800C7C58,VCHECKS=0x800C66B0,RDTS=0x8009F6C8,
 T_rows=0x800A04FC,T_ems=0x800935DC,T_snd=0x8009F8B8,T_esnd=0x8009FF7C,T_doorid=0x80092C98,T_door=0x80092D08,T_bgm=0x800A05A4,T_sub=0x800A0624,T_stage=0x8009A8C0,
 FRAME=0x800C6750,D760=0x800D0760,BGMF=0x800D3BE8,T0=0x800CF71C,BGMNOW=0x800CF8CC,MASK=0x800D7D1C,STOPFL=0x800CC930,BGREQ=0x800BBE84,DOORW=0x800BBE80,DISP=0x800D7C00,MCOUNT=0x800D7AC4,MSTATE=0x800D7330,STOPF=0x800C7D08,GFLAGS=0x800C7D04,PLAYER=0x800CFBD8,PLTIMER=0x800CF79C,VCOUNT=0x800A5110)
if __name__=='__main__':
    res={}
    for n in NAMES[1:]:
        r=res[n]={}; weak=[]
        for k,a in CODE.items():
            v,s,sec=find(n,a)
            if s<.9 or s-sec<.08: weak.append(f'{k} {v and hex(v)} {s:.2f}/{sec:.2f}')
            r[k]=v
        for k,a in DATA.items():
            v,c,t=data(n,a)
            if c<1 or c<t*.7: weak.append(f'{k} {v and hex(v)} {c}/{t}')
            r[k]=v
        print(n,'unsure:',len(weak),'|','; '.join(weak))
    import json; json.dump(res,open(H/'map.json','w'))
