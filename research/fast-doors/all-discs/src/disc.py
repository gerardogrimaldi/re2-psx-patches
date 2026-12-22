"""ISO9660 reader over a raw 2352 track."""
import struct
from pathlib import Path
class Track:
    def __init__(self, path):
        self.f = open(path, 'rb'); self.size = Path(path).stat().st_size
        root = self.read(16, 2048)[156:190]
        self.files = {}
        self._walk(struct.unpack_from('<I', root, 2)[0], struct.unpack_from('<I', root, 10)[0], '')
    def raw(self, lba, n=1):
        self.f.seek(lba * 2352); return self.f.read(2352 * n)
    def read(self, lba, size):
        n = (size + 2047) // 2048; r = self.raw(lba, n)
        return b''.join(r[i * 2352 + 24:i * 2352 + 2072] for i in range(n))[:size]
    def _walk(self, l, s, p):
        d = self.read(l, s); i = 0
        while i < len(d):
            n = d[i]
            if not n: i = (i // 2048 + 1) * 2048; continue
            r = d[i:i + n]; i += n; nm = r[33:33 + r[32]]
            if nm in (b'\0', b'\1'): continue
            nm = nm.decode('ascii', 'replace').split(';')[0]
            L, S = struct.unpack_from('<I', r, 2)[0], struct.unpack_from('<I', r, 10)[0]
            if r[25] & 2: self._walk(L, S, p + nm + '/')
            else: self.files[p + nm] = (L, S)
    def file(self, name): return self.read(*self.files[name])
