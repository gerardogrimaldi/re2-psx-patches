# HAND OFF - Resident Evil 2 patches (updated Dec 22 2026)

Read this first, then `CLAUDE.md` (rules) and `DOOR_LOADING_PROBLEM.md` (how fast doors work and
every test). The old Codex notes about the clock are kept at the bottom.

## 1. Released (committed, public)
Pause stops the time, clock on screen, CLOCK ON/OFF on the Option screen, time stops there.
All 8 discs (USA, Dual Shock USA, Japan v1.0, Japan Dual Shock). Releases v1.0.0 to v1.2.0.
Builders: `patch_re2_pause.py`, `patch_re2_clock.py`, `patch_re2_option.py`.

## 2. Fast doors (RELEASED v1.3.0, Dec 22; repo renamed to gerardogrimaldi/re2-psx-patches)
`git push` from this shell can hang on a login window: use `git -c credential.helper= -c credential.helper='!gh auth git-credential' push`.

| Discs | Door tests in DuckStation |
|---|---|
| USA Leon SLUS-00421 | all passed (room 11C cannot be tested) |
| USA Claire SLUS-00592 | all passed (same) |
| Japan Leon / Claire SLPS-01222 / 01223 | all passed (same) |
| Dual Shock USA Leon SLUS-00748 | stages 1-2 only: 96 doors arrived, 0 wrong files. Stages 3-7 untested |
| Dual Shock USA Claire SLUS-00756 | built, file checks pass, doors not tested |
| Dual Shock Japan SLPS-01510 / 01511 | built, file checks pass, doors not tested |

