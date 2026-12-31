"""TEST ONLY: "what next" hint for all four versions.

Shows the next item's picture and where to get it, on discs with the clock, fast
doors and a HINTS ON/OFF line on the Option screen. The routes are in routes.py.
Pictures are read from your own disc while building; none are stored here.

    python local/hint/build.py [--source folder] [--output new folder] [--game version] [--disc 1|2]

The output folder is "Hint Patched" unless given; without --game and --disc it builds all eight discs.
"""
import shutil
import struct
import sys
from collections import Counter
from math import hypot
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for _path in (str(ROOT), str(ROOT / 'local' / 'hint')):
    if _path not in sys.path:
        sys.path.append(_path)

import patch_re2_clock as clock          # noqa: E402
import patch_re2_option as option        # noqa: E402
import patch_re2_pause as base           # noqa: E402
from fastdoors.disc import Track         # noqa: E402
from routes import ROUTES, BRING, NEVER, ANY, EVENT, ITEM, GONE, DOOR, HAVE, LATE, STAGE, FLAG3   # noqa: E402
from routes import WARN_ITEMS, BOX_FOR_NOW, FINISHED, FAR   # noqa: E402

RESERVE = 0xF000                          # heap bytes for clock, menu lines and hint
# Offsets from the start of that area (the Option screen code is at 0x4500..0x4C00).
CODE_AT, TABLE_AT, STRINGS_AT, CACHE_AT, PACKETS_AT, PICTURES_AT = 0x1100, 0x1900, 0x1D00, 0x3500, 0x4C00, 0x6640
FRAME_AT = 0xD400                         # the silver frame, one set of packets per screen page
NEEDS_AT, NAMES_AT = 0xE800, 0xEB00       # what each step needs carried, and the warning lines
HIDDEN_AT = 0x5F9                         # set by HINTS OFF on the Option screen

# Game memory. In all eight programs these sit at the same distance from the flags word
# (flags, state and the print routine are clock.VARIANTS'); the other four are per program.
SAVE = dict(character=-0x0A, stage=0x164, group3=0x17C, events=0x19C,     # events and taken: script
            taken=0x204, late_taken=0x224, doors=0x37C, inventory=0x384)  # flag groups 4 and 8
# buffer: which frame buffer is drawn. draw: the game's two buffer setups, 152 bytes apart,
# +10 is the line that buffer draws at (buffer 0 draws at line 240 while line 0 is on screen).
OWN = {serial: dict(buffer=buffer, draw=draw, text_list=text_list) for serial, buffer, draw, text_list in (
    ('SLUS-00421', 0x800C6750, 0x800D7AC8, 0x800DAA70), ('SLUS-00592', 0x800C6518, 0x800D7888, 0x800DA830),
    ('SLUS-00748', 0x800CE5E0, 0x800DFAE0, 0x800E2AB0), ('SLUS-00756', 0x800CE598, 0x800DFA98, 0x800E2A68),
    ('SLPS-01222', 0x800C7278, 0x800D85F8, 0x800DB5A0), ('SLPS-01223', 0x800C7080, 0x800D83F8, 0x800DB3A0),
    ('SLPS-01510', 0x800CEF50, 0x800E0448, 0x800E3418), ('SLPS-01511', 0x800CEFF8, 0x800E04F0, 0x800E34C0))}
GAME = {serial: dict(OWN[serial], state=variant['state'], flags=variant['flags'], print=variant['print_text'],
                     **{name: variant['flags'] + at for name, at in SAVE.items()})
        for serial, variant in clock.VARIANTS.items()}
# The room scripts place the same key items and locks in every version, so each disc takes
# the routes of the plain USA disc of its character.
USA_DISC = dict(zip(clock.VARIANTS, ('SLUS-00421', 'SLUS-00592') * 4))
SLOTS = 11

