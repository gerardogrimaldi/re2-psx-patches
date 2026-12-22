"""A second row on the Option screen, FAST DOORS ON/OFF, under CLOCK.

Prototype on top of patch_re2_option.py (same style, to be merged into it). OFF puts
the game's own code back (fastcode.APPLY); ON puts the quick code in again. Like CLOCK,
it starts as ON after every power on. So far only the USA screen.
"""

import dataclasses
from pathlib import Path
import struct
import sys

from conf import C                   # noqa: E402
sys.path.insert(0, C["root"])
import patch_re2_clock as clock      # noqa: E402
import patch_re2_option as o         # noqa: E402
import patch_re2_pause as base       # noqa: E402
import fastcode                      # noqa: E402
from conf import M                  # noqa: E402

DOORS_AT = 0x5F8                                              # 0 = quick doors, 1 = the game's own
# The screen draws each letter as a 40 byte record and has room for only 90 a frame (two buffers,
# with other variables right behind them). Our two lines get buffers of their own.
RESERVE = 0xD00
RECORDS_AT, TEXTS_AT, PRIMS_AT = 0x600, 0x620, 0x640
LETTERS = 21                                                  # CLOCK OFF FAST DOORS OFF
PRIMS = {"SLUS-00421": (0x800C6750, 0x801C4AF0)}
PRIMS["SLUS-00592"] = (M(0x800C6750), 0x801C4AF0)              # frame number, the screen's write pointer
PRIMS["SLPS-01222"] = PRIMS["SLPS-01223"] = (M(0x800C6750), 0x801C4530)
for _s, _p in (("SLUS-00748", 0x801C6680), ("SLUS-00756", 0x801C6680), ("SLPS-01510", 0x801C6778), ("SLPS-01511", 0x801C6778)):
    PRIMS[_s] = (M(0x800C6750), _p)
DUAL = ("SLUS-00748", "SLUS-00756", "SLPS-01510", "SLPS-01511")
WORDS = o.WORDS + bytes.fromhex("05001011" "37" "030d0d0f10" "ff")       # ... FAST DOORS
SERIALS = ("SLUS-00421", "SLUS-00592", "SLPS-01222", "SLPS-01223", "SLUS-00748", "SLUS-00756", "SLPS-01510", "SLPS-01511")


def screen_for(serial: str) -> tuple:
    """The USA screen with one row more: rows closer together, FAST DOORS below CLOCK."""
    if serial not in SERIALS:
        raise ValueError("The FAST DOORS row is not laid out for the Dual Shock screens so far")
    if serial in DUAL:                                        # one row more than the other screens: 15 apart
        return dataclasses.replace(o.DISCS[serial][0], clock_y=128,
                                   moved={77: 68, 95: 83, 113: 98, 131: 113, 149: 158, 174: 175}), 143
    return dataclasses.replace(o.DISCS[serial][0], clock_y=123,
                               moved={80: 72, 100: 89, 120: 106, 140: 157, 167: 176}), 140


