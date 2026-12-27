# "What next" hint: technical notes

State on Dec 26 2026. The code is on git branch `hint` (added with `git add -f`, as `local\` is
ignored); nothing is pushed or released. No game data or save states belong in it
(`tools\recs.json` and `user-save\` stay out).

## What it does

While playing, the top left shows the next item's picture and two lines of text (what, where).
`HINTS ON/OFF` on the Option screen hides it (ON after every power on).
The discs also have the clock and fast doors.

| Disc | Program | Run | Steps |
|---|---|---|---|
| 1 (Leon) | SLUS-00421 | Leon A | 42 |
| 1 (Leon) | SLUS-00421 | Leon B | 46 |
| 2 (Claire) | SLUS-00592 | Claire A | 46 |
| 2 (Claire) | SLUS-00592 | Claire B | 49 |

Each character has both runs on their own disc. Disc 1 holds only `PL0/RDT` room files (Leon),
disc 2 only `PL1/RDT` (Claire). The last digit of a room file name is also the character.

Only the plain USA discs. Not Dual Shock, not Japan.

## Build

    python local/hint/build.py "dumped roms/Hint Test 11"

Needs `dumped roms\Resident Evil 2 (USA)\`. Makes `<folder>\usa\Disc 1 - ...` and `Disc 2 - ...`.
It refuses an existing disc folder. Newest build: `dumped roms\Hint Test 10\`
(6 had a flickering picture, 7 has no frame, 8 has no carry warnings, 9 has them under the hint).

| File | What is in it |
|---|---|
| `routes.py` | the four step lists (the only thing to edit for wording or order) |
| `build.py` | the in game code, pictures, tables, disc build |
| `option_doors.py` | copy of `fastdoors\option_doors.py` with a third Option line |

`build.py` wraps `patch_re2_doors.build_disc` and copies `option_doors.py` into the fast doors
work folder, over the released one.

## Steps

`step(done, picture, first, second, or1, or2, flags)`. The hint shows the first step of the
current run with none of `done`, `or1`, `or2` true. `flags=ANY` also shows it while playing
Ada or Sherry. Lines are at most 22 characters, **letters, digits and spaces only** (the game's
font draws a comma as another sign; `build.py` now refuses punctuation).

| Kind | True when | Game data |
|---|---|---|
| EVENT n | script flag n is set | flag group 4 |
| ITEM n | item with flag n was taken, rooms 1xx-4xx | flag group 8 |
| LATE n | the same, rooms 5xx-7xx | second array |
| GONE id | item id is not carried | 11 inventory slots |
| HAVE id | item id is carried | 11 inventory slots |
| DOOR n | locked door n was opened (lock byte & 0x3F) | flag group 31 |
| STAGE n | stage number (0 based) is at least n | current stage |
| FLAG3 n | flag n of group 3 (plugs, stones) | flag group 3 |

`SEWERS`, `FACTORY`, `LAB` (STAGE 3, 4, 5) end the steps of an area you have left.
STAGE 8 and 9 are never reached: a last step that stays.

Flag bits count from the top of each word: word `base + (n >> 5) * 4`, mask `0x80000000 >> (n & 31)`.

## Inside the disc

`space` is the end of the program's BSS: 0x800E0AB0 (disc 1), 0x800E0870 (disc 2). The area is
zero in the original program and nothing points into it. The heap start is moved up by
`RESERVE = 0xF000` with `ori a0, v1, 0xF000` at `crt_setup + 12`. It must be `ori`: `addiu` reads
a value of 0x8000 or more as negative. `space & RESERVE` must be 0.

| Offset from `space` | Content |
|---|---|
| 0x000 - 0x1100 | clock, menu records |
| 0x5F8, 0x5F9 | FAST DOORS off, HINTS off |
| 0x1100 | hint code (944 bytes) |
| 0x1900 | step table, 8 bytes a step, 128 steps at most |
| 0x1D00 | text, 2 x 24 bytes a step |
| 0x3500 | which picture each frame buffer holds (2 bytes) |
| 0x4500 - 0x4C00 | Option screen code |
| 0x4C00 | 2 x 60 copy-to-VRAM packets |
| 0x6640 | pictures, 632 bytes each, 46 at most (now 34 and 40) |
| 0xD400 | silver frame: 2 x 2512 bytes of copy-to-VRAM packets |

The frame round the picture (`frame_pixel` in `build.py`: 4 pixels wide, corner radius 6, lit
from the top left) is made at build time. It hangs off the last picture packet of each page, so
it is drawn over the picture's corners, and the game links the last frame packet on to the list.

Table row: `done kind, n, or1 kind, n, or2 kind, n, picture index, flags`
(flags bit 0 = ANY, bit 1 = character: 1 Claire, 0 Leon). Both runs of a disc are one table;
the scenario bit picks the half.

The code is hooked into the main loop (0x8002A8D0 disc 1, 0x8002A880 disc 2) in front of what
was called there. It draws only while the in game bit (state bit 30) is set and the status
screen bit (14) is clear.

- Text: the game's print routine, `a0=x a1=y a2=0 a3=0x4000 16(sp)=ASCII`.
- Picture: `COMMON/DATA/ITEMALL.PIX` (40x30, 8 bit, index = item id), colours from
  `COMMON/DATA/ST0.TIM` bytes 532..1044. Reduced at build time to 16 colours a picture
  (weighted k-means) to fit; expanded into the packets in game only when the picture changes.
  The packets are chained into the list that already holds the text.
- **Where to copy:** a copy to video memory ignores the drawing offset, so the code reads the
  line the current buffer draws at, `lhu draw + buffer * 152 + 10`, and uses the packet set and
  picture cache for that line. Buffer 0 draws at line 240 while line 0 is on screen.

### Game memory

| | Disc 1 | Disc 2 |
|---|---|---|
| state | 0x800C7CE4 | 0x800C7AAC |
| character (1 Claire, 0 Leon) | 0x800CC7DA | 0x800CC5A2 |
| flags (bit 31 Claire, bit 30 scenario B) | 0x800CC7E4 | 0x800CC5AC |
| events (group 4) | 0x800CC980 | 0x800CC748 |
| items taken (group 8) | 0x800CC9E8 | 0x800CC7B0 |
| items taken, stages 5-7 | 0x800CCA08 | 0x800CC7D0 |
| doors (group 31) | 0x800CCB60 | 0x800CC928 |
| group 3 | 0x800CC960 | 0x800CC728 |
| stage, room, cut (halfwords) | 0x800CC948 | 0x800CC710 |
| inventory | 0x800CCB68 | 0x800CC930 |
| frame buffer index | 0x800C6750 | 0x800C6518 |
| text list | 0x800DAA70 | 0x800DA830 |
| print routine | 0x8002EE40 | 0x8002EE0C |
| draw setup of buffer 0 (152 bytes a buffer) | 0x800D7AC8 | 0x800D7888 |

The last one is 0x240 apart, not 0x238.

## Carry warnings (experiment)

The name of a missing item, in amber at the bottom right on the clock's line (`SPADE KEY`), while
the step shown needs something that is not in the inventory. It was a third line under the hint
(`BRING THE SPADE KEY`) until the user asked for it beside the clock. `step(..., needs=[need(item,
unless)])` in `routes.py`; `BRING` holds the name for each item. 68 steps have one. It shows with
CLOCK OFF too: HINTS decides.

**At most 10 letters.** The font is about 12 pixels a letter and Claire's clock ends near x 180.
The build checks it and right-aligns each name at x 308.

- **Keys:** the locked door on the way from the step before, worked out from the door records
  (remove one lock: is the target still reachable?). Not needed once that door is open.
- **Puzzle pieces:** not needed once the game has marked the piece as placed: jewels EVENT 43,
  cog EVENT 76 (also ends the crank warning), Leon's plugs FLAG3 101-104, Claire's stones
  FLAG3 2-4, medals EVENT 116/117, joint plugs EVENT 136, vaccine base EVENT 157, box key EVENT 159.
- **Lighter:** Claire only. Leon carries it in the eleventh inventory slot, which is his own.
- **In the program:** table at `space + 0xE800` (8 bytes: step, item, kind, n, text, 0, x as a
  halfword), ending 0xFF; names at `space + 0xEB00`. The colour hook at the glyph renderer goes to
  the hint first: a line printed at y 216 with x 150 or more is amber, anything else goes on to the
  clock's check.
- **Tested (Hint Test 10):** spade key, red handle, eagle, wolf medal (Claire A), four plugs
  (Leon A), beside the clock; spade key and plugs gone once carried. Lighter and cog were last
  seen in Hint Test 9. The other names were not looked at.
- **Known gaps:** `UNICORN` may show between putting the medal in the statue and
  taking the key; it does not say whether the item is in the item box; `USE BLUE CARD KEY` counts
  as done when the card is stored in the box (its done test is "not carried").

## Where the route data comes from

Order of the steps (speed runs; the guides are copyrighted, their text is not in the project):

- Claire A: PS1 Claire A speed guide by Mark Kim, pasted by the user.
- Claire B: speed guide by Jim Irwin, pasted by the user (joint plugs added, it leaves them out).
- Leon B: speed guide by Mark Kim, pasted by the user.
- Leon A: "Scenario A speed walkthrough" by minesweeper.

Room, flag and lock numbers come from the disc's own room scripts (`tools\scen.py`,
`tools\subs4.py`, `tools\who.py`). Script opcodes: item 0x4E/0x69 (id at +14/+22, flag 4 bytes
after), door 0x3B/0x68, check 0x21, set 0x22, take item 0x62, has item 0x5E, give item 0x76,
if 0x06, else 0x07. `ck 1:1` is the scenario (1 = B).

GameFAQs, geocities and video-games-museum refuse automated fetches.

## Is every item on a route? (`python local/hint/tools/cover.py`)

It lists key items a run places that no step mentions. All of them on Dec 26 are on purpose:

- rooms 7xx (joint plugs, platform key, rocket) exist only for the B endings;
- the red card key (armory) is optional; only Claire B's guide takes it;
- second copies (crank 43@29 / 43@106, shotgun in room 101, cabin key in A runs);
- Leon B unicorn medal and spade key: the files room is a dead end in that run;
- lab key card in B runs, master key in Leon A, vaccine in Claire B (its base is A only);
- **open:** Claire B has a second wolf medal in room 40C (flag 45). Taking that one does not
  end the wolf medal step; placing the medals does.

## Testing

Always a separate DuckStation copy, off the desktop, never the user's window or saves.

Make the copy (`<LABS>\lab4`) from the DuckStation folder, then in its `settings.ini`:
RAM 2 MB (no 8 MB option), `[CPU] ExecutionMode = Interpreter`, `[Debug] EnableGDBServer = true`,
`GDBServerPort = 19177`, `[Audio] OutputMuted = true`, `[Main] ConfirmPowerOff = false`,
`PauseOnFocusLoss = false`, `SaveStateOnExit = false`, `[AutoUpdater] CheckAtStartup = false`,
`[BIOS] PatchFastBoot = true`, `[GPU] Renderer = D3D11`, pad keys W S A Q (circle, cross,
square, triangle), arrows, Enter, Backspace, hotkeys F1 F2 F10 Tab. Port = 19173 + N for labN.

From `local\hint\tools\` (Git Bash):

    export LABS=<folder that holds lab4> LAB=lab4 BUILD=<build folder>
    DISC=1 SCEN=0 python walk.py      # Leon A    (DISC=2 Claire, SCEN=1 the B run)
    powershell -File sheet.ps1 -out sheet.png -names s00,s01,s02

`walk.py` starts a new game, jumps to the main hall before the street zombies arrive, sets the
B bit if asked, then sets each step's `done` flag in turn and takes a screenshot (`s00.png` ...),
and checks that code, table, text and pictures in memory still equal the disc.

Result on Dec 26: all 183 steps showed their picture and text; HINTS OFF hid them.
After the last change (commas removed) Leon B was walked again on `Hint Test 6`.

Other tools: `addr.py` (map disc 2 addresses to disc 1), `scen.py` (items and doors per run),
`who.py` (which room sets a flag), `preview.py` (original and 16 colour pictures side by side),
`rooms4.py` (items by room as JSON), `recs.json` (door records used to jump; game data).

To check that something drawn does not flicker, add `ShowVRAM = true` under `[Debug]` in the
test copy's `settings.ini` and take screenshots: every freshly drawn frame must have it. Plain
screenshots do not show this.

## Not proven, not done

- Flags were set by the test, not by playing. A step could stay after you did it.
- Many room names are guesses.
- On the real PS1 only played by the user; Leon A showed the flicker, the fix is not yet seen there.
- B runs: powering the lab elevator (block, vent, switch) has no step of its own.
- B runs: if the alligator was killed in the A run, its step stays until a medal is taken.
- Ada and Sherry parts: no hint, except the club key box puzzle.
- 4th Survivor and Tofu: not looked at.

## Mistakes not to repeat

- The picture was first copied to `buffer * 240`, which is the frame on screen: steady text,
  flickering picture on the real PS1. All the emulator screenshots had looked right.
- The B runs were first put on the wrong discs. Check which `PL` folder a disc has.
- Save states carry the old code and bring the old disc back.
- Writing whole flag blocks while testing turns the game black; set single bits.
- A failed screenshot step leaves old PNGs that look like results; delete `s??.png` first.
- A window of the test emulator was once one the user was playing. Keep it off screen and ask
  before driving or closing any window that was not just started.
- The reserve must not be loaded with `addiu`.

## Kept from the user

`user-save\SLUS-00592_1.sav`: their DuckStation save state from the test window. It only works
with `dumped roms\Hint Test 2\`.
