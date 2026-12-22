import sys,struct; exec(open('map.py').read().split("if __name__=='__main__':")[0].replace('Path(__file__).parent','Path(".")'))
exec(open('map2.py').read() if False else "")
def lo16(x): return x-65536 if x&0x8000 else x
def refs(n,lo,hi):
    w=W[n]; out=[]
    for i,x in enumerate(w[:(0x80096000-B)//4]):
        if x>>26==15:
            r=x>>16&31
            for k in range(1,8):
                y=w[i+k]
                if y>>21&31==r and y>>26 in(9,32,33,35,36,37,40,41,43):
                    v=(((x&0xffff)<<16)+lo16(y&0xffff))&0xffffffff
                    if lo<=v<hi: out.append((hex(B+4*(i+k)),hex(v)))
                    break
    return out
