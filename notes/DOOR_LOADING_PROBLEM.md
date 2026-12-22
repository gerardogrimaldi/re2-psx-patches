# Door loading: solved on a test disc (USA, Leon, disc 1)

Updated 2026-12-22. Status: works in DuckStation at normal disc speed, now with an ON/OFF switch
on the Option screen. Not yet tried on the real console. Only USA disc 1 so far. Not committed,
not released.

## What the user wants
Faster doors in RE2 on the **real PS1 with an xStation**. DuckStation is only for testing and
must run at normal disc speed (read/seek speedup 1, no "Fast Forward While Loading"): a real
PS1 cannot read faster than 2x (150 sectors/s), whatever the xStation's card can do.

## Result (button press until the player is back in control)
| | original | test disc |
|---|---|---|
| ten usual doors | 7.3 s | 2.35 s |
| same random walks, 93 doors | about 7.1 s | about 2.1 s |
| all doors of the disc (257 timed) | - | average 2.07, median 1.97, 0.75 to 5.0 |

The slowest one, 219>216, contains about 1 s of the room's own scene.
The first room with zombies after loading a memory card save takes about 1.2 s more.

## Where the original loses the time
- Fixed wait of 90 frames for the music fade, then a 31 frame black fade.
- About ten files per door, each with its own seek, pause and restart.
- The animation has a fixed length (about 300 steps, one per frame; ladders 165).
- The room's picture is only read after the animation.

## How the test disc does it
1. **One read per door.** Every door has a "bundle": all files it needs, packed (LZ), in the
   order the game asks for them. It is read as one stream into a ring in memory. The game's
   file reader is hooked: files in the bundle are unpacked from the ring straight to their
   place, everything else is read the old way.
2. **Disc order.** The pictures of a room are followed by the bundles of the doors leaving that
   room, so the drive hardly has to seek. All other files are unchanged, only moved.
3. **No waiting.** No 90 frame wait, short music fade during the screen fade, 16 frame fade, and
   the picture is loaded during the door.
4. **Animation speed per door** (1 to 4 steps per frame, stored in the bundle) so that the door
   is wide open when the room is ready.

Safety: every sector's own position is checked (a lost one is read again), and every file is
checked with the game's own check byte. If that fails, the game reads the file the old way.

Time per door now: 99 of 129 frames are pure reading at 2x, 10 start, 5 restarts, 15-18 end.
More speed would need less data (better packing) or an earlier start.

## The switch: FAST DOORS ON/OFF
- A line under CLOCK on the Option screen (title menu OPTION, or SELECT in the game). Left, right
  or confirm changes it. ON at every power on, like CLOCK; it is kept after RESET.
- OFF puts the game's own 18 instructions back (`apply` in `fastcode.py`, then FlushCache), so
  doors behave as on the original disc: about 7 s. Only the disc layout stays different.
- The Option screen has room for 90 letter records a frame, and the two new lines together with the
  game's own need more: they draw from buffers of their own. Without that the screen froze.
- The reserve after the program grew from 0x600 to 0xD00 bytes (`option_doors.py`). The game keeps
  nothing there; checked after the intro movie, a new game and a death.

## Facts (SLUS-00421)
- File table: RAM 0x800917D0, 0x277 entries {u32 size, u24 LBA, u8 check}. Check = XOR of the
  byte at every 512th position, start value from the table, result 0 = good. 0xFF = no check.
- ZNULL.DAT (LBA 263539) is the **audio track 2**, not spare space.
- STAGEn.BIN is one sector. Enemy files contain code that calls the exe, so "unused" functions
  must be checked against all files of the disc (`dead2.py`).
- Tasks: 3 game tasks in BIOS threads. Slot 3 has no GTE enabled (original weakness): a second
  door task started on top of a running one crashes. Cannot happen in normal play, only when a
  test forces a door during another screen ("You died", inventory).
- Main state byte 0x800D7330: 0 playing, 1 door, 2/3/5 other screens.
- The end of the music clears the echo memory with the same "transfer finished" signal that the
  door sound waits for. With the shorter fade that froze some doors; `music_end` waits for it.
- Door drawing memory: all types stay below 0x801B2494, except type 4 (to 0x801B9CD8) and type
  27 (to 0x801B8888). Those two use a small ring.

