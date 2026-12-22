"""CLOCK ON/OFF row on the Option screen, which also stops the playtime while it is open.

Used by patch_re2_clock.py. The screen lives in COMMON/BIN/CONFIG.BIN; the new
code sits next to the clock at the start of the game's heap.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
from pathlib import Path
import struct

import patch_re2_clock as clock
import patch_re2_pause as base


CONFIG_LBA = 25
RESERVE = 0x600            # heap bytes kept for the clock and this module
CODE_AT, RECORDS_AT, TEXTS_AT = 0x200, 0x5A0, 0x5C0
FLAG_AT, ON_CLOCK_AT, DIRECTIONS_AT, LAST_AT = 0x5F0, 0x5F1, 0x5F2, 0x5F4

# The screen's own letter codes, each word ended by 0xFF.
WORDS = bytes.fromhex("020a0d0209ff" "0d0cff" "0d0505ff")       # CLOCK, ON, OFF


@dataclass(frozen=True)
class Screen:
    """One build of the Option screen; addresses are where the game loads it."""
    load: int
    size: int
    cursor_code: int       # entry of the list's input handler
    highlight: int         # reads the cursor to light a row (hooked a little later)
    words: int             # picks the word list for a row
    row_end: int           # end-of-rows test
    cursor: int
    rows: int              # row records, 8 bytes each
    rows_end: int
    row_register: str
    color_register: str
    monitor: int           # cursor position of MONITOR ADJUST; CLOCK goes below it
    clock_y: int
    moved: dict            # old row height -> new one


USA = Screen(0x801BF218, 22748, 0x801BFB98, 0x801C1EC8, 0x801C2010, 0x801C2188,
             0x801C2AA8, 0x801C26E0, 0x801C2988, "t1", "t0", 2, 140, {140: 158, 167: 177})
DUAL_SHOCK = Screen(0x801BFA18, 27756, 0x801C04A0, 0x801C3018, 0x801C31E0, 0x801C3358,
                    0x801C3CD8, 0x801C38C4, 0x801C3BA4, "a3", "t0", 3, 142,
                    {77: 74, 95: 91, 113: 108, 131: 125, 149: 159, 174: 177})
JAPAN = Screen(0x801BF218, 21276, 0x801BFB44, 0x801C18C0, 0x801C1A40, 0x801C1BB8,
               0x801C24E8, 0x801C20F0, 0x801C23D8, "a3", "t1", 2, 140, {140: 158, 167: 177})
JAPAN_DUAL_SHOCK = Screen(0x801BFA18, 28004, 0x801C04F8, 0x801C312C, 0x801C32F4, 0x801C346C,
                          0x801C3DD0, 0x801C39D8, 0x801C3CA0, "a3", "t0", 3, 142,
                          DUAL_SHOCK.moved)

# Keyed by serial: screen, newly pressed buttons, the menu sound, CONFIG.BIN hash.
DISCS = {
    "SLUS-00421": (USA, 0x800C6474, 0x80057668,
                   "714bf2c9676b0a7332277782442e9e25d27f0fe717cae8c1f5b788d7d18ac96f"),
    "SLUS-00592": (USA, 0x800C623C, 0x800575EC,
                   "ad4923e5ebb09937dd6c5dfc57fb4f47f8b3ece774bed23a12caaa100d5b4146"),
    "SLUS-00748": (DUAL_SHOCK, 0x800CE304, 0x8005BA28,
                   "f0c2d7a6d1dfb6b494559bbb14a4b088f9dc58aeaa73c606a4934390de08cac7"),
    "SLUS-00756": (DUAL_SHOCK, 0x800CE2BC, 0x8005BA00,
                   "efd4b78b9f5cbc26c927178c6d88f4ac2674d0d5b9e04c28db49211193cffd4f"),
    "SLPS-01222": (JAPAN, 0x800C6F9C, 0x80057B44,
                   "fe6158b8cd600a3d14ab5545e1bde9e2acc54af7464b27f96b31766923b7da94"),
    "SLPS-01223": (JAPAN, 0x800C6DA4, 0x80057AC8,
                   "528298eeb4e9697fee5bb9c737ca9fdd2408f24c7389873547a750d89ed9b4f3"),
    "SLPS-01510": (JAPAN_DUAL_SHOCK, 0x800CEC74, 0x8005BDE0,
                   "b86b6e193baf2c39a7cb8faa5184038fb9d77a78026951d8ae384cbce7f6d924"),
    "SLPS-01511": (JAPAN_DUAL_SHOCK, 0x800CED1C, 0x8005BE58,
                   "81fbb3d40e2611dc26efc4eccf9f801f767f881ba80bbf49205b235e008f5c85"),
}

REGISTERS = {name: number for number, name in enumerate(
    "zero at v0 v1 a0 a1 a2 a3 t0 t1 t2 t3 t4 t5 t6 t7 "
    "s0 s1 s2 s3 s4 s5 s6 s7 t8 t9 k0 k1 gp sp fp ra".split())}
IMMEDIATE = {"addiu": 9, "sltiu": 11, "andi": 12, "ori": 13, "xori": 14}
MEMORY = {"lw": 35, "lbu": 36, "lhu": 37, "sb": 40, "sh": 41, "sw": 43}
THREE = {"addu": 33, "subu": 35, "and": 36, "or": 37, "sltu": 43}


def assemble(origin: int, lines: list) -> tuple[list[int], dict[str, int]]:
    """A string is a label; a tuple is one instruction, destination first."""
    labels, address = {}, origin
    for line in lines:
        if isinstance(line, str):
            labels[line] = address
        else:
            address += 4
    code = []
    for op, *args in (line for line in lines if not isinstance(line, str)):
        r = [REGISTERS.get(arg) if isinstance(arg, str) else None for arg in args]
        if op in IMMEDIATE:
            word = base.instruction(IMMEDIATE[op], r[1], r[0], args[2])
        elif op in MEMORY:                                   # op, rt, offset, rs
            word = base.instruction(MEMORY[op], r[2], r[0], args[1])
        elif op in THREE:
            word = (r[1] << 21) | (r[2] << 16) | (r[0] << 11) | THREE[op]
        elif op == "lui":
            word = base.instruction(15, 0, r[0], args[1])
        elif op in ("beq", "bne"):
            offset = (labels[args[2]] - (origin + 4 * len(code)) - 4) >> 2
            word = base.instruction(4 if op == "beq" else 5, r[0], r[1], offset)
        elif op in ("j", "jal"):
            word = clock.jump(2 if op == "j" else 3, labels.get(args[0], args[0]))
        elif op == "jr":
            word = (r[0] << 21) | 8
        elif op == "nop":
            word = 0
        else:
            raise ValueError(f"Unknown instruction: {op}")
        code.append(word)
    return code, labels


def access(op: str, register: str, address: int, via: str = "at") -> list:
    """Load or store at a fixed address."""
    low = ((address & 0xFFFF) ^ 0x8000) - 0x8000
    return [("lui", via, base.high(address)), (op, register, low, via)]


def address_of(register: str, address: int) -> list:
    low = ((address & 0xFFFF) ^ 0x8000) - 0x8000
    return [("lui", register, base.high(address)), ("addiu", register, register, low)]


def build_code(disc) -> tuple[list[int], dict[str, int]]:
    screen, pads, sound_call, _ = DISCS[disc.serial]
    variant = clock.VARIANTS[disc.serial]
    space = variant["space"]
    flag, on_clock = space + FLAG_AT, space + ON_CLOCK_AT
    directions, last = space + DIRECTIONS_AT, space + LAST_AT
    records, texts = space + RECORDS_AT, space + TEXTS_AT
    row, color = screen.row_register, screen.color_register
    monitor, reset = screen.monitor, screen.monitor + 1

    def sound(effect: int) -> list:
        return [("lui", "a0", effect), ("jal", sound_call), ("addu", "a1", "zero", "zero")]

    def to_clock(leave_row: int) -> list:
        """Unlight the game's row and give CLOCK the highlight."""
        return [("addiu", "t5", "zero", 5), *access("sb", "t5", screen.rows + leave_row * 8),
                ("addiu", "t5", "zero", monitor), *access("sb", "t5", screen.cursor),
                ("addiu", "t5", "zero", 1), *access("sb", "t5", on_clock),
                *sound(0x404), ("j", "done"), ("nop",)]

    # Main-loop call: the clock, unless it is switched off.
    main_loop = [
        "main", *access("lbu", "t0", flag), ("nop",),
        ("bne", "t0", "zero", "off"), ("nop",),
        ("j", space), ("nop",),
        "off", ("j", variant["draw"]), ("nop",),
    ]

    # The list's input, before the game's own handling. v1 holds confirm (0x1000)
    # and cancel (0x2000). While CLOCK is lit the game's cursor waits on MONITOR.
    keys = [
        "keys", ("addiu", "sp", "sp", -24), ("sw", "ra", 16, "sp"),
        *access("lbu", "t0", screen.cursor), *access("lbu", "t1", on_clock),
        ("addiu", "t2", "zero", monitor),
        *access("lhu", "t3", pads), ("nop",),
        ("beq", "t0", "t2", "kept"), ("nop",),
        ("addiu", "t1", "zero", 0), *access("sb", "zero", on_clock),     # screen reopened
        "kept",
        # A direction stays "new" for several frames: act on it once.
        ("andi", "t6", "t3", 0xF000), *access("lhu", "t7", directions),
        *access("sh", "t6", directions), ("and", "t7", "t7", "t6"),
        ("andi", "t4", "v1", 0x2000), ("beq", "t4", "zero", "no_cancel"), ("nop",),
        *access("sb", "zero", on_clock), ("j", "game"), ("nop",),
        "no_cancel",
        ("bne", "t7", "zero", "done"), ("nop",),
        ("beq", "t1", "zero", "elsewhere"), ("nop",),
        # CLOCK is lit
        ("andi", "t4", "t3", 0x1000), ("beq", "t4", "zero", "not_up"), ("nop",),
        *access("sb", "zero", on_clock), *sound(0x404), ("j", "done"), ("nop",),
        "not_up",
        ("andi", "t4", "t3", 0x4000), ("beq", "t4", "zero", "not_down"),
        ("addiu", "t5", "zero", reset),
        *access("sb", "zero", on_clock), *access("sb", "t5", screen.cursor),
        *sound(0x404), ("j", "done"), ("nop",),
        "not_down",
        ("andi", "t4", "v1", 0x1000), ("andi", "t5", "t3", 0xA000), ("or", "t4", "t4", "t5"),
        ("beq", "t4", "zero", "done"), ("nop",),
        *access("lbu", "t5", flag), ("nop",), ("xori", "t5", "t5", 1), *access("sb", "t5", flag),
        *sound(0x406), ("j", "done"), ("nop",),
        # A game row is lit: catch moving onto CLOCK
        "elsewhere",
        ("bne", "t0", "t2", "not_above"), ("andi", "t4", "t3", 0x4000),
        ("beq", "t4", "zero", "not_above"), ("nop",),
        *to_clock(monitor),
        "not_above",
        ("addiu", "t5", "zero", reset), ("bne", "t0", "t5", "game"), ("andi", "t4", "t3", 0x1000),
        ("beq", "t4", "zero", "game"), ("nop",),
        *to_clock(reset),
        "done",
        ("lw", "ra", 16, "sp"), ("addiu", "sp", "sp", 24), ("jr", "ra"), ("nop",),
        "game",
        ("lw", "ra", 16, "sp"), ("andi", "v0", "v1", 0x2000),
        ("j", screen.cursor_code + 8), ("nop",),
    ]

    # Renderer: light no game row while CLOCK has the highlight. This replaces
    # "ori v0, 0x22 / lui at"; a0 is the row's page.
    highlight = [
        "highlight", ("bne", "a0", "zero", "lit"), ("nop",),
        *access("lbu", "at", on_clock), ("nop",),
        ("beq", "at", "zero", "lit"), ("nop",),
        ("j", screen.highlight + 0x28), ("lui", "at", 0x801C),
        "lit", ("ori", "v0", "v0", 0x22), ("j", screen.highlight + 0x28), ("lui", "at", 0x801C),
    ]

    # Renderer: the new rows take their words from the list next to them.
    words_from = [
        "words_from", ("lui", "s6", 0x801C), ("sltu", "at", row, "s6"),
        ("beq", "at", "zero", "theirs"), ("nop",),
        *address_of("s6", texts), ("j", screen.words + 8), ("nop",),
        "theirs", ("addiu", "s6", "s6", screen.rows_end & 0xFFFF),
        ("j", screen.words + 8), ("nop",),
    ]

    # Renderer: after the game's last row, draw the two new records. This runs
    # once a frame, so it also gives back the time spent on this screen.
    rows_end = [
        "rows_end", *address_of("v0", screen.rows_end), ("bne", row, "v0", "ours"), ("nop",),
        *access("lw", "t3", disc.vblank_counter), *access("lw", "t4", last),
        *access("sw", "t3", last),
        ("subu", "t4", "t3", "t4"), ("sltiu", "t5", "t4", 16),      # a big gap: it was closed
        ("beq", "t5", "zero", "counted"), ("nop",),
        *access("lbu", "t5", disc.start_pause), ("nop",),
        ("andi", "t5", "t5", disc.pause_mask or 0xFF),
        ("bne", "t5", "zero", "counted"), ("nop",),                 # already frozen
        *access("lw", "t5", disc.time_offset), ("nop",),
        ("addu", "t5", "t5", "t4"), *access("sw", "t5", disc.time_offset),
        "counted",
        *access("lbu", "t3", on_clock), *access("lbu", "t4", flag),
        ("addiu", "t5", "zero", 0x05), ("addiu", "t6", "zero", 0x41),       # not lit
        ("beq", "t3", "zero", "colors"), ("nop",),
        ("addiu", "t5", "zero", 0x23), ("addiu", "t6", "zero", 0x23),
        "colors",
        *address_of(row, records), ("addiu", "t4", "t4", 1),                # word 1 ON, 2 OFF
        ("sb", "t5", 0, row), ("sb", "t6", 8, row), ("sb", "t4", 11, row),
        ("addiu", "fp", row, 6), ("j", screen.highlight - 0x44), ("nop",),
        "ours",
        *address_of("v0", records + 16), ("beq", row, "v0", "finish"), ("nop",),
        ("j", screen.highlight - 0x44), ("addiu", "fp", "fp", 8),
        "finish", ("j", screen.row_end + 0x10), ("nop",),
    ]

    code, labels = assemble(space + CODE_AT, main_loop + keys + highlight + words_from + rows_end)
    if CODE_AT + 4 * len(code) > RECORDS_AT:
        raise ValueError("Option screen code exceeds reserved space")
    return code, labels


