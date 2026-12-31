"""TEST ONLY: the Option screen with CLOCK, FAST DOORS and HINTS, plus the hint itself.

build.py copies this over fastdoors/option_doors.py in the fast doors work folder.
It is that module with a third line.
"""

import dataclasses
import struct
import sys

from conf import C, M, ORIG             # noqa: E402
sys.path.insert(0, C["root"])
sys.path.insert(1, C["root"] + "/local/hint")
import patch_re2_clock as clock      # noqa: E402
import patch_re2_option as o         # noqa: E402
import patch_re2_pause as base       # noqa: E402
import fastcode                      # noqa: E402
import build as hint                 # noqa: E402

DOORS_AT, HINTS_AT = 0x5F8, 0x5F9                             # 0 = on, 1 = off; both ON after power on
RECORDS_AT, TEXTS_AT, PRIMS_AT, OPTION_AT = 0x600, 0x640, 0x680, 0x4500
RESERVE = hint.RESERVE
LETTERS = 32                                                  # CLOCK OFF FAST DOORS OFF HINTS OFF
WORDS = o.WORDS + bytes.fromhex("05001011" "37" "030d0d0f10" "ff")       # ... FAST DOORS
HINTS = bytes.fromhex("07080c1110ff")
TIPS = bytes.fromhex("11080e10ff")      # the Japanese screens have a button label where H is
FRAME = M(0x800C6750)                                         # frame number
# The screen's write pointer.
POINTERS = {"SLUS-00421": 0x801C4AF0, "SLUS-00592": 0x801C4AF0, "SLPS-01222": 0x801C4530, "SLPS-01223": 0x801C4530,
            "SLUS-00748": 0x801C6680, "SLUS-00756": 0x801C6680, "SLPS-01510": 0x801C6778, "SLPS-01511": 0x801C6778}
DUAL = ("SLUS-00748", "SLUS-00756", "SLPS-01510", "SLPS-01511")


def screen_for(serial: str) -> tuple:
    """The game's screen with two rows more, 15 apart, and the three rows' heights."""
    if serial in DUAL:                                        # one game row more than the other screens
        rows, moved = (118, 132, 146), {77: 62, 95: 76, 113: 90, 131: 104, 149: 160, 174: 174}
    else:
        rows, moved = (115, 130, 145), {80: 70, 100: 85, 120: 100, 140: 160, 167: 176}
    return dataclasses.replace(o.DISCS[serial][0], clock_y=rows[0], moved=moved), rows