## Memory and code used
| What | Where |
|---|---|
| Ring | 0x801B2C00-0x801BCC00 (types 4 and 27: from 0x801BA400), only during a door |
| List of the door's files | 0x801BCC00, 1020 bytes, only during a door |
| New code, in unused functions | 0x80045EBC, 0x8008C908, 0x8008296C, 0x800285BC, 0x8005A3F4 |
| Door table (266 x 6 bytes) | 0x80047EE0 |
| Variables | 0x80046578 (64 bytes) |
| Switch routine and its 18 word pairs | 0x8002900C |
| Option screen code, letter buffers | reserve at 0x800E0AB0 (with the clock) |
| Hooks | end of `fastcode.py` (`build`) |

## Tests done
- Every door of the disc: right room, 2,074 files compared inside the game, 0 wrong, 10 read
  the old way. Room 11C cannot be tested (jumping there stops the original disc too).
- Copy set up like the user's DuckStation (2 MB, recompiler) and the interpreter: 390 doors in
  random walks, 0 problems. Before that about 450 doors, only test artefacts.
- Marvin's scene (202): same camera cuts and same end as on the original.
- Disc: 634 files, all identical to the original content; positions and checksums right.
- Cold start, intro, memory card, new game, Kendo scene with voices, pause, clock, Option menu.
- R3000 load delay rules (`hazard.py`): 0 problems. Stacks (`stack.py`): door task 552 of 768
  bytes (original 424), main task 1360 of 2048 (original 1328).
- With the switch: all doors again (266; 2.06 s average, 2,074 files, 0 wrong, only room 11C
  untestable). 420 doors in walks flipping the switch every third door, 0 problems (ON 1.7 s,
  OFF 6.8 s). Menu moves, confirm, cancel, RESET, title and in-game OPTION, new game.

## Limits
- The disc is 357,809 sectors (79:31). Fine for xStation and emulators, 80 minute CD-R at most.
- A save state made with another build keeps the old code: load from the memory card.

## Claire, plain USA disc 2 (SLUS-00592), Dec 22
- Built with the ported tools (`fast-doors\all-discs\`). The G and H areas differ from Leon's disc:
  0x8008E73C and 0x800825AC.
- All 267 doors forced: 2,079 files, 0 wrong, average 2.2 s; only the three doors to or from room 11C
  untestable. 300>308 is long with the switch on or off (13.4 s / 15.2 s in one run): Claire's room 308
  loads many enemy models after the door.
- The Option screen line turns the 18 words on and off. New Game reaches gameplay.
- The black screen on the intro narration during scripted New Game starts also happens on the
  released disc without fast doors: it is the test script's fast forward.
- Forcing a door during the opening scene crashes: wait until the player has control.

## Japan v1.0 (SLPS-01222, SLPS-01223), Dec 22
- Option screen: JAPAN layout, write pointer 0x801C4530, confirm is Circle.
- Disc 1: 266 doors forced, disc 2: 267; 0 wrong files, about 2.1 to 2.2 s; only room 11C untestable.
  Some doors give no end time in one pass (cutscene in the room); rerun alone they are fine.
- Menu words on/off checked on disc 1. Builds in `dumped roms\Fast Doors Switch Test\japan\`.
- The player brought the character to the gun shop (room 101) and the tests ran from a save state there:
  much quicker than scripting the opening.
- Seen on Japan disc 1: the clock shows during the title demo. Not checked on the released disc.

## Dual Shock (SLUS-00748/00756, SLPS-01510/01511), Dec 22
- Reader differs (frame 56, saves s5; JP sound reader saves s4 first): `reader`/`vab` in profile.json.
  Door code takes the stage modulo 9, and one door kind skips the animation (music_late).
  G and H areas differ per disc (see `fast-doors\all-discs\profile.py`). Sound files start at entry 353.
- Option screen: 8 rows, 15 apart. Extra-mode rooms (A-G) are not planned: they load as always.
- USA disc 1: forced doors in stages 1-2: 96 arrived, 0 wrong files. Forced entry into most later
  rooms loops re-reading a door file; tried on the untouched original too (10D>21B, 300, 600).
  Walking door by door stops at 20F>211. So stages 3-7 are untested: needs a later save.
- Other three discs: built, file checks pass; doors not tested.

## Next
1. User tries both USA discs on the xStation.
2. If they like it: one builder in the style of `patch_re2_*.py` for all 8 discs (addresses per
   disc, unused functions and door memory checked again for each), then README and TECHNICAL.
3. Release only when asked.

## Where things are
- Test discs with the switch: `dumped roms\Fast Doors Switch Test\usa\` (Disc 1 and Disc 2)
- Test disc always on (also on the SD card, "Fast Hack"): `dumped roms\Fast Doors Test\usa\...`
- Sources and tests: `research\fast-doors\` (read its README)
- Older tools of the first attempt: `local\tools\`
