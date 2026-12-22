"""Build patched Resident Evil 2 BIN/CUE copies from the two verified US dumps."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
from pathlib import Path
import shutil
import struct
import uuid


HERE = Path(__file__).resolve().parent
SECTOR_SIZE = 2352
PAYLOAD_SIZE = 2048
TEXT_ADDRESS = 0x80010000
EXE_SIZE = 987136


@dataclass(frozen=True)
class Disc:
    number: int
    serial: str
    track_size: int
    exe_lba: int
    exe_hash: str
    crt_setup: int
    heap_reserve: int
    vblank_hook: int
    vblank_counter: int
    start_pause: int
    time_offset: int

    @property
    def name(self) -> str:
        return f"Resident Evil 2 (USA) (Disc {self.number})"


DISCS = (
    Disc(1, "SLUS-00421", 619490928, 262757,
         "1cd618bc4390db4bd60735b0db1e91534f6134ede56fae454eb580be2aa686ef",
         0x80073BFC, 0x3FC8, 0x80082204, 0x5110, 0x7D22, 0x674C),
    Disc(2, "SLUS-00592", 627927552, 266344,
         "2800c21f6a468cf030af75703b952062d8dc98c20753c8f8735558764f2f6814",
         0x80073B7C, 0x3E90, 0x80081F64, 0x4FC4, 0x7AE2, 0x6514),
)


def instruction(op: int, source: int, target: int, immediate: int) -> int:
    return (op << 26) | (source << 21) | (target << 16) | (immediate & 0xFFFF)


def jump(address: int) -> int:
    return 0x08000000 | ((address & 0x0FFFFFFF) >> 2)


def words(*values: int) -> bytes:
    return struct.pack(f"<{len(values)}I", *values)


def patch_executable(exe: bytes, disc: Disc) -> bytes:
    if hashlib.sha256(exe).hexdigest() != disc.exe_hash:
        raise ValueError(f"{disc.serial} boot executable does not match the supported dump.")

    # The original startup table selects physical RAM end 0x00200000 in
    # all four entries. At this point v1 still holds the virtual BSS end.
    # Reproduce the original register values before jumping to the original
    # return-address store. The remaining startup words hold the VBlank code.
    start = disc.crt_setup
    end = start + 0x58
    setup = words(
        0x3C020020,  # lui   v0, 0x0020
        0x3C088000,  # lui   t0, 0x8000
        0x3C1D8020,  # lui   sp, 0x8020
        0x00602021,  # addu  a0, v1, zero
        0x3C03800A,  # lui   v1, 0x800a
        instruction(35, 3, 3, disc.heap_reserve),  # lw v1, heap reserve(v1)
        0x03A42823,  # subu  a1, sp, a0 (also the load delay)
        0x00A32823,  # subu  a1, a1, v1
        jump(end),
        0x3C01800C,  # lui   at, 0x800c (jump delay)
    )
    routine = start + len(setup)
    vblank = words(
        instruction(43, 1, 2, disc.vblank_counter),  # original VBlank counter store
        0x3C02800D,  # lui   v0, 0x800d
        instruction(36, 2, 2, disc.start_pause),  # lbu v0, Start pause byte(v0)
        0x3C01800C,  # lui   at, 0x800c (load delay)
        0x10400004,  # beq   v0, zero, return
        instruction(35, 1, 2, disc.time_offset),  # lw v0, playtime offset(at)
        0x00000000,  # load delay
        0x24420001,  # addiu v0, v0, 1
        instruction(43, 1, 2, disc.time_offset),  # sw v0, playtime offset(at)
        jump(disc.vblank_hook + 8),
        0x3C01800A,  # lui   at, 0x800a (restore before resuming the dispatcher)
    )
    if routine + len(vblank) > end:
        raise ValueError("VBlank routine exceeds the space reserved in startup.")

    result = bytearray(exe)
    startup_offset = PAYLOAD_SIZE + start - TEXT_ADDRESS
    hook_offset = PAYLOAD_SIZE + disc.vblank_hook - TEXT_ADDRESS
    result[startup_offset:startup_offset + len(setup + vblank)] = setup + vblank
    result[hook_offset:hook_offset + 8] = words(jump(routine), 0x3C01800A)
    return bytes(result)


def checksum_tables() -> tuple[list[int], list[int], list[int]]:
    edc = []
    forward = [0] * 256
    backward = [0] * 256
    for value in range(256):
        doubled = (value << 1) ^ (0x11D if value & 0x80 else 0)
        forward[value] = doubled
        backward[value ^ doubled] = value
        remainder = value
        for _ in range(8):
            remainder = (remainder >> 1) ^ (0xD8018001 if remainder & 1 else 0)
        edc.append(remainder)
    return edc, forward, backward


EDC, ECC_FORWARD, ECC_BACKWARD = checksum_tables()


def parity(source: bytes, majors: int, minors: int, multiplier: int, stride: int) -> bytes:
    result = bytearray(2 * majors)
    size = majors * minors
    for major in range(majors):
        position = (major // 2) * multiplier + major % 2
        first = second = 0
        for _ in range(minors):
            value = source[position]
            position = (position + stride) % size
            first = ECC_FORWARD[first ^ value]
            second ^= value
        first = ECC_BACKWARD[ECC_FORWARD[first] ^ second]
        result[major] = first
        result[major + majors] = first ^ second
    return bytes(result)


def fix_sector(sector: bytes) -> bytes:
    if (
        len(sector) != SECTOR_SIZE or sector[15] != 2 or
        sector[16:20] != sector[20:24] or sector[18] & 0x20
    ):
        raise ValueError("Expected a raw Mode 2 Form 1 sector.")
    data = bytearray(sector)
    checksum = 0
    for value in data[16:2072]:
        checksum = (checksum >> 8) ^ EDC[(checksum ^ value) & 0xFF]
    data[2072:2076] = struct.pack("<I", checksum)
    data[2076:2248] = parity(bytes(4) + data[16:2076], 86, 24, 2, 86)
    data[2248:2352] = parity(bytes(4) + data[16:2248], 52, 43, 86, 88)
    return bytes(data)


def plan_changes(track: Path, disc: Disc) -> dict[int, bytes]:
    if track.stat().st_size != disc.track_size:
        raise ValueError(f"Track 1 size for {disc.serial} does not match the supported dump.")
    with track.open("rb") as stream:
        stream.seek(disc.exe_lba * SECTOR_SIZE)
        image = stream.read((EXE_SIZE // PAYLOAD_SIZE) * SECTOR_SIZE)
    sectors = [image[i:i + SECTOR_SIZE] for i in range(0, len(image), SECTOR_SIZE)]
    exe = b"".join(sector[24:2072] for sector in sectors)
    patched_exe = patch_executable(exe, disc)
    changes = {}
    for i, sector in enumerate(sectors):
        position = i * PAYLOAD_SIZE
        payload = patched_exe[position:position + PAYLOAD_SIZE]
        if payload != sector[24:2072]:
            if fix_sector(sector) != sector:
                raise ValueError(f"Invalid original sector checksums at LBA {disc.exe_lba + i}.")
            changes[disc.exe_lba + i] = fix_sector(sector[:24] + payload + sector[2072:])
    return changes


def build_disc(source: Path, output: Path, disc: Disc) -> Path:
    cue = source / f"{disc.name}.cue"
    data = source / f"{disc.name} (Track 1).bin"
    audio = source / f"{disc.name} (Track 2).bin"
    target = output / f"Disc {disc.number} - {disc.serial}"
    if target.exists():
        raise FileExistsError(f"Output already exists: {target}")
    expected_cue = [
        f'FILE "{data.name}" BINARY',
        'TRACK 01 MODE2/2352',
        'INDEX 01 00:00:00',
        f'FILE "{audio.name}" BINARY',
        'TRACK 02 AUDIO',
        'INDEX 00 00:00:00',
        'INDEX 01 00:02:00',
    ]
    cuesheet = cue.read_text(encoding="ascii")
    if cuesheet.split() != " ".join(expected_cue).split() or audio.stat().st_size != 37396800:
        raise ValueError(f"CUE or audio track for {disc.serial} does not match the supported dump.")
    changes = plan_changes(data, disc)
    output.mkdir(parents=True, exist_ok=True)
    # Not tempfile: since Python 3.13 its folders are private to the account that
    # created them on Windows, and the finished disc would keep that restriction.
    staging = output / f".{disc.serial}-{uuid.uuid4().hex}"
    staging.mkdir()
    try:
        ready = staging / "disc"
        ready.mkdir()
        shutil.copyfile(data, ready / data.name)
        shutil.copyfile(audio, ready / audio.name)
        shutil.copyfile(cue, ready / cue.name)
        with (ready / data.name).open("r+b") as stream:
            for lba, sector in changes.items():
                stream.seek(lba * SECTOR_SIZE)
                stream.write(sector)
            for lba, sector in changes.items():
                stream.seek(lba * SECTOR_SIZE)
                if stream.read(SECTOR_SIZE) != sector:
                    raise OSError(f"Could not verify patched sector at LBA {lba}.")
        ready.rename(target)
    finally:
        shutil.rmtree(staging, ignore_errors=True)
    return target / cue.name


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=HERE / "dumped roms")
    parser.add_argument("--output", type=Path, default=HERE / "Pause Timer Patched")
    parser.add_argument("--disc", type=int, choices=(1, 2), help="Build one disc. Default builds both.")
    args = parser.parse_args()
    try:
        for disc in DISCS:
            if args.disc is None or args.disc == disc.number:
                print(build_disc(args.source.resolve(), args.output.resolve(), disc), flush=True)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