ROW, HALF = 40, 20                        # picture width, pixels per packet
NODES, NODE = 60, 56                      # 30 rows x 2 halves; tag + 13 words
COPY = NODES * NODE
LEFT, TOP, TEXT_X = 16, 15, 66
# The warning shares the clock's line, against the right edge. The font is about 12 pixels a
# letter and the clock ends near x 180, so a warning has at most 10 letters.
WARN_Y, WARN_RIGHT, WARN_LETTER, WARN_FROM = 216, 308, 12, 150
WARN_COLOUR, BOX_COLOUR = 0x6430B0F0, 0x6450E060   # command, B, G, R: amber, green
EDGE, ROUND = 4, 6                        # frame width and outer corner radius, pixels
PICTURE = 32 + 600                        # 16 colours, then 40x30 at half a byte each

REG = option.REGISTERS


def assemble(origin, lines):
    """option.assemble plus the shifts this code needs."""
    shifts = {'sll': 0, 'srl': 2}
    plain, extra, position = [], {}, 0
    for line in lines:
        if isinstance(line, str):
            plain.append(line)
            continue
        op = line[0]
        if op in shifts:
            extra[position] = (REG[line[2]] << 16) | (REG[line[1]] << 11) | (line[3] << 6) | shifts[op]
            line = ('nop',)
        elif op == 'srlv':
            extra[position] = (REG[line[3]] << 21) | (REG[line[2]] << 16) | (REG[line[1]] << 11) | 6
            line = ('nop',)
        plain.append(line)
        position += 1
    code, labels = option.assemble(origin, plain)
    for index, word in extra.items():
        code[index] = word
    return code, labels


def steps_of(serial):
    """Both scenarios of a disc in one list, the second one after the first."""
    (first, who1), (second, who2) = ROUTES[USA_DISC[serial]]
    rows = [(row, who1) for row in first] + [(row, who2) for row in second]
    return rows, len(first), len(rows)


def needs_of(serial):
    """(first step, item, unless kind, unless number, text number, last step) rows, the lines
    they print and how many of those are amber: the rest are green. Amber rows come first."""
    rows, count_a, count = steps_of(serial)
    amber, green = [], []
    for start, end in ((0, count_a), (count_a, count)):
        wanted = {}
        for index in range(start, end):
            for item, (kind, n) in rows[index][0][7]:
                if item in WARN_ITEMS:
                    amber.append((index, item, kind, n, BRING[item], index))
                    wanted.setdefault(item, []).append(index)
        for item, at in wanted.items():
            if item in BOX_FOR_NOW:
                for previous, following in zip([start - 1] + at, at):
                    if following - FAR >= previous + 1:
                        green.append((previous + 1, item, NEVER, 0, BOX_FOR_NOW[item], following - FAR))
            if item in FINISHED and at[-1] + 1 < end:
                green.append((at[-1] + 1, item, NEVER, 0, FINISHED[item], end - 1))
    ambers = sorted({row[4] for row in amber})
    texts = ambers + sorted({row[4] for row in green})
    return [row[:4] + (texts.index(row[4]), row[5]) for row in amber + green], texts, len(ambers)


def icons_of(serial):
    return sorted({row[3] for row, _ in steps_of(serial)[0]})


