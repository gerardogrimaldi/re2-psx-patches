# Resident Evil 2 / Biohazard 2 (PS1): pause fix, playtime clock and fast doors

In the original game the playtime keeps running while you are paused. This patch freezes it,
and adds a clock at the bottom left of the screen showing who you play, which run it is,
and your playtime. The **Option** screen gets a `CLOCK ON/OFF` line and no longer
counts as playtime.

A second, experimental builder also makes the [doors load much faster](#fast-doors-experimental),
and a third, newer one adds a [next item hint](#next-item-hint-test).

![Original PlayStation on a CRT TV](docs/images/crt-clock.jpg)

*Running on original hardware (Claire's disc, Sony WEGA CRT).*

## Supported versions

| Version | Discs | Clock | Start freezes time |
|---|---|---|---|
| USA, first version | SLUS-00421, SLUS-00592 | yes | yes |
| USA, Dual Shock Ver. | SLUS-00748, SLUS-00756 | yes | yes |
| Japan, first version (Biohazard 2 v1.0) | SLPS-01222, SLPS-01223 | yes | yes, while the status screen is open |
| Japan, Dual Shock Ver. | SLPS-01510, SLPS-01511 | yes | yes |

The Japanese first version has no pause screen: **Start** opens the status (inventory) screen. The patch
freezes the time whenever that screen is open.

## What you get

- **Start** pauses the game *and* the playtime. In the USA versions the inventory still counts, as before.
- `Leon A` in blue or `Claire A` in red, followed by the time in white (`HH:MM:SS`, up to 99 hours).
- `B` instead of `A` in the second scenario.
- The Hunk and Tofu minigames show the time only.

The time is the game's own playtime, the value stored in your save file and shown at the
end of the game, not the time of day.

The clock appears only while a game is being played. The title screen, main menus and intro have no
clock. Pause and the inventory keep it on screen.

## The CLOCK line on the Option screen

Open **Option** from the main menu, or press **Select** during the game.

![CLOCK and FAST DOORS on the Option screen](docs/images/option-fast-doors-on.png)

*With the fast doors builder there is also a `FAST DOORS` line, as in this picture.*

- `CLOCK` sits above `RESET`. Press the confirm button, or left or right, to switch it
  (confirm is Cross on the USA discs and Circle on the Japanese ones).
- The playtime is stopped for as long as the Option screen is open.
- The choice is not saved: the clock is `ON` again after you turn the console off.

| Gameplay | Paused |
|---|---|
| ![Leon A during gameplay](docs/images/leon-a-gameplay.png) | ![Paused](docs/images/leon-a-paused.png) |
| **Inventory** | **Second scenario** |
| ![Inventory](docs/images/leon-a-inventory.png) | ![Leon B](docs/images/leon-b.png) |

| Dual Shock Ver. | Main menu: no clock |
|---|---|
| ![Dual Shock gameplay](docs/images/dualshock-gameplay.png) | ![Japanese main menu](docs/images/japan-menu-no-clock.png) |
| **Japan: gameplay** | **Japan: status screen, time frozen** |
| ![Japanese gameplay](docs/images/japan-gameplay.png) | ![Japanese status screen](docs/images/japan-status-screen.png) |

## Fast doors (experimental)

A door takes about 2 seconds instead of about 7. Instead of reading about ten files one by one, the
game reads everything a door needs in one go, and the door opens faster.

| Option screen, fast doors on | Fast doors off |
|---|---|
| ![FAST DOORS ON](docs/images/option-fast-doors-on.png) | ![FAST DOORS OFF](docs/images/option-fast-doors-off.png) |

```powershell
python patch_re2_doors.py
```

The discs appear in `Fast Doors`, one folder per version. They include the pause fix and the clock,
and the same `--game`, `--disc`, `--source` and `--output` options work. Building takes about 10
seconds per disc.

- The **Option** screen gets a second line, `FAST DOORS ON/OFF`, under `CLOCK`. It is `ON` again
  after you turn the console off. `OFF` gives the game's own doors.
- **Only briefly tried on an original PlayStation** (with xStation): the first minutes of all eight
  discs, with movies, sound and the `ON`/`OFF` switch. The door tests below ran in DuckStation at
  normal disc speed.
- The new discs are bigger. Use an emulator or a drive emulator such as xStation. Only the first
  version's Leon discs (SLUS-00421, SLPS-01222) still fit on an 80 minute CD-R.
- Saves on the memory card work as before. Do not load save states made on another disc.

| Discs | Door tests in DuckStation |
|---|---|
| USA, Leon and Claire | every door passed, except the three around one room that cannot be tested |
| Japan first version, Leon and Claire | the same |
| USA Dual Shock, Leon | first two areas only; the later areas are **not tested** |
| USA Dual Shock, Claire, and Japan Dual Shock | discs build and pass the file checks; **doors not tested** |

If a door freezes the game, restart, set `FAST DOORS` to `OFF` and please report the disc and the room.

## Next item hint (test)

The top left of the screen shows the next item's picture, what to do with it and where, in speed run
order, for both characters and both scenarios. Beside the clock it warns when a step needs an item
you are not carrying.

![Next item hint](docs/images/hint.png)

```powershell
python local/hint/build.py
```

The discs appear in `Hint Patched`, one folder per version. They include fast doors, the pause fix
and the clock, and the same `--game`, `--disc`, `--source` and `--output` options work. The window
(below) offers it too.

- The **Option** screen gets a third line, `HINTS ON/OFF` (`TIPS` on the Japanese discs: their font
  there has no H). It is `ON` again after you turn the console off.
- The hint text is in English on all discs.
- **Dual Shock Arrange Game is not supported:** items and locks differ there, and the hint still
  shows the normal route.
- **This is a test.** The USA first version was tried in play on DuckStation. On the other six discs
  every step was checked in DuckStation by setting the game's progress by hand, not by playing.
  No complete playthrough, and not yet confirmed on an original PlayStation.
- The route order follows speed run guides by Mark Kim and Jim Irwin. Their text is not included.

## What you need

- Your own dumps (BIN/CUE, raw) of one or more supported versions.
  This repository contains **no game data**, and none will be provided.
- Python 3.10 or newer. No extra packages.
- About 1.4 GB of free space for each version you patch (about 3 GB while building fast doors).

## The easy way: a window

Put your dumps in `dumped roms` (step 2 below) and double click **`patch_re2_gui.pyw`**. It shows which
discs it found: tick the ones you want, choose what to add, and press **Build**. It uses only what
comes with Python. The command line below does the same.

![The patcher window](docs/images/patcher-window.png)

## Build the patched discs

1. Download this repository.
2. Create a folder named `dumped roms` inside it and copy your dumps there. Subfolders are fine,
   for example one per version. Keep both tracks of a disc together; their names must differ only
   in `(Track 1)` and `(Track 2)`, as in Redump-style names.
3. Open a terminal in the repository folder and run:

   ```powershell
   python patch_re2_clock.py
   ```

   The patched discs appear in `Pause and Clock Patched`, one folder per version
   (`usa`, `dualshock`, `japan`, `japan-dualshock`). Versions you don't have are skipped. Your dumps are not modified.

The patcher recognizes each disc by the contents of its game program, not by its file name, and
writes a new `.cue` for every patched disc.

| Option | Meaning |
|---|---|
| `--game usa`, `dualshock`, `japan` or `japan-dualshock` | build one version only |
| `--disc 1` or `--disc 2` | build one disc only |
| `--source <folder>` | read your dumps from another folder |
| `--output <folder>` | write to another folder (existing disc folders are never overwritten) |

For the pause fix **without** the clock, run `python patch_re2_pause.py` instead.

## Instructions by disc code

The code is printed on the disc label. Run the command, then open or burn the `.cue` in the folder
shown, inside `Pause and Clock Patched`. The `.cue` names follow Redump-style dump names; if your
files are named differently, the `.cue` follows your names.

| Disc code | Version | Command | Folder and `.cue` |
|---|---|---|---|
| SLUS-00421 | USA, Leon | `python patch_re2_clock.py --game usa --disc 1` | `usa/Disc 1 - SLUS-00421/Resident Evil 2 (USA) (Disc 1).cue` |
| SLUS-00592 | USA, Claire | `python patch_re2_clock.py --game usa --disc 2` | `usa/Disc 2 - SLUS-00592/Resident Evil 2 (USA) (Disc 2).cue` |
| SLUS-00748 | Dual Shock, Leon | `python patch_re2_clock.py --game dualshock --disc 1` | `dualshock/Disc 1 - SLUS-00748/Resident Evil 2 - Dual Shock Ver. (USA) (Disc 1) (Leon).cue` |
| SLUS-00756 | Dual Shock, Claire | `python patch_re2_clock.py --game dualshock --disc 2` | `dualshock/Disc 2 - SLUS-00756/Resident Evil 2 - Dual Shock Ver. (USA) (Disc 2) (Claire).cue` |
| SLPS-01222 | Japan, Leon | `python patch_re2_clock.py --game japan --disc 1` | `japan/Disc 1 - SLPS-01222/Biohazard 2 (Japan) (Leon-hen) (v1.0) (Disc 1).cue` |
| SLPS-01223 | Japan, Claire | `python patch_re2_clock.py --game japan --disc 2` | `japan/Disc 2 - SLPS-01223/Biohazard 2 (Japan) (Claire-hen) (v1.0) (Disc 2).cue` |
| SLPS-01510 | Japan Dual Shock, Leon | `python patch_re2_clock.py --game japan-dualshock --disc 1` | `japan-dualshock/Disc 1 - SLPS-01510/Biohazard 2 - Dual Shock Ver. (Japan) (Disc 1) (Leon-hen).cue` |
| SLPS-01511 | Japan Dual Shock, Claire | `python patch_re2_clock.py --game japan-dualshock --disc 2` | `japan-dualshock/Disc 2 - SLPS-01511/Biohazard 2 - Dual Shock Ver. (Japan) (Disc 2) (Claire-hen).cue` |

## Play in an emulator (DuckStation)

1. **File → Start File** and open the patched `.cue` file (not the `.bin`).
2. If it asks to resume, say **no**.
3. Choose **Load Game** (memory card save) or **New Game**.

**Do not load save states made on the unpatched disc.** A save state restores the whole
memory, including the old program, so the clock and the pause fix disappear. Memory card
saves work normally.

## Play on an original PlayStation

![Paused on a CRT TV](docs/images/crt-paused.jpg)

- A stock console does not boot burned discs. You need a modchip, a drive emulator
  (such as xStation) or a softmod (such as tonyhax).
- The USA discs are NTSC-U and the Japanese discs NTSC-J: a console of another region also
  needs a way around the region lock.
- To burn a CD-R, open the `.cue` in a program such as ImgBurn and use the lowest speed.

## If the clock does not appear

| Check | Fix |
|---|---|
| Are you on the title screen, a menu or the intro? | Start or load a game: the clock only shows during play. |
| Is `CLOCK` set to `OFF` on the Option screen? | Set it to `ON`. |
| Did it vanish after loading a save state? | Restart the disc and use **Load Game**. |

## Tested

| Where | What |
|---|---|
| DuckStation, USA | load save, gameplay, pause, inventory (Leon) |
| DuckStation, USA | `B` label and minigame case, by changing the game's value in memory |
| DuckStation, Dual Shock | title screens (both discs); new game, pause (Leon) |
| DuckStation, Japan | title screens (both discs); new game, frozen time on the status screen (Leon) |
| DuckStation, all three versions | no clock on menus, clock in a new game (Leon) |
| DuckStation, all three versions (Leon) | `CLOCK` line, time stopped on the Option screen |
| DuckStation, Japan Dual Shock | `CLOCK` line and playtime (Leon) |
| Original hardware, Dual Shock and Japan | reported working, before the clock was hidden on menus |
| Original hardware, CRT TV, USA Claire disc | clock on screen, pause |

Not tested: the Japanese Dual Shock discs on original hardware, the `CLOCK` line on original hardware or on Claire's discs, a complete playthrough, the final boss, a real second scenario, Extreme Battle, and
hiding the clock on menus on original hardware or on Claire's discs.
On the CRT, the clock looked blue instead of red and white in one paused opening scene;
the cause has not been investigated.

Technical details are in [docs/TECHNICAL.md](docs/TECHNICAL.md). The working notes and research tools are in [notes](notes/README.md).

## Legal

This is an unofficial fan project, not affiliated with or endorsed by Capcom or Sony.
Resident Evil is a trademark of Capcom. The window icon (`app.ico`) is Capcom's artwork. Screenshots and photos of my own gameplay are shown to document the patch.
Use it only with discs you own, and do not share patched disc images.
