"""Tiny MIPS I assembler. Text in, bytes out. Labels, expressions, li/la/move/b/nop, %hi/%lo and
absolute loads (lw t0,SYMBOL -> lui at + lw)."""
import re, struct
R = {n: i for i, n in enumerate("zero at v0 v1 a0 a1 a2 a3 t0 t1 t2 t3 t4 t5 t6 t7 s0 s1 s2 s3 s4 s5 s6 s7 t8 t9 k0 k1 gp sp fp ra".split())}
IMM = dict(addi=8, addiu=9, slti=10, sltiu=11, andi=12, ori=13, xori=14)
MEM = dict(lb=32, lh=33, lwl=34, lw=35, lbu=36, lhu=37, lwr=38, sb=40, sh=41, swl=42, sw=43, swr=46)
RRR = dict(add=32, addu=33, sub=34, subu=35, **{'and': 36, 'or': 37, 'xor': 38, 'nor': 39}, slt=42, sltu=43)
SHI = dict(sll=0, srl=2, sra=3); SHV = dict(sllv=4, srlv=6, srav=7)
JUMPS = {'beq', 'bne', 'b', 'beqz', 'bnez', 'blez', 'bgtz', 'bltz', 'bgez', 'j', 'jal', 'jr', 'jalr'}
def reads(w):
    op, rs, rt = w >> 26, (w >> 21) & 31, (w >> 16) & 31
    if op == 0: return {rt} if (w & 63) < 4 else {rs} if (w & 63) in (8, 9) else {rs, rt}
    if op in (2, 3, 15): return set()
    if op in (4, 5) or op >= 40: return {rs, rt}
    if op == 16: return {rt} if rs == 4 else set()
    return {rs}
def check(out, src, origin):
    """a loaded register is not there yet for the next instruction"""
    def jump(i):
        w = out[i]; op = w >> 26
        if op in (1, 4, 5, 6, 7): return i + 1 + ((w & 0xffff) ^ 0x8000) - 0x8000, w >> 16 == 0x1000
        if op in (2, 3): return ((0x80000000 | (w & 0x3ffffff) << 2) - origin) // 4, True
        if op == 0 and (w & 63) in (8, 9): return None, True
    for i, w in enumerate(out):
        if src[i][2]: continue
        op = w >> 26
        if i and src[i - 1][1] and src[i][1]: raise SystemExit(f'line {src[i][0]}: jump behind a jump')
        if not (32 <= op <= 38 or (op == 16 and (w >> 21) & 31 == 0)): continue
        r = (w >> 16) & 31; nxt = [i + 1]
        if i and src[i - 1][1]:
            t, always = jump(i - 1); nxt = ([] if always else [i + 1]) + ([t] if t is not None else [])
        for k in nxt:
            if 0 <= k < len(out) and not src[k][2] and r and r in reads(out[k]) and not (op in (34, 38) and out[k] >> 26 in (34, 38)): raise SystemExit(f'line {src[i][0]}: register used right after loading it (line {src[k][0]})')
