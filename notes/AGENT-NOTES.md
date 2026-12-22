# Resident Evil 2 (PS1, USA) pause + playtime clock patch — notes for Claude

Taking over from a Codex session (it stopped on a usage limit, Dec 21 2026, 22:22).
These are patches of the user's own disc dumps, played in DuckStation.

## Layout (deploy-ready since Dec 21 2026)

- Committed: `README.md`, `docs/`, the two builders. `.gitignore` is a whitelist.
- Local only: `dumped roms\`, `Duckstation PS1\`, `Play * with clock.bat`, `notes\` (old notes,
  research handoff, previews, original photos).
- Dumps: `dumped roms\<version folder>\` (USA, Dual Shock, Japan, Japan Dual Shock). Never modify them.
- Current patched discs: `dumped roms\Pause and Clock Patched\{usa,dualshock,japan,japan-dualshock}\`.
- USA works on the user's hardware. Dual Shock and Japan tested only in DuckStation.
- Japan v1.0: no pause; Start opens the status screen. Time freezes there (flags bit 15), the
  user asked for it. Tested live in DuckStation on Leon.
- `patch_re2_option.py`: CLOCK ON/OFF on the Option screen (CONFIG.BIN), time stops there.
  On the Japanese discs confirm is Circle (W), not Cross.
- The user wants short tests.

## Rules

- Never overwrite or delete the original dumps in `dumped roms\`.
- Never commit game data, BIOS, memory cards or save states.
- Builders refuse to overwrite an output folder: build into a new folder.
- Keep `README.md` and `docs/TECHNICAL.md` true when things change.
- Test in an isolated copy of DuckStation; don't touch the user's settings or save states.

## Fast doors (released v1.3.0, Dec 22 2026)
- Cleaned Dec 22: all built discs and `Play*.bat` were deleted (only original dumps left). Disc paths below are history; rebuild with the builders.
- Target is the real PS1 with an xStation. Time doors only at normal disc speed (no DuckStation speedups).
- Test discs, plain USA (both discs): `dumped roms\Fast Doors Switch Test\usa\`; on the SD card in
  `Resident Evil 2 (USA) (Fast Hack Switch)`. Doors take about 2 s instead of 7 s.
  `FAST DOORS ON/OFF` on the Option screen (ON at power on).
  The first Leon version without the switch is in `dumped roms\Fast Doors Test\`.
- Japan v1.0 (both discs): built and all doors tested Dec 22, in `dumped roms\Fast Doors Switch Test\japan\`;
  all 8 discs are on the SD card in the four `... (Fast Hack Switch)` folders (copied and read back Dec 22).
- Dual Shock USA and Japan (4 discs): built Dec 22 in `...\dualshock\` and `...\japan-dualshock\`.
  Only USA disc 1 door-tested, stages 1-2 (96 doors arrived, no wrong data); the rest untested.
  Forced jumps into many later rooms hang on the untouched original disc too.
  Tools for all 8 discs: `research\fast-doors\all-discs\`.
- Released Dec 22 as v1.3.0 (`patch_re2_doors.py` + `fastdoors/`). Commit, push and release only when the user asks.
- Never call BIOS FlushCache from the switch: it froze the real PS1. Current builds: USA and Japan v1.0 in `dumped roms\Fast Doors v2\`, Dual Shock in `...\Fast Doors v3\`.
- How it was built, how to port or test, mistakes not to repeat: `notes\HOW-IT-WAS-BUILT.md`.
- Current state and next steps: `notes\CLOCK-PATCH-HANDOFF.md` (the hand off file).
- Read `notes\DOOR_LOADING_PROBLEM.md` first; sources and tests in `research\fast-doors\`.
