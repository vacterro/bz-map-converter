"""BZN Map Compatibility Converter — main window.

Golden Default (Wintage) palette per saipen UI.md: 21 fixed tokens,
2px bevels as the only depth, no rounding, no animation, Verdana.
Layout mirrors the handoff mockup: drop zone, browse buttons,
selected label, target line, primary CONVERT action, restore/open
output, footer promise, status strip. Advanced options live in a
collapsed section and never complicate the default flow.
"""
from __future__ import annotations

import os
import queue
import sys
from pathlib import Path
from tkinter import BOTH, BOTTOM, DISABLED, END, LEFT, NORMAL, RIGHT, TOP, \
    X, BooleanVar, DoubleVar, E, N, S, StringVar, Toplevel, W, filedialog, \
    messagebox, ttk

from . import service as svc
from .dnd import DropTarget
from .version import APP_NAME, APP_VERSION, TARGET_LATER, TARGET_PUBLIC

# -- Golden Default tokens (saipen UI.md, closed set) -----------------------
BACKGROUND = "#1A1810"
BACKGROUND_SOFT = "#232018"
SURFACE = "#332E22"
SURFACE_RAISED = "#3D372A"
SURFACE_ALT = "#453D30"
BORDER_DARK = "#100E08"
BEVEL_LIGHT = "#75663D"
TEXT_PRIMARY = "#D4C89A"
TEXT_SECONDARY = "#9C9371"
TEXT_MUTED = "#6E674E"
DANGER_TEXT = "#D66464"
COMPARE_BACK = "#14120C"

FONT = "Verdana"


def bevel(widget, light=True):
    """2px bevel: raised (buttons) or sunken (inputs/drop zone)."""
    if light:
        widget.config(highlightbackground=BEVEL_LIGHT,
                      highlightcolor=BORDER_DARK)
    return widget


