"""Build Resident Evil 2 discs with fast doors, the pause fix and the clock, from your own dumps.

Experimental: tested in DuckStation only, not yet on an original PlayStation.
"""

from __future__ import annotations

import glob
import json
from pathlib import Path
import shutil
import subprocess
import sys
import uuid

import patch_re2_option as option
import patch_re2_pause as base
from fastdoors.disc import Track


DOORS = base.HERE / "fastdoors"
STEPS = (("doors.py", "reading the doors"), ("packall.py", "packing"),
         ("builddisc.py", "writing the disc"), ("checkdisc.py", "checking the disc"))


def prepare(work: Path, disc: base.Disc, original: Path, patched: Path) -> None:
    """Everything the steps need, taken from the user's disc."""
    for name in DOORS.glob("*.py"):
        shutil.copy(name, work)
    shutil.copy(DOORS / "flags.json", work)
    profile = json.loads((DOORS / "profiles.json").read_text())[disc.serial]
    source = Track(original)
    exe_name = next(name for name in source.files if name.startswith(("SLUS", "SLPS")))
    (work / "us1.exe").write_bytes(source.file(exe_name))
    track = Track(patched / original.name)
    files = {name: [lba, (size + 2047) // 2048] for name, (lba, size) in track.files.items()}
    (work / "files.json").write_text(json.dumps(files))
    for name in track.files:
        if name.startswith("COMMON/BIN/"):
            (work / name.split("/")[-1]).write_bytes(track.file(name))
    profile.update(serial=disc.serial, number=disc.number, root=str(base.HERE),
                   exe_lba=disc.exe_lba, exe_name=exe_name,
                   audio=track.files["ZNULL.DAT"][0] - 150,
                   patched=str(patched), orig=str(original.parent),
                   orig_glob=glob.escape(original.name))
    (work / "profile.json").write_text(json.dumps(profile))


def build_disc(source: Path, output: Path, disc: base.Disc) -> Path:
    original, _ = base.find_tracks(source, disc)
    target = output / f"Disc {disc.number} - {disc.serial}"
    if target.exists():
        raise FileExistsError(f"Output already exists: {target}")
    output.mkdir(parents=True, exist_ok=True)
    staging = output / f".{disc.serial}-{uuid.uuid4().hex}"
    work = staging / "w"
    work.mkdir(parents=True)
    try:
        print(f"{disc.serial}: pause and clock", flush=True)
        cue = base.build_disc(source, staging / "clock", disc)
        prepare(work, disc, original, cue.parent)
        for script, label in STEPS:
            print(f"{disc.serial}: {label}", flush=True)
            run = subprocess.run([sys.executable, script], cwd=work, capture_output=True, text=True)
            if run.returncode:
                raise ValueError(f"{script} failed:\n{run.stdout}{run.stderr}")
        (staging / "menu").rename(target)
    finally:
        shutil.rmtree(staging, ignore_errors=True)
    return target / cue.name


def main() -> None:
    args = base.arguments(__doc__, "Fast Doors")
    base.patch_executable = option.patch_executable
    base.plan_changes = option.plan_changes
    built = 0
    for disc in base.DISCS:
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


if __name__ == "__main__":
    main()
