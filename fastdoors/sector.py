"""Raw Mode 2 Form 1 sectors, quick (whole rows as big numbers)."""
import struct
from operator import itemgetter
def _edc8():
    t = []
    for i in range(256):
        for _ in range(8): i = (i >> 1) ^ (0xD8018001 if i & 1 else 0)
        t.append(i)
    return t
T8 = _edc8(); T16 = [T8[T8[i & 255] ^ (i >> 8)] ^ (T8[i & 255] >> 8) if 0 else 0 for i in range(1)]
def _edc16():
    r = []
    for i in range(65536):
        c = i
        c = (c >> 8) ^ T8[c & 255]; c = (c >> 8) ^ T8[c & 255]; r.append(c)
    return r
T16 = _edc16()
def edc(b):
    c = 0; t = T16
    for w in struct.unpack(f'<{len(b)//2}H', b): c ^= w; c = (c >> 16) ^ t[c & 0xffff]
    return c
GF = [(i << 1) ^ (0x11d if i & 0x80 else 0) for i in range(256)]
INV = bytearray(256)
for i in range(256): INV[i ^ GF[i]] = i
INV = bytes(INV)
def _m(n): return int.from_bytes(b'\x7f' * n, 'little'), int.from_bytes(b'\x01' * n, 'little')
P7, P1 = _m(86); Q7, Q1 = _m(52)
QI = itemgetter(*[((k >> 1) * 86 + (k & 1) + 88 * m) % 2236 for m in range(43) for k in range(52)])
def _par(rows, n, m7, m1):
    a = b = 0
    for r in rows:
        a ^= r; b ^= r; a = ((a & m7) << 1) ^ (((a >> 7) & m1) * 0x1d)
    a = ((a & m7) << 1) ^ (((a >> 7) & m1) * 0x1d) ^ b
    p = a.to_bytes(n, 'little').translate(INV)
    return p + (int.from_bytes(p, 'little') ^ b).to_bytes(n, 'little')
SYNC = b'\0' + b'\xff' * 10 + b'\0'
bcd = lambda v: (v // 10) << 4 | v % 10
def make(lba, data, sub=b'\0\0\x08\0'):
    """full 2352 byte sector for a position on the disc"""
    a = lba + 150; body = sub + sub + data; body += struct.pack('<I', edc(body)); src = b'\0\0\0\0' + body; I = int.from_bytes
    p = _par([I(src[i:i+86], 'little') for i in range(0, 2064, 86)], 86, P7, P1); s2 = src + p; q = bytes(QI(s2))
    return SYNC + bytes((bcd(a // 4500), bcd(a // 75 % 60), bcd(a % 75), 2)) + body + p + _par([I(q[i:i+52], 'little') for i in range(0, 2236, 52)], 52, Q7, Q1)
def block(a):
    lba, data = a; return b''.join(make(lba + i // 2048, data[i:i+2048]) for i in range(0, len(data), 2048))
if __name__ == '__main__':
    import sys, time; sys.path.insert(0, '.')
    from conf import C; sys.path.insert(0, C['root']); from patch_re2_pause import fix_sector
    from disc import Track; from doors import P
    t = Track(sorted(P.glob('*.bin'))[0]); bad = 0; a = time.time(); L = [30, 5000, 40000, 69345, 262757, 100, 77000]
    for l in L:
        r = t.raw(l); m = make(l, r[24:2072], r[16:20]); bad += m != r; assert fix_sector(m) == m
    print('different from the real disc:', bad); a = time.time()
    for _ in range(300): make(5, r[24:2072])
    print('ms per sector', (time.time() - a) / 300 * 1000)
