import sys,struct; sys.path.insert(0,'fastdoors')
from disc import Track; from pathlib import Path
def exe(n,serial):
    t=Track(sorted(Path('dumped roms/Resident Evil 2 (USA)').rglob('*Disc %d*Track 1*.bin'%n))[0])
    name=[f for f in t.files if f.replace('_','').replace('.','').endswith(serial.replace('-',''))][0]
    d=t.file(name)[0x800:]; return struct.unpack('<%dI'%(len(d)//4),d[:len(d)//4*4])
E1=exe(1,'SLUS-00421'); E2=exe(2,'SLUS-00592')
def mask(w):
    op=w>>26
    if op in (2,3): return w&0xFC000000
    if op in (15,9,13) or op>=32: return w&0xFFFF0000
    return w
M1=[mask(w) for w in E1]; M2=[mask(w) for w in E2]
def refs(E,target):
    """(index of instruction, index of its lui) that compute target"""
    out=[]
    for i,w in enumerate(E):
        op=w>>26
        if op in (9,13) or op>=32:
            base=(w>>21)&31; imm=w&0xFFFF; imm-=0x10000 if imm&0x8000 and op!=13 else 0
            for j in range(i-1,max(i-8,-1),-1):
                v=E[j]
                if v>>26==15 and (v>>16)&31==base:
                    if (((v&0xFFFF)<<16)+imm)&0xFFFFFFFF==target: out.append((i,j))
                    break
    return out
def value(E,i,j):
    w=E[i]; imm=w&0xFFFF; imm-=0x10000 if imm&0x8000 and w>>26!=13 else 0
    return (((E[j]&0xFFFF)<<16)+imm)&0xFFFFFFFF
def to421(target,width=10):
    found={}
    for i,j in refs(E2,target):
        sig=M2[i-width:i+width]
        hits=[k for k in range(width,len(M1)-width) if M1[k]==sig[width] and M1[k-width:k+width]==sig]
        if len(hits)==1:
            k=hits[0]; a=value(E1,k,k-(i-j)); found[a]=found.get(a,0)+1
    return {hex(a):n for a,n in found.items()}, len(refs(E2,target))
for name,a in [('TEXT_LIST',0x800DA830),('CHARACTER',0x800CC5A2),('FLAGS',0x800CC5AC),('EVENTS',0x800CC748),('TAKEN',0x800CC7B0),('LATE',0x800CC7D0),
               ('DOORS',0x800CC928),('GROUP3',0x800CC728),('STAGE',0x800CC710),('INV',0x800CC930),('STATE',0x800C7AAC),('BUFFER',0x800C6518),('FLAGTABLE',0x8009FC40),
               ('WARP_REC',0x800C6488),('WARP_BYTE',0x800D70F0),('WARP_STATE',0x800C7AD0)]:
    print(name,hex(a),to421(a))
