import sys,struct; a=sys.argv[1:]; sys.path.insert(0,'src'); from mips import dec
for spec in a:
    n,s,c=spec.split(':'); w=open(n,'rb').read(); s=int(s,16)
    print('==',n,hex(s))
    for i in range(int(c)):
        x=s+4*i; print(f'{x:08x} {dec(struct.unpack_from("<I",w,x-0x80010000+0x800)[0],x)}')
