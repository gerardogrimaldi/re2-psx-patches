# Resident Evil 2 playtime clock and pause patch

Open the appropriate CUE file from the `dumped roms\Pause and Clock Patched v5` folder in DuckStation. The bottom-left shows the character and run (`Leon A` in blue, `Claire A` in red, `B` in the second scenario) followed by the total saved and current playtime in white, in hours, minutes and seconds. The Hunk and Tofu minigames show the time only.

The run letter and character come from the same game values the save screen uses for names such as `LeonA`: character byte `0x800cc7da` (Leon) / `0x800cc5a2` (Claire) and bit 30 of the word at `0x800cc7e4` / `0x800cc5ac`.

Press Start to pause the game and freeze playtime. Playtime resumes when you unpause. The inventory continues to count.

Use a memory-card save after booting the patched disc. A save state created on an older disc can restore the old code and bypass the patch. This includes the "resume" state DuckStation offers when a game starts, because the original and patched discs share a serial number.

The clock can also appear on title screens, loading screens and some cutscenes. The current clock display supports up to 99 hours.

Both discs were booted from scratch in DuckStation. Their clocks were checked against the underlying total playtime during gameplay. Both passed two pause/resume checks and an inventory time check. The entire game, every room transition, and the final boss have not been tested with this combined patch.

To build new copies from the supported original dumps, use Python 3.10 or newer:

```powershell
python .\patch_re2_clock.py --output "C:\path\to\new\folder"
```

The builder checks the original executable hashes, refuses to overwrite existing disc folders, reserves 512 bytes at the beginning of the heap for the clock routine and uses the existing pause patch.

On this computer you can also double-click `Play Leon with clock.bat` or `Play Claire with clock.bat`, which open the matching patched disc. Close DuckStation first.
