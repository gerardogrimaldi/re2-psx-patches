"""Per-frame recorder living in the extra test RAM. Hooks the VBlank counter store."""
import struct,json,os
from conf import T
from asm import assemble
_D=json.load(open("fast.json"))["sym"]["DATA"] if os.path.exists("fast.json") else 0x80046580
CODE, DATA, HEAD = 0x80600000, 0x80610000, 0x8060F000
# (name, address, size) sampled every VBlank
FIELDS = [('state',T(0x800c7ce4)),('flags',T(0x800c7d04)),('stop',T(0x800c7d08)),('cd0',T(0x800cd380)),('left',T(0x800cd380)+12),('cd18',T(0x800cd380)+24),
          ('cd1c',T(0x800cd380)+28),('cdlba',T(0x800cd380)+40),('fade',T(0x800d7c04)),('disp',T(0x800d7c00)),('room',T(0x800d7330)),('dtask',T(0x800d0760)),
          ('bgmfade',T(0x800d3be8)),('t0',T(0x800cf71c)),('t1',T(0x800cf79c)),('bgmnow',T(0x800cf8cc)),('mask',T(0x800d7d1c)),('where',T(0x800cc948)),('cut',T(0x800cc948)+4),
          ('stopfl',T(0x800cc930)),('bgreq',T(0x800bbe84)),
          ('want',T(0x800cd380)+20),('smode',_D+0),('son',_D+4),('sst',_D+8),('sprod',_D+12),('scons',_D+16),('sbase',_D+28),('bright',T(0x800d7c00)),('mcount',T(0x800d7ac4))]
WORDS = 4 + len(FIELDS)          # counter, epc, ra-ish, door frame, fields...
SIZE = WORDS * 4
def source(hook_next, lui_at):
    s = f'''
    sw v1,0(at_)
    '''
    body = ['lui at,%hi(HEAD)', 'sw v1,%lo(HEAD+0x10)(at)', 'sw a0,%lo(HEAD+0x14)(at)', 'sw a1,%lo(HEAD+0x18)(at)', 'sw t0,%lo(HEAD+0x1c)(at)',
            'lw a0,%lo(HEAD)(at)', 'lw a1,%lo(HEAD+4)(at)', 'nop', 'beqz a1,skip', 'nop',
            'sw v0,0(a0)', 'mfc0 v1,14', 'nop', 'sw v1,4(a0)', 'sw ra,8(a0)',
            f'lui t0,%hi({T(0x800bbe80)})', f'lw t0,%lo({T(0x800bbe80)})(t0)', 'nop', 'srl v1,t0,24', 'sltiu v1,v1,0x80', 'bnez v1,noptr', 'move v1,zero',
            'lhu v1,0x22e(t0)', 'nop', 'noptr: sw v1,12(a0)']
    for i, (n, a) in enumerate(FIELDS):
        body += [f'lui t0,%hi({a&~3})', f'lw v1,%lo({a&~3})(t0)', 'nop', f'sw v1,{16+4*i}(a0)']
    body += [f'addiu a0,a0,{SIZE}', 'addiu a1,a1,-1', 'lui at,%hi(HEAD)', 'sw a0,%lo(HEAD)(at)', 'sw a1,%lo(HEAD+4)(at)',
             'skip: lui at,%hi(HEAD)', 'lw v1,%lo(HEAD+0x10)(at)', 'lw a0,%lo(HEAD+0x14)(at)', 'lw a1,%lo(HEAD+0x18)(at)', 'lw t0,%lo(HEAD+0x1c)(at)',
             f'j {hook_next}', f'.word {lui_at}']
    return '\n'.join(body)
HOOK = T(0x80082204)
def install(L):
    """keeps the hook that is there already and runs it afterwards"""
    w0, w1 = struct.unpack('<2I', L.read(HOOK, 8))
    if w0 == 0x08000000 | ((CODE & 0x0fffffff) >> 2): return 'already'
    assert w0 >> 26 == 2 and w1 >> 26 == 15, (hex(w0), hex(w1))
    nxt = 0x80000000 | ((w0 & 0x3ffffff) << 2)
    code, _ = assemble(source(nxt, w1), CODE, {'HEAD': HEAD})
    L.write(CODE, code); L.write(HEAD, bytes(32)); L.write(HOOK, struct.pack('<2I', 0x08000000 | ((CODE & 0x0fffffff) >> 2), w1)); return len(code)
def arm(L, frames): L.write(HEAD, struct.pack('<2I', DATA, frames))
def fetch(L):
    end, left = struct.unpack('<2I', L.read(HEAD, 8)); n = (end - DATA) // SIZE
    raw = L.read(DATA, n * SIZE); names = ['count', 'epc', 'ra', 'doorf'] + [f[0] for f in FIELDS]
    return [dict(zip(names, struct.unpack_from(f'<{WORDS}I', raw, i * SIZE))) for i in range(n)]