def build_code(serial, original_target):
    space, game = clock.VARIANTS[serial]['space'], GAME[serial]
    CODE, TABLE, STRINGS, CACHE, PACKETS, PICTURES, HIDDEN = (
        space + at for at in (CODE_AT, TABLE_AT, STRINGS_AT, CACHE_AT, PACKETS_AT, PICTURES_AT, HIDDEN_AT))
    STATE, CHARACTER, FLAGS, PRINT = game['state'], game['character'], game['flags'], game['print']
    EVENTS, TAKEN, DOORS, GROUP3 = game['events'], game['taken'], game['doors'], game['group3']
    LATE_TAKEN, STAGE_NOW, INVENTORY = game['late_taken'], game['stage'], game['inventory']
    BUFFER, TEXT_LIST = game['buffer'], game['text_list']
    _, count_a, count = steps_of(serial)
    ambers = needs_of(serial)[2]
    frame_data, frame_size, frame_last = frames(space)
    last_words = frame_data[frame_last + 3]

    def load(register, address, op='lw', via='at'):
        return option.access(op, register, address, via)

    def address(register, value):
        return option.address_of(register, value)

    def print_line(y, extra):
        return [('addiu', 'a0', 'zero', TEXT_X), ('addiu', 'a1', 'zero', y), ('addu', 'a2', 'zero', 'zero'),
                ('addiu', 'a3', 'zero', 0x4000),
                ('sll', 't0', 's1', 5), ('sll', 't1', 's1', 4), ('addu', 't0', 't0', 't1'),   # step * 48
                *address('t1', STRINGS + extra), ('addu', 't0', 't0', 't1'),
                ('sw', 't0', 16, 'sp'), ('jal', PRINT), ('nop',)]

    lines = [
        'main',
        ('addiu', 'sp', 'sp', -40), ('sw', 's3', 20, 'sp'), ('sw', 's2', 24, 'sp'), ('sw', 'ra', 36, 'sp'), ('sw', 's0', 32, 'sp'), ('sw', 's1', 28, 'sp'),
        ('addu', 's0', 'zero', 'zero'), ('addiu', 's1', 'zero', -1),
        *load('t0', HIDDEN, 'lbu'), ('nop',), ('bne', 't0', 'zero', 'run'), ('nop',),
        # Only while playing (state bit 30 set) and not on the status screen
        # (bit 14 clear).
        *load('t0', STATE), ('lui', 't1', 0x4000), ('ori', 't2', 't1', 0x4000), ('and', 't0', 't0', 't2'),
        ('bne', 't0', 't1', 'run'), ('nop',),
        # s0 walks this scenario's steps up to s3; the first one with no true condition is shown.
        *load('t0', FLAGS), ('nop',), ('srl', 't0', 't0', 30), ('andi', 't0', 't0', 1),
        ('beq', 't0', 'zero', 'step'), ('addiu', 's3', 'zero', count_a),
        ('addiu', 's0', 'zero', count_a), ('addiu', 's3', 'zero', count),
        'step',
        ('sltu', 't0', 's0', 's3'), ('beq', 't0', 'zero', 'run'), ('sll', 't0', 's0', 3),
        *address('s2', TABLE), ('addu', 's2', 's2', 't0'),
        ('lbu', 'a0', 0, 's2'), ('lbu', 'a1', 1, 's2'), ('jal', 'met'), ('nop',),
        ('bne', 'v0', 'zero', 'done'), ('nop',),
        ('lbu', 'a0', 2, 's2'), ('lbu', 'a1', 3, 's2'), ('jal', 'met'), ('nop',),
        ('bne', 'v0', 'zero', 'done'), ('nop',),
        ('lbu', 'a0', 4, 's2'), ('lbu', 'a1', 5, 's2'), ('jal', 'met'), ('nop',),
        ('bne', 'v0', 'zero', 'done'), ('nop',),
        # Only for this scenario's character (flag bit 1), except the steps played as the partner.
        *load('t0', CHARACTER, 'lbu'), ('lbu', 't2', 7, 's2'), ('nop',), ('andi', 't1', 't2', ANY),
        ('bne', 't1', 'zero', 'show'), ('srl', 't1', 't2', 1),
        ('beq', 't0', 't1', 'show'), ('nop',), ('j', 'run'), ('nop',),
        'done',
        ('j', 'step'), ('addiu', 's0', 's0', 1),
        'show',
        ('addu', 's1', 's0', 'zero'),
        *print_line(TOP + 1, 0),
        *print_line(TOP + 16, 24),
        # Bottom right: the first row for this step that applies. Amber rows want the item
        # missing, green ones carried.
        *address('s2', space + NEEDS_AT),
        'need',
        ('lbu', 't0', 0, 's2'), ('addiu', 't1', 'zero', 0xFF), ('beq', 't0', 't1', 'run'), ('nop',),
        ('lbu', 't2', 5, 's2'), ('sltu', 't3', 's1', 't0'), ('bne', 't3', 'zero', 'next'), ('nop',),
        ('sltu', 't3', 't2', 's1'), ('bne', 't3', 'zero', 'next'), ('nop',),
        ('addiu', 'a0', 'zero', HAVE), ('lbu', 'a1', 1, 's2'), ('jal', 'met'), ('nop',),
        ('lbu', 't0', 4, 's2'), ('nop',), ('sltiu', 't1', 't0', ambers),
        ('beq', 'v0', 't1', 'next'), ('nop',),
        ('lbu', 'a0', 2, 's2'), ('lbu', 'a1', 3, 's2'), ('addiu', 't0', 'zero', NEVER),
        ('beq', 'a0', 't0', 'warn'), ('nop',), ('jal', 'met'), ('nop',), ('bne', 'v0', 'zero', 'next'), ('nop',),
        # A green line is printed one pixel lower, which is how it gets its colour.
        'warn',
        ('lbu', 't0', 4, 's2'), ('lhu', 'a0', 6, 's2'), ('addiu', 'a1', 'zero', WARN_Y + 1),
        ('sltiu', 't1', 't0', ambers), ('subu', 'a1', 'a1', 't1'),
        ('sll', 't1', 't0', 4), ('sll', 't0', 't0', 3), ('addu', 't0', 't0', 't1'),     # text * 24
        *address('t1', space + NAMES_AT), ('addu', 't0', 't0', 't1'), ('sw', 't0', 16, 'sp'),
        ('addu', 'a2', 'zero', 'zero'), ('jal', PRINT), ('addiu', 'a3', 'zero', 0x4000),
        ('j', 'run'), ('nop',),
        'next',
        ('j', 'need'), ('addiu', 's2', 's2', 8),
        # The clock, its menu code and the game's own message drawing.
        'run',
        ('jal', original_target), ('nop',),
        ('addiu', 't0', 'zero', -1), ('beq', 's1', 't0', 'exit'), ('nop',),
        # Picture: it is copied straight to video memory, so it has to go where this
        # frame is being drawn, the same place as the text, and not to the frame on screen.
        # s2 is 1 for line 240: one set of copy packets for each.
        *load('s0', BUFFER, 'lbu'), ('nop',),
        ('sll', 't0', 's0', 7), ('sll', 't1', 's0', 4), ('addu', 't0', 't0', 't1'), ('sll', 't1', 's0', 3),
        ('addu', 't0', 't0', 't1'),                                     # buffer * 152
        *address('t1', game['draw']), ('addu', 't0', 't0', 't1'), ('lhu', 't0', 10, 't0'), ('nop',),
        ('sltu', 's2', 'zero', 't0'),
        *address('t1', PACKETS), ('beq', 's2', 'zero', 'first'), ('nop',),
        ('addiu', 't1', 't1', COPY),
        'first',
        *address('t2', CACHE), ('addu', 't2', 't2', 's2'), ('lbu', 't3', 0, 't2'), ('addiu', 't4', 's1', 1),
        ('beq', 't3', 't4', 'link'), ('sll', 't5', 's1', 3),
        ('sb', 't4', 0, 't2'),
        *address('t6', TABLE), ('addu', 't6', 't6', 't5'), ('lbu', 't4', 6, 't6'), ('nop',),
        ('sll', 't5', 't4', 9), ('sll', 't6', 't4', 6), ('addu', 't5', 't5', 't6'),    # picture * 632
        ('sll', 't6', 't4', 5), ('addu', 't5', 't5', 't6'), ('sll', 't6', 't4', 4), ('addu', 't5', 't5', 't6'),
        ('sll', 't6', 't4', 3), ('addu', 't5', 't5', 't6'),
        *address('t6', PICTURES), ('addu', 't4', 't5', 't6'),           # t4 its colours, t5 its pixels
        ('addiu', 't5', 't4', 32), ('addiu', 't2', 't1', 16), ('addiu', 't6', 'zero', NODES),
        'packet',
        ('addiu', 't7', 'zero', HALF),
        'pixel',                                      # two pixels a byte, low half first
        ('lbu', 't8', 0, 't5'), ('addiu', 't5', 't5', 1), ('andi', 't9', 't8', 15), ('sll', 't9', 't9', 1),
        ('addu', 't9', 't9', 't4'), ('lhu', 't9', 0, 't9'), ('srl', 't8', 't8', 4), ('sll', 't8', 't8', 1),
        ('addu', 't8', 't8', 't4'), ('lhu', 't8', 0, 't8'), ('sh', 't9', 0, 't2'), ('sh', 't8', 2, 't2'),
        ('addiu', 't7', 't7', -2), ('bne', 't7', 'zero', 'pixel'), ('addiu', 't2', 't2', 4),
        ('addiu', 't6', 't6', -1), ('bne', 't6', 'zero', 'packet'), ('addiu', 't2', 't2', 16),
        # AddPrims: put the whole chain into the list that already holds the text.
        'link',
        ('sll', 't0', 's0', 7), ('sll', 't2', 's0', 6), ('addu', 't0', 't0', 't2'),     # buffer * 192
        *address('t2', TEXT_LIST), ('addu', 't0', 't0', 't2'),
        ('lw', 't3', 0, 't0'), ('lui', 't2', 0x00FF), ('ori', 't2', 't2', 0xFFFF), ('and', 't4', 't3', 't2'),
        ('lui', 't5', last_words << 8), ('or', 't4', 't4', 't5'),
        *address('t6', space + FRAME_AT + frame_last), ('beq', 's2', 'zero', 'tail'), ('nop',),
        ('addiu', 't6', 't6', frame_size),
        'tail',
        ('sw', 't4', 0, 't6'),
        ('and', 't5', 't1', 't2'), ('lui', 't6', 0xFF00), ('and', 't3', 't3', 't6'), ('or', 't3', 't3', 't5'),
        ('sw', 't3', 0, 't0'),
        'exit',
        ('lw', 's3', 20, 'sp'), ('lw', 's2', 24, 'sp'), ('lw', 'ra', 36, 'sp'), ('lw', 's0', 32, 'sp'), ('lw', 's1', 28, 'sp'), ('nop',),
        ('jr', 'ra'), ('addiu', 'sp', 'sp', 40),
        # The glyph renderer asks for a colour, t3 holding where the line was printed:
        # amber on the clock's line right of the time, else on to the clock's own check.
        'colour',
        ('lui', 'a2', WARN_Y), ('ori', 'a2', 'a2', WARN_FROM), ('subu', 'a2', 't3', 'a2'),
        ('sltiu', 'a2', 'a2', 320 - WARN_FROM), ('beq', 'a2', 'zero', 'green'), ('nop',),
        ('lui', 'a2', WARN_COLOUR >> 16), ('j', clock.VARIANTS[serial]['color_hook'] + 8),
        ('ori', 'a2', 'a2', WARN_COLOUR & 0xFFFF),
        'green',
        ('lui', 'a2', WARN_Y + 1), ('ori', 'a2', 'a2', WARN_FROM), ('subu', 'a2', 't3', 'a2'),
        ('sltiu', 'a2', 'a2', 320 - WARN_FROM), ('beq', 'a2', 'zero', 'plain'), ('nop',),
        ('lui', 'a2', BOX_COLOUR >> 16), ('j', clock.VARIANTS[serial]['color_hook'] + 8),
        ('ori', 'a2', 'a2', BOX_COLOUR & 0xFFFF),
        'plain',
        ('j', space + clock.COLOR_CODE), ('nop',),
        # met(a0 = kind, a1 = number) -> v0 is 1 when true
        'met',
        ('addiu', 't0', 'zero', GONE), ('beq', 'a0', 't0', 'gone'), ('addiu', 't0', 'zero', HAVE),
        ('beq', 'a0', 't0', 'have'), ('addiu', 't0', 'zero', STAGE), ('beq', 'a0', 't0', 'stage'), ('nop',),
        *address('t5', EVENTS), ('beq', 'a0', 'zero', 'bit'), ('addiu', 't0', 'zero', ITEM),
        *address('t5', TAKEN), ('beq', 'a0', 't0', 'bit'), ('addiu', 't0', 'zero', DOOR),
        *address('t5', DOORS), ('beq', 'a0', 't0', 'bit'), ('addiu', 't0', 'zero', LATE),
        *address('t5', LATE_TAKEN), ('beq', 'a0', 't0', 'bit'), ('nop',),
        *address('t5', GROUP3),
        'bit',                                        # bit n counts from the top of each word
        ('srl', 't6', 'a1', 5), ('sll', 't6', 't6', 2), ('addu', 't5', 't5', 't6'), ('lw', 't7', 0, 't5'),
        ('andi', 't6', 'a1', 31), ('lui', 't8', 0x8000), ('srlv', 't8', 't8', 't6'), ('and', 't7', 't7', 't8'),
        ('jr', 'ra'), ('sltu', 'v0', 'zero', 't7'),
        'stage',
        *load('t5', STAGE_NOW, 'lhu'), ('nop',), ('sltu', 'v0', 't5', 'a1'),
        ('jr', 'ra'), ('xori', 'v0', 'v0', 1),
        'gone',
        ('addiu', 't9', 'zero', 1), ('j', 'search'), ('nop',),
        'have',
        ('addu', 't9', 'zero', 'zero'),
        'search',                                     # t9 is the answer when it is not carried
        *address('t5', INVENTORY), ('addiu', 't6', 'zero', SLOTS),
        'slot',
        ('lbu', 't7', 0, 't5'), ('addiu', 't6', 't6', -1), ('beq', 't7', 'a1', 'found'), ('addiu', 't5', 't5', 4),
        ('bne', 't6', 'zero', 'slot'), ('nop',),
        ('jr', 'ra'), ('addu', 'v0', 't9', 'zero'),
        'found',
        ('jr', 'ra'), ('xori', 'v0', 't9', 1),
    ]
    return assemble(CODE, lines)