def patch_executable(exe: bytes, disc) -> bytes:
    """The clock patch, plus the code and data for the Option row."""
    result = bytearray(clock.combined_patch(exe, disc))
    screen = DISCS[disc.serial][0]
    variant = clock.VARIANTS[disc.serial]
    space = variant["space"]

    def offset(address: int) -> int:
        return base.PAYLOAD_SIZE + address - base.TEXT_ADDRESS

    if any(exe[offset(space):offset(space) + RESERVE]):
        raise ValueError("Reserved area is not empty in original executable")
    code, labels = build_code(disc)
    records = (struct.pack("<4B2H", 0x05, 0, 0x0A, 0, 37, screen.clock_y)
               + struct.pack("<4B2H", 0x41, 0, 0x0A, 1, 210, screen.clock_y))
    for address, data in ((space + CODE_AT, base.words(*code)),
                          (space + RECORDS_AT, records), (space + TEXTS_AT, WORDS)):
        result[offset(address):offset(address) + len(data)] = data
    setup = offset(disc.crt_setup + 12)
    result[setup:setup + 4] = base.words(clock.instruction(9, 3, 4, RESERVE))
    hook = offset(variant["hook"])
    result[hook:hook + 4] = base.words(clock.jump(3, labels["main"]))
    return bytes(result)