- Builds on the PC: `dumped roms\Fast Doors Switch Test\{usa,japan,dualshock,japan-dualshock}\`.
- Tools: `research\fast-doors\all-discs\` (read its README). `research\fast-doors\` = first version.

## Solved Dec 22: freeze on the real PS1 when switching FAST DOORS OFF
BIOS FlushCache in apply() froze the console (USA Claire; Leon did not). Test disc without the call worked.
Fixed in `fastdoors/fastcode.py`; all 8 rebuilt in `dumped roms\Fast Doors v2\` (Claire = the tested disc,
byte for byte). The `(Fast Hack Switch)` folders on the card hold the new builds (16 bins read back OK); test folders deleted.
Fixed, on the card (8 bins read back OK), waiting for the console test: Dual Shock had no voices in the fast discs. Their file table has 859/858 entries but
only 631/627 were updated (Leon's count), so voices, movies and extra-mode rooms pointed at old places. Fixed in
`fastdoors/profiles.json` (+ check in checkdisc.py); DS discs rebuilt in `dumped roms\Fast Doors v3\`.
USA/Japan v1.0 current builds stay `Fast Doors v2`.

**Dec 22, PS1 test by the user:** first two minutes of every disc fine (movies, audio, ON/OFF). Deployed as v1.3.0.

**Cleaned Dec 22:** all built discs and the `Play*.bat` shortcuts were deleted; only the original dumps remain.
Paths to builds below no longer exist. Rebuild: `python patch_re2_clock.py` / `python patch_re2_doors.py`.
The old test tools in `research\fast-doors\all-discs` need those builds first (their `setup.py` reads `Pause and Clock Patched`).

## 3. Open
1. Dual Shock stages 3-7: needs a save from later in the game, or play through. Forced jumps there loop
   re-reading a door file, also on the untouched original, so they prove nothing. Cause not known.
2. Door tests for Dual Shock Claire and both Japanese Dual Shock discs.
3. A complete playthrough and most doors on a real console.

## 4. Known things
- Claire's door 300>308 takes over 10 s (13.4 s on, 15.2 s off in one run): the room loads many enemies.
- Dual Shock: rooms of the extra modes (A-G files) are not prepared; they should load the normal way
  (not tested).
- Japanese disc 1: the clock showed during the title demo. Not checked on the released disc; if it
  does there too, it is a small bug in the released clock.
- A save state made with another build keeps the old code: use memory card saves.

# Older notes (Codex, Dec 21): combined pause and clock patch

## Requested result

Create separate patched disc copies for Leon SLUS-00421 and Claire SLUS-00592 that include the existing Start-pause playtime fix and display the current total playtime during gameplay. Draw a small blue clock in the bottom-left corner, visually similar to the green final-boss countdown. The player supplied a screenshot as the visual reference. Keep the existing pause-only output available.

## Current state

The pause-only patch is complete. `patch_re2_pause.py` builds it from the original tracks and verifies the expected executable hash. `PAUSE-TIMER.md` documents its operation and DuckStation tests. A combined clock and pause patch is now built by `patch_re2_clock.py` and is documented in `CLOCK-AND-PAUSE.md`. Both variants have been tested in DuckStation during gameplay, pauses and inventory. Complete playthrough and final boss testing remain.

Leon uses VBlank counter `0x800a5110`, current playtime offset `0x800c674c`, saved time `0x800cc7d0`, and Start pause byte `0x800d7d22`. Claire uses `0x800a4fc4`, `0x800c6514`, `0x800cc598`, and `0x800d7ae2`. During play the total is the saved time plus VBlank count minus offset. The save routine updates the saved time and offset together, so sample coherently and verify transitions. The existing pause patch increments the offset during Start pause.

The local helper a script in temporary storage extracts each original PS-X executable and decodes MIPS instructions. Its `trace-re2.py` can control an isolated DuckStation instance through its debugger. These files are in temporary storage and may be removed by the system. The user’s original dumps are in `dumped roms` and their DuckStation executable is in `Duckstation PS1`.

The external Resident Evil 2 Starter Kit symbol map names `Print8`, `Print14`, `Print_main`, and `Moji_trans_main` in MOJIDISP.C. It targets a different edition, so its addresses must not be used directly for these discs. Source: https://raw.githubusercontent.com/MeganGrass/Resident-Evil-2-Starter-Kit/main/source/assembly/bio2.s

## Rendering investigation

The actual Leon main loop draws the literal `Paused` using `jal 0x8002ee40` at `0x8002a5c8`. The corresponding Claire call is `jal 0x8002ee0c` at `0x8002a57c`. Both pass x=135 in `a0`, y=107 in `a1`, zero in `a2`, `0x4000` in `a3`, and a string pointer at `16(sp)`. The entry routines set up a pointer to the stack arguments and call a shared formatter at `0x8002ee6c` (Leon) or `0x8002ee38` (Claire). The formatter queues x, y, and flags before processing the string. The relationship of flags to color and rendering, and whether these text assets can match the desired countdown digits, still requires runtime verification.

Both main loops call other rendering functions after the pause handling. For Leon inspect around `0x8002a7a0` and the unpaused loop path near `0x8002a8d0`. For Claire inspect around `0x8002a750`. These addresses are leads, not verified clock hooks. The startup region used by the existing pause patch is already occupied and cannot also contain the clock routine.

An experimental Leon RAM-only hook at `0x8002a8d0` successfully drew a live `HH:MM:SS` value in the bottom-left corner with `0x8002ee40` and then invoked the displaced `0x8002f620`. The screenshot `clock-preview.png` captures it. The prototype called the game formatter with x=12, y=216, a2=0, a3=0x4000, and a pointer to the formatted string at 16(sp). It used the total saved time plus (VBlank count minus time offset), divided by 60 for seconds. This temporary hook was tested only on an original save state and uses temporary space at `0x80100100`, which is not established as safe beyond the initial room. It is not part of the disc image and does not establish that the pause fix is active in that save state. The comparable Claire call at `0x8002a880` targets `0x8002f5ec`.

The observed prototype text is white. Leon's text renderer near `0x80030dac` loads a fixed `0x64808080` primitive color value, so the clock needs a targeted color implementation that does not recolor other text. Investigate the glyph rendering path and texture modulation. A possible way to reserve permanent code space is extending the heap start after the BSS end, but code loading, initialization, and collision with overlays must be verified before use.

## Work remaining

1. Locate and verify the final-boss countdown renderer and its texture or find another game-native digit renderer available throughout gameplay. Identify render coordinates, color, scaling, resource lifetime, and rendering order on both exact disc versions.
2. Find a safe per-frame rendering hook and space for code and any assets. Do not put drawing inside the VBlank callback. Preserve the existing pause patch and the game’s register, stack, and GPU state.
3. Render total saved time plus current elapsed time in a compact blue bottom-left display. Check game startup, loading a memory-card save, saves, pausing, inventory, room transitions, cutscenes, and the final boss countdown.
4. Extend the image builder to create a separate output directory with both features. Recalculate and validate changed Mode 2 Form 1 sector EDC/ECC using the existing functions. Verify the source hashes and boot both patched CUE files from a cold start.
5. Compare the displayed playtime with the game’s saved and ending playtime, including repeated pauses and time in inventory. Test both discs and document exact limitations and paths.
