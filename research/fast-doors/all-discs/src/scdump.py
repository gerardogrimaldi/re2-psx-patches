import sys,struct; sys.path.insert(0,'.')
from scd import *; from disc import Track; from doors import P
N={1:'end',2:'next',4:'evt_exec',6:'if',7:'else',8:'endif',9:'sleep',0x18:'gosub',0x19:'ret',0x13:'switch',0x14:'case',0x16:'eswitch',0x17:'goto',0x21:'ck',0x22:'set',0x23:'cmp',0x44:'ENEMY',0x57:'bgmtbl',0x3b:'door',0x68:'door4',0x2c:'aot',0x4e:'item',0x2d:'obj',0x1a:'break',0x1b:'for2',0x0f:'while',0x10:'ewhile',0x11:'do',0x12:'edwhile',0x15:'default'}
t=Track(sorted(P.glob('*.bin'))[0])
def dump(room,which,sub,only=None):
    d=t.file([n for n in t.files if n.endswith(f'ROOM{room}.RDT')][0]); off=struct.unpack_from('<23I',d,8); o=off[which]; s=subs(d,o)
    end=min([x for x in s if x>s[sub]]+[off[17] if which==16 else len(d)]); p=s[sub]; ind=0
    print(room,which,'subs',len(s),'sub',sub)
    while p<end:
        op=d[p]
        if op in(8,7): ind-=1
        print('  '*(ind+1)+f'{p-o:04x}',N.get(op,f'{op:02x}'),d[p+1:p+LEN[op]].hex())
        if op in(6,7): ind+=1
        p+=LEN[op]
        if op==1: break
dump(sys.argv[1],int(sys.argv[2]),int(sys.argv[3]))
