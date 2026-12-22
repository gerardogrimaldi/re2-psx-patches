import sys,json; from pathlib import Path
sys.path.insert(0,sys.argv[1]); from mips import Image,Dis
ref=(Path('d00421/w/us1.exe').read_bytes()); n=sys.argv[2]; oth=(Path(n)/'w/us1.exe').read_bytes()
A=json.load(open(Path(n)/'w/profile.json'))['addr']
for a,c in [x.split(':') for x in sys.argv[3:]]:
    a=int(a,16); b=A[hex(a)]
    print('== ref',hex(a)); Dis(Image(ref[2048:],0x80010000)).show(a,int(c))
    print('== got',hex(b)); Dis(Image(oth[2048:],0x80010000)).show(b,int(c))