def packets(start_of_packets, frame_starts):
    """Static headers: copy a 20x1 strip to the screen. The pixels are filled in the game.
    The last strip leads on to that page's frame, drawn over the picture's corners."""
    data = bytearray(2 * COPY)
    for page in range(2):                     # drawing at line 0, at line 240
        start = start_of_packets + page * COPY
        for n in range(NODES):
            row, half = divmod(n, 2)
            following = (start + (n + 1) * NODE if n + 1 < NODES else frame_starts[page]) & 0xFFFFFF
            struct.pack_into('<4I', data, page * COPY + n * NODE, (13 << 24) | following, 0xA0000000,
                             ((TOP + page * 240 + row) << 16) | (LEFT + half * HALF), (1 << 16) | HALF)
    return bytes(data)


def frame_pixel(x, y):
    """15 bit colour of the frame at x, y from its top left corner, or None outside it."""
    half_w, half_h = ROW / 2 + EDGE, 30 / 2 + EDGE
    dx, dy = x + 0.5 - half_w, y + 0.5 - half_h
    qx, qy = abs(dx) - (half_w - ROUND), abs(dy) - (half_h - ROUND)
    depth = ROUND - hypot(max(qx, 0), max(qy, 0)) - min(max(qx, qy), 0)     # from the outer edge
    if not 0 <= depth < EDGE:                 # outside the rounded corner, or the picture
        return None
    if qx > 0 and qy > 0:                     # which way this bit of edge faces
        nx, ny = qx / hypot(qx, qy), qy / hypot(qx, qy)
    else:
        nx, ny = (1, 0) if qx > qy else (0, 1)
    nx, ny = nx if dx > 0 else -nx, ny if dy > 0 else -ny
    light = -(nx + ny) / 2 ** 0.5             # the lamp is at the top left
    ring = int(depth)
    grey = (64, 206 + 48 * light, 164 + 56 * light, 52)[ring]     # outline, silver, silver, inner line
    r, g, b = (max(0, min(255, round(grey + tint))) >> 3 for tint in (-4, -1, 10))
    return r | g << 5 | b << 10


