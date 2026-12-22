"""LZ packer made for a small, quick MIPS unpacker.
Token byte: O LLL MMMM.  O=1: 16 bit distance, O=0: 8 bit distance (distance-1 stored).
LLL literals (7: one more byte is added, 255 there means a 16 bit count follows).
MMMM match length-3 (15: same extension).
The packed data lies at the end of the place where the file belongs. When the writing position meets the
reading position, the rest is stored as it is and already in place: nothing outside the file is touched."""
import struct
def matches(d, chain=6):
    """best (length, distance) for near and far matches at every position, found lazily"""
def pack(d, chain=8):
    n = len(d); head = {}; prev = [0] * n; toks = []; lit = 0; i = 0; lim = n - 3
    def find(i):
        best = 2; dist = 0; k = d[i:i+3]; j = head.get(k, -1); c = chain
        while j >= 0 and i - j <= 65535 and c:
            if d[j+best:j+best+1] == d[i+best:i+best+1]:
                l = 3
                while l < 8192 and d[j+l:j+l+16] == d[i+l:i+l+16] and i + l + 16 <= n: l += 16
                while i + l < n and d[j+l] == d[i+l]: l += 1
                gain = l - (0 if i - j <= 256 else 1); bg = best - (0 if dist <= 256 else 1)
                if gain > bg or not dist: best, dist = l, i - j
                if l >= 512: break
            j = prev[j] - 1; c -= 1
        if dist > 256 and best < 4: return 0, 0
        return (best, dist) if dist else (0, 0)
    def put(i):
        if i < lim + 1:
            k = d[i:i+3]; prev[i] = head.get(k, -1) + 1; head[k] = i
    def emit(ls, le, m, dist): toks.append((ls, le, m, dist))
    while i < n:
        l, dist = find(i) if i < lim else (0, 0)
        if not l: put(i); i += 1; continue
        put(i)
        while i + 1 < lim and l < 64:   # lazy
            l2, d2 = find(i + 1)
            if l2 > l: i += 1; l, dist = l2, d2; put(i)
            else: break
        emit(lit, i, l, dist)
        for k in range(i + 1, min(i + l, lim)): put(k)
        i += l; lit = i
    return finish(d, toks)
def coded(d, tok, far=False):
    ls, le, m, dist = tok; out = bytearray(); L = le - ls; ln = min(L, 7); mm = m - 3; mn = min(mm, 15); far = far or dist > 256
    out.append((0x80 if far else 0) | ln << 4 | mn)
    if ln == 7:
        if L - 7 < 255: out.append(L - 7)
        else: out.append(255); out.extend(struct.pack('<H', L))
    out.extend(d[ls:le]); out.extend(struct.pack('<H', dist) if far else bytes((dist - 1,)))
    if mn == 15:
        if mm - 15 < 255: out.append(mm - 15)
        else: out.append(255); out.extend(struct.pack('<H', m))
    return out
def finish(d, toks):
    """packs up to the point where most is saved; that number of bytes must be a multiple of 4"""
    code = [coded(d, t) for t in toks]; waste = 0
    for _ in range(4):
        out = used = best = cut = 0
        for i, t in enumerate(toks):
            out = t[1] + t[2]; used += len(code[i])
            if out - used > best: best = out - used; cut = i + 1
        if best % 4 == 0: break
        for i in range(cut):                 # lose 1 to 3 bytes: write a short distance the long way
            if best % 4 == 0: break
            if toks[i][3] <= 256 and not code[i][0] & 0x80: code[i] = coded(d, toks[i], True); best -= 1
    assert best % 4 == 0, best
    return b''.join(code[:cut]) + d[toks[cut-1][1] + toks[cut-1][2]:] if cut else bytes(d)
def unpack(s, n):
    """in place, just like the game does it; n = size of the file"""
    b = bytearray(n); r = n - len(s); b[r:] = s; o = 0; assert r % 4 == 0
    while o != r:
        assert o < r; t = b[r]; r += 1; L = t >> 4 & 7
        if L == 7:
            x = b[r]; r += 1
            if x < 255: L = 7 + x
            else: L = b[r] | b[r+1] << 8; r += 2
        b[o:o+L] = b[r:r+L]; r += L; o += L; m = t & 15
        if t & 0x80: dist = b[r] | b[r+1] << 8; r += 2
        else: dist = b[r] + 1; r += 1
        if m == 15:
            x = b[r]; r += 1
            if x < 255: m = 15 + x
            else: m = (b[r] | b[r+1] << 8) - 3; r += 2
        m += 3; assert 0 < dist <= o and o + m <= r, (o, m, r)
        if dist >= m: b[o:o+m] = b[o-dist:o-dist+m]
        else:
            for k in range(m): b[o+k] = b[o+k-dist]
        o += m
    return bytes(b)
