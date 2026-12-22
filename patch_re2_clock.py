"""Build patched copies with the Start-pause fix and the on-screen playtime clock."""

import argparse
import struct
from pathlib import Path

import patch_re2_pause as base


COLOR_CODE = 0x1A0

VARIANTS = {
    1: dict(space=0x800E0AB0, hook=0x8002A8D0, draw=0x8002F620,
            print_text=0x8002EE40, color_hook=0x80030DAC,
            color=0x64F07840, saved=0xC7D0,
            name='Leon', time_x=85, character=0xC7DA, flags=0xC7E4),
    2: dict(space=0x800E0870, hook=0x8002A880, draw=0x8002F5EC,
            print_text=0x8002EE0C, color_hook=0x80030D78,
            color=0x644040F0, saved=0xC598,
            name='Claire', time_x=94, character=0xC5A2, flags=0xC5AC),
}


def instruction(op, source, target, immediate):
    return (op << 26) | (source << 21) | (target << 16) | (immediate & 0xFFFF)


def register(source, target, dest, function):
    return (source << 21) | (target << 16) | (dest << 11) | function


def jump(op, address):
    return (op << 26) | ((address >> 2) & 0x03FFFFFF)


def build_clock(disc):
    variant = VARIANTS[disc.number]
    start = variant['space']
    # The label and the time are printed separately: only the label's position
    # matches the color hook, so the time keeps the font's normal white.
    label = start + 0x1E0
    text = start + 0x1F0
    color_code = start + COLOR_CODE
    prefix = f"{variant['name']} A".encode('ascii')
    ops = []

    def add(target, source, value):
        return instruction(9, source, target, value)

    def lui(target, value):
        return instruction(15, 0, target, value)

    def load(target, source, value):
        return instruction(35, source, target, value)

    def store(target, source, value):
        return instruction(43, source, target, value)

    def emit(*values):
        ops.extend(values)

    def division(source, target):
        return register(source, target, 0, 27)

    def digit(source, offset):
        emit(division(source, 11), 0, 0,
             register(0, 0, 12, 18), register(0, 0, 13, 16),
             add(12, 12, 48), add(13, 13, 48),
             instruction(40, 9, 12, offset), instruction(40, 9, 13, offset + 1))

    emit(add(29, 29, -40), store(31, 29, 36),
         lui(8, 0x800A), load(8, 8, disc.vblank_counter),
         lui(9, 0x800C), load(9, 9, disc.time_offset),
         lui(10, 0x800D), load(10, 10, variant['saved']), 0,
         register(8, 9, 8, 35), register(8, 10, 8, 33),
         add(11, 0, 60), division(8, 11), 0, 0,
         # R3000: keep two instructions between mflo/mfhi and the next divide.
         register(0, 0, 8, 18), 0, 0, division(8, 11), 0, 0,
         register(0, 0, 8, 18), register(0, 0, 14, 16), 0, 0,
         division(8, 11), 0, 0, register(0, 0, 15, 18),
         register(0, 0, 24, 16),
         lui(9, (text + 0x8000) >> 16), add(9, 9, text),
         add(11, 0, 10))
    digit(15, 0)
    digit(24, 3)
    digit(14, 6)
    # Run letter: bit 30 of the flags word is set in the second (B) scenario.
    emit(lui(8, 0x800D), load(10, 8, variant['flags']), lui(11, 0x4000),
         register(10, 11, 10, 36), register(0, 10, 10, 43), add(10, 10, ord('A')),
         lui(8, (label + 0x8000) >> 16),
         instruction(40, 8, 10, label + len(prefix) - 1))

    def show(string):
        """Print at the x already in a0, on the bottom line."""
        emit(add(5, 0, 216), add(6, 0, 0), add(7, 0, 0x4000),
             lui(9, (string + 0x8000) >> 16), add(9, 9, string),
             store(9, 29, 16), jump(3, variant['print_text']), 0)

    # Characters 12 and 13 are the Hunk and Tofu minigames: show the time only,
    # one pixel right of the colored position so that it stays white.
    emit(lui(8, 0x800D), instruction(36, 8, 10, variant['character']), 0, add(10, 10, -12),
         instruction(11, 10, 10, 2))
    branch = len(ops)
    emit(0, add(4, 0, 13))
    emit(add(4, 0, 12))
    show(label)
    emit(add(4, 0, variant['time_x']))
    ops[branch] = instruction(5, 10, 0, len(ops) - branch - 1)
    show(text)
    emit(jump(3, variant['draw']), 0, load(31, 29, 36), 0,
         add(29, 29, 40), register(31, 0, 0, 8), 0)
    code = base.words(*ops)
    if len(code) > color_code - start:
        raise ValueError('Clock code exceeds reserved space')

    # At the glyph renderer, r11 contains packed y/x. Restrict the colored
    # primitive to the clock's coordinates so other text retains its palette.
    color = variant['color']
    color_ops = [
        lui(6, 0x00D8),
        instruction(13, 6, 6, 12),
        instruction(5, 11, 6, 4),
        lui(6, 0x6480),
        lui(6, color >> 16),
        jump(2, variant['color_hook'] + 8),
        instruction(13, 6, 6, color),
        jump(2, variant['color_hook'] + 8),
        instruction(13, 6, 6, 0x8080),
    ]
    data = bytearray(512)
    data[:len(code)] = code
    data[color_code-start:color_code-start+len(color_ops)*4] = base.words(*color_ops)
    data[label-start:label-start+len(prefix)] = prefix
    data[text-start:text-start+8] = b'00:00:00'
    return bytes(data)


original_patch = base.patch_executable


def combined_patch(exe, disc):
    result = bytearray(original_patch(exe, disc))
    variant = VARIANTS[disc.number]

    def offset(address):
        return base.PAYLOAD_SIZE + address - base.TEXT_ADDRESS

    start = offset(variant['space'])
    if any(exe[start:start + 512]):
        raise ValueError('Reserved clock area is not empty in original executable')
    result[start:start + 512] = build_clock(disc)
    # Reserve space at the start of the heap, directly after the BSS.
    setup = offset(disc.crt_setup + 12)
    if result[setup:setup + 4] != base.words(0x00602021):
        raise ValueError('Unexpected startup instruction')
    result[setup:setup + 4] = base.words(instruction(9, 3, 4, 512))
    hook = offset(variant['hook'])
    if result[hook:hook + 4] != base.words(jump(3, variant['draw'])):
        raise ValueError('Unexpected main-loop call')
    result[hook:hook + 4] = base.words(jump(3, variant['space']))
    color_hook = offset(variant['color_hook'])
    expected = base.words(0x3C066480, 0x34C68080)
    if result[color_hook:color_hook + 8] != expected:
        raise ValueError('Unexpected font renderer color')
    result[color_hook:color_hook + 8] = base.words(jump(2, variant['space'] + COLOR_CODE), 0)
    return bytes(result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=base.HERE / 'dumped roms',
                        help='Folder with your own BIN/CUE dumps.')
    parser.add_argument('--disc', type=int, choices=(1, 2), help='Build one disc. Default builds both.')
    parser.add_argument('--output', type=Path, default=base.HERE / 'Pause and Clock Patched')
    args = parser.parse_args()
    base.patch_executable = combined_patch
    try:
        for disc in base.DISCS:
            if args.disc is None or disc.number == args.disc:
                print(base.build_disc(args.source.resolve(), args.output.resolve(), disc), flush=True)
    except (OSError, ValueError) as exc:
        parser.exit(1, f'{exc}\n')


if __name__ == '__main__':
    main()
