"""Build patched Resident Evil 2 BIN/CUE copies from your own verified dumps."""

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
    game: str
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
    # Japan v1.0 has no Start pause: Start opens the status screen, so freeze on
    # that screen's bit instead. Zero means the whole byte is the pause flag.
    pause_mask: int = 0


DISCS = (
    Disc("usa", 1, "SLUS-00421", 619490928, 262757,
         "1cd618bc4390db4bd60735b0db1e91534f6134ede56fae454eb580be2aa686ef",
         0x80073BFC, 0x800A3FC8, 0x80082204, 0x800A5110, 0x800D7D22, 0x800C674C),
    Disc("usa", 2, "SLUS-00592", 627927552, 266344,
         "2800c21f6a468cf030af75703b952062d8dc98c20753c8f8735558764f2f6814",
         0x80073B7C, 0x800A3E90, 0x80081F64, 0x800A4FC4, 0x800D7AE2, 0x800C6514),
    Disc("dualshock", 1, "SLUS-00748", 668960544, 283790,
         "e576348f64d015ecff6e1ce875a8924ee252ba7f3f9478b0917cbbdeb97db441",
         0x8007842C, 0x800ABBCC, 0x80086814, 0x800ACD00, 0x800DFD5A, 0x800CE5DC),
    Disc("dualshock", 2, "SLUS-00756", 671284320, 284778,
         "1664e7c634f8cfd03e421f10a6d7e8e8e9fa9bc7982f7c649cc86d28a983fbee",
         0x800783E4, 0x800ABB88, 0x800867CC, 0x800ACCBC, 0x800DFD12, 0x800CE594),
    Disc("japan", 1, "SLPS-01222", 618202032, 262209,
         "c99b51527ec0124d6903a98783e288780e7cef15071a4d0d0f4ce7c578689822",
         0x80073FBC, 0x800A4AEC, 0x800825C4, 0x800A5C34, 0x800C882D, 0x800C7274, 0x80),
    Disc("japan", 2, "SLPS-01223", 626638656, 265796,
         "58656d7a7d7e966b993b11c270b3fcf80babeb007f71ec0aa1f1a713e32631c2",
         0x80073F84, 0x800A49FC, 0x8008236C, 0x800A5B30, 0x800C8635, 0x800C707C, 0x80),
    Disc("japan-dualshock", 1, "SLPS-01510", 667674000, 283243,
         "c8a96081a373530330c9f9ee5ec6d4fd4586f3ca5943ab449f3b8cf0cabe841e",
         0x8007865C, 0x800AC53C, 0x80086A44, 0x800AD670, 0x800E06C2, 0x800CEF4C),
    Disc("japan-dualshock", 2, "SLPS-01511", 669997776, 284231,
         "c65d67ba8322f2ff624ca3363f68306439e6aae03e14e55d0b93f6f063fd77b7",
         0x80078700, 0x800AC5E4, 0x80086AE8, 0x800AD718, 0x800E076A, 0x800CEFF4),
)
AUDIO_SIZE = 37396800


def high(address: int) -> int:
    """Upper half for lui, allowing for the sign of the lower half."""
    return ((address + 0x8000) >> 16) & 0xFFFF


def instruction(op: int, source: int, target: int, immediate: int) -> int:
    return (op << 26) | (source << 21) | (target << 16) | (immediate & 0xFFFF)


def jump(address: int) -> int:
    return 0x08000000 | ((address & 0x0FFFFFFF) >> 2)


def words(*values: int) -> bytes:
    return struct.pack(f"<{len(values)}I", *values)


