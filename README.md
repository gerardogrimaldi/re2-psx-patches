# Resident Evil 2 (PS1, USA): pause fix and on-screen playtime clock

In the original game the playtime keeps running while you are paused. This patch freezes it,
and adds a clock at the bottom left of the screen showing who you play, which run it is,
and your playtime.

![Original PlayStation on a CRT TV](docs/images/crt-clock.jpg)

*Running on original hardware (Claire's disc, Sony WEGA CRT).*

## What you get

- **Start** pauses the game *and* the playtime. The inventory still counts, as before.
- `Leon A` in blue or `Claire A` in red, followed by the time in white (`HH:MM:SS`, up to 99 hours).
- `B` instead of `A` in the second scenario.
- The Hunk and Tofu minigames show the time only.

The time is the game's own playtime, the value stored in your save file and shown at the
end of the game, not the time of day.

| Gameplay | Paused |
|---|---|
| ![Leon A during gameplay](docs/images/leon-a-gameplay.png) | ![Paused](docs/images/leon-a-paused.png) |
| **Inventory** | **Second scenario** |
| ![Inventory](docs/images/leon-a-inventory.png) | ![Leon B](docs/images/leon-b.png) |

![Claire's title screen](docs/images/claire-a-title.png)

## What you need

- Your own dump of the **USA** version: SLUS-00421 (Leon disc) and SLUS-00592 (Claire disc).
  This repository contains **no game data**, and none will be provided.
- Python 3.10 or newer. No extra packages.
- About 1.4 GB of free space for the patched copies.

## Build the patched discs

1. Download this repository.
2. Create a folder named `dumped roms` inside it and copy your dumps there, with these names:

   ```text
   Resident Evil 2 (USA) (Disc 1).cue
   Resident Evil 2 (USA) (Disc 1) (Track 1).bin
   Resident Evil 2 (USA) (Disc 1) (Track 2).bin
   Resident Evil 2 (USA) (Disc 2).cue
   Resident Evil 2 (USA) (Disc 2) (Track 1).bin
   Resident Evil 2 (USA) (Disc 2) (Track 2).bin
   ```

3. Open a terminal in the repository folder and run:

   ```powershell
   python patch_re2_clock.py
   ```

   The patched discs appear in `Pause and Clock Patched`. Your dumps are not modified.

Options:

| Option | Meaning |
|---|---|
| `--disc 1` or `--disc 2` | build one disc only |
| `--source <folder>` | read your dumps from another folder |
| `--output <folder>` | write to another folder (existing disc folders are never overwritten) |

For the pause fix **without** the clock, run `python patch_re2_pause.py` instead.

The patcher checks that your game program matches the supported version and stops if it
does not.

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
- These are NTSC-U discs: other regions also need a way around the region lock.
- To burn a CD-R, open the `.cue` in a program such as ImgBurn and use the lowest speed.

## If the clock does not appear

| Check | Fix |
|---|---|
| Is it on the title screen? | If not, you started the unpatched disc. |
| Did it vanish after loading a save state? | Restart the disc and use **Load Game**. |

## Tested

| Where | What |
|---|---|
| DuckStation, Leon disc | load save, gameplay, pause, inventory |
| DuckStation, Leon disc | `B` label and minigame case, by changing the game's value in memory |
| DuckStation, Claire disc | title screen |
| Original hardware, CRT TV, Claire disc | clock on screen, pause |

Not tested: a complete playthrough, the final boss, and a real second scenario.
On the CRT, the clock looked blue instead of red and white in one paused opening scene;
the cause has not been investigated.

Technical details are in [docs/TECHNICAL.md](docs/TECHNICAL.md).

## Legal

This is an unofficial fan project, not affiliated with or endorsed by Capcom or Sony.
Resident Evil is a trademark of Capcom. Screenshots and photos of my own gameplay are shown to document the patch.
Use it only with discs you own, and do not share patched disc images.