def frame(start_of_frame, page):
    """Copy packets for the frame on one screen page: strips of at most 20 pixels, like the
    picture. Returns the bytes and the offset of the last packet, which the game links on."""
    strips = []
    for y in range(30 + 2 * EDGE):
        row = [frame_pixel(x, y) for x in range(ROW + 2 * EDGE)]
        x = 0
        while x < len(row):
            if row[x] is None:
                x += 1
                continue
            end = x
            while end < len(row) and end - x < HALF and row[end] is not None:
                end += 1
            strips.append((x, y, row[x:end]))
            x = end
    data = bytearray()
    for n, (x, y, colours) in enumerate(strips):
        words = 3 + (len(colours) + 1) // 2
        last = len(data)
        following = 0 if n + 1 == len(strips) else (start_of_frame + len(data) + 4 * (words + 1)) & 0xFFFFFF
        data += struct.pack('<4I', words << 24 | following, 0xA0000000,
                            (TOP - EDGE + page * 240 + y) << 16 | (LEFT - EDGE + x), 1 << 16 | len(colours))
        data += struct.pack('<%dH' % len(colours), *colours) + bytes(2 * (len(colours) & 1))
    return bytes(data), last


def frames(space):
    """Both pages: the bytes, the size of one page and where its last packet is."""
    one, last = frame(space + FRAME_AT, 0)
    two, _ = frame(space + FRAME_AT + len(one), 1)
    return one + two, len(one), last


