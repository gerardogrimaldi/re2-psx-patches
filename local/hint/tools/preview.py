import sys,struct,zlib; sys.path.insert(0,'local/hint'); sys.path.insert(0,'.')
import build as h
from pathlib import Path
out=sys.argv[1]; rows=[]
for serial,n in (('SLUS-00421',1),('SLUS-00592',2)):
    track=sorted(Path('dumped roms/Resident Evil 2 (USA)').rglob('*Disc %d*Track 1*.bin'%n))[0]
    disc=h.Track(track); px=disc.file('COMMON/DATA/ITEMALL.PIX'); st=disc.file('COMMON/DATA/ST0.TIM')
    pal=struct.unpack('<256H',st[532:1044]); data=h.read_pictures(track,serial)
    for k,i in enumerate(h.icons_of(serial)):
        orig=[pal[p] for p in px[i*1200:(i+1)*1200]]
        rec=data[k*632:(k+1)*632]; small=struct.unpack('<16H',rec[:32])
        new=[small[(rec[32+j//2]>>(4*(j&1)))&15] for j in range(1200)]
        rows.append((orig,new))
    print(serial,'pictures',len(h.icons_of(serial)),'end +0x%X'%(h.PICTURES_AT+len(data)),'steps',h.steps_of(serial)[1:],'code',4*len(h.build_code(serial,0x80030000)[0]))
S=3; PER=7; W=PER*(2*40+6)*S; H=((len(rows)+PER-1)//PER)*34*S
img=bytearray(W*H*3)
for n,(o,nw) in enumerate(rows):
    ox=(n%PER)*86*S; oy=(n//PER)*34*S
    for side,pic in enumerate((o,nw)):
        for y in range(30*S):
            for x in range(40*S):
                c=pic[(y//S)*40+x//S]; p=((oy+y)*W+ox+side*41*S+x)*3
                img[p:p+3]=bytes(((c&31)<<3,((c>>5)&31)<<3,((c>>10)&31)<<3))
raw=b''.join(b'\0'+bytes(img[y*W*3:(y+1)*W*3]) for y in range(H))
def chunk(t,d): return struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d))
Path(out).write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>2I5B',W,H,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b''))
