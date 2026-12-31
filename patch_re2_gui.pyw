"""A window for the patchers: choose your dumps, tick the discs, press Build.

It only starts patch_re2_pause.py, patch_re2_clock.py, patch_re2_doors.py or
local/hint/build.py (the hint, a test) for you.
Double click this file, or run: python patch_re2_gui.pyw
"""

from __future__ import annotations

import os
from pathlib import Path
import queue
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import patch_re2_pause as base


GAMES = {"usa": "USA", "dualshock": "USA, Dual Shock Ver.",
         "japan": "Japan (Biohazard 2)", "japan-dualshock": "Japan, Dual Shock Ver."}
CHARACTERS = {1: "Leon", 2: "Claire"}
# builder, default output folder, label
PATCHES = {
    "hint": ("local/hint/build.py", "Hint Patched", "Next item hint + fast doors + pause fix + clock  (test)"),
    "doors": ("patch_re2_doors.py", "Fast Doors", "Fast doors + pause fix + clock  (experimental)"),
    "clock": ("patch_re2_clock.py", "Pause and Clock Patched", "Pause fix + clock"),
    "pause": ("patch_re2_pause.py", "Pause Timer Patched", "Pause fix only"),
}
# what each choice does, shown under it
ABOUT = {
    "hint": "Shows the next item and where to get it. HINTS ON/OFF on the Option screen (TIPS on Japanese discs).\n"
            "Has everything below. Speed run route; Dual Shock Arrange Game is not supported.",
    "doors": "Doors load in about 2 seconds instead of 7. FAST DOORS ON/OFF on the Option screen.\n"
             "Has everything below. Bigger discs: use xStation or an emulator, most do not fit a CD-R.",
    "clock": "Start pause stops the playtime. Your character and playtime show at the bottom left.\n"
             "CLOCK ON/OFF on the Option screen, where the time also stops.",
    "pause": "Only stops the playtime while the game is paused. Nothing new on screen.\n"
             "Japanese first version: the time stops on the status screen.",
}
QUIET = {"creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0)}


def target(output: Path, disc: base.Disc) -> Path:
    return output / disc.game / f"Disc {disc.number} - {disc.serial}"


class Window:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.messages: queue.Queue = queue.Queue()
        self.process: subprocess.Popen | None = None
        self.busy = False
        self.closing = False
        root.title("Resident Evil 2 patcher")
        icon = base.HERE / "app.ico"            # the window also works without it
        if icon.is_file():
            try:
                root.iconbitmap(default=str(icon))
            except tk.TclError:
                pass
        scale = root.winfo_fpixels("1i") / 96
        root.minsize(int(640 * scale), int(600 * scale))

        self.source = tk.StringVar(value=str(base.HERE / "dumped roms"))
        self.patch = tk.StringVar(value="clock")
        self.output = tk.StringVar(value=str(base.HERE / PATCHES["clock"][1]))

        page = ttk.Frame(root, padding=12)
        page.pack(fill="both", expand=True)
        page.columnconfigure(0, weight=1)
        page.rowconfigure(5, weight=1)

        dumps = self.folder_row(page, 0, "1. Folder with your own dumps (BIN/CUE)", self.source, self.scan)

        discs = ttk.LabelFrame(page, text="2. Discs found", padding=8)
        discs.grid(row=1, column=0, sticky="ew", pady=4)
        self.ticks, self.boxes, self.notes = {}, {}, {}
        for column, name in enumerate(("Version", "Leon", "Claire")):
            ttk.Label(discs, text=name, font=("TkDefaultFont", 9, "bold")).grid(
                row=0, column=column, sticky="w", padx=8)
        for disc in base.DISCS:
            row = list(GAMES).index(disc.game) + 1
            ttk.Label(discs, text=GAMES[disc.game]).grid(row=row, column=0, sticky="w", padx=8)
            tick = tk.BooleanVar(value=False)
            box = ttk.Checkbutton(discs, variable=tick, state="disabled", text="looking...",
                                  command=self.refresh, width=18)
            box.grid(row=row, column=disc.number, sticky="w", padx=8)
            self.ticks[disc.serial], self.boxes[disc.serial] = tick, box

        choice = ttk.LabelFrame(page, text="3. What to add", padding=8)
        choice.grid(row=2, column=0, sticky="ew", pady=4)
        self.choices = []
        for key, (_, _, label) in PATCHES.items():
            button = ttk.Radiobutton(choice, text=label, value=key, variable=self.patch,
                                     command=self.patch_changed)
            button.pack(anchor="w")
            ttk.Label(choice, text=ABOUT[key], foreground="#555555", justify="left").pack(
                anchor="w", padx=(int(24 * scale), 0), pady=(0, 6))
            self.choices.append(button)

        saved = self.folder_row(page, 3, "4. Folder for the new discs (your dumps are not changed)",
                                self.output, self.refresh)
        self.controls = dumps + saved

        actions = ttk.Frame(page)
        actions.grid(row=4, column=0, sticky="ew", pady=8)
        actions.columnconfigure(1, weight=1)
        self.build_button = ttk.Button(actions, text="Build", command=self.build, state="disabled")
        self.build_button.grid(row=0, column=0, padx=(0, 8))
        self.progress = ttk.Progressbar(actions, mode="determinate")
        self.progress.grid(row=0, column=1, sticky="ew")
        ttk.Button(actions, text="Open folder", command=self.open_output).grid(row=0, column=2, padx=(8, 0))

        self.log = tk.Text(page, height=4, state="disabled", wrap="word")
        self.log.grid(row=5, column=0, sticky="nsew")

        root.protocol("WM_DELETE_WINDOW", self.close)
        root.after(100, self.pump)
        self.scan()

    def folder_row(self, page, row, title, variable, changed) -> list:
        frame = ttk.LabelFrame(page, text=title, padding=8)
        frame.grid(row=row, column=0, sticky="ew", pady=4)
        frame.columnconfigure(0, weight=1)
        entry = ttk.Entry(frame, textvariable=variable)
        entry.grid(row=0, column=0, sticky="ew")
        entry.bind("<Return>", lambda _: changed())
        entry.bind("<FocusOut>", lambda _: changed())

        def browse() -> None:
            chosen = filedialog.askdirectory(initialdir=variable.get() or str(base.HERE))
            if chosen:
                variable.set(str(Path(chosen)))
                changed()

        button = ttk.Button(frame, text="Browse...", command=browse)
        button.grid(row=0, column=1, padx=(8, 0))
        return [entry, button]

    def say(self, text: str) -> None:
        self.log.configure(state="normal")
        self.log.insert("end", text + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    # Looking for the dumps

    def scan(self) -> None:
        folder = Path(self.source.get())
        if self.busy or folder == getattr(self, "scanned", None):
            return
        self.scanned = folder
        self.notes = {}
        for serial, box in self.boxes.items():
            box.configure(state="disabled", text="looking...")
            self.ticks[serial].set(False)
        self.refresh()

        def work() -> None:
            for disc in base.DISCS:
                try:
                    base.find_tracks(folder, disc)
                    note = ""
                except FileNotFoundError:
                    note = "not found"
                except (OSError, ValueError) as exc:
                    note = str(exc)
                self.messages.put(("disc", folder, disc.serial, note))

        threading.Thread(target=work, daemon=True).start()

    def found(self, folder: Path, serial: str, note: str) -> None:
        if folder != self.scanned:
            return                              # the folder was changed meanwhile
        self.notes[serial] = note
        if not note:
            self.boxes[serial].configure(state="normal", text=serial)
            self.ticks[serial].set(True)
        else:
            self.boxes[serial].configure(text="not found" if note == "not found" else "problem (see below)")
            if note != "not found":
                self.say(f"{serial}: {note}")
        if len(self.notes) == len(base.DISCS):
            count = sum(not value for value in self.notes.values())
            self.say(f"Found {count} of {len(base.DISCS)} discs.")
        self.refresh()

    def selected(self) -> list:
        return [disc for disc in base.DISCS if self.ticks[disc.serial].get()]

    def refresh(self) -> None:
        ready = not self.busy and len(self.notes) == len(base.DISCS) and self.selected()
        self.build_button.configure(state="normal" if ready else "disabled")

    def patch_changed(self) -> None:
        defaults = {str(base.HERE / folder) for _, folder, _ in PATCHES.values()}
        if self.output.get() in defaults:       # keep a folder the user chose
            self.output.set(str(base.HERE / PATCHES[self.patch.get()][1]))

    # Building

    def lock(self, busy: bool) -> None:
        self.busy = busy
        state = "disabled" if busy else "normal"
        for widget in self.controls + self.choices:
            widget.configure(state=state)
        for serial, box in self.boxes.items():
            box.configure(state="disabled" if busy or self.notes.get(serial) else "normal")
        self.refresh()

    def build(self) -> None:
        self.scan()                             # in case the folder was typed and not confirmed
        discs = self.selected()
        if not discs or len(self.notes) != len(base.DISCS):
            return
        source, output = Path(self.source.get()).resolve(), Path(self.output.get()).resolve()
        script = base.HERE / PATCHES[self.patch.get()][0]
        exists = [disc for disc in discs if target(output, disc).exists()]
        if exists:
            names = "\n".join(str(target(output, disc)) for disc in exists)
            messagebox.showinfo("Already built", "Nothing is overwritten. These folders exist already:\n\n"
                                f"{names}\n\nChoose another folder, or untick those discs.")
            return
        self.lock(True)
        self.progress.configure(maximum=len(discs), value=0)
        threading.Thread(target=self.run, args=(script, source, output, discs), daemon=True).start()

    def run(self, script: Path, source: Path, output: Path, discs: list) -> None:
        failed = []
        for number, disc in enumerate(discs, 1):
            if self.closing:
                return
            self.messages.put(("say", f"Building {GAMES[disc.game]}, {CHARACTERS[disc.number]}..."))
            command = [sys.executable, "-u", str(script), "--source", str(source),
                       "--output", str(output), "--game", disc.game, "--disc", str(disc.number)]
            try:
                self.process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                                text=True, errors="replace", **QUIET)
                for line in self.process.stdout:
                    self.messages.put(("say", "   " + line.rstrip()))
                if self.process.wait():
                    failed.append(disc.serial)
            except OSError as exc:
                self.messages.put(("say", f"   {exc}"))
                failed.append(disc.serial)
            self.messages.put(("progress", number))
        self.messages.put(("done", failed, output))

    def pump(self) -> None:
        while not self.messages.empty():
            kind, *values = self.messages.get()
            if kind == "say":
                self.say(values[0])
            elif kind == "disc":
                self.found(*values)
            elif kind == "progress":
                self.progress.configure(value=values[0])
            elif kind == "done":
                failed, output = values
                self.lock(False)
                self.say(f"Failed: {', '.join(failed)}" if failed else f"Done. The new discs are in {output}")
                self.say("Open or burn the .cue file, not the .bin.")
        self.root.after(100, self.pump)

    def open_output(self) -> None:
        folder = Path(self.output.get())
        if not folder.is_dir():
            messagebox.showinfo("Nothing there yet", "The folder is made when you press Build.")
        elif hasattr(os, "startfile"):
            os.startfile(folder)
        else:
            subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(folder)])

    def close(self) -> None:
        if self.busy:
            if not messagebox.askyesno("Still building", "Stop building and close?"):
                return
            self.closing = True
            if self.process and self.process.poll() is None:
                if os.name == "nt":             # the builder starts helpers of its own
                    subprocess.run(["taskkill", "/T", "/F", "/PID", str(self.process.pid)],
                                   capture_output=True, **QUIET)
                else:
                    self.process.terminate()
        self.root.destroy()


def main() -> None:
    if os.name == "nt":                         # sharp text on scaled screens
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("re2.psx.patcher")   # own taskbar icon
        except (AttributeError, OSError):
            pass
    root = tk.Tk()
    Window(root)
    root.mainloop()


if __name__ == "__main__":
    main()