class App:
    def __init__(self, root):
        self.root = root
        self.svc = svc.Service()
        self.paths: list[Path] = []
        self.last_output: Path | None = None
        self._advanced_open = False

        root.title(f"{APP_NAME}")
        root.configure(bg=BACKGROUND)
        root.minsize(560, 420)
        self._try_dpi_awareness()
        self._apply_window_icon()

        self.status_var = StringVar(value="Ready.")
        self.selected_var = StringVar(value="Nothing selected.")
        self.target_var = StringVar(value=TARGET_PUBLIC)
        self.advanced_var = BooleanVar(value=False)
        self.ratio_var = StringVar(value="0.5")

        self._build()
        self._poll()
        self.drop = DropTarget(root, self.on_drop)
        self.drop_enabled = self.drop.enable()

    # -- chrome -------------------------------------------------------------
    def _try_dpi_awareness(self):
        """Per-monitor DPI awareness so Windows scaling does not blur the
        interface; Tk's scaling factor follows the system DPI so fonts and
        geometry stay crisp instead of bitmap-stretched."""
        if sys.platform != "win32":
            return
        import ctypes
        try:
            try:
                ctypes.windll.shcore.SetProcessDpiAwareness(2)
                dpi = ctypes.windll.user32.GetDpiForSystem()
            except Exception:  # noqa: BLE001 - older systems
                ctypes.windll.user32.SetProcessDPIAware()
                dc = ctypes.windll.user32.GetDC(0)
                dpi = ctypes.windll.gdi32.GetDeviceCaps(dc, 88)  # LOGPIXELSX
                ctypes.windll.user32.ReleaseDC(0, dc)
            if dpi and dpi > 0:
                self.root.tk.call("scaling", dpi / 72.0)
        except Exception:  # noqa: BLE001 - cosmetic only
            pass

    def _apply_window_icon(self):
        """Show the application icon in the titlebar (Tk would otherwise
        fall back to its own feather logo). The .ico ships inside the
        frozen bundle; in dev it sits in the project's assets/."""
        base = Path(getattr(sys, "_MEIPASS",
                            Path(__file__).resolve().parent.parent))
        icon = base / "assets" / "icon.ico"
        if icon.is_file():
            try:
                self.root.iconbitmap(str(icon))
            except Exception:  # noqa: BLE001 - cosmetic only
                pass

    def _label(self, parent, text, size=10, color=TEXT_PRIMARY,
               bg=None, **pack):
        label = ttk.Label(parent, text=text, font=(FONT, size),
                          background=bg or getattr(parent, "_bg", BACKGROUND),
                          foreground=color)
        if pack:
            label.pack(**pack)
        return label

    def _button(self, parent, text, command, primary=False, **pack):
        style = "Primary.TButton" if primary else "TButton"
        button = ttk.Button(parent, text=text, style=style, command=command)
        if pack:
            button.pack(**pack)
        return button

    def _build(self):
        self._styles()
        outer = ttk.Frame(self.root, style="Background.TFrame", padding=10)
        outer._bg = BACKGROUND
        outer.pack(fill=BOTH, expand=True)

        self._label(outer, APP_NAME, 16)
        self._label(outer, "Battlezone Combat Commander", 10,
                    TEXT_SECONDARY).pack(anchor=W, pady=(0, 8))

        self.drop_zone = ttk.Frame(outer, style="Sunken.TFrame", padding=22)
        self.drop_zone._bg = BACKGROUND_SOFT
        self.drop_zone.pack(fill=X)
        self._label(self.drop_zone,
                    "Drag & drop your map or map folder here",
                    12).pack()
        self._label(self.drop_zone,
                    ".bzn file  or  complete map-pack folder",
                    10, TEXT_SECONDARY).pack()

        browse_row = ttk.Frame(outer, style="Background.TFrame")
        browse_row.pack(fill=X, pady=8)
        self._button(browse_row, "Browse File...", self.browse_file,
                     side=LEFT)
        self._button(browse_row, "Browse Folder...", self.browse_folder,
                     side=LEFT, padx=6)

        self._label(outer, "Selected:", 10, TEXT_SECONDARY).pack(anchor=W)
        self.selected_label = self._label(outer, "", 10)
        self.selected_label.pack(anchor=W, fill=X)
        self.selected_label.configure(wraplength=540)

        self._label(outer, "Target compatibility:", 10,
                    TEXT_SECONDARY).pack(anchor=W, pady=(10, 0))
        self._label(outer, self.target_var.get(), 11).pack(anchor=W)

        self.convert_button = self._button(
            outer, "CONVERT MAP", self.on_convert, primary=True)
        self.convert_button.pack(fill=X, pady=10, ipady=4)

        action_row = ttk.Frame(outer, style="Background.TFrame")
        action_row.pack(fill=X)
        self.restore_button = self._button(action_row, "Restore Original",
                                           self.on_restore, side=LEFT)
        self.open_button = self._button(action_row, "Open Output",
                                        self.on_open_output, side=LEFT,
                                        padx=6)
        self.cancel_button = self._button(action_row, "Stop",
                                         self.on_cancel, side=RIGHT)
        self.cancel_button.state(["disabled"])

        self._label(outer, "Original files are never modified.", 10,
                    TEXT_SECONDARY).pack(anchor=W, pady=(8, 0))

        # Advanced (collapsed by default)
        self.adv_toggle = ttk.Button(outer, text="Advanced",
                                     style="Link.TButton",
                                     command=self.on_toggle_advanced)
        self.adv_toggle.pack(anchor=E, pady=(6, 0))
        self.adv_frame = ttk.Frame(outer, style="Background.TFrame")
        self.adv_frame._bg = BACKGROUND
        self.target_choice = ttk.Combobox(
            self.adv_frame, textvariable=self.target_var, state="readonly",
            values=[TARGET_PUBLIC, TARGET_LATER], style="Golden.TCombobox")
        self.target_choice.pack(anchor=W)
        self._label(self.adv_frame,
                    "Ejection ratio (only for the later layout):", 10,
                    TEXT_SECONDARY).pack(anchor=W, pady=(6, 0))
        self.ratio_entry = ttk.Entry(self.adv_frame, textvariable=self.ratio_var,
                                    style="Golden.TEntry", width=8)
        self.ratio_entry.pack(anchor=W)
        self._label(self.adv_frame,
                    "Used only when adding ejectRatio to an old map. 0.0 to 1.0",
                    10, TEXT_MUTED).pack(anchor=W)

        # Status strip
        self.status = ttk.Label(self.root, textvariable=self.status_var,
                                style="Status.TLabel", anchor=W,
                                font=(FONT, 10))
        self.status.pack(fill=X, side=BOTTOM)

    def _styles(self):
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except Exception:  # noqa: BLE001
            pass
        style.configure(".", background=BACKGROUND, foreground=TEXT_PRIMARY,
                        font=(FONT, 10), bordercolor=BORDER_DARK)
        style.configure("Background.TFrame", background=BACKGROUND)
        style.configure("Sunken.TFrame", background=BACKGROUND_SOFT,
                        bordercolor=BORDER_DARK, relief="sunken")
        style.configure("TButton", background=SURFACE_RAISED,
                        foreground=TEXT_PRIMARY, borderwidth=2,
                        relief="raised", padding=(8, 3), font=(FONT, 10))
        style.map("TButton",
                  background=[("disabled", SURFACE_RAISED),
                              ("pressed", SURFACE)],
                  foreground=[("disabled", TEXT_MUTED)])
        style.configure("Primary.TButton", background=SURFACE_ALT,
                        padding=(8, 8), font=(FONT, 12))
        style.configure("Link.TButton", background=BACKGROUND,
                        foreground="#F0D060", borderwidth=0, font=(FONT, 10))
        style.configure("Golden.TEntry", fieldbackground=COMPARE_BACK,
                        foreground=TEXT_PRIMARY, borderwidth=2,
                        insertcolor=TEXT_PRIMARY)
        style.configure("Golden.TCombobox",
                        fieldbackground=COMPARE_BACK,
                        foreground=TEXT_PRIMARY, background=SURFACE_RAISED,
                        arrowcolor=TEXT_PRIMARY)
        style.configure("Status.TLabel", background=BACKGROUND_SOFT,
                        foreground=TEXT_SECONDARY, padding=(8, 4))

    # -- selection ----------------------------------------------------------
    def set_paths(self, paths):
        self.paths = [Path(p) for p in paths]
        if len(self.paths) == 1:
            self.selected_var.set(str(self.paths[0]))
        elif len(self.paths) > 1:
            names = ", ".join(p.name for p in self.paths[:3])
            more = "" if len(self.paths) <= 3 else " ..."
            self.selected_var.set(f"{len(self.paths)} items: {names}{more}")
        else:
            self.selected_var.set("Nothing selected.")
        self.refresh_selected()

    def refresh_selected(self):
        self.selected_label.config(text=self.selected_var.get())

    def on_drop(self, paths):
        if paths:
            self.set_paths(paths)

    def browse_file(self):
        names = filedialog.askopenfilenames(
            parent=self.root, title="Select Battlezone map(s)",
            filetypes=[("Battlezone map", "*.bzn *.BZN"), ("All files", "*.*")])
        if names:
            self.set_paths(list(names))

    def browse_folder(self):
        folder = filedialog.askdirectory(
            parent=self.root, title="Select map-pack folder")
        if folder:
            self.set_paths([folder])

    def on_toggle_advanced(self):
        self._advanced_open = not self._advanced_open
        if self._advanced_open:
            self.adv_frame.pack(fill=X, pady=(6, 0))
            self.adv_toggle.config(text="Advanced (hide)")
        else:
            self.adv_frame.pack_forget()
            self.adv_toggle.config(text="Advanced")

    # -- actions ------------------------------------------------------------
    def _target(self) -> str:
        return "200" if self.target_var.get() == TARGET_LATER else "185"

    def _ratio(self):
        if not self._advanced_open or self._target() != "200":
            return None
        try:
            value = float(self.ratio_var.get())
        except ValueError:
            raise svc.engine.ConversionError(
                "The ejection ratio must be a number between 0.0 and 1.0.")
        return value

    def on_convert(self):
        if self.svc.busy:
            return
        if not self.paths:
            self.set_status("Select a map or map folder first.")
            return
        try:
            ratio = self._ratio()
        except svc.engine.ConversionError as error:
            messagebox.showerror(APP_NAME, str(error), parent=self.root)
            return
        job = svc.Job(kind="convert", paths=list(self.paths),
                      target=self._target(), eject_ratio=ratio)
        self.start_job(job)

    def on_restore(self):
        if self.svc.busy:
            return
        if not self.paths or self.paths[0].suffix.lower() != ".bzn":
            self.set_status("Select a converted .bzn map to restore.")
            return
        source = self.paths[0]
        companion = source.with_name(source.name + ".compat.json")
        job = svc.Job(kind="restore", paths=[source])
        if not companion.is_file():
            answer = messagebox.askyesno(
                APP_NAME,
                "Could not find the restoration information next to this map.\n"
                "Do you want to select the .bzn.compat.json file yourself?",
                parent=self.root)
            if not answer:
                return
            proof = filedialog.askopenfilename(
                parent=self.root, title="Select restoration file",
                filetypes=[("Restoration file", "*.compat.json"),
                           ("All files", "*.*")])
            if not proof:
                return
            job.metadata = Path(proof)
        self.start_job(job)

    def start_job(self, job):
        self.set_busy(True)
        self.set_status("Preparing...")
        if not self.svc.start(job):
            self.set_busy(False)

    def on_cancel(self):
        self.svc.cancel()
        self.set_status("Stopping after the current file...")

    def on_open_output(self):
        if self.last_output and self.last_output.is_dir():
            os.startfile(str(self.last_output))  # noqa: S606 - explorer
        else:
            self.set_status("Nothing converted yet in this session.")

    # -- events -------------------------------------------------------------
    def set_status(self, text):
        self.status_var.set(text)

    def set_busy(self, busy):
        state = ["disabled"] if busy else ["!disabled"]
        for button in (self.convert_button, self.restore_button,
                       self.open_button):
            button.state(state)
        self.cancel_button.state(["!disabled"] if busy else ["disabled"])

    def _poll(self):
        try:
            while True:
                event, payload = self.svc.events.get_nowait()
                handler = getattr(self, f"_on_{event}", None)
                if handler:
                    handler(payload)
        except queue.Empty:
            pass
        self.root.after(50, self._poll)

    def _on_phase(self, text):
        self.set_status(text)

    def _on_file(self, payload):
        index, total, name = payload
        self.set_status(f"Converting {index}/{total}: {name}")

    def _on_done(self, summary):
        self.set_busy(False)
        self.last_output = summary.primary_output
        self.set_status("Done.")
        self.result_dialog(summary)

    def _on_cancelled(self, _payload):
        self.set_busy(False)
        self.set_status("Stopped. Completed files are valid; nothing half-written.")

    def _on_error(self, payload):
        friendly, technical = payload
        self.set_busy(False)
        self.set_status("Failed. Your original files are unchanged.")
        self.error_dialog(friendly, technical)

    # -- dialogs ------------------------------------------------------------
    def result_dialog(self, summary):
        box = Toplevel(self.root)
        box.title(APP_NAME)
        box.configure(bg=SURFACE_RAISED, padx=14, pady=12)
        box.transient(self.root)
        box.grab_set()
        ttk.Label(box, text=summary.as_text(), style="Dialog.TLabel",
                  justify=LEFT, font=(FONT, 11)).pack(anchor=W)
        row = ttk.Frame(box, style="Dialog.TFrame")
        row.pack(fill=X, pady=(10, 0))
        ttk.Button(row, text="OPEN OUTPUT FOLDER",
                   style="Primary.TButton",
                   command=lambda: (self.on_open_output(), box.destroy())
                   ).pack(side=LEFT)
        ttk.Button(row, text="Close", style="TButton",
                   command=box.destroy).pack(side=LEFT, padx=6)
        ttk.Style(box).configure("Dialog.TLabel", background=SURFACE_RAISED,
                                 foreground=TEXT_PRIMARY)
        ttk.Style(box).configure("Dialog.TFrame", background=SURFACE_RAISED)

    def error_dialog(self, friendly, technical):
        box = Toplevel(self.root)
        box.title(APP_NAME)
        box.configure(bg=SURFACE_RAISED, padx=14, pady=12)
        box.transient(self.root)
        box.grab_set()
        style = ttk.Style(box)
        style.configure("Dialog.TLabel", background=SURFACE_RAISED,
                        foreground=TEXT_PRIMARY)
        style.configure("Dialog.TFrame", background=SURFACE_RAISED)
        style.configure("Tech.TText", background=COMPARE_BACK,
                        foreground=TEXT_SECONDARY, font=(FONT, 9),
                        borderwidth=2, relief="sunken")
        ttk.Label(box, text=friendly, style="Dialog.TLabel",
                  font=(FONT, 11), justify=LEFT, wraplength=420).pack(anchor=W)

        detail = None

        def show_details():
            nonlocal detail
            if detail is not None:
                detail.destroy()
                detail = None
                return
            detail = ttk.Frame(box, style="Dialog.TFrame")
            detail.pack(fill=X, pady=(8, 0))
            text = ttk.Text(detail, style="Tech.TText", height=8, width=64,
                            font=(FONT, 9))
            text.insert(END, technical)
            text.config(state=DISABLED)
            text.pack(fill=X)

        row = ttk.Frame(box, style="Dialog.TFrame")
        row.pack(fill=X, pady=(10, 0))
        ttk.Button(row, text="Show Technical Details", style="TButton",
                   command=show_details).pack(side=LEFT)
        ttk.Button(row, text="Copy Error Details", style="TButton",
                   command=lambda: (self.root.clipboard_clear(),
                                    self.root.clipboard_append(technical))
                   ).pack(side=LEFT, padx=6)
        ttk.Button(row, text="Close", style="TButton",
                   command=box.destroy).pack(side=RIGHT)


def run():
    import tkinter as tk
    root = tk.Tk()
    App(root)
    root.mainloop()
