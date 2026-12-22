# Fast doors for all 8 discs

The newest tools. (The folder above holds the first version, USA Leon only.)
Checked Dec 22 2026: a clean copy of this folder rebuilds SLUS-00421 and SLPS-01511 byte for byte
like the builds in `dumped roms\Fast Doors Switch Test\`.

## Build one disc
Needs the originals and `dumped roms\Pause and Clock Patched\` (`python patch_re2_clock.py --output "dumped roms/Pause and Clock Patched"`) (project path is written in
`setup.py` and `src\boot.py`). Run in this folder:

    python getexe.py                 (once: copies the 8 programs out of the dumps)
    python profile.py SLUS-00421     (addresses for that disc)
    python setup.py SLUS-00421       (makes d00421\w)
    cd d00421\w
    python doors.py
    python packall.py
    python mkdisc2.py                (writes ..\menu)
    python checkdisc.py
    python hazard.py                 (8 "problems" are the expected notes)

`d<last 5 digits>` folders and the program copies are game data: keep them out of git.

## Test (from dXXXXX\w, with your own DuckStation copy)
Make the copy: copy the DuckStation program folder to `<somewhere>\lab2`, set `LABS=<somewhere>` and
`LAB=lab2`. In its settings.ini: RAM 8MB, CPU ExecutionMode = Interpreter, GDB server on port
19173 + N (lab2 = 19175), sound muted, keys as in the user's Pad1 plus F1 load state, F2 save state,
Tab fast forward, F10 screenshot. Never use the user's own settings, saves or states.

- `python boot.py <cue>` starts it. `python newrun.py` starts a new game (often lands in the title
  demo: quicker to ask the player to bring the character somewhere safe).
- Put the character somewhere safe (the gun shop, room 101, is good) and press F2.
- `python verify.py t1.json 0/4` (parts 0..3, one emulator each, same save state), then
  `python sum.py`: rooms reached, wrong files, times.
- `python one.py 300>308` times a door with the switch ON and OFF.
- `python pure.py` / `orig_door.py`: the same forced door with our code removed / on the untouched disc.
- `python walk.py ROOM` goes door by door instead of jumping.
- `tocard.py <build folder> <new folder on D:>` copies and reads back from the card.
