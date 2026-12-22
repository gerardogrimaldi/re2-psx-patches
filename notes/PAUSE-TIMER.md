# Resident Evil 2 pause timer

In DuckStation, choose **Start File** from the **File** menu and open the patched `.cue`. The CUE loads both tracks.

- [Disc 1, Leon (SLUS-00421)](dumped%20roms/Pause%20Timer%20Patched%20v2/Disc%201%20-%20SLUS-00421/Resident%20Evil%202%20(USA)%20(Disc%201).cue)
- [Disc 2, Claire (SLUS-00592)](dumped%20roms/Pause%20Timer%20Patched%20v2/Disc%202%20-%20SLUS-00592/Resident%20Evil%202%20(USA)%20(Disc%202).cue)

**Start** freezes the main playtime while the in-game **Paused** message is active. Press **Start** again and the timer continues from the held value. The timer keeps running in the **Circle** inventory menu.

Boot the patched disc and load an in-game memory-card save from the title menu, or start a new game. DuckStation save states made before the patch can restore the original executable in RAM and undo the patch for that session.

## Rebuild

Run this command from this project folder with Python 3.10 or later.

```powershell
python .\patch_re2_pause.py
```

Use `--disc 1` or `--disc 2` to rebuild one disc and `--output <folder>` to choose a new destination. The patcher verifies the original boot executable and refuses to overwrite an existing output folder for a disc.

The game derives playtime from its vertical-blank counter and a start-time offset. The patch advances that offset with the counter while the Start pause flag is set. It leaves the counter running for other game systems. Each patched image has two modified Mode 2 Form 1 sectors with recalculated error detection and correction data. The original BIN/CUE dumps and the BIOS stay intact.

## Verification

Both patched discs booted in DuckStation. On each disc, playtime held through two pauses lasting 128 and 180 vertical blanks, resumed without adding the paused time, and advanced by 74 vertical blanks during a sample in the inventory. The memory-card save and ending routines on both discs use the playtime calculation adjusted by the patch.
