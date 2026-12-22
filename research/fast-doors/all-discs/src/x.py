"""x.py f:ADDR (whole function) | s:ADDR:COUNT | c:ADDR (callers) | r:ADDR (refs) | w:VAL (word search)"""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent))
from mips import *
W = Path(__file__).parent
raw = (W / 'us1.exe').read_bytes()
main = Image(raw[2048:], 0x80010000)
names = {}
nf = W / 'names.txt'
if nf.exists():
    for l in nf.read_text().splitlines():
        if l.strip() and not l.startswith('#'):
            a, n = l.split(None, 1); names[int(a, 16)] = n.strip()
d = Dis(main, names=names)
if __name__ == '__main__':
    for spec in sys.argv[1:]:
        k, *r = spec.split(':'); a = int(r[0], 16)
        if k == 'f':
            s, e = d.func(a); print(f'===== {s:08x}-{e:08x} {names.get(s,"")}'); d.show(s, end=e)
        elif k == 's': print('=====', r[0]); d.show(a, int(r[1]))
        elif k == 'c':
            print('callers', r[0], names.get(a, ''))
            for c in d.callers(a): s, e = d.func(c); print(f'   {c:08x} in {s:08x} {names.get(s,"")}')
        elif k == 'r':
            print('refs', r[0], names.get(a, ''))
            for c, o in d.refs(a)[a]: s, e = d.func(c); print(f'   {c:08x} {o:6} in {s:08x} {names.get(s,"")}')
        elif k == 'w': print('words', r[0], [f'{x:08x}' for x in d.words_at(a)[a]])
        elif k == 'd':
            n = int(r[1]); o = a - 0x80010000 + 2048
            for i in range(0, n, 16): print(f'{a+i:08x} {raw[o+i:o+i+16].hex(" ",4)}')