def assemble(text, origin, symbols=None):
    sym = dict(symbols or {}); lines = []
    for n, raw in enumerate(text.splitlines(), 1):
        l = re.sub(r'(;|#|//).*', '', raw).strip()
        while (m := re.match(r'([A-Za-z_.][\w.]*):\s*', l)): lines.append(('label', m[1], n)); l = l[m.end():]
        if not l: continue
        if (m := re.match(r'([A-Za-z_]\w*)\s*=\s*(.+)$', l)): lines.append(('set', m[1], m[2], n)); continue
        op, _, rest = l.partition(' '); args = [a.strip() for a in rest.split(',')] if rest.strip() else []
        lines.append(('op', op, args, n))
    def ev(e):
        v = eval(re.sub(r'%hi\((.+)\)', r'__hi(\1)', re.sub(r'%lo\((.+)\)', r'__lo(\1)', e)), {'__builtins__': {}},
                 {**sym, '__hi': lambda x: ((x + 0x8000) >> 16) & 0xffff, '__lo': lambda x: x & 0xffff})
        return v
    def size(op, a):
        if op == 'li':
            try: v = ev(a[1]) & 0xffffffff
            except NameError: return 2
            return 1 if (v < 0x10000 or v >= 0xffff8000 or not v & 0xffff) else 2
        if op == 'la': return 2
        if op in MEM and not a[1].endswith(')'): return 2
        if op == '.word': return len(a)
        if op == '.space': return ev(a[0]) // 4
        return 1
    for _ in range(3):
        pc = origin
        for l in lines:
            if l[0] == 'label': sym[l[1]] = pc
            elif l[0] == 'set':
                try: sym[l[1]] = ev(l[2])
                except NameError: pass
            else: pc += 4 * size(l[1], l[2])
    out = []; pc = origin; src = []
    I = lambda o, rs, rt, i: (o << 26) | (rs << 21) | (rt << 16) | (i & 0xffff)
    for l in lines:
        if l[0] != 'op': continue
        _, op, a, n = l
        try:
            w = []
            def br(t):
                d = (ev(t) - (pc + 4)) >> 2; assert -32768 <= d < 32768; return d
            if op == 'nop': w = [0]
            elif op == '.word': w = [ev(x) & 0xffffffff for x in a]
            elif op == '.space': w = [0] * (ev(a[0]) // 4)
            elif op == 'move': w = [(R[a[1]] << 21) | (R[a[0]] << 11) | 33]
            elif op == 'li':
                v = ev(a[1]) & 0xffffffff
                if size(op, a) == 2: w = [I(15, 0, R[a[0]], v >> 16), I(13, R[a[0]], R[a[0]], v)]
                elif v >= 0xffff8000: w = [I(9, 0, R[a[0]], v)]
                elif v < 0x10000: w = [I(13, 0, R[a[0]], v)]
                else: w = [I(15, 0, R[a[0]], v >> 16)]
            elif op == 'la':
                v = ev(a[1]); w = [I(15, 0, R[a[0]], (v + 0x8000) >> 16), I(9, R[a[0]], R[a[0]], v)]
            elif op == 'lui': w = [I(15, 0, R[a[0]], ev(a[1]))]
            elif op in IMM:
                v = ev(a[2]); assert -32768 <= v < 65536, v; w = [I(IMM[op], R[a[1]], R[a[0]], v)]
            elif op in MEM:
                if a[1].endswith(')'):
                    m = re.match(r'(.*)\((\w+)\)$', a[1]); v = ev(m[1] or '0')
                    assert -32768 <= v < 65536, v; w = [I(MEM[op], R[m[2]], R[a[0]], v)]
                else:
                    v = ev(a[1]); w = [I(15, 0, 1, (v + 0x8000) >> 16), I(MEM[op], 1, R[a[0]], v)]
            elif op in RRR: w = [(R[a[1]] << 21) | (R[a[2]] << 16) | (R[a[0]] << 11) | RRR[op]]
            elif op in SHI: w = [(R[a[1]] << 16) | (R[a[0]] << 11) | (ev(a[2]) << 6) | SHI[op]]
            elif op in SHV: w = [(R[a[2]] << 21) | (R[a[1]] << 16) | (R[a[0]] << 11) | SHV[op]]
            elif op in ('mult', 'multu', 'div', 'divu'): w = [(R[a[0]] << 21) | (R[a[1]] << 16) | {'mult':24,'multu':25,'div':26,'divu':27}[op]]
            elif op in ('mfhi', 'mflo'): w = [(R[a[0]] << 11) | {'mfhi':16,'mflo':18}[op]]
            elif op in ('beq', 'bne'): w = [I(4 if op == 'beq' else 5, R[a[0]], R[a[1]], br(a[2]))]
            elif op == 'b': w = [I(4, 0, 0, br(a[0]))]
            elif op in ('beqz', 'bnez'): w = [I(4 if op == 'beqz' else 5, R[a[0]], 0, br(a[1]))]
            elif op in ('blez', 'bgtz'): w = [I(6 if op == 'blez' else 7, R[a[0]], 0, br(a[1]))]
            elif op in ('bltz', 'bgez'): w = [I(1, R[a[0]], 0 if op == 'bltz' else 1, br(a[1]))]
            elif op in ('j', 'jal'): w = [((2 if op == 'j' else 3) << 26) | ((ev(a[0]) >> 2) & 0x3ffffff)]
            elif op == 'jr': w = [(R[a[0]] << 21) | 8]
            elif op == 'jalr': w = [(R[a[0]] << 21) | (31 << 11) | 9]
            elif op == 'mfc0': w = [(16 << 26) | (R[a[0]] << 16) | (ev(a[1]) << 11)]
            elif op == 'mtc0': w = [(16 << 26) | (4 << 21) | (R[a[0]] << 16) | (ev(a[1]) << 11)]
            else: raise ValueError('unknown op ' + op)
        except Exception as e: raise SystemExit(f'line {n}: {op} {a}: {e!r}')
        if op not in ('.word', '.space') and src and src[-1][1] and len(w) != 1: raise SystemExit(f'line {n}: {op} {a} takes {len(w)} instructions, but only one fits behind a jump')
        out += [x & 0xffffffff for x in w]; pc += 4 * len(w); src += [(n, op in JUMPS, op[0] == '.')] * len(w)
    check(out, src, origin)
    return struct.pack(f'<{len(out)}I', *out), sym
