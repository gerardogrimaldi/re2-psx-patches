"""Small MIPS R3000 disassembler with constant tracking, xrefs and function bounds."""
import struct, sys, re
from pathlib import Path
R = "zero at v0 v1 a0 a1 a2 a3 t0 t1 t2 t3 t4 t5 t6 t7 s0 s1 s2 s3 s4 s5 s6 s7 t8 t9 k0 k1 gp sp fp ra".split()
def sx(v): return ((v & 0xffff) ^ 0x8000) - 0x8000
class Image:
    def __init__(self, data, base):
        self.data, self.base = data, base
        self.end = base + len(data)
        n = len(data) // 4
        self.w = struct.unpack(f'<{n}I', data[:n * 4])
    def word(self, a): return self.w[(a - self.base) >> 2]
    def has(self, a): return self.base <= a < self.base + len(self.w) * 4
def dec(w, a):
    op = w >> 26; rs = (w >> 21) & 31; rt = (w >> 16) & 31; rd = (w >> 11) & 31; sh = (w >> 6) & 31; fn = w & 63; im = w & 0xffff
    if w == 0: return 'nop'
    if op == 0:
        n = {0:'sll',2:'srl',3:'sra'}.get(fn)
        if n: return f'{n} {R[rd]},{R[rt]},{sh}'
        n = {4:'sllv',6:'srlv',7:'srav'}.get(fn)
        if n: return f'{n} {R[rd]},{R[rt]},{R[rs]}'
        if fn == 8: return f'jr {R[rs]}'
        if fn == 9: return f'jalr {R[rs]}'
        if fn == 12: return f'syscall {w>>6:x}'
        if fn == 13: return f'break {w>>6:x}'
        n = {16:'mfhi',18:'mflo'}.get(fn)
        if n: return f'{n} {R[rd]}'
        n = {17:'mthi',19:'mtlo'}.get(fn)
        if n: return f'{n} {R[rs]}'
        n = {24:'mult',25:'multu',26:'div',27:'divu'}.get(fn)
        if n: return f'{n} {R[rs]},{R[rt]}'
        n = {32:'add',33:'addu',34:'sub',35:'subu',36:'and',37:'or',38:'xor',39:'nor',42:'slt',43:'sltu'}.get(fn)
        if n:
            if n in ('addu','or') and rt == 0: return f'move {R[rd]},{R[rs]}'
            if n in ('addu',) and rs == 0: return f'move {R[rd]},{R[rt]}'
            return f'{n} {R[rd]},{R[rs]},{R[rt]}'
    if op == 1:
        n = {0:'bltz',1:'bgez',16:'bltzal',17:'bgezal'}.get(rt)
        if n: return f'{n} {R[rs]},{a+4+sx(im)*4:08x}'
    if op in (2, 3): return f"{'j' if op==2 else 'jal'} {(a&0xf0000000)|((w&0x3ffffff)<<2):08x}"
    if op in (4, 5):
        if op == 4 and rs == rt == 0: return f'b {a+4+sx(im)*4:08x}'
        return f"{'beq' if op==4 else 'bne'} {R[rs]},{R[rt]},{a+4+sx(im)*4:08x}"
    if op in (6, 7): return f"{'blez' if op==6 else 'bgtz'} {R[rs]},{a+4+sx(im)*4:08x}"
    if op in (8, 9, 10, 11):
        if op == 9 and rs == 0: return f'li {R[rt]},{sx(im)}' + (f' ;{sx(im)&0xffffffff:#x}' if abs(sx(im)) > 9 else '')
        return f"{ {8:'addi',9:'addiu',10:'slti',11:'sltiu'}[op]} {R[rt]},{R[rs]},{sx(im)}"
    if op in (12, 13, 14):
        if op == 13 and rs == 0: return f'li {R[rt]},{im:#x}'
        return f"{ {12:'andi',13:'ori',14:'xori'}[op]} {R[rt]},{R[rs]},{im:#x}"
    if op == 15: return f'lui {R[rt]},{im:#x}'
    n = {32:'lb',33:'lh',34:'lwl',35:'lw',36:'lbu',37:'lhu',38:'lwr',40:'sb',41:'sh',42:'swl',43:'sw',46:'swr',50:'lwc2',58:'swc2'}.get(op)
    if n: return f"{n} {R[rt] if op < 50 else 'gte%d'%rt},{sx(im)}({R[rs]})"
    if op == 16: return f'cop0 {w:08x}'
    if op == 18:
        if rs == 0: return f'mfc2 {R[rt]},{rd}'
        if rs == 2: return f'cfc2 {R[rt]},{rd}'
        if rs == 4: return f'mtc2 {R[rt]},{rd}'
        if rs == 6: return f'ctc2 {R[rt]},{rd}'
        return f'gte {w&0x1ffffff:07x}'
    return f'.word {w:08x}'