def build_code(disc) -> tuple:
    _, pads, sound_call, _ = o.DISCS[disc.serial]
    screen, _ = screen_for(disc.serial)
    pointer = POINTERS[disc.serial]
    variant = clock.VARIANTS[disc.serial]
    space = variant["space"]
    flag, on_row = space + o.FLAG_AT, space + o.ON_CLOCK_AT          # on_row: 0, 1 CLOCK, 2 DOORS, 3 HINTS
    doorflag, hintflag = space + DOORS_AT, space + HINTS_AT
    directions, last = space + o.DIRECTIONS_AT, space + o.LAST_AT
    records, texts = space + RECORDS_AT, space + TEXTS_AT
    prims = space + PRIMS_AT
    row = screen.row_register
    monitor, reset = screen.monitor, screen.monitor + 1
    access, address_of = o.access, o.address_of

    def sound(effect: int) -> list:
        return [("lui", "a0", effect), ("jal", sound_call), ("addu", "a1", "zero", "zero")]

    def to_row(leave_row: int, value: int) -> list:
        """Unlight the game's row and give one of our rows the highlight."""
        return [("addiu", "t5", "zero", 5), *access("sb", "t5", screen.rows + leave_row * 8),
                ("addiu", "t5", "zero", monitor), *access("sb", "t5", screen.cursor),
                ("addiu", "t5", "zero", value), *access("sb", "t5", on_row),
                *sound(0x404), ("j", "done"), ("nop",)]

    def flip(address: int) -> list:
        return [*access("lbu", "t5", address), ("nop",), ("xori", "t5", "t5", 1), *access("sb", "t5", address)]

    main_loop = [
        "main", *access("lbu", "t0", flag), ("nop",),
        ("bne", "t0", "zero", "off"), ("nop",),
        ("j", space), ("nop",),
        "off", ("j", variant["draw"]), ("nop",),
    ]

    # v1 holds confirm (0x1000) and cancel (0x2000). While one of our rows is lit
    # the game's cursor waits on MONITOR ADJUST.
    keys = [
        "keys", ("addiu", "sp", "sp", -24), ("sw", "ra", 16, "sp"),
        *access("lbu", "t0", screen.cursor), *access("lbu", "t1", on_row),
        ("addiu", "t2", "zero", monitor),
        *access("lhu", "t3", pads), ("nop",),
        ("beq", "t0", "t2", "kept"), ("nop",),
        ("addiu", "t1", "zero", 0), *access("sb", "zero", on_row),       # screen reopened
        "kept",
        ("andi", "t6", "t3", 0xF000), *access("lhu", "t7", directions),
        *access("sh", "t6", directions), ("and", "t7", "t7", "t6"),
        ("andi", "t4", "v1", 0x2000), ("beq", "t4", "zero", "no_cancel"), ("nop",),
        *access("sb", "zero", on_row), ("j", "game"), ("nop",),
        "no_cancel",
        ("bne", "t7", "zero", "done"), ("nop",),
        ("beq", "t1", "zero", "elsewhere"), ("nop",),
        # one of our rows is lit
        ("andi", "t4", "t3", 0x1000), ("beq", "t4", "zero", "not_up"), ("addiu", "t5", "t1", -1),
        ("j", "move"), ("nop",),
        "not_up",
        ("andi", "t4", "t3", 0x4000), ("beq", "t4", "zero", "not_down"), ("addiu", "t5", "t1", 1),
        ("addiu", "t4", "zero", 4), ("bne", "t5", "t4", "move"), ("nop",),
        ("addiu", "t4", "zero", reset), *access("sb", "t4", screen.cursor),
        ("addiu", "t5", "zero", 0),
        "move",
        *access("sb", "t5", on_row), *sound(0x404), ("j", "done"), ("nop",),
        "not_down",
        ("andi", "t4", "v1", 0x1000), ("andi", "t5", "t3", 0xA000), ("or", "t4", "t4", "t5"),
        ("beq", "t4", "zero", "done"), ("nop",),
        ("addiu", "t4", "zero", 2), ("beq", "t1", "t4", "doors"), ("nop",),
        ("addiu", "t4", "zero", 3), ("beq", "t1", "t4", "hints"), ("nop",),
        *flip(flag),
        "beep", *sound(0x406), ("j", "done"), ("nop",),
        "doors",
        *flip(doorflag),
        ("jal", fastcode.APPLY), ("or", "a0", "t5", "zero"),
        ("j", "beep"), ("nop",),
        "hints",
        *flip(hintflag),
        ("j", "beep"), ("nop",),
        # A game row is lit: catch moving onto our rows
        "elsewhere",
        ("bne", "t0", "t2", "not_above"), ("andi", "t4", "t3", 0x4000),
        ("beq", "t4", "zero", "not_above"), ("nop",),
        *to_row(monitor, 1),
        "not_above",
        ("addiu", "t5", "zero", reset), ("bne", "t0", "t5", "game"), ("andi", "t4", "t3", 0x1000),
        ("beq", "t4", "zero", "game"), ("nop",),
        *to_row(reset, 3),
        "done",
        ("lw", "ra", 16, "sp"), ("addiu", "sp", "sp", 24), ("jr", "ra"), ("nop",),
        "game",
        ("lw", "ra", 16, "sp"), ("andi", "v0", "v1", 0x2000),
        ("j", screen.cursor_code + 8), ("nop",),
    ]

    highlight = [
        "highlight", ("bne", "a0", "zero", "lit"), ("nop",),
        *access("lbu", "at", on_row), ("nop",),
        ("beq", "at", "zero", "lit"), ("nop",),
        ("j", screen.highlight + 0x28), ("lui", "at", 0x801C),
        "lit", ("ori", "v0", "v0", 0x22), ("j", screen.highlight + 0x28), ("lui", "at", 0x801C),
    ]

    words_from = [
        "words_from", ("lui", "s6", 0x801C), ("sltu", "at", row, "s6"),
        ("beq", "at", "zero", "theirs"), ("nop",),
        *address_of("s6", texts), ("j", screen.words + 8), ("nop",),
        "theirs", ("addiu", "s6", "s6", screen.rows_end & 0xFFFF),
        ("j", screen.words + 8), ("nop",),
    ]

    # Each of our rows is two 8 byte records: the name, then ON or OFF.
    def word_of(address: int, record: int) -> list:
        return [*access("lbu", "t4", address), ("nop",), ("addiu", "t4", "t4", 1),     # word 1 ON, 2 OFF
                ("sb", "t4", record * 16 + 11, row)]

    unlit = []
    for record in range(3):
        unlit += [("sb", "t5", record * 16, row), ("sb", "t6", record * 16 + 8, row)]

    # After the game's last row draw our records. Once a frame, so this also
    # gives back the time spent on this screen.
    rows_end = [
        "rows_end", *address_of("v0", screen.rows_end), ("bne", row, "v0", "ours"), ("nop",),
        *access("lw", "t3", disc.vblank_counter), *access("lw", "t4", last),
        *access("sw", "t3", last),
        ("subu", "t4", "t3", "t4"), ("sltiu", "t5", "t4", 16),
        ("beq", "t5", "zero", "counted"), ("nop",),
        *access("lbu", "t5", disc.start_pause), ("nop",),
        ("andi", "t5", "t5", disc.pause_mask or 0xFF),
        ("bne", "t5", "zero", "counted"), ("nop",),
        *access("lw", "t5", disc.time_offset), ("nop",),
        ("addu", "t5", "t5", "t4"), *access("sw", "t5", disc.time_offset),
        "counted",
        *address_of("t5", prims), *access("lbu", "t4", FRAME), ("nop",),
        ("beq", "t4", "zero", "first"), ("nop",),
        ("addiu", "t5", "t5", 40 * LETTERS),
        "first", *access("sw", "t5", pointer),
        *address_of(row, records),
        *word_of(flag, 0), *word_of(doorflag, 1), *word_of(hintflag, 2),
        ("addiu", "t5", "zero", 0x05), ("addiu", "t6", "zero", 0x41),       # nothing lit
        *unlit,
        *access("lbu", "t3", on_row), ("addiu", "t5", "zero", 0x23),
        ("addiu", "t4", "zero", 1), ("bne", "t3", "t4", "not_first"), ("addiu", "t4", "zero", 2),
        ("sb", "t5", 0, row), ("sb", "t5", 8, row),
        "not_first",
        ("bne", "t3", "t4", "not_second"), ("addiu", "t4", "zero", 3),
        ("sb", "t5", 16, row), ("sb", "t5", 24, row),
        "not_second",
        ("bne", "t3", "t4", "drawn"), ("nop",),
        ("sb", "t5", 32, row), ("sb", "t5", 40, row),
        "drawn",
        ("addiu", "fp", row, 6), ("j", screen.highlight - 0x44), ("nop",),
        "ours",
        *address_of("v0", records + 48), ("beq", row, "v0", "finish"), ("nop",),
        ("j", screen.highlight - 0x44), ("addiu", "fp", "fp", 8),
        "finish", ("j", screen.row_end + 0x10), ("nop",),
    ]

    code, labels = o.assemble(space + OPTION_AT, main_loop + keys + highlight + words_from + rows_end)
    if OPTION_AT + 4 * len(code) > 0x4C00:
        raise ValueError(f"Option screen code too long: {4 * len(code)} bytes")
    return code, labels


