# Fast doors: sources and tests (USA Leon, disc 1)

Prototype, with a `FAST DOORS ON/OFF` line on the Option screen. It builds from the user's dump and
the finished disc in `dumped roms\Pause and Clock Patched\usa\`, and writes a new disc. No game data is stored here; the first steps take it from the user's own discs.
Background and facts: `..\DOOR_LOADING_PROBLEM.md`.

## Build
Copy this folder to a work folder `X\w` (the scripts write next to themselves, the disc goes to
`X\menu`). Put the three `patch_re2_*.py` in `X`, unless `X` is already inside the project.
Paths to the project are fixed in `prep.py`, `doors.py` and `boot.py`.

1. `python prep.py` - takes the program and the small BIN files from the dump
2. `python doors.py` - lists all doors (`doors.json`, already here)
3. `python packall.py` - packs every piece once (`pieces.pickle`)
4. `python mkdisc2.py` - writes the disc (about 5 s)
5. `python checkdisc.py` - compares all files, positions and checksums

Checked 2026-12-22: steps 1 to 4 give the disc in `dumped roms\Fast Doors Switch Test` again, byte
for byte.

`fastcode_always_on.py` and `mkdisc2_always_on.py` are the earlier version without the menu line (the
disc in `dumped roms\Fast Doors Test`): rename them to `fastcode.py` and `mkdisc2.py` to build it.

`files.json` (name -> place, size in sectors of the source disc) is already here. So is `flags.json`:
the story flags of a real game in the police station, read from the emulator (`scrun.py`). They decide
which enemies stand in a room; only 4 doors depend on them. Keep that file.

## Files
| File | What it is |
|---|---|
| `fastcode.py` | all new game code, the list of patches, and `apply` which swaps them on/off |
| `option_doors.py` | the Option screen with CLOCK and FAST DOORS (on top of `patch_re2_option.py`) |
| `asm.py`, `mips.py`, `x.py` | small assembler, disassembler, look-up tool |
| `pack.py` | the packer (packed data lies at the end of the file's own place) |
| `plan.py`, `bundle.py`, `scd.py`, `scrun.py` | what every door loads, in which order |
| `mkdisc2.py`, `sector.py`, `disc.py` | disc layout, raw sectors, disc reader |
| `dead2.py` | unused functions, checked against every file of the disc |

## Tests (own copy of DuckStation with its debug server on, see `lab.py`)
| File | What it does |
|---|---|
| `verify.py`, `all.sh` | every door: right room, every file compared inside the game |
| `plain.py` | random walk with nothing added to the game, normal 2 MB memory |
| `tour2.py`, `stay.py` | random walk with details; stay in a room and watch |
| `film.py` | picture sheet of a door |
| `opt.py`, `onoff.py`, `mixwalk.py` | press keys on the Option screen; time a door ON/OFF; walk while flipping the switch |
| `stalls.py`, `lost.py` | where the time goes |
| `hazard.py`, `stack.py`, `tcb.py`, `crash.py` | CPU rules, stacks, threads, state after a stop |
| `freeall2.py`, `freeroom.py`, `steps.py` | original disc: memory and length of every door animation |

`result_all_doors.json` holds the last full run, `door_animation_lengths.json` the lengths of the
original animations (key: door type, variant).

Only force a door when the main state byte 0x800D7330 is 0 and no other screen is open, as
`plain.py` does. Forcing one during "You died" or the inventory stops the original disc too.