def sixteen_colours(colours):
    """40x30 pixels of 15 bit colour -> 16 colours and one nibble a pixel (weighted k-means)."""
    def rgb(c):
        return (c & 31, (c >> 5) & 31, (c >> 10) & 31)

    def distance(a, b):
        return 3 * (a[0] - b[0]) ** 2 + 4 * (a[1] - b[1]) ** 2 + 2 * (a[2] - b[2]) ** 2

    counts = Counter(colours)
    points = [(rgb(c), n) for c, n in counts.most_common()]
    centres = [points[0][0]]
    while len(centres) < min(16, len(points)):      # the next one: what is worst served so far
        centres.append(max(points, key=lambda p: min(distance(p[0], c) for c in centres) * p[1] ** 0.5)[0])
    for _ in range(12):
        sums = [[0, 0, 0, 0] for _ in centres]
        for point, n in points:
            best = min(range(len(centres)), key=lambda i: distance(point, centres[i]))
            for axis in range(3):
                sums[best][axis] += point[axis] * n
            sums[best][3] += n
        centres = [tuple(round(s[a] / s[3]) for a in range(3)) if s[3] else c for s, c in zip(sums, centres)]
    index = {c: min(range(len(centres)), key=lambda i: distance(rgb(c), centres[i])) for c in counts}
    palette = [r | (g << 5) | (b << 10) for r, g, b in centres] + [0] * (16 - len(centres))
    pixels = bytes(index[colours[i]] | index[colours[i + 1]] << 4 for i in range(0, len(colours), 2))
    return struct.pack('<16H', *palette) + pixels