def patch_executable(exe: bytes, disc) -> bytes:
    """The clock patch, the three rows and the hint."""
    result = bytearray(clock.combined_patch(exe, disc))
    space = clock.VARIANTS[disc.serial]["space"]

    def offset(address: int) -> int:
        return base.PAYLOAD_SIZE + address - base.TEXT_ADDRESS

    assert RECORDS_AT + 48 <= TEXTS_AT and TEXTS_AT + len(WORDS + HINTS) <= PRIMS_AT
    assert PRIMS_AT + 2 * 40 * LETTERS <= hint.CODE_AT
    if any(exe[offset(space):offset(space) + RESERVE]):
        raise ValueError("Reserved area is not empty in original executable")
    code, labels = build_code(disc)
    words = WORDS + (TIPS if disc.serial.startswith("SLPS") else HINTS)
    clock_y, doors_y, hints_y = screen_for(disc.serial)[1]
    records = b"".join(struct.pack("<4B2H", flags, 0, 0x0A, word, x, y) for flags, word, x, y in (
        (0x05, 0, 37, clock_y), (0x41, 1, 210, clock_y),
        (0x05, 3, 37, doors_y), (0x41, 1, 210, doors_y),
        (0x05, 4, 37, hints_y), (0x41, 1, 210, hints_y)))
    for address, data in ((space + OPTION_AT, base.words(*code)),
                          (space + RECORDS_AT, records), (space + TEXTS_AT, words)):
        result[offset(address):offset(address) + len(data)] = data
    hook = offset(clock.VARIANTS[disc.serial]["hook"])
    result[hook:hook + 4] = base.words(clock.jump(3, labels["main"]))
    pictures = hint.read_pictures(sorted(ORIG.glob(C["orig_glob"]))[0], disc.serial)
    hint.add_hint(result, disc, pictures)          # takes over the hook and reserves the memory
    return bytes(result)


def patch_screen(config: bytes, disc) -> bytes:
    """o.patch_screen with our code and our row places."""
    saved = o.build_code, o.DISCS[disc.serial]
    o.build_code = build_code
    o.DISCS[disc.serial] = (screen_for(disc.serial)[0], *saved[1][1:])
    try:
        return o.patch_screen(config, disc)
    finally:
        o.build_code, o.DISCS[disc.serial] = saved
