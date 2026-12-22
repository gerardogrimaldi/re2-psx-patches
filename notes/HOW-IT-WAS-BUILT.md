# How the patches were made (for the next person or agent)

Order to read: `AGENT-NOTES.md` (rules) - `CLOCK-PATCH-HANDOFF.md` (state) - this - `DOOR_LOADING_PROBLEM.md`
(fast doors in detail, addresses, test results). The released code is the truth: `patch_re2_*.py`, `fastdoors\`,
`docs\TECHNICAL.md`.

## Build
- `python patch_re2_clock.py` - pause + clock + CLOCK ON/OFF. `python patch_re2_doors.py` - the same + fast doors.
- Only the user's dumps are needed. Options `--game --disc --source --output`.

## What fast doors does, step by step (`patch_re2_doors.py`)
1. Builds the pause and clock disc in a staging folder (`patch_re2_pause.build_disc`).
2. `prepare`: copies `fastdoors\` there, takes the original program (`us1.exe`), the file list and BIN files,
   and writes `profile.json` from `fastdoors\profiles.json`.
3. `doors.py` lists every door of every room file - `packall.py` packs each file once - `builddisc.py` plans
   what each door loads (`plan.py`, `bundle.py`, `scd.py`, `scrun.py` + `flags.json`), lays out the disc,
   rewrites the game's file table and ISO directory, adds code (`fastcode.py`) and menu (`option_doors.py`),
   and makes the sectors (`sector.py`) - `checkdisc.py` compares every file with the source disc.

## How the per disc addresses were found (tools in `fast-doors\all-discs\`)
The code is written with USA Leon (SLUS-00421) addresses; `M(address)` translates.
`getexe.py` takes the 8 programs from the dumps. `map.py`/`map2.py` match functions and data of another disc's
program against SLUS-00421 (same instructions, addresses masked). `profile.py SERIAL` writes the result, with
hand made overrides (read `profile.py`: Claire and Dual Shock unused areas, Dual Shock reader and sound
hook, sound file number). Checked Dec 22: it gives the same `addr`, `num`, `reader`, `vab`, `h_size` as the
released `profiles.json`; `entries` and `middle` come from `setup.py`.
`imm.py`, `find.py`, `side.py`, `same.py`, `ref.py`, `dis.py` are the helpers used to read the differences.
Space for new code is taken from functions the game never calls (`src\dead2.py`), and `src\hazard.py` checks
the R3000 delay rules.

## Another version of the game (e.g. PAL)
Add the disc to `DISCS` (`patch_re2_pause.py`), the clock in `VARIANTS` (`patch_re2_clock.py`), the Option
screen (`patch_re2_option.py`), then run `map.py`/`profile.py`, check every `doubt` line by hand, find unused
areas, check the file table length, and test every door.

## Test
- The tools need the clock discs first: `python patch_re2_clock.py --output "dumped roms/Pause and Clock Patched"`. `setup.py` and `src\boot.py` hold the
  project path. `python getexe.py`, `python profile.py SERIAL`, `python setup.py SERIAL`, then work in
  `d#####\w` (see the README there). These folders are game data: never commit them.
- Own DuckStation copy: copy `Duckstation PS1` to `<folder>\lab2`, put `lab-settings.ini` there as
  `settings.ini` (8 MB, interpreter, debug server on port 19175, muted; add your BIOS setting if asked),
  set `LABS=<folder>`, `LAB=lab2`. Never the user's settings or saves.
- DuckStation at normal disc speed. Quickest way to a test position: ask the player to bring the character to a
  quiet room (gun shop, 101) and press F2. `verify.py` then forces every door.

## Mistakes already made - do not repeat them
1. **BIOS FlushCache froze the real console** (USA Claire) although DuckStation was fine. The switch must not
   call it.
2. **Dual Shock's file table is longer** (859/858 entries, not 631/627). Voices, movies and extra mode rooms
   pointed at old places. The file check did not see it because it used the same count; it now looks past the end.
3. **The test emulator was muted**, so missing voices went unnoticed. Listen, or check every table entry.
4. Emulator tests are not a console test. Ask for a short test on the PS1 (switch, voices, a movie, doors)
   before a release.
5. Do not force a door while the player has no control, and do not load save states made with another build.

## Still untested
Later areas on Dual Shock (stages 3-7), extra modes, a complete playthrough, and most doors on the console.