def read_pictures(track, serial):
    disc = Track(track)
    pixels = disc.file('COMMON/DATA/ITEMALL.PIX')            # 40x30, one byte per pixel
    status = disc.file('COMMON/DATA/ST0.TIM')
    palette = struct.unpack('<256H', status[20 + 512:20 + 1024])    # second row of its palettes
    return b''.join(sixteen_colours([palette[p] for p in pixels[i * 1200:(i + 1) * 1200]])
                    for i in icons_of(serial))


def add_hint(result, disc, pictures):
    """Put the hint into a patched program and run it in front of whatever the main loop calls."""
    def offset(address):
        return base.PAYLOAD_SIZE + address - base.TEXT_ADDRESS

    serial = disc.serial
    space = clock.VARIANTS[serial]['space']
    rows = steps_of(serial)[0]
    icons = icons_of(serial)
    hook = offset(clock.VARIANTS[serial]['hook'])
    word = struct.unpack_from('<I', result, hook)[0]
    code, labels = build_code(serial, 0x80000000 | ((word & 0x03FFFFFF) << 2))
    table = b''.join(struct.pack('<8B', *done, *or1, *or2, icons.index(picture), flags | who << 1)
                     for (done, or1, or2, picture, flags, _, _, _), who in rows)
    # the game's font has other signs where ASCII has punctuation
    needs, warnings, _ = needs_of(serial)
    assert all(len(line) < 23 and line.replace(' ', '').isalnum()
               for line in [line for row, _ in rows for line in row[5:7]] + warnings)
    assert all(len(line) <= (WARN_RIGHT - 180) // WARN_LETTER for line in warnings)
    need_data = b''.join(struct.pack('<6BH', *entry, WARN_RIGHT - WARN_LETTER * len(warnings[entry[4]]))
                         for entry in needs) + bytes([0xFF]) * 8
    name_data = b''.join(line.encode('ascii').ljust(24, b'\0') for line in warnings)
    frame_data, frame_size, _ = frames(space)
    frame_starts = (space + FRAME_AT, space + FRAME_AT + frame_size)
    text = b''.join(line.encode('ascii').ljust(24, b'\0') for row, _ in rows for line in row[5:7])
    blocks = ((CODE_AT, base.words(*code), TABLE_AT), (TABLE_AT, table, STRINGS_AT),
              (STRINGS_AT, text, CACHE_AT), (PACKETS_AT, packets(space + PACKETS_AT, frame_starts), PICTURES_AT),
              (PICTURES_AT, pictures, FRAME_AT), (FRAME_AT, frame_data, NEEDS_AT),
              (NEEDS_AT, need_data, NAMES_AT), (NAMES_AT, name_data, RESERVE))
    for at, data, limit in blocks:
        if at + len(data) > limit:
            raise ValueError(f'Block at +{at:#x} is too big')
        result[offset(space + at):offset(space + at) + len(data)] = data
    result[hook:hook + 4] = base.words(clock.jump(3, labels['main']))
    colour = offset(clock.VARIANTS[serial]['color_hook'])
    assert result[colour:colour + 4] == base.words(clock.jump(2, space + clock.COLOR_CODE))
    result[colour:colour + 4] = base.words(clock.jump(2, labels['colour']))
    setup = offset(disc.crt_setup + 12)
    assert RESERVE < 0x10000
    if not space & RESERVE:
        # ori, not addiu: addiu would read a number this big as negative. v1 is the end
        # of the program's BSS (space), so this only works while the two share no bits.
        result[setup:setup + 4] = base.words(clock.instruction(13, 3, 4, RESERVE))
        return
    # The others add it in two halves: here, and where the start address is handed to the
    # heap setup. The heap's length was worked out in between, from the first half only,
    # so the other half goes on the stack reserve.
    half = RESERVE // 2
    call = offset(disc.crt_setup + 0x6C)
    stack = offset(disc.heap_reserve)
    if result[call:call + 4] != base.words(0x20840004) or result[stack:stack + 4] != base.words(0x8000):
        raise ValueError('Unexpected startup code')
    result[setup:setup + 4] = base.words(clock.instruction(9, 3, 4, half))
    result[call:call + 4] = base.words(clock.instruction(9, 4, 4, half + 4))
    result[stack:stack + 4] = base.words(0x8000 + half)


def main():
    import patch_re2_doors as doors
    args = base.arguments(__doc__, 'Hint Patched')
    prepare = doors.prepare

    def prepare_with_hint(work, *rest):
        prepare(work, *rest)
        shutil.copy(ROOT / 'local' / 'hint' / 'option_doors.py', work)

    doors.prepare = prepare_with_hint
    base.patch_executable = option.patch_executable
    base.plan_changes = option.plan_changes
    for disc in base.DISCS:
        if args.game not in (None, disc.game) or args.disc not in (None, disc.number):
            continue
        print(doors.build_disc(args.source.resolve(), args.output.resolve() / disc.game, disc), flush=True)


if __name__ == '__main__':
    main()