STORE = (40, 41, 42, 43, 46, 58)
class Dis:
    def __init__(self, *images, names=None, gp=None):
        self.im = list(images); self.names = names or {}; self.gp = gp; self._x = None
    def img(self, a):
        for i in self.im:
            if i.has(a): return i
    def word(self, a):
        i = self.img(a); return i.word(a) if i else None
    def name(self, a): return self.names.get(a, '')
    def line(self, a, st):
        w = self.word(a)
        if w is None: return None
        t = dec(w, a); note = ''
        op = w >> 26; rs = (w >> 21) & 31; rt = (w >> 16) & 31; rd = (w >> 11) & 31; im = w & 0xffff
        if op == 15: st[rt] = im << 16
        elif op == 9 and st.get(rs) is not None and rs != 29:
            v = (st[rs] + sx(im)) & 0xffffffff; note = f'{v:08x}' if v >= 0x1000 else ''; st[rt] = v
        elif op == 13 and st.get(rs) is not None:
            v = st[rs] | im; note = f'{v:08x}' if v >= 0x1000 else ''; st[rt] = v
        elif 32 <= op <= 46:
            if st.get(rs) is not None and rs != 29: note = f'[{(st[rs]+sx(im))&0xffffffff:08x}]'
            if op < 40 and rt: st[rt] = None
        elif op == 0:
            if (w & 63) == 33 and rt == 0: st[rd] = st.get(rs)
            elif (w & 63) == 33 and rs != 0 and rt != 0:
                st[rd] = st.get(rs) if st.get(rs) and st[rs] >= 0x10000 else (st.get(rt) if st.get(rt) and st[rt] >= 0x10000 else None)
                if st[rd]: st[rd] = st[rd]
            elif rd: st[rd] = None
        elif op in (8, 10, 11, 12, 14): st[rt] = None
        elif op in (2, 3):
            tgt = (a & 0xf0000000) | ((w & 0x3ffffff) << 2); note = self.name(tgt)
        if op == 0 and rd == 0: pass
        st[0] = 0
        m = re.match(r'\[?([0-9a-f]{8})\]?$', note)
        if m and int(m[1], 16) in self.names: note += ' ' + self.names[int(m[1], 16)]
        return f'{a:08x} {w:08x}  {t:<34}{"; " + note if note else ""}'
    def show(self, a, n=None, end=None):
        if end is None: end = a + 4 * n
        st = {0: 0}
        # branch targets inside range
        tg = set()
        for x in range(a, end, 4):
            w = self.word(x)
            if w is None: break
            op = w >> 26
            if op in (1, 4, 5, 6, 7): tg.add(x + 4 + sx(w & 0xffff) * 4)
            if op == 2: tg.add((x & 0xf0000000) | ((w & 0x3ffffff) << 2))
        for x in range(a, end, 4):
            l = self.line(x, st)
            if l is None: print(f'{x:08x} --'); break
            if x in tg: print(f'  L{x:08x}:' + (f' <{self.name(x)}>' if self.name(x) else ''))
            print(l)
            w = self.word(x - 4) if x > a else 0
            # after a call delay slot forget caller-saved
            if w and (w >> 26) == 3:
                for r in range(1, 16): st[r] = None
                st[24] = st[25] = None
    def func(self, a):
        """(start, end) of the function containing a: from previous jr ra+8 (heuristic)"""
        i = self.img(a); s = a
        while s > i.base:
            if self.word(s - 8) == 0x03e00008: break
            s -= 4
        while self.word(s) == 0: s += 4
        e = a
        while e < i.end - 4 and self.word(e) != 0x03e00008: e += 4
        return s, e + 8
    def callers(self, a, ops=(2, 3)):
        out = []
        for i in self.im:
            for k, w in enumerate(i.w):
                if (w >> 26) in ops and (((i.base + k * 4) & 0xf0000000) | ((w & 0x3ffffff) << 2)) == a: out.append(i.base + k * 4)
        return out
    def refs(self, *targets, span=24):
        """places that form or access target through lui + low half"""
        res = {t: [] for t in targets}; T = set(targets)
        for i in self.im:
            hi = {}
            for k, w in enumerate(i.w):
                a = i.base + k * 4; op = w >> 26; rs = (w >> 21) & 31; rt = (w >> 16) & 31; im = w & 0xffff
                if op == 15: hi[rt] = (im << 16, a); continue
                if op in (8, 9, 13) or 32 <= op <= 46 or op in (50, 58):
                    if rs in hi and a - hi[rs][1] <= span * 4:
                        v = (hi[rs][0] + (im if op == 13 else sx(im))) & 0xffffffff
                        if v in T: res[v].append((a, dec(w, a).split()[0]))
                if self.gp and rs == 28 and (op == 9 or 32 <= op <= 46):
                    v = (self.gp + sx(im)) & 0xffffffff
                    if v in T: res[v].append((a, dec(w, a).split()[0] + ' gp'))
        return res
    def words_at(self, *vals):
        out = {v: [] for v in vals}; S = set(vals)
        for i in self.im:
            for k, w in enumerate(i.w):
                if w in S: out[w].append(i.base + k * 4)
        return out
