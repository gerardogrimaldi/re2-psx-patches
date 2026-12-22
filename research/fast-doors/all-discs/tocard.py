"""tocard.py <source folder> <new folder on the card> : copy, then read it back from the card itself (not from the PC's memory) and compare"""
import sys,os,hashlib,ctypes as c,mmap,time; from pathlib import Path
src,dst=Path(sys.argv[1]),Path(sys.argv[2]); files=sorted(f for f in src.iterdir() if f.is_file()); t0=time.time()
if dst.exists() and '--replace' not in sys.argv: raise SystemExit('folder exists already, nothing done')
dst.mkdir(exist_ok=True); want={}
for f in files:
    h=hashlib.sha256()
    with open(f,'rb') as a, open(dst/f.name,'wb') as b:
        while d:=a.read(4<<20): h.update(d); b.write(d)
        b.flush(); os.fsync(b.fileno())
    want[f.name]=(h.hexdigest(),f.stat().st_size); print(f'copied {f.name} {time.time()-t0:.0f}s',flush=True)
k=c.WinDLL('kernel32',use_last_error=True); k.CreateFileW.restype=c.c_void_p; k.CreateFileW.argtypes=[c.c_wchar_p,c.c_uint32,c.c_uint32,c.c_void_p,c.c_uint32,c.c_uint32,c.c_void_p]
k.ReadFile.argtypes=[c.c_void_p,c.c_void_p,c.c_uint32,c.POINTER(c.c_uint32),c.c_void_p]; k.CloseHandle.argtypes=[c.c_void_p]; good=True
for n,(h0,size) in want.items():
    f=k.CreateFileW(str(dst/n),0x80000000,1,None,3,0x20000000|0x08000000,None); assert f and f!=c.c_void_p(-1).value,c.get_last_error()
    m=mmap.mmap(-1,4<<20); buf=(c.c_char*len(m)).from_buffer(m); got=c.c_uint32(); h=hashlib.sha256(); total=0
    while total<size:
        assert k.ReadFile(f,buf,len(m),c.byref(got),None),c.get_last_error()
        if not got.value: break
        h.update(m[:got.value]); total+=got.value
    k.CloseHandle(f); ok=h.hexdigest()==h0 and total==size; good&=ok; print(('same on the card: ' if ok else 'DIFFERENT: ')+n,total,f'{time.time()-t0:.0f}s',flush=True); del buf
print('ALL GOOD' if good else 'PROBLEM')
