# How the patch works

Both builders patch the boot program inside a copy of Track 1 and recalculate the error
detection and correction data (EDC/ECC) of every changed Mode 2 Form 1 sector. The original
program is identified by its SHA-256 hash.

## Pause fix

The game computes playtime as `saved time + (VBlank counter - start offset)`. While the
Start pause flag is set, a small routine in the VBlank handler advances the start offset
together with the counter. The counter itself keeps running for the rest of the game.

## Clock

A main-loop draw call is redirected to a routine that formats the time and prints it with
the game's own text function. The routine lives in 512 bytes reserved at the start of the
heap. The label and the time are printed separately; a hook in the glyph renderer colors
only the text that starts at the label position, so the time stays white.

The character and run come from the values the save screen (`COMMON/BIN/MEM_CARD.BIN`)
uses for names such as `LeonA`. Character values 12 and 13 are the minigames.

For real hardware, the code keeps two instructions between reading a division result and
starting the next division, as the R3000 requires.

## Hiding the clock outside a game

Bit 30 of the game's state word (`0x800c7ce4` USA Leon) is set only while a game is being played.
The clock routine skips its text when the bit is clear (title screen, main menus, intro, after
game over). The address for each disc is `state` in `VARIANTS`.

## Addresses

The table lists the first USA version. The other versions use the same routines at different
addresses; they are in `DISCS` in `patch_re2_pause.py` and `VARIANTS` in `patch_re2_clock.py`.
The Japanese first version has no Start pause. There the VBlank routine tests bit 15 of the
game's flags word (`0x800c882c` Leon, `0x800c8634` Claire), which is set while the status screen
is open.

| | Leon, SLUS-00421 | Claire, SLUS-00592 |
|---|---|---|
| VBlank counter | `0x800a5110` | `0x800a4fc4` |
| Playtime start offset | `0x800c674c` | `0x800c6514` |
| Saved playtime | `0x800cc7d0` | `0x800cc598` |
| Start pause byte | `0x800d7d22` | `0x800d7ae2` |
| Character byte | `0x800cc7da` | `0x800cc5a2` |
| Flags word (bit 30: scenario B) | `0x800cc7e4` | `0x800cc5ac` |
| Clock routine | `0x800e0ab0` | `0x800e0870` |
| Main-loop hook | `0x8002a8d0` | `0x8002a880` |
| Text function | `0x8002ee40` | `0x8002ee0c` |
| Color hook | `0x80030dac` | `0x80030d78` |
