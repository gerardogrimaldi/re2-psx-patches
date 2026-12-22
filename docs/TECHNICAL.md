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

## The CLOCK line and the stopped time on the Option screen

`patch_re2_option.py` hooks `COMMON/BIN/CONFIG.BIN` (LBA 25) in four places: the list's input,
the row highlight, the choice of word list and the end of the row loop. The last one draws the
`CLOCK` row and its `ON`/`OFF` word with the screen's own font. The new code, two row records
and the words live in the heap reserve, which is now 1536 bytes. The other rows are moved to
make room.

The game keeps a direction "newly pressed" for several frames, so the input code acts on it once.

The end of the row loop runs once a frame. It adds the frames since the screen was last drawn
to the playtime start offset, unless the pause routine is already doing so. A gap of 16 frames
or more means the screen was closed in between.

There are four builds of the screen (USA, Dual Shock, Japan, Japan Dual Shock); their addresses are `USA`,
`DUAL_SHOCK`, `JAPAN` and `JAPAN_DUAL_SHOCK` in that file, and the per-disc ones are in its `DISCS`. Both Dual Shock builds load it at `0x801bfa18`, the others at `0x801bf218`.
On Dual Shock a hook on the instruction that reads the cursor stopped the screen from loading,
for a reason not found; the hook sits eight instructions later.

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

## Fast doors

Built by `patch_re2_doors.py` with the scripts in `fastdoors/`, on top of the pause and clock patch.

### Where the original loses the time
A fixed wait of 90 frames for the music fade and a 31 frame black fade; about ten files per door,
each with its own seek, pause and restart; a door animation of fixed length; and the room's picture
read only after the animation.

### What changes
- **One read per door.** Each door has a list of the files it needs, packed (LZ) in the order the
  game asks for them. It is read as one stream into a ring in memory. The game's file reader is
  hooked: listed files are unpacked from the ring to their place, other files are read as before.
- **Disc order.** A room's pictures are followed by the doors leaving that room, so the drive hardly
  seeks. Other files are unchanged, only moved; the game's file table and the ISO directory follow.
- **No waiting.** The 90 frame wait is gone, the fades are shorter, and the picture loads during the door.
- **Animation speed per door** (1 to 4 steps a frame), so the door is open when the room is ready.

Each sector's own position is checked, and each file is checked with the game's own check byte.
If that fails, the game reads the file the normal way.

The new code and the door table sit in functions the game never calls. `FAST DOORS OFF` writes the
game's own instructions back; only the disc order stays different. It does not call the BIOS
`FlushCache`: on a real console that call froze the game. The 4 KB instruction cache is refilled
many times before a changed place runs again.
The reserve after the program grows from 0x600 to 0xD00 bytes, for the second Option row and its
own letter buffers (the game's buffer holds only 90 letters a frame).

### Per disc
`fastdoors/profiles.json` holds, for each disc, the addresses that correspond to the ones used in
the code for USA Leon (SLUS-00421), plus a few file numbers. The Dual Shock discs also differ in the
file reader (`reader`, `vab`). It contains no game data. `flags.json` holds story flags read from a
game in progress; they decide which enemies a door has to load.
