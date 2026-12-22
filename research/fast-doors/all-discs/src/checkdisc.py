"""every file of the new disc must be the same as on the old one; every sector must carry its own position and right checksums (sample)"""
import sys,struct,random,time; sys.path.insert(0,'.')
from concurrent.futures import ThreadPoolExecutor
from doors import P
from conf import C,M
from disc import Track
import sector
sys.path.insert(0,C['root']); from patch_re2_pause import fix_sector
a=time.time(); A=Track(sorted(P.glob('*.bin'))[0]); B=Track(sorted(__import__('pathlib').Path('../menu').glob('*Track 1*.bin'))[0]); bad=0
print('files',len(A.files),len(B.files),'same names',set(A.files)==set(B.files))
X=C['exe_name']; exe=A.file(X); xb=B.file(X); T=M(0x800917D0)-0x80010000+0x800; pos={l:n for n,(l,s) in A.files.items()}
for i in range(C['entries']):
    l=int.from_bytes(exe[T+8*i+4:T+8*i+7],'little'); m=int.from_bytes(xb[T+8*i+4:T+8*i+7],'little')
    if B.files[pos[l]][0]!=m or exe[T+8*i:T+8*i+4]!=xb[T+8*i:T+8*i+4] or exe[T+8*i+7]!=xb[T+8*i+7]: bad+=1; print('table entry',i,pos[l],m)
past=[pos.get(int.from_bytes(exe[T+8*i+4:T+8*i+7],'little')) for i in range(C['entries'],C['entries']+8)]
if sum(x is not None for x in past)>2: bad+=1; print('the file table is longer than',C['entries'],'entries:',past)
for n,(l,s) in A.files.items():
    if n in('ZNULL.DAT',X,'COMMON/BIN/CONFIG.BIN'): continue      # changed on purpose
    m,z=B.files[n]; c=(s+2047)//2048
    if z!=s: bad+=1; print('size',n)
    for i in range(0,c,2048):
        k=min(2048,c-i); x,y=bytearray(A.raw(l+i,k)),bytearray(B.raw(m+i,k))
        for q in(12,13,14): x[q::2352]=y[q::2352]=bytes(k)
        if x!=y: bad+=1; print('content',n,i); break
print('different files',bad,f'{time.time()-a:.1f}s','ZNULL',A.files['ZNULL.DAT'],B.files['ZNULL.DAT'])
N=B.size//2352; b2=0
for i in range(0,N,4096):
    k=min(4096,N-i); r=B.raw(i,k); mm=r[12::2352]; ss=r[13::2352]; ff=r[14::2352]
    for j in range(k):
        v=i+j+150
        if mm[j]!=sector.bcd(v//4500) or ss[j]!=sector.bcd(v//75%60) or ff[j]!=sector.bcd(v%75): b2+=1
print('sectors',N,'wrong position',b2); random.seed(1); b3=0
for l in random.sample(range(N),1500)+list(range(0,120)):
    r=B.raw(l)
    if r[18]&0x20 or r[16:2352]==bytes(2336): continue
    b3+=fix_sector(r)!=r
print('wrong checksums in the sample',b3,f'{time.time()-a:.1f}s')
if bad or b2 or b3: sys.exit('the new disc failed its check')