def build_code(disc) -> tuple:
    _, pads, sound_call, _ = o.DISCS[disc.serial]
    screen, _ = screen_for(disc.serial)
    variant = clock.VARIANTS[disc.serial]
    space = variant["space"]
    flag, on_row = space + o.FLAG_AT, space + o.ON_CLOCK_AT          # on_row: 0, 1 CLOCK, 2 DOORS
    doorflag = space + DOORS_AT
    directions, last = space + o.DIRECTIONS_AT, space + o.LAST_AT
    records, texts = space + RECORDS_AT, space + TEXTS_AT
    prims = space + PRIMS_AT
    frame, pointer = PRIMS[disc.serial]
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
        # one of our rows is lit: t1 = 1 CLOCK, 2 FAST DOORS
        ("andi", "t4", "t3", 0x1000), ("beq", "t4", "zero", "not_up"), ("addiu", "t5", "t1", -1),
        ("j", "move"), ("nop",),
        "not_up",
        ("andi", "t4", "t3", 0x4000), ("beq", "t4", "zero", "not_down"), ("addiu", "t5", "t1", 1),
        ("addiu", "t4", "zero", 3), ("bne", "t5", "t4", "move"), ("nop",),
        ("addiu", "t4", "zero", reset), *access("sb", "t4", screen.cursor),
        ("addiu", "t5", "zero", 0),
        "move",
        *access("sb", "t5", on_row), *sound(0x404), ("j", "done"), ("nop",),
        "not_down",
        ("andi", "t4", "v1", 0x1000), ("andi", "t5", "t3", 0xA000), ("or", "t4", "t4", "t5"),
        ("beq", "t4", "zero", "done"), ("nop",),
        ("addiu", "t4", "zero", 2), ("beq", "t1", "t4", "doors"), ("nop",),
        *access("lbu", "t5", flag), ("nop",), ("xori", "t5", "t5", 1), *access("sb", "t5", flag),
        "beep", *sound(0x406), ("j", "done"), ("nop",),
        "doors",
        *access("lbu", "t5", doorflag), ("nop",), ("xori", "t5", "t5", 1),
        *access("sb", "t5", doorflag),
        ("jal", fastcode.APPLY), ("or", "a0", "t5", "zero"),
        ("j", "beep"), ("nop",),
        # A game row is lit: catch moving onto our rows
        "elsewhere",
        ("bne", "t0", "t2", "not_above"), ("andi", "t4", "t3", 0x4000),
        ("beq", "t4", "zero", "not_above"), ("nop",),
        *to_row(monitor, 1),
        "not_above",
        ("addiu", "t5", "zero", reset), ("bne", "t0", "t5", "game"), ("andi", "t4", "t3", 0x1000),
        ("beq", "t4", "zero", "game"), ("nop",),
        *to_row(reset, 2),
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

    # After the game's last row draw our four records (two rows). Once a frame,
    # so this also gives back the time spent on this screen.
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
        *address_of("t5", prims), *access("lbu", "t4", frame), ("nop",),
        ("beq", "t4", "zero", "first"), ("nop",),
        ("addiu", "t5", "t5", 40 * LETTERS),
        "first", *access("sw", "t5", pointer),
        *address_of(row, records),
        *access("lbu", "t3", on_row), *access("lbu", "t4", flag), ("nop",),
        ("addiu", "t4", "t4", 1), ("sb", "t4", 11, row),                    # word 1 ON, 2 OFF
        *access("lbu", "t4", doorflag), ("nop",),
        ("addiu", "t4", "t4", 1), ("sb", "t4", 27, row),
        ("addiu", "t5", "zero", 0x05), ("addiu", "t6", "zero", 0x41),       # nothing lit
        ("sb", "t5", 0, row), ("sb", "t6", 8, row), ("sb", "t5", 16, row), ("sb", "t6", 24, row),
        ("beq", "t3", "zero", "drawn"), ("addiu", "t4", "zero", 1),
        ("bne", "t3", "t4", "second"), ("addiu", "t5", "zero", 0x23),
        ("sb", "t5", 0, row), ("sb", "t5", 8, row), ("beq", "zero", "zero", "drawn"), ("nop",),
        "second", ("sb", "t5", 16, row), ("sb", "t5", 24, row),
        "drawn",
        ("addiu", "fp", row, 6), ("j", screen.highlight - 0x44), ("nop",),
        "ours",
        *address_of("v0", records + 32), ("beq", row, "v0", "finish"), ("nop",),
        ("j", screen.highlight - 0x44), ("addiu", "fp", "fp", 8),
        "finish", ("j", screen.row_end + 0x10), ("nop",),
    ]

    code, labels = o.assemble(space + o.CODE_AT, main_loop + keys + highlight + words_from + rows_end)
    if o.CODE_AT + 4 * len(code) > o.FLAG_AT:
        raise ValueError(f"Option screen code too long: {4 * len(code)} bytes")
    return code, labels


def patch_executable(exe: bytes, disc) -> bytes:
    """The clock patch, plus the code and data for both rows."""
    result = bytearray(clock.combined_patch(exe, disc))
    screen, doors_y = screen_for(disc.serial)
    variant = clock.VARIANTS[disc.serial]
    space = variant["space"]

    def offset(address: int) -> int:
        return base.PAYLOAD_SIZE + address - base.TEXT_ADDRESS

    assert PRIMS_AT + 2 * 40 * LETTERS <= RESERVE and RECORDS_AT + 32 <= TEXTS_AT and TEXTS_AT + len(WORDS) <= PRIMS_AT
    if any(exe[offset(space):offset(space) + RESERVE]):
        raise ValueError("Reserved area is not empty in original executable")
    code, labels = build_code(disc)
    records = b"".join(struct.pack("<4B2H", flags, 0, 0x0A, word, x, y) for flags, word, x, y in (
        (0x05, 0, 37, screen.clock_y), (0x41, 1, 210, screen.clock_y),
        (0x05, 3, 37, doors_y), (0x41, 1, 210, doors_y)))
    for address, data in ((space + o.CODE_AT, base.words(*code)),
                          (space + RECORDS_AT, records), (space + TEXTS_AT, WORDS)):
        result[offset(address):offset(address) + len(data)] = data
    setup = offset(disc.crt_setup + 12)
    result[setup:setup + 4] = base.words(clock.instruction(9, 3, 4, RESERVE))
    hook = offset(variant["hook"])
    result[hook:hook + 4] = base.words(clock.jump(3, labels["main"]))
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