def patch_executable(exe: bytes, disc: Disc) -> bytes:
    if hashlib.sha256(exe).hexdigest() != disc.exe_hash:
        raise ValueError(f"{disc.serial} boot executable does not match the supported dump.")

    # The original startup table selects physical RAM end 0x00200000. At this
    # point v1 still holds the virtual BSS end. Reproduce the original register
    # values before jumping to the original return-address store. The remaining
    # startup words hold the VBlank code.
    start = disc.crt_setup
    end = start + 0x58
    startup_offset = PAYLOAD_SIZE + start - TEXT_ADDRESS
    # The original "lui at" before that store becomes the jump delay slot.
    restore_at = struct.unpack_from("<I", exe, startup_offset + 0x54)[0]
    setup = words(
        0x3C020020,  # lui   v0, 0x0020
        0x3C088000,  # lui   t0, 0x8000
        0x3C1D8020,  # lui   sp, 0x8020
        0x00602021,  # addu  a0, v1, zero
        0x3C030000 | high(disc.heap_reserve),  # lui v1
        instruction(35, 3, 3, disc.heap_reserve),  # lw v1, heap reserve(v1)
        0x03A42823,  # subu  a1, sp, a0 (also the load delay)
        0x00A32823,  # subu  a1, a1, v1
        jump(end),
        restore_at,  # lui   at (jump delay)
    )
    routine = start + len(setup)
    # The "lui at" fills the load delay; a masked flag needs one more instruction.
    mask = (instruction(12, 2, 2, disc.pause_mask),) if disc.pause_mask else ()  # andi v0
    vblank = words(
        instruction(43, 1, 2, disc.vblank_counter),  # original VBlank counter store
        0x3C020000 | high(disc.start_pause),  # lui   v0
        instruction(36, 2, 2, disc.start_pause),  # lbu v0, pause byte(v0)
        0x3C010000 | high(disc.time_offset),  # lui   at (load delay)
        *mask,
        0x10400004,  # beq   v0, zero, return
        instruction(35, 1, 2, disc.time_offset),  # lw v0, playtime offset(at)
        0x00000000,  # load delay
        0x24420001,  # addiu v0, v0, 1
        instruction(43, 1, 2, disc.time_offset),  # sw v0, playtime offset(at)
        jump(disc.vblank_hook + 8),
        0x3C010000 | high(disc.vblank_counter),  # restore before resuming
    )
    if routine + len(vblank) > end:
        raise ValueError("VBlank routine exceeds the space reserved in startup.")

    result = bytearray(exe)
    hook_offset = PAYLOAD_SIZE + disc.vblank_hook - TEXT_ADDRESS
    result[startup_offset:startup_offset + len(setup + vblank)] = setup + vblank
    result[hook_offset:hook_offset + 8] = words(jump(routine), 0x3C010000 | high(disc.vblank_counter))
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


def find_tracks(source: Path, disc: Disc) -> tuple[Path, Path]:
    """Find the dump of a disc anywhere under source by size and program hash."""
    for data in sorted(source.rglob("*(Track 1)*.bin")):
        try:
            if data.stat().st_size != disc.track_size:
                continue
            with data.open("rb") as stream:
                stream.seek(disc.exe_lba * SECTOR_SIZE)
                image = stream.read((EXE_SIZE // PAYLOAD_SIZE) * SECTOR_SIZE)
        except OSError:
            continue
        exe = b"".join(image[i + 24:i + 2072] for i in range(0, len(image), SECTOR_SIZE))
        if hashlib.sha256(exe).hexdigest() != disc.exe_hash:
            continue  # another dump, or an already patched copy
        audio = data.with_name(data.name.replace("(Track 1)", "(Track 2)"))
        if not audio.is_file() or audio.stat().st_size != AUDIO_SIZE:
            raise ValueError(f"Audio track for {disc.serial} is missing or has the wrong size: {audio}")
        return data, audio
    raise FileNotFoundError(f"No supported dump of {disc.serial} found under {source}")


def build_disc(source: Path, output: Path, disc: Disc) -> Path:
    data, audio = find_tracks(source, disc)
    cue_name = data.name.replace(" (Track 1)", "").removesuffix(".bin") + ".cue"
    target = output / f"Disc {disc.number} - {disc.serial}"
    if target.exists():
        raise FileExistsError(f"Output already exists: {target}")
    cuesheet = "\n".join((
        f'FILE "{data.name}" BINARY',
        "  TRACK 01 MODE2/2352",
        "    INDEX 01 00:00:00",
        f'FILE "{audio.name}" BINARY',
        "  TRACK 02 AUDIO",
        "    INDEX 00 00:00:00",
        "    INDEX 01 00:02:00",
    )) + "\n"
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
        (ready / cue_name).write_text(cuesheet, encoding="ascii")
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
    return target / cue_name


def arguments(description: str, default_output: str) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--source", type=Path, default=HERE / "dumped roms",
                        help="Folder with your own dumps (searched including subfolders).")
    parser.add_argument("--output", type=Path, default=HERE / default_output)
    parser.add_argument("--game", choices=("usa", "dualshock", "japan", "japan-dualshock"), help="Build one version only.")
    parser.add_argument("--disc", type=int, choices=(1, 2), help="Build one disc only.")
    return parser.parse_args()


def build_all(args: argparse.Namespace) -> None:
    built = 0
    for disc in DISCS:
        if args.game not in (None, disc.game) or args.disc not in (None, disc.number):
            continue
        try:
            print(build_disc(args.source.resolve(), args.output.resolve() / disc.game, disc), flush=True)
            built += 1
        except FileNotFoundError as exc:
            print(f"Skipped: {exc}", flush=True)
        except (OSError, ValueError) as exc:
            raise SystemExit(f"{disc.serial}: {exc}")
    if not built:
        raise SystemExit("Nothing was built.")


def main() -> None:
    build_all(arguments(__doc__, "Pause Timer Patched"))


if __name__ == "__main__":
    main()