def patch_screen(config: bytes, disc) -> bytes:
    """Hook CONFIG.BIN and make room for the new row."""
    screen = DISCS[disc.serial][0]
    _, labels = build_code(disc)
    result = bytearray(config)

    def expect(address: int, *found: int) -> int:
        position = address - screen.load
        if struct.unpack_from(f"<{len(found)}I", config, position) != found:
            raise ValueError(f"Unexpected Option screen code at {address:#x}")
        return position

    rows_end_low = screen.rows_end & 0xFFFF
    for address, label, old in (
            (screen.cursor_code, "keys", (0x27BDFFE8, 0x30622000)),
            (screen.highlight + 0x20, "highlight", (0x34420022, 0x3C01801C)),
            (screen.words, "words_from", (0x3C16801C, 0x26D60000 | rows_end_low)),
            (screen.row_end, "rows_end", (0x3C02801C, 0x24420000 | rows_end_low))):
        position = expect(address, *old)
        result[position:position + 8] = base.words(clock.jump(2, labels[label]), 0)

    # Row records are: flags, page, priority, word, x, y. Page 0 is the Option list.
    moved = set()
    for position in range(screen.rows - screen.load, screen.rows_end - screen.load, 8):
        page, priority, y = config[position + 1], config[position + 2], struct.unpack_from(
            "<H", config, position + 6)[0]
        if page == 0 and priority == 0x0A and y in screen.moved:
            struct.pack_into("<H", result, position + 6, screen.moved[y])
            moved.add(y)
    if moved != set(screen.moved):
        raise ValueError("Unexpected Option screen layout")
    return bytes(result)


original_plan = base.plan_changes


def plan_changes(track: Path, disc) -> dict[int, bytes]:
    changes = original_plan(track, disc)
    screen, _, _, digest = DISCS[disc.serial]
    count = (screen.size + base.PAYLOAD_SIZE - 1) // base.PAYLOAD_SIZE
    with track.open("rb") as stream:
        stream.seek(CONFIG_LBA * base.SECTOR_SIZE)
        sectors = [stream.read(base.SECTOR_SIZE) for _ in range(count)]
    data = b"".join(sector[24:2072] for sector in sectors)
    if hashlib.sha256(data[:screen.size]).hexdigest() != digest:
        raise ValueError(f"{disc.serial} Option screen does not match the supported dump.")
    patched = patch_screen(data[:screen.size], disc) + data[screen.size:]
    for i, sector in enumerate(sectors):
        payload = patched[i * base.PAYLOAD_SIZE:(i + 1) * base.PAYLOAD_SIZE]
        if payload != sector[24:2072]:
            if base.fix_sector(sector) != sector:
                raise ValueError(f"Invalid original sector checksums at LBA {CONFIG_LBA + i}.")
            changes[CONFIG_LBA + i] = base.fix_sector(sector[:24] + payload + sector[2072:])
    return changes
