"""Desktop interface for Windows Tweaks."""

from __future__ import annotations

import ctypes
import queue
import json
import re
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, font, messagebox, simpledialog, ttk
from typing import Callable

from . import update as updater
from .formatting import registry_value_text
from .service import (
    PREFERENCE_QUESTIONS,
    PREFERENCES,
    TweaksService,
    _protected_tweak,
    _user_protected_app,
    operation_has_failures,
    preference_from_answer,
    preference_to_answer,
)
from .windows import relaunch_gui_as_admin, require_admin


PAGES = {
    "Overview": "Review system preferences, planned changes, and recovery options.",
    "Setup": "Tell Windows Tweaks what to preserve, then review suggested changes.",
    "Registry": "Review human-readable registry changes and their technical values.",
    "Apps": "Decide which installed apps to keep, protect, or remove.",
    "Services": "Inspect installed Windows services, startup modes, and dependencies.",
    "Startup": "Review startup entries and reversible startup changes.",
    "Cleanup": "Review and run safe Windows-owned cleanup categories.",
    "Registry backups": "Restore, export, or import portable registry backups.",
    "Audit log": "Review commands executed and the changes recorded by Windows Tweaks.",
    "Batch processing": "Bulk and batch workflows are not implemented yet.",
    "About": "Learn about the desktop application and its safety model.",
}

PAGE_GROUPS = (
    ("HOME", ("Overview",)),
    ("CONFIGURE", ("Setup",)),
    ("SYSTEM", ("Registry", "Apps")),
    ("PERFORMANCE", ("Services", "Startup", "Cleanup")),
    ("RECOVERY", ("Registry backups", "Audit log")),
)

PREFERENCE_LABELS = {
    "use_office_365": ("Microsoft 365 and Office", "Keep Office and Office Hub features available."),
    "use_onedrive": ("OneDrive", "Preserve OneDrive and personal folder backup."),
    "use_teams": ("Microsoft Teams", "Preserve Teams and its startup behavior."),
    "use_windows_search": ("Windows Search", "Keep search and document indexing available."),
    "use_windows_update": (
        "Automatic update downloads",
        "Download updates automatically, then notify before installation.",
    ),
    "use_copilot": ("Windows Copilot", "Preserve Copilot-related Windows features."),
    "use_xbox": ("Gaming features", "Preserve Xbox, Game Bar, and related gaming features."),
}

TABLES = {
    "Registry": ("Tweak", "Value", "Current", "Configured", "Status", "Selected", "Protected"),
    "Apps": ("App", "Version", "Category", "Selected", "Protected", "Status"),
    "Services": ("Service", "Description", "Startup", "State", "Dependencies"),
    "Registry backups": ("Created", "Source", "Values", "Complete", "Path"),
    "Audit log": ("Time", "Operation", "Result", "Changes"),
    "Startup": ("Item", "Context", "State", "Impact", "Source"),
    "Cleanup": ("Category",),
}
TABLE_WIDTHS = {
    "Tweak": 260, "Path": 340, "App": 220, "Value": 140, "Current": 130,
    "Configured": 130, "Status": 120, "Selected": 70, "Protected": 100,
    "Version": 90, "Category": 100, "Complete": 90, "Kind": 90, "Item": 220,
    "Context": 180, "State": 130, "Impact": 290, "Time": 210,
    "Service": 220, "Description": 320, "Startup": 110, "Dependencies": 220,
    "Source": 260,
    "Operation": 210, "Result": 100, "Changes": 420,
    "Created": 190, "Source": 90, "Values": 80,
}

STATUS_COLORS = {
    "failed": ("#a31621", "#ff8a80"),
    "protected": ("#174ea6", "#8ab4f8"),
    "attention": ("#805000", "#ffc65c"),
    "good": ("#176335", "#81c995"),
}

THEME = {
    "background": "#f5f7fa",
    "surface": "#ffffff",
    "surface_variant": "#edf1f6",
    "surface_high": "#e4e9f0",
    "text": "#202124",
    "muted": "#5f6368",
    "outline": "#d8dce2",
    "primary": "#0b57d0",
    "primary_container": "#dce8ff",
    "primary_text": "#ffffff",
    "danger_container": "#fce8e6",
    "danger_text": "#b3261e",
    "warning_container": "#fef3d0",
    "warning_text": "#6b4f00",
    "live_container": "#e9f7ef",
    "live_text": "#137333",
    "idle_container": "#e8f0fe",
    "idle_text": "#1967d2",
    "danger_soft": "#fce8e6",
}


class MaterialScrollbar(tk.Scrollbar):
    def __init__(
        self, parent: tk.Widget, *, grid_row: int, grid_column: int,
        sticky: str, **kwargs: object,
    ) -> None:
        super().__init__(
            parent,
            bd=0,
            highlightthickness=0,
            relief="flat",
            width=8,
            troughcolor=THEME["background"],
            background=THEME["outline"],
            activebackground=THEME["muted"],
            **kwargs,
        )
        self.grid_options = {"row": grid_row, "column": grid_column, "sticky": sticky}
        self.grid(**self.grid_options)

    def set(self, first: str, last: str) -> None:
        super().set(first, last)
        if float(first) <= 0 and float(last) >= 1:
            self.grid_remove()
        else:
            self.grid(**self.grid_options)


def _readable_color(root: tk.Tk, background: str, colors: tuple[str, str]) -> str:
    def luminance(color: str) -> float:
        channels = (channel / 65535 for channel in root.winfo_rgb(color))
        linear = (channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4
                  for channel in channels)
        red, green, blue = linear
        return 0.2126 * red + 0.7152 * green + 0.0722 * blue

    background_luminance = luminance(background)

    def contrast(color: str) -> float:
        foreground_luminance = luminance(color)
        lighter = max(background_luminance, foreground_luminance)
        darker = min(background_luminance, foreground_luminance)
        return (lighter + 0.05) / (darker + 0.05)

    best = max(colors, key=contrast)
    return best if contrast(best) >= 4.5 else max(("#000000", "#ffffff"), key=contrast)


def _draw_navigation_icon(
    canvas: tk.Canvas,
    name: str,
    color: str = THEME["muted"],
) -> None:
    canvas.delete("icon")

    def line(points: list[tuple[int, int]]) -> None:
        canvas.create_line(
            *[coordinate for point in points for coordinate in point],
            fill=color,
            width=1.8,
            capstyle="round",
            joinstyle="round",
            tags="icon",
        )

    if name == "Overview":
        line([(4, 12), (12, 5), (20, 12)])
        line([(6, 11), (6, 20), (18, 20), (18, 11)])
        line([(10, 20), (10, 15), (14, 15), (14, 20)])
    elif name == "Setup":
        for x, y in ((6, 9), (12, 15), (18, 7)):
            line([(x, 4), (x, 20)])
            canvas.create_oval(
                x - 2, y - 2, x + 2, y + 2,
                fill=THEME["surface"], outline=color, width=1.8, tags="icon",
            )
    elif name == "Registry":
        canvas.create_rectangle(
            5, 4, 19, 20, outline=color, width=1.8, tags="icon"
        )
        line([(5, 9), (19, 9)])
        line([(10, 9), (10, 20)])
        line([(10, 14), (19, 14)])
    elif name == "Apps":
        for x0, y0 in ((4, 4), (14, 4), (4, 14), (14, 14)):
            canvas.create_rectangle(
                x0, y0, x0 + 6, y0 + 6,
                outline=color, width=1.6, tags="icon",
            )
    elif name == "Services":
        canvas.create_oval(
            8, 8, 16, 16, outline=color, width=1.8, tags="icon"
        )
        for points in (
            [(12, 3), (12, 7)],
            [(12, 17), (12, 21)],
            [(3, 12), (7, 12)],
            [(17, 12), (21, 12)],
            [(6, 6), (9, 9)],
            [(15, 15), (18, 18)],
            [(18, 6), (15, 9)],
            [(9, 15), (6, 18)],
        ):
            line(points)
    elif name == "Startup":
        canvas.create_oval(
            4, 4, 20, 20, outline=color, width=1.8, tags="icon"
        )
        canvas.create_polygon(
            10, 8, 17, 12, 10, 16,
            fill=color, outline=color, tags="icon",
        )
    elif name == "Cleanup":
        line([(5, 20), (12, 13)])
        canvas.create_polygon(
            10, 11, 17, 4, 21, 8, 14, 15,
            fill=THEME["surface"], outline=color, width=1.6, tags="icon",
        )
        line([(15, 6), (19, 10)])
        line([(17, 5), (21, 9)])
        line([(5, 21), (8, 18)])
    elif name == "Registry backups":
        canvas.create_arc(
            5, 5, 19, 19, start=35, extent=290,
            style="arc", outline=color, width=1.8, tags="icon",
        )
        line([(5, 8), (5, 4), (9, 5)])
        line([(12, 8), (12, 12), (15, 14)])
    elif name == "Audit log":
        canvas.create_rectangle(
            5, 4, 19, 21, outline=color, width=1.6, tags="icon"
        )
        line([(9, 9), (10, 10), (12, 8)])
        line([(14, 9), (17, 9)])
        line([(9, 14), (10, 15), (12, 13)])
        line([(14, 14), (17, 14)])
        line([(9, 18), (17, 18)])
    else:
        canvas.create_oval(
            4, 4, 20, 20, outline=color, width=1.8, tags="icon"
        )
        canvas.create_oval(
            11.2, 8, 12.8, 9.6, fill=color, outline=color, tags="icon"
        )
        line([(12, 12), (12, 17)])


def _draw_cleanup_icon(canvas: tk.Canvas, category_id: str, color: str) -> None:
    canvas.delete("icon")

    def line(points: list[tuple[int, int]]) -> None:
        canvas.create_line(
            *[coordinate for point in points for coordinate in point],
            fill=color,
            width=1.8,
            capstyle="round",
            joinstyle="round",
            tags="icon",
        )

    if category_id == "recycle-bin":
        line([(6, 8), (7, 21), (17, 21), (18, 8)])
        line([(5, 8), (19, 8)])
        line([(9, 5), (15, 5), (16, 8), (8, 8), (9, 5)])
        line([(10, 11), (11, 18)])
        line([(14, 11), (13, 18)])
    elif category_id == "delivery-optimization":
        canvas.create_oval(
            5, 5, 19, 19, outline=color, width=1.8, tags="icon"
        )
        line([(6, 9), (10, 9), (8, 6)])
        line([(18, 15), (14, 15), (16, 18)])
        line([(6, 9), (9, 17)])
        line([(18, 15), (15, 7)])
    elif category_id == "old-crash-dumps":
        canvas.create_polygon(
            6, 3, 15, 3, 19, 7, 19, 21, 6, 21,
            outline=color, width=1.6, fill="", tags="icon",
        )
        line([(15, 3), (15, 8), (19, 8)])
        line([(9, 10), (16, 17)])
        line([(16, 10), (9, 17)])
    elif category_id == "old-windows-temp":
        canvas.create_rectangle(
            4, 5, 20, 19, outline=color, width=1.6, tags="icon"
        )
        line([(4, 10), (20, 10)])
        canvas.create_oval(7, 13, 11, 17, outline=color, width=1.6, tags="icon")
        line([(12, 3), (12, 7)])
        line([(10, 5), (14, 5)])
    else:
        canvas.create_polygon(
            5, 8, 18, 8, 20, 11, 18, 21, 6, 21,
            outline=color, width=1.6, fill="", tags="icon",
        )
        line([(5, 8), (9, 4), (18, 4), (20, 8)])
        line([(9, 11), (9, 17)])
        line([(13, 11), (13, 18)])
        line([(16, 11), (16, 17)])


def _position_window(window: tk.Toplevel, parent: tk.Misc) -> None:
    window.update_idletasks()
    parent.update_idletasks()
    width = max(window.winfo_width(), window.winfo_reqwidth())
    height = max(window.winfo_height(), window.winfo_reqheight())
    parent_width, parent_height = parent.winfo_width(), parent.winfo_height()
    parent_x, parent_y = parent.winfo_rootx(), parent.winfo_rooty()
    if parent_width <= 1 or parent_height <= 1:
        match = re.fullmatch(
            r"(\d+)x(\d+)([+-]\d+)([+-]\d+)",
            str(parent.wm_geometry()),
        )
        if match:
            parent_width = int(match.group(1))
            parent_height = int(match.group(2))
            parent_x = int(match.group(3))
            parent_y = int(match.group(4))
    x = parent_x + max(0, (parent_width - width) // 2)
    y = parent_y + max(0, (parent_height - height) // 2)
    x = max(0, min(x, window.winfo_screenwidth() - width))
    y = max(0, min(y, window.winfo_screenheight() - height))
    window.geometry(f"{width}x{height}+{x}+{y}")
    _apply_windows_corner_rounding(window)


def _enable_windows_dpi_awareness() -> None:
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except (AttributeError, OSError):
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except (AttributeError, OSError):
            return


def _configure_tk_scaling(root: tk.Tk) -> None:
    pixels_per_inch = root.winfo_fpixels("1i")
    current = float(root.tk.call("tk", "scaling"))
    expected = pixels_per_inch / 72
    if abs(current - expected) >= 0.05:
        root.tk.call("tk", "scaling", expected)


def _apply_windows_corner_rounding(window: tk.Misc) -> None:
    try:
        preference = ctypes.c_int(3)
        set_attribute = ctypes.windll.dwmapi.DwmSetWindowAttribute
        set_attribute.argtypes = [
            ctypes.c_void_p,
            ctypes.c_uint,
            ctypes.c_void_p,
            ctypes.c_uint,
        ]
        set_attribute(
            ctypes.c_void_p(window.winfo_id()),
            33,
            ctypes.byref(preference),
            ctypes.sizeof(preference),
        )
    except (AttributeError, OSError):
        return


def _apply_windows_round_rect(window: tk.Misc, radius: int = 10) -> None:
    width, height = window.winfo_width(), window.winfo_height()
    if width < radius * 2 or height < radius * 2:
        return
    try:
        gdi32 = ctypes.windll.gdi32
        user32 = ctypes.windll.user32
        create_region = gdi32.CreateRoundRectRgn
        set_region = user32.SetWindowRgn
        create_region.argtypes = [
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
        ]
        create_region.restype = ctypes.c_void_p
        set_region.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_bool]
        region = create_region(0, 0, width + 1, height + 1, radius * 2, radius * 2)
        if region and not set_region(ctypes.c_void_p(window.winfo_id()), region, True):
            gdi32.DeleteObject(region)
    except (AttributeError, OSError):
        return


def _status_tag(status: str, *, protected: bool = False) -> str:
    if status == "failed":
        return "failed"
    if protected:
        return "protected"
    if status in ("differs", "pending", "incomplete"):
        return "attention"
    if status in ("already_set", "complete"):
        return "good"
    return ""


class RegistryValueDialog(simpledialog.Dialog):
    def __init__(self, parent: tk.Tk, tweak: dict, value: dict) -> None:
        self.dialog_parent = parent
        self.tweak = tweak
        self.value = value
        super().__init__(parent, title="Edit registry value")

    def body(self, master: tk.Widget) -> tk.Widget:
        label = f"{self.tweak['description']}\n{self.value['name'] or '(Default)'}"
        if self.value.get("note"):
            label += f"\n{self.value['note']}"
        if self.value.get("source"):
            label += f"\nSource: {self.value['source']}"
        ttk.Label(master, text=label, justify="left", wraplength=560).pack(anchor="w", pady=(0, 8))
        options = self.value.get("options", [])
        if options:
            choices = [f"{json.dumps(item['value'])} - {item['label']}" for item in options]
            choices.append("Custom value (advanced JSON)")
            self.combo = ttk.Combobox(master, values=choices, state="readonly", width=70)
            self.combo.pack(fill="x", pady=(0, 8))
            matching = next((index for index, option in enumerate(options)
                             if type(option["value"]) is type(self.value["desired"])
                             and option["value"] == self.value["desired"]), len(options))
            self.combo.current(matching)
            self.combo.bind("<<ComboboxSelected>>", self._choose_option)
        else:
            ttk.Label(master, text="No documented choices are available. Advanced JSON value:",
                      wraplength=560).pack(anchor="w")
        self.entry = ttk.Entry(master, width=70)
        self.entry.insert(0, json.dumps(self.value["desired"], ensure_ascii=False))
        self.entry.pack(fill="x", pady=(0, 8))
        ttk.Label(master, text="Saving this choice does not apply it.").pack(anchor="w")
        dialog = master.winfo_toplevel()
        dialog.after_idle(_position_window, dialog, self.dialog_parent)
        return self.entry

    def _choose_option(self, _event: tk.Event) -> None:
        index = self.combo.current()
        options = self.value["options"]
        if 0 <= index < len(options):
            self.entry.delete(0, "end")
            self.entry.insert(0, json.dumps(options[index]["value"], ensure_ascii=False))

    def validate(self) -> bool:
        try:
            self.parsed = json.loads(self.entry.get())
        except ValueError as exc:
            messagebox.showerror("Invalid JSON", str(exc), parent=self)
            return False
        return True

    def apply(self) -> None:
        self.result = {"value": self.parsed}


class WindowsTweaksApp:
    def __init__(
        self,
        root: tk.Tk,
        service: TweaksService | None = None,
        *,
        check_updates: bool = False,
    ) -> None:
        self.root = root
        self.service = service if service is not None else TweaksService()
        self._results: queue.Queue[tuple[str, dict | None, str | None]] = queue.Queue()
        self._worker: threading.Thread | None = None
        self._worker_page: str | None = None
        self._error_page: str | None = None
        self._setup_pending = False
        self._setup_loaded = False
        self._setup_previous = None
        self._setup_packages = []
        self._setup_tweaks = []
        self._row_data: dict[str, dict] = {}
        self._operation_done: Callable[[dict], None] | None = None
        self._operation_done_on_close = False
        self._closing = False
        self._update_results: queue.Queue[dict | None] = queue.Queue()
        self._update_worker: threading.Thread | None = None
        root.title("Windows Tweaks")
        root.geometry("1120x720")
        root.minsize(840, 560)
        root.configure(background=THEME["background"])
        root.columnconfigure(0, minsize=248)
        root.columnconfigure(1, weight=1)
        root.rowconfigure(0, weight=1)

        self.page = tk.StringVar(root, value="Overview")
        families = {name.casefold() for name in font.families(root)}
        self.font_family = next(
            (name for name in ("Inter", "Segoe UI Variable", "Segoe UI", "Noto Sans", "DejaVu Sans")
             if name.casefold() in families),
            font.nametofont("TkDefaultFont").actual("family"),
        )
        self.mono_family = next(
            (name for name in ("Cascadia Mono", "Consolas", "DejaVu Sans Mono")
             if name.casefold() in families),
            font.nametofont("TkFixedFont").actual("family"),
        )
        self.heading_font = font.Font(root, family=self.font_family, size=22, weight="bold")
        self.section_font = font.Font(root, family=self.font_family, size=14, weight="bold")
        self.card_title_font = font.Font(root, family=self.font_family, size=12, weight="bold")
        self.body_font = font.Font(root, family=self.font_family, size=10)
        self.body_bold_font = font.Font(root, family=self.font_family, size=10, weight="bold")
        self.caption_font = font.Font(root, family=self.font_family, size=9)
        self.nav_font = font.Font(root, family=self.font_family, size=11)
        self.mono_font = font.Font(root, family=self.mono_family, size=9)

        root.protocol("WM_DELETE_WINDOW", self._request_close)

        self._configure_theme()

        self.navigation = ttk.Frame(root, padding=(20, 14, 20, 12), style="Drawer.TFrame")
        self.navigation.grid(row=0, column=0, sticky="ns")
        self.navigation.columnconfigure(0, weight=1)
        ttk.Label(self.navigation, text="Windows Tweaks", font=self.section_font,
                  style="DrawerHeading.TLabel").grid(row=0, column=0, columnspan=2, sticky="w")
        ttk.Label(self.navigation, text="DESKTOP PREVIEW", style="Preview.TLabel").grid(
            row=1, column=0, sticky="w", pady=(4, 14)
        )
        nav_row = 2
        self.navigation_buttons = {}
        self.navigation_icons = {}
        self.navigation_rows = {}
        for group, pages in PAGE_GROUPS:
            ttk.Label(self.navigation, text=group, style="DrawerCaption.TLabel").grid(
                row=nav_row, column=0, sticky="w", pady=(4, 3)
            )
            nav_row += 1
            for name in pages:
                row = tk.Frame(
                    self.navigation,
                    background=THEME["surface"],
                    highlightthickness=0,
                    cursor="hand2",
                )
                row.grid(row=nav_row, column=0, sticky="ew", pady=2)
                row.columnconfigure(1, weight=1)
                icon = tk.Canvas(
                    row,
                    width=26,
                    height=28,
                    background=THEME["surface"],
                    borderwidth=0,
                    highlightthickness=0,
                    cursor="hand2",
                )
                icon.grid(row=0, column=0, sticky="w", padx=(7, 0))
                _draw_navigation_icon(icon, name)
                button = tk.Label(
                    row,
                    text=name,
                    background=THEME["surface"],
                    foreground=THEME["text"],
                    font=self.nav_font,
                    anchor="w",
                    padx=2,
                    pady=6,
                )
                button.grid(row=0, column=1, sticky="ew")
                for widget in (row, icon, button):
                    widget.bind("<Button-1>", lambda _event, name=name: self.show_page(name))
                    widget.bind(
                        "<Enter>",
                        lambda _event, name=name: self._hover_navigation(name, True),
                    )
                    widget.bind(
                        "<Leave>",
                        lambda _event, name=name: self._hover_navigation(name, False),
                    )
                self.navigation_icons[name] = icon
                self.navigation_buttons[name] = button
                self.navigation_rows[name] = row
                nav_row += 1
        ttk.Label(self.navigation, text="Help", style="DrawerCaption.TLabel").grid(
            row=nav_row, column=0, sticky="w", pady=(8, 3)
        )
        about_row = tk.Frame(
            self.navigation,
            background=THEME["surface"],
            highlightthickness=0,
            cursor="hand2",
        )
        about_row.grid(row=nav_row + 1, column=0, sticky="ew", pady=2)
        about_row.columnconfigure(1, weight=1)
        about_icon = tk.Canvas(
            about_row,
            width=26,
            height=28,
            background=THEME["surface"],
            borderwidth=0,
            highlightthickness=0,
            cursor="hand2",
        )
        about_icon.grid(row=0, column=0, sticky="w", padx=(7, 0))
        _draw_navigation_icon(about_icon, "About")
        about = tk.Label(
            about_row,
            text="About",
            background=THEME["surface"],
            foreground=THEME["text"],
            font=self.nav_font,
            anchor="w",
            padx=2,
            pady=6,
        )
        about.grid(row=0, column=1, sticky="ew")
        for widget in (about_row, about_icon, about):
            widget.bind("<Button-1>", lambda _event: self.show_page("About"))
            widget.bind("<Enter>", lambda _event: self._hover_navigation("About", True))
            widget.bind("<Leave>", lambda _event: self._hover_navigation("About", False))
        self.navigation_icons["About"] = about_icon
        self.navigation_buttons["About"] = about
        self.navigation_rows["About"] = about_row
        nav_row += 2
        self.navigation.rowconfigure(nav_row, weight=1)
        nav_footer = ttk.Frame(self.navigation, style="Drawer.TFrame")
        nav_footer.grid(row=nav_row + 1, column=0, sticky="ew")
        ttk.Separator(nav_footer).pack(fill="x", pady=(0, 8))
        ttk.Label(nav_footer, text="Changes are explicit",
                  font=self.body_bold_font, style="Drawer.TLabel").pack(anchor="w")

        content = ttk.Frame(root, padding=(32, 28, 32, 24), style="Page.TFrame")
        content.grid(row=0, column=1, sticky="nsew")
        content.columnconfigure(0, weight=1)
        content.rowconfigure(4, weight=1)
        header = ttk.Frame(content, style="Page.TFrame")
        header.grid(row=0, column=0, sticky="ew")
        header.columnconfigure(0, weight=1)
        self.title = ttk.Label(header, font=self.heading_font, style="Title.TLabel")
        self.title.grid(row=0, column=0, sticky="w")
        self.update_button = ttk.Button(
            header,
            text="↻ Update available",
            command=self._show_update_notice,
            style="Update.TButton",
        )
        self.update_button.grid(row=0, column=1, sticky="ne", padx=(16, 0), pady=5)
        self.update_button.grid_remove()
        ttk.Label(header, text="Preview", style="TonalBadge.TLabel").grid(
            row=0, column=2, sticky="ne", padx=(8, 0), pady=5
        )
        self.description = ttk.Label(header, style="Muted.TLabel")
        self.description.grid(row=1, column=0, columnspan=2, sticky="w", pady=(5, 0))

        feedback = ttk.Frame(content, style="Feedback.TFrame", padding=(14, 10))
        feedback.grid(row=1, column=0, sticky="ew", pady=(20, 0))
        self.status = tk.StringVar(root)
        self.status_label = ttk.Label(
            feedback, textvariable=self.status, style="Feedback.TLabel", justify="left"
        )
        self.status_label.pack(fill="x")
        self.error = tk.StringVar(root)
        self.error_label = ttk.Label(
            feedback, textvariable=self.error, style="Error.TLabel", justify="left"
        )
        self.error.trace_add("write", self._sync_error_visibility)
        self._sync_error_visibility()

        section_header = ttk.Frame(content, style="Page.TFrame")
        section_header.grid(row=2, column=0, sticky="ew", pady=(22, 10))
        section_header.columnconfigure(0, weight=1)
        self.section = ttk.Label(section_header, font=self.section_font, style="Section.TLabel")
        self.section.grid(row=0, column=0, sticky="w")
        self.message = ttk.Label(section_header, justify="left", style="Muted.TLabel")
        self.message.grid(row=1, column=0, sticky="nw", pady=(4, 0))

        self.overview = ttk.Frame(content, style="Page.TFrame")
        self.overview.grid(row=4, column=0, sticky="nsew")
        self.overview.columnconfigure((0, 1), weight=1)
        self.overview_cards: list[ttk.Frame] = []
        self._build_overview()

        self.results = ttk.Frame(content, style="Page.TFrame")
        self.results.grid(row=4, column=0, sticky="nsew")
        self.results.columnconfigure(0, weight=1)
        self.results.rowconfigure(1, weight=1)
        self.results.columnconfigure(1, weight=0)
        self.table_actions = ttk.Frame(self.results, style="Page.TFrame")
        self.table_actions.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 10))
        self.table_actions.columnconfigure(1, weight=1)
        self.refresh = ttk.Button(
            self.table_actions, text="Refresh", command=self.refresh_page, style="Secondary.TButton"
        )
        self.refresh.pack(side="left")
        self.cleanup_run_all = ttk.Button(
            self.table_actions,
            text="Run all",
            command=self._run_all_cleanup,
            style="Primary.TButton",
        )
        self.cleanup_run_all.pack_forget()
        self.actions_button = ttk.Menubutton(
            self.table_actions, text="More actions", style="Secondary.TMenubutton"
        )
        self.actions_button.pack(side="left", padx=(8, 0))
        self.actions_menu = tk.Menu(self.actions_button, tearoff=False)
        self.actions_button.configure(menu=self.actions_menu)
        self.export_backup_button = ttk.Button(
            self.table_actions, text="Export selected",
            command=self._export_selected_backup, style="Secondary.TButton"
        )
        self.import_backup_button = ttk.Button(
            self.table_actions, text="Import backup",
            command=self._import_backup, style="Secondary.TButton"
        )
        self.export_backup_button.pack_forget()
        self.import_backup_button.pack_forget()
        self.app_removals_filter = ttk.Button(
            self.table_actions, text="Show AppX removals",
            command=self._show_app_removal_history, style="Secondary.TButton"
        )
        self.app_removals_filter.pack_forget()
        self.selection_count = tk.StringVar(root, value="Select rows to act on them")
        ttk.Label(self.table_actions, textvariable=self.selection_count,
                  style="Muted.TLabel").pack(side="left", padx=(16, 0))
        self.context_menu = tk.Menu(root, tearoff=False)
        self.table = ttk.Treeview(self.results, show="headings", style="Material.Treeview")
        self.table.grid(row=1, column=0, sticky="nsew")
        self.vertical = MaterialScrollbar(
            self.results, orient="vertical", command=self.table.yview,
            grid_row=1, grid_column=1, sticky="ns"
        )
        self.horizontal = MaterialScrollbar(
            self.results, orient="horizontal", command=self.table.xview,
            grid_row=2, grid_column=0, sticky="ew"
        )
        self.table.configure(yscrollcommand=self.vertical.set, xscrollcommand=self.horizontal.set)
        self.details = tk.StringVar(root)
        details_card = ttk.Frame(self.results, style="Card.TFrame", padding=16)
        details_card.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(12, 0))
        ttk.Label(details_card, text="Selection details", style="CardTitle.TLabel").pack(anchor="w")
        self.details_label = ttk.Label(
            details_card, textvariable=self.details, justify="left", font=self.mono_font,
            style="Card.TLabel"
        )
        self.details_label.pack(anchor="w", fill="x", pady=(6, 0))
        self.details_card = details_card
        self.table.bind("<<TreeviewSelect>>", self._show_details)
        self.table.bind("<Button-3>", self._show_context_menu)
        self.table.bind("<Control-a>", self._select_all_rows)
        self.table.bind(
            "<Configure>",
            lambda _event: _apply_windows_round_rect(self.table),
            add="+",
        )
        self.app_cards = ttk.Frame(self.results, style="Page.TFrame")
        self.app_cards.grid(row=1, column=0, columnspan=2, sticky="nsew")
        self.app_cards.columnconfigure(0, weight=1)
        self.app_cards.rowconfigure(0, weight=1)
        app_canvas = tk.Canvas(
            self.app_cards, highlightthickness=0, background=THEME["background"], borderwidth=0
        )
        app_canvas.grid(row=0, column=0, sticky="nsew")
        app_scroll = MaterialScrollbar(
            self.app_cards, orient="vertical", command=app_canvas.yview,
            grid_row=0, grid_column=1, sticky="ns"
        )
        app_canvas.configure(yscrollcommand=app_scroll.set)
        self._bind_canvas_mousewheel(app_canvas)
        self.app_card_body = ttk.Frame(app_canvas, style="Page.TFrame")
        app_window = app_canvas.create_window(0, 0, window=self.app_card_body, anchor="nw")

        def resize_app_cards(_event: tk.Event) -> None:
            app_canvas.itemconfigure(app_window, width=app_canvas.winfo_width())
            app_canvas.configure(scrollregion=app_canvas.bbox("all"))

        self.app_card_body.bind("<Configure>", resize_app_cards)
        app_canvas.bind("<Configure>", resize_app_cards)
        self.app_card_body.columnconfigure(0, weight=1)
        self.app_cards.grid_remove()
        self.cleanup_cards = ttk.Frame(self.results, style="Page.TFrame")
        self.cleanup_cards.grid(row=1, column=0, columnspan=2, sticky="nsew")
        self.cleanup_cards.columnconfigure(0, weight=1)
        self.cleanup_cards.rowconfigure(0, weight=1)
        cleanup_canvas = tk.Canvas(
            self.cleanup_cards,
            highlightthickness=0,
            background=THEME["background"],
            borderwidth=0,
        )
        cleanup_canvas.grid(row=0, column=0, sticky="nsew")
        cleanup_scroll = MaterialScrollbar(
            self.cleanup_cards,
            orient="vertical",
            command=cleanup_canvas.yview,
            grid_row=0,
            grid_column=1,
            sticky="ns",
        )
        cleanup_canvas.configure(yscrollcommand=cleanup_scroll.set)
        self._bind_canvas_mousewheel(cleanup_canvas)
        self.cleanup_card_body = ttk.Frame(cleanup_canvas, style="Page.TFrame")
        cleanup_window = cleanup_canvas.create_window(
            0, 0, window=self.cleanup_card_body, anchor="nw"
        )

        def resize_cleanup_cards(_event: tk.Event) -> None:
            cleanup_canvas.itemconfigure(cleanup_window, width=cleanup_canvas.winfo_width())
            cleanup_canvas.configure(scrollregion=cleanup_canvas.bbox("all"))

        self.cleanup_card_body.bind("<Configure>", resize_cleanup_cards)
        cleanup_canvas.bind("<Configure>", resize_cleanup_cards)
        self.cleanup_card_body.columnconfigure(
            (0, 1, 2, 3), weight=1, uniform="cleanup"
        )
        self.cleanup_cards.grid_remove()
        self._cleanup_items: list[dict] = []
        self.table_primary = ttk.Button(
            self.results, text="Review selected changes", command=self._primary_table_action,
            style="Primary.TButton"
        )
        self.table_primary.grid(row=4, column=0, columnspan=2, sticky="e", pady=(12, 0))
        self.setup = ttk.Frame(self.results, style="Page.TFrame")
        self.setup.grid(row=1, column=0, columnspan=2, sticky="nsew")
        self.setup.columnconfigure(0, weight=1)
        self.setup.rowconfigure(0, weight=1)
        setup_canvas = tk.Canvas(
            self.setup, highlightthickness=0, background=THEME["background"], borderwidth=0
        )
        setup_canvas.grid(row=0, column=0, sticky="nsew")
        setup_scroll = MaterialScrollbar(
            self.setup, orient="vertical", command=setup_canvas.yview,
            grid_row=0, grid_column=1, sticky="ns"
        )
        setup_canvas.configure(yscrollcommand=setup_scroll.set)
        self._bind_canvas_mousewheel(setup_canvas)
        setup_body = ttk.Frame(setup_canvas)
        setup_window = setup_canvas.create_window(0, 0, window=setup_body, anchor="nw")
        def resize_setup(_event: tk.Event) -> None:
            setup_canvas.itemconfigure(setup_window, width=setup_canvas.winfo_width())
            setup_canvas.configure(scrollregion=setup_canvas.bbox("all"))
        setup_body.bind("<Configure>", resize_setup)
        setup_canvas.bind("<Configure>", resize_setup)
        setup_body.columnconfigure(0, weight=1)
        self.setup.grid_remove()
        setup_left = ttk.Frame(setup_body, style="Card.TFrame", padding=18)
        setup_left.grid(row=0, column=0, sticky="nsew")
        setup_right = ttk.Frame(setup_body, style="Card.TFrame", padding=18)
        setup_right.grid(row=1, column=0, sticky="nsew", pady=(16, 0))
        ttk.Label(setup_left, text="What do you use?", style="CardTitle.TLabel").grid(
            row=0, column=0, sticky="w"
        )
        ttk.Label(
            setup_left,
            text="Keep enabled features protected from suggested registry changes.",
            style="CardMuted.TLabel", wraplength=440,
        ).grid(
            row=1, column=0, sticky="w", pady=(4, 12)
        )
        self.setup_preference_vars = {}
        preference_row = 2
        for key in PREFERENCE_QUESTIONS:
            var = tk.BooleanVar(root)
            self.setup_preference_vars[key] = var
            title, explanation = PREFERENCE_LABELS[key]
            preference_card = ttk.Frame(setup_left, style="Preference.TFrame", padding=(12, 9))
            preference_card.grid(row=preference_row, column=0, sticky="ew", pady=4)
            preference_card.columnconfigure(0, weight=1)
            ttk.Label(preference_card, text=title, style="PreferenceTitle.TLabel").grid(
                row=0, column=0, sticky="w"
            )
            ttk.Label(
                preference_card, text=explanation, style="PreferenceMuted.TLabel",
                wraplength=440,
            ).grid(row=1, column=0, sticky="w", pady=(2, 0))
            ttk.Checkbutton(
                preference_card, variable=var, command=self._setup_preferences_changed,
                style="Switch.TCheckbutton",
            ).grid(row=0, column=1, rowspan=2, sticky="e", padx=(12, 0))
            preference_row += 1
        ttk.Label(setup_right, text="Apps available to review", style="CardTitle.TLabel").grid(
            row=0, column=0, sticky="w"
        )
        ttk.Label(
            setup_right,
            text="Recommendations are optional. Protected apps cannot be selected for removal.",
            style="CardMuted.TLabel", wraplength=440,
        ).grid(
            row=1, column=0, sticky="w", pady=(4, 12)
        )
        appx_buttons = ttk.Frame(setup_right)
        appx_buttons.grid(row=2, column=0, sticky="ew", pady=(0, 10))
        ttk.Button(appx_buttons, text="Clear app selections",
                   command=self._clear_setup_appx, style="Secondary.TButton").pack(side="left")
        ttk.Button(appx_buttons, text="Select recommended",
                   command=self._select_setup_recommended, style="Primary.TButton").pack(
                       side="left", padx=(8, 0)
                   )
        self.setup_appx_frame = ttk.Frame(setup_right)
        self.setup_appx_frame.grid(row=3, column=0, sticky="nsew")
        self.setup_appx_vars = {}
        setup_actions = ttk.Frame(self.setup, style="ActionBar.TFrame", padding=(16, 12))
        setup_actions.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        self.setup_review = tk.StringVar(root)
        ttk.Label(setup_actions, textvariable=self.setup_review, justify="left",
                  style="ActionBar.TLabel").pack(
            side="left", padx=(0, 16)
        )
        self.setup_save = ttk.Button(setup_actions, text="Save choices",
                                     command=self._save_setup, style="Primary.TButton")
        self.setup_save.pack(side="right")
        ttk.Button(setup_actions, text="Reload", command=self._load_setup,
                   style="Secondary.TButton").pack(
            side="right", padx=(0, 8)
        )
        content.bind("<Configure>", self._resize_content)
        root.bind("<<ThemeChanged>>", self._configure_colors, add="+")
        self._configure_colors()
        self.show_page("Overview")
        root.after_idle(_apply_windows_corner_rounding, root)
        if check_updates:
            self.root.after(500, self._start_update_check)

    def _configure_theme(self) -> None:
        style = ttk.Style(self.root)
        if "clam" in style.theme_names():
            style.theme_use("clam")
        for named_font in ("TkDefaultFont", "TkTextFont", "TkMenuFont"):
            font.nametofont(named_font).configure(
                family=self.font_family, size=10
            )
        style.configure(".", font=self.body_font, foreground=THEME["text"])
        style.configure("TFrame", background=THEME["background"])
        style.configure("Page.TFrame", background=THEME["background"])
        style.configure("Drawer.TFrame", background=THEME["surface"])
        style.configure("Card.TFrame", background=THEME["surface"], relief="flat", borderwidth=0)
        style.configure("AppCard.TFrame", background=THEME["surface"], relief="flat", borderwidth=0)
        style.configure(
            "CleanupCard.TFrame",
            background=THEME["surface"],
            relief="flat",
            borderwidth=0,
        )
        style.configure(
            "CleanupCardUnavailable.TFrame",
            background=THEME["surface_variant"],
            relief="flat",
            borderwidth=0,
        )
        style.configure("Preference.TFrame", background=THEME["surface_variant"])
        style.configure("Feedback.TFrame", background=THEME["surface_variant"])
        style.configure("ActionBar.TFrame", background=THEME["primary_container"])
        style.configure("TLabel", background=THEME["background"], font=self.body_font)
        style.configure("Title.TLabel", foreground=THEME["text"], font=self.heading_font)
        style.configure("Section.TLabel", foreground=THEME["text"], font=self.section_font)
        style.configure("Muted.TLabel", foreground=THEME["muted"], font=self.body_font)
        style.configure("Drawer.TLabel", background=THEME["surface"])
        style.configure(
            "DrawerHeading.TLabel", background=THEME["surface"], foreground=THEME["text"],
            font=self.section_font
        )
        style.configure(
            "DrawerMuted.TLabel", background=THEME["surface"], foreground=THEME["muted"],
            font=self.caption_font
        )
        style.configure(
            "DrawerCaption.TLabel", background=THEME["surface"], foreground=THEME["muted"],
            font=self.caption_font
        )
        style.configure(
            "Preview.TLabel", background=THEME["primary_container"], foreground=THEME["primary"],
            font=self.caption_font, padding=(8, 3)
        )
        style.configure(
            "TonalBadge.TLabel", background=THEME["primary_container"],
            foreground=THEME["primary"], font=self.caption_font, padding=(9, 4)
        )
        style.configure(
            "Feedback.TLabel", background=THEME["surface_variant"], foreground=THEME["text"],
            font=self.body_font
        )
        style.configure(
            "Error.TLabel", background=THEME["surface_variant"], foreground=THEME["danger_text"],
            font=self.body_font
        )
        style.configure(
            "CardTitle.TLabel", background=THEME["surface"], foreground=THEME["text"],
            font=self.card_title_font
        )
        style.configure(
            "Card.TLabel", background=THEME["surface"], foreground=THEME["text"]
        )
        style.configure(
            "AppIdentity.TLabel", background=THEME["surface"], foreground=THEME["text"],
            font=self.card_title_font
        )
        style.configure(
            "AppMuted.TLabel", background=THEME["surface"], foreground=THEME["muted"],
            font=self.body_font
        )
        style.configure(
            "NotRunning.TLabel", background=THEME["surface_variant"], foreground=THEME["muted"],
            font=self.body_bold_font, padding=(9, 3)
        )
        style.configure(
            "RemovalDecision.TLabel", background=THEME["danger_soft"],
            foreground=THEME["danger_text"], font=self.caption_font, padding=(8, 3)
        )
        style.configure(
            "CardMuted.TLabel", background=THEME["surface"], foreground=THEME["muted"],
            font=self.body_font
        )
        style.configure(
            "CleanupTitle.TLabel",
            background=THEME["surface"],
            foreground=THEME["text"],
            font=self.body_bold_font,
        )
        style.configure(
            "CleanupTitleUnavailable.TLabel",
            background=THEME["surface_variant"],
            foreground=THEME["muted"],
            font=self.body_bold_font,
        )
        style.configure(
            "CleanupMuted.TLabel",
            background=THEME["surface"],
            foreground=THEME["muted"],
            font=self.caption_font,
        )
        style.configure(
            "CleanupMutedUnavailable.TLabel",
            background=THEME["surface_variant"],
            foreground=THEME["muted"],
            font=self.caption_font,
        )
        style.configure(
            "PreferenceTitle.TLabel", background=THEME["surface_variant"],
            foreground=THEME["text"], font=self.body_bold_font
        )
        style.configure(
            "PreferenceMuted.TLabel", background=THEME["surface_variant"],
            foreground=THEME["muted"], font=self.caption_font
        )
        style.configure(
            "ActionBar.TLabel", background=THEME["primary_container"],
            foreground=THEME["text"], font=self.body_font
        )
        style.configure(
            "CommandPalette.TFrame",
            background=THEME["surface"],
            relief="flat",
            borderwidth=0,
        )
        style.configure(
            "CommandPaletteTitle.TLabel",
            background=THEME["surface"],
            foreground=THEME["text"],
            font=self.card_title_font,
        )
        style.configure(
            "CommandPaletteHint.TLabel",
            background=THEME["surface"],
            foreground=THEME["muted"],
            font=self.caption_font,
        )
        style.configure(
            "TButton", font=self.body_bold_font, padding=(14, 8), borderwidth=0
        )
        style.configure(
            "Primary.TButton", background=THEME["primary"], foreground=THEME["primary_text"],
            padding=(16, 9), borderwidth=0, relief="flat",
            lightcolor="#6f9fe8", darkcolor="#073f98", bordercolor="#6f9fe8",
        )
        style.map(
            "Primary.TButton",
            background=[("disabled", THEME["surface_high"]), ("active", "#0849af")],
            foreground=[("disabled", THEME["muted"]), ("!disabled", THEME["primary_text"])],
            relief=[("pressed", "sunken"), ("active", "raised"), ("!active", "flat")],
            borderwidth=[("active", 1), ("!active", 0)],
        )
        style.configure(
            "Secondary.TButton", background=THEME["surface"], foreground=THEME["primary"],
            padding=(14, 8)
        )
        style.map(
            "Secondary.TButton",
            background=[
                ("disabled", THEME["surface"]),
                ("active", THEME["primary_container"]),
            ],
            foreground=[
                ("disabled", THEME["muted"]),
                ("!disabled", THEME["primary"]),
            ],
            relief=[("pressed", "sunken"), ("active", "raised"), ("!active", "flat")],
            borderwidth=[("active", 1), ("!active", 0)],
            lightcolor=[("active", THEME["surface"])],
            darkcolor=[("active", "#b7c6d9")],
            bordercolor=[("active", "#b7c6d9")],
        )
        style.configure(
            "Secondary.TMenubutton", background=THEME["surface"], foreground=THEME["primary"],
            font=self.body_bold_font, padding=(14, 8), borderwidth=0
        )
        style.configure(
            "Update.TButton", background=THEME["warning_container"],
            foreground=THEME["warning_text"], font=self.body_bold_font, padding=(10, 7)
        )
        style.configure("TCheckbutton", font=self.body_font, background=THEME["surface"])
        style.configure(
            "Switch.TCheckbutton", background=THEME["surface_variant"], padding=(4, 4)
        )
        style.configure(
            "Material.Treeview", background=THEME["surface"], fieldbackground=THEME["surface"],
            foreground=THEME["text"], rowheight=34, font=self.body_font, borderwidth=0,
        )
        style.configure(
            "Material.Treeview.Heading", background=THEME["surface_variant"],
            foreground=THEME["muted"], font=self.caption_font, padding=(10, 8),
            borderwidth=0, relief="flat",
        )
        style.map(
            "Material.Treeview.Heading",
            background=[
                ("active", THEME["surface_high"]),
                ("!active", THEME["surface_variant"]),
            ],
            relief=[("active", "flat"), ("!active", "flat")],
        )

    def _build_overview(self) -> None:
        cards = (
            ("Setup", "Start with your preferences",
             "Protect the features you use and choose optional app removals."),
            ("Registry", "Review registry tweaks",
             "Compare current values with the configured changes."),
            ("Apps", "Review installed apps",
             "Keep, protect, or select removable apps for review."),
            ("Registry backups", "Recover registry values",
             "Inspect complete backups and restore when needed."),
        )
        for index, (page, title, text) in enumerate(cards):
            card = ttk.Frame(self.overview, style="Card.TFrame", padding=20)
            row, column = divmod(index, 2)
            card.grid(row=row, column=column, sticky="nsew", padx=(0 if column == 0 else 8, 0),
                      pady=(0 if row == 0 else 16, 0))
            card.columnconfigure(0, weight=1)
            ttk.Label(card, text=title, style="CardTitle.TLabel").grid(
                row=0, column=0, sticky="w"
            )
            value = ttk.Label(card, text="Loading...", style="CardMuted.TLabel")
            value.grid(row=1, column=0, sticky="w", pady=(5, 0))
            body = ttk.Label(
                card, text=text, style="CardMuted.TLabel", justify="left", wraplength=240
            )
            body.grid(row=2, column=0, sticky="w", pady=(16, 14))
            ttk.Button(
                card, text=f"Open {page}", command=lambda page=page: self.show_page(page),
                style="Secondary.TButton"
            ).grid(row=3, column=0, sticky="w")
            self.overview_cards.append(card)
            setattr(self, f"overview_{page.casefold().replace(' ', '_')}_value", value)

    def _configure_colors(self, _event: tk.Event | None = None) -> None:
        if _event is not None and _event.widget is not self.root:
            return
        style = ttk.Style(self.root)
        fallback = self.root.cget("background")
        table_background = style.lookup("Treeview", "background") or fallback
        label_background = style.lookup("Error.TLabel", "background") or fallback
        for tag, colors in STATUS_COLORS.items():
            self.table.tag_configure(tag, foreground=_readable_color(self.root, table_background, colors))
        self.error_label.configure(foreground=_readable_color(self.root, label_background, STATUS_COLORS["failed"]))

    def _sync_error_visibility(self, *_args: object) -> None:
        if self.error.get():
            self.error_label.pack(fill="x", pady=(4, 0))
        else:
            self.error_label.pack_forget()

    def _start_update_check(self) -> None:
        if self._update_worker is not None:
            return

        def check() -> None:
            self._update_results.put(updater.update_notice())

        self._update_worker = threading.Thread(target=check, daemon=True)
        self._update_worker.start()
        self.root.after(250, self._poll_update_notice)

    def _poll_update_notice(self) -> None:
        try:
            status = self._update_results.get_nowait()
        except queue.Empty:
            self.root.after(250, self._poll_update_notice)
            return
        self._update_worker = None
        if status and status.get("revisions_differ"):
            self._update_status = status
            self.update_button.grid()

    def _show_update_notice(self) -> None:
        status = getattr(self, "_update_status", None)
        if not status:
            return
        branch = status.get("branch", status.get("current_branch", "current branch"))
        lines = [
            f"An update is available on {branch}.",
            "",
            f"Current: {status.get('current_commit', '')[:12]}",
            f"Available: {status.get('remote_commit', '')[:12]}",
            "",
            f"Review it with: wintweaks update --branch {branch} --dry-run",
            "Nothing is downloaded or installed automatically.",
        ]
        if not status.get("worktree_clean", True):
            lines.append("")
            lines.append("Resolve local checkout changes before updating.")
        self._text_dialog("Update available", "\n".join(lines))

    def _bind_canvas_mousewheel(self, canvas: tk.Canvas) -> None:
        def contains_pointer(event: tk.Event) -> bool:
            widget = canvas.winfo_containing(event.x_root, event.y_root)
            while widget is not None:
                if widget is canvas:
                    return canvas.winfo_ismapped()
                widget = widget.master
            return False

        def wheel(event: tk.Event) -> str | None:
            if not contains_pointer(event):
                return None
            units = -1 if event.delta > 0 else 1
            canvas.yview_scroll(units, "units")
            return "break"

        def wheel_up(event: tk.Event) -> str | None:
            if not contains_pointer(event):
                return None
            canvas.yview_scroll(-1, "units")
            return "break"

        def wheel_down(event: tk.Event) -> str | None:
            if not contains_pointer(event):
                return None
            canvas.yview_scroll(1, "units")
            return "break"

        self.root.bind_all("<MouseWheel>", wheel, add="+")
        self.root.bind_all("<Button-4>", wheel_up, add="+")
        self.root.bind_all("<Button-5>", wheel_down, add="+")

    def _resize_content(self, event: tk.Event) -> None:
        wraplength = max(event.width - 96, 100)
        self.description.configure(wraplength=wraplength)
        self.message.configure(wraplength=wraplength)
        self.details_label.configure(wraplength=wraplength - 32)
        self.status_label.configure(wraplength=wraplength - 28)
        self.error_label.configure(wraplength=wraplength - 28)

    def _request_close(self) -> None:
        if self._worker is None:
            self.root.destroy()
            return
        self._closing = True
        self.status.set("Finishing the current operation before closing...")

    def _require_admin_for_change(self) -> bool:
        try:
            require_admin()
        except OSError as exc:
            message = str(exc)
            self.error.set(message)
            messagebox.showerror("Administrator privileges required", message, parent=self.root)
            return False
        return True

    def _hover_navigation(self, name: str, hover: bool) -> None:
        active = name == self.page.get()
        background = (
            THEME["primary_container"]
            if active
            else THEME["surface_high"] if hover else THEME["surface"]
        )
        foreground = THEME["primary"] if active else THEME["text"]
        self.navigation_rows[name].configure(background=background)
        self.navigation_buttons[name].configure(background=background, foreground=foreground)
        self.navigation_icons[name].configure(background=background)
        _draw_navigation_icon(
            self.navigation_icons[name],
            name,
            THEME["primary"] if active else THEME["muted"],
        )

    def show_page(self, name: str) -> None:
        if self._closing:
            return
        description = PAGES[name]
        self.page.set(name)
        for page in self.navigation_rows:
            self._hover_navigation(page, False)
        self.title.configure(text=name)
        self.description.configure(text=description)
        if name == "Overview":
            section = "Your workspace"
            message = (
                "Choose the next task. Nothing changes your system until you review and confirm it."
            )
        elif name == "About":
            section = "Desktop preview"
            message = (
                "Built with Python and Tkinter.\n"
                "The existing CLI remains the supported way to use Windows Tweaks."
            )
        elif name in TABLES:
            if name == "Registry":
                section = "Review proposed registry changes"
                message = "Open a row for details, then select the changes you want to review."
            elif name == "Apps":
                section = "Review installed applications"
                message = "Protected apps are kept safe; selected apps can be removed only after review."
            elif name == "Startup":
                section = "Manage startup entries"
                message = (
                    "Enable or disable supported startup entries after reviewing the target "
                    "and source."
                )
            elif name == "Cleanup":
                section = "Clean temporary data"
                message = (
                    "Review each Windows-owned cleanup category before running it. "
                    "Recent temporary files and locked files are excluded."
                )
            elif name == "Services":
                section = "Inspect installed services"
                message = (
                    "Service identity, startup mode, and dependencies are read-only. "
                    "Startup changes require an explicit compatibility review."
                )
            elif name == "Registry backups":
                section = "Registry recovery points"
                message = (
                    "Only complete registry backups can be restored, exported, or imported. "
                    "Importing validates an archive but does not apply it."
                )
            elif name == "Audit log":
                section = "Local operation history"
                message = (
                    "Review which approved operations ran and what they changed. "
                    "Raw registry values and command output are not recorded."
                )
            else:
                section = "Review and inspect"
                message = "Refresh the view and inspect the selected row."
        elif name == "Setup":
            section = "First-run choices"
            message = (
                "Choose what to preserve and optionally select AppX removals. "
                "Saving replaces prior registry selections with unprotected defaults. "
                "Saving stores choices only; no registry settings or apps will change."
            )
        else:
            section = "Not available yet"
            message = "This workspace is a placeholder. Its workflow is not implemented."
        self.section.configure(text=section)
        self.message.configure(text=message)
        if name in TABLES:
            self.overview.grid_remove()
            self.results.grid()
            self.setup.grid_remove()
            if name == "Apps":
                self.table.grid_remove()
                self.vertical.grid_remove()
                self.horizontal.grid_remove()
                self.details_card.grid_remove()
                self.cleanup_cards.grid_remove()
                self.app_cards.grid()
            elif name == "Cleanup":
                self.table.grid_remove()
                self.vertical.grid_remove()
                self.horizontal.grid_remove()
                self.details_card.grid_remove()
                self.app_cards.grid_remove()
                self.cleanup_cards.grid()
            else:
                self.app_cards.grid_remove()
                self.cleanup_cards.grid_remove()
                self.table.grid()
                self.vertical.grid()
                self.horizontal.grid()
                self.details_card.grid()
            if name == "Audit log":
                self.details_card.grid_remove()
            self.table_actions.grid()
            if name not in ("Audit log", "Services", "Cleanup"):
                self.table_primary.grid()
            else:
                self.table_primary.grid_remove()
            self._configure_table(name)
            self.refresh_page()
        elif name == "Setup":
            self.overview.grid_remove()
            self.results.grid()
            self.app_cards.grid_remove()
            self.cleanup_cards.grid_remove()
            self.table.grid_remove()
            self.vertical.grid_remove()
            self.horizontal.grid_remove()
            self.details_card.grid_remove()
            self.table_actions.grid_remove()
            self.table_primary.grid_remove()
            self.setup.grid()
            self._load_setup()
        elif name == "Overview":
            self.results.grid_remove()
            self.app_cards.grid_remove()
            self.cleanup_cards.grid_remove()
            self.setup.grid_remove()
            self.overview.grid()
            self.status.set("Review the saved choices and choose a workspace.")
            self._refresh_overview()
        else:
            self.results.grid_remove()
            self.app_cards.grid_remove()
            self.cleanup_cards.grid_remove()
            self.overview.grid_remove()

    def _configure_table(self, page: str) -> None:
        self.table.delete(*self.table.get_children())
        self._row_data.clear()
        self.details.set("Select a row to inspect its details.")
        self.selection_count.set("Select rows to act on them")
        self.table.configure(columns=TABLES[page])
        for column in TABLES[page]:
            self.table.heading(column, text=column)
            self.table.column(column, width=TABLE_WIDTHS[column], minwidth=60, stretch=False)
        self._configure_actions(page)
        self.cleanup_run_all.pack_forget()
        if page == "Registry backups":
            self.actions_button.pack_forget()
            self.app_removals_filter.pack_forget()
            self.export_backup_button.pack(side="left", padx=(8, 0))
            self.import_backup_button.pack(side="left", padx=(8, 0))
            self.export_backup_button.state(["disabled"])
        elif page in ("Audit log", "Cleanup"):
            self.actions_button.pack_forget()
            self.export_backup_button.pack_forget()
            self.import_backup_button.pack_forget()
            if page == "Audit log":
                self.app_removals_filter.pack(side="left", padx=(8, 0))
            else:
                self.app_removals_filter.pack_forget()
                self.cleanup_run_all.pack(
                    side="left", padx=(8, 0), after=self.refresh
                )
        else:
            self.export_backup_button.pack_forget()
            self.import_backup_button.pack_forget()
            self.app_removals_filter.pack_forget()
            self.actions_button.pack(side="left", padx=(8, 0), after=self.refresh)
        self.table_primary.configure(
            text={
                "Registry": "Preview selected changes",
                "Apps": "Review marked removals",
                "Services": "Service information is read-only",
                "Startup": "Review startup changes",
                "Cleanup": "Select a cleanup category",
                "Registry backups": "Restore selected registry backup",
                "Audit log": "Refresh audit log",
            }[page]
        )
        self.table_primary.state(["disabled"])

    def _configure_actions(self, page: str) -> None:
        for menu in (self.actions_menu, self.context_menu):
            menu.delete(0, "end")
            if page != "Apps":
                menu.add_command(label="Select all visible rows", command=self._select_all_rows)
                menu.add_separator()
            if page == "Registry":
                entries = (
                    ("Select tweaks", lambda: self._registry_selection(True)),
                    ("Deselect tweaks", lambda: self._registry_selection(False)),
                    ("Edit value...", self._edit_registry_value),
                    ("Reset value to configured default", self._reset_registry_value),
                    ("Preview and apply selected rows...", self._preview_selected),
                )
            elif page == "Apps":
                entries = (
                    ("Preview and remove selected rows...", self._preview_selected),
                )
            elif page == "Startup":
                entries = (
                    ("Review selected startup changes...", self._preview_selected),
                    ("Open desktop performance tweaks", lambda: self.show_page("Registry")),
                )
            elif page == "Cleanup":
                entries = ()
            elif page == "Services":
                entries = ()
            elif page == "Registry backups":
                entries = (
                    ("Restore selected registry backup...", self._restore_selected),
                    ("Export selected registry backup...", self._export_selected_backup),
                    ("Import registry backup...", self._import_backup),
                )
            elif page == "Audit log":
                entries = ()
            for label, command in entries:
                menu.add_command(label=label, command=command)

    def _refresh_overview(self) -> None:
        try:
            preferences = self.service.preferences()
        except (OSError, ValueError, TypeError) as exc:
            preferences = None
            self.error.set(f"Overview: {exc}")
        if preferences is None:
            self.overview_setup_value.configure(text="Setup required")
            self.overview_registry_value.configure(text="No saved selections")
            self.overview_apps_value.configure(text="No saved selections")
        else:
            self.overview_setup_value.configure(text="Choices saved")
            self.overview_registry_value.configure(
                text=f"{len(preferences.get('selected_tweak_ids', []))} tweaks selected"
            )
            self.overview_apps_value.configure(
                text=f"{len(preferences.get('selected_appx_names', []))} apps selected"
            )
        try:
            backups = self.service.list_backups()["backups"]
        except (OSError, ValueError, TypeError) as exc:
            self.overview_registry_backups_value.configure(text="Registry backups unavailable")
            self.error.set(f"Overview: {exc}")
        else:
            complete = sum(bool(backup["complete"]) for backup in backups)
            self.overview_registry_backups_value.configure(
                text=f"{complete} complete" if backups else "No backups yet"
            )

    def _primary_table_action(self) -> None:
        if self.page.get() == "Registry backups":
            self._restore_selected()
        elif self.page.get() == "Audit log":
            self.refresh_page()
        elif self.page.get() == "Startup":
            self._preview_maintenance()
        else:
            self._preview_selected()

    def _show_app_removal_history(self) -> None:
        try:
            data = self.service.list_app_removals()
        except (OSError, ValueError, TypeError) as exc:
            self.error.set(str(exc))
            return
        self.table.delete(*self.table.get_children())
        self._row_data.clear()
        for item in data["removals"]:
            values = (
                item["timestamp"],
                "AppX removal",
                item["result"],
                f"{item['name']} · scope: {item['scope']} · no rollback",
            )
            row = self.table.insert(
                "", "end", values=values, tags=("good",)
            )
            self._row_data[row] = item
        self.status.set(
            f"Loaded {len(data['removals'])} AppX removal history entries. "
            "No app data was backed up and removal cannot be undone by this tool."
        )

    def _show_context_menu(self, event: tk.Event) -> None:
        row = self.table.identify_row(event.y)
        if not row:
            return
        if row not in self.table.selection():
            self.table.selection_set(row)
        try:
            self.context_menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.context_menu.grab_release()

    def _select_all_rows(self, _event: tk.Event | None = None) -> str:
        self.table.selection_set(self.table.get_children())
        return "break"

    def _show_details(self, _event: tk.Event) -> None:
        selected = self.table.selection()
        columns = TABLES.get(self.page.get())
        count = len(selected)
        if count:
            noun = "backup" if self.page.get() == "Registry backups" else "row"
            self.selection_count.set(f"{count} {noun}{'' if count == 1 else 's'} selected")
            if self.page.get() == "Startup":
                selected_data = [self._row_data[row] for row in selected if row in self._row_data]
                actionable = [
                    row for row in selected_data
                    if row.get("kind") != "service"
                    and (row.get("kind") != "startup" or row.get("can_toggle"))
                    and (row.get("kind") != "cleanup" or row.get("supported"))
                ]
                self.selection_count.set(
                    f"{len(actionable)} actionable item{'s' if len(actionable) != 1 else ''}; "
                    f"{count - len(actionable)} information-only"
                )
                if actionable:
                    self.table_primary.state(["!disabled"])
                else:
                    self.table_primary.state(["disabled"])
            else:
                self.table_primary.state(["!disabled"])
        else:
            self.selection_count.set("Select rows to act on them")
            self.table_primary.state(["disabled"])
        if self.page.get() == "Registry backups":
            if selected:
                self.export_backup_button.state(["!disabled"])
            else:
                self.export_backup_button.state(["disabled"])
        if not selected or columns is None:
            self.details.set("")
            return
        values = self.table.item(selected[0], "values")
        details = "\n".join(f"{column}: {value}" for column, value in zip(columns, values))
        row = self._row_data.get(selected[0], {})
        if self.page.get() == "Registry":
            tweak, value = row.get("tweak", {}), row.get("value", {})
            details += f"\nRegistry path: {tweak.get('hive', '')}\\{tweak.get('subkey', '')}"
            for label, text in (("Category", tweak.get("category")),
                                ("Risk", tweak.get("risk")),
                                ("Confidence", tweak.get("confidence")),
                                ("Compatibility", tweak.get("compatibility", {}).get("state")),
                                ("Compatibility reason", tweak.get("compatibility", {}).get("reason")),
                                ("Conflicts with", ", ".join(
                                    tweak.get("compatibility", {}).get("conflicts", [])
                                ) or None),
                                ("Build applicable", (
                                    "yes" if tweak.get("build_applicable", True) else "no"
                                )),
                                ("Restart required", (
                                    "yes" if tweak.get("requires_reboot") else "no"
                                )),
                                ("Note", tweak.get("note")),
                                ("Value note", value.get("note")), ("Source", value.get("source"))):
                if text:
                    details += f"\n{label}: {text}"
        elif self.page.get() == "Apps" and row.get("description"):
            details += f"\nDescription: {row['description']}"
            if row.get("protection_sources"):
                details += f"\nProtected by: {', '.join(row['protection_sources'])}"
            if row.get("recommendation_sources"):
                details += f"\nRecommended by: {', '.join(row['recommendation_sources'])}"
        self.details.set(details)

    @staticmethod
    def _format_bytes(value: int) -> str:
        amount = float(value)
        for unit in ("B", "KB", "MB", "GB", "TB"):
            if amount < 1024 or unit == "TB":
                return f"{amount:.0f} {unit}" if amount >= 10 or unit == "B" else f"{amount:.1f} {unit}"
            amount /= 1024
        return f"{value} B"

    def _change_app_decision(self, package: dict, action: str) -> None:
        package_name = package["name"]
        self._start_operation(
            {
                "select": "Marking app for removal review...",
                "deselect": "Keeping app...",
                "protect": "Adding personal protection...",
            }[action],
            lambda: self.service.decide_appx([package_name], action),
        )

    def _build_app_cards(self) -> None:
        for child in self.app_card_body.winfo_children():
            child.destroy()
        apps = [
            self._row_data[row]
            for row in self.table.get_children()
            if row in self._row_data and not self._row_data[row].get("is_result_only")
        ]
        selected_count = sum(bool(package.get("selected_for_removal")) for package in apps)
        if selected_count:
            self.selection_count.set(
                f"{selected_count} app{' is' if selected_count == 1 else 's are'} marked. "
                "Nothing has been removed."
            )
            self.table_primary.state(["!disabled"])
        else:
            self.selection_count.set("Mark apps for removal, protection, or keep")
            self.table_primary.state(["disabled"])
        for index, package in enumerate(apps):
            selected = bool(package.get("selected_for_removal"))
            protected = package.get("classification") == "protected"
            card = ttk.Frame(self.app_card_body, style="AppCard.TFrame", padding=(18, 16))
            card.grid(row=index, column=0, sticky="ew", pady=(0, 12))
            card.columnconfigure(0, weight=1)
            title = package.get("manifest_display_name") or package.get("description") or package["name"]
            ttk.Label(card, text=title, style="AppIdentity.TLabel").grid(
                row=0, column=0, sticky="w"
            )
            status = (
                "◆ Protected"
                if protected
                else "◉ Marked for removal"
                if selected
                else "○ Keep"
            )
            status_style = "RemovalDecision.TLabel" if selected else "NotRunning.TLabel"
            ttk.Label(card, text=status, style=status_style).grid(
                row=0, column=1, sticky="e", padx=(12, 0)
            )
            publisher = package.get("publisher") or "Publisher not reported"
            ttk.Label(
                card,
                text=f"{publisher} · {package.get('version') or 'Version unknown'}",
                style="AppMuted.TLabel",
            ).grid(row=1, column=0, columnspan=2, sticky="w", pady=(3, 0))
            description = package.get("manifest_description") or package.get("description") or package["name"]
            ttk.Label(
                card, text=description, style="AppMuted.TLabel", wraplength=640, justify="left"
            ).grid(row=2, column=0, columnspan=2, sticky="w", pady=(8, 12))

            actions = ttk.Frame(card, style="AppCard.TFrame")
            actions.grid(row=3, column=0, columnspan=2, sticky="e", pady=(2, 0))
            if protected:
                if package.get("protected_by") == "user":
                    ttk.Button(
                        actions, text="Remove personal protection",
                        command=lambda package=package: self._change_app_decision(package, "unprotect"),
                        style="Secondary.TButton",
                    ).pack(side="right")
                else:
                    protected_button = ttk.Button(
                        actions, text="Protected by Windows", style="Secondary.TButton"
                    )
                    protected_button.state(["disabled"])
                    protected_button.pack(side="right")
            else:
                ttk.Button(
                    actions, text="Mark for removal",
                    command=lambda package=package: self._change_app_decision(package, "select"),
                    style="Secondary.TButton",
                ).pack(side="right")
                ttk.Button(
                    actions, text="Keep",
                    command=lambda package=package: self._change_app_decision(package, "deselect"),
                    style="Secondary.TButton",
                ).pack(side="right", padx=(0, 8))
                ttk.Button(
                    actions, text="Always keep",
                    command=lambda package=package: self._change_app_decision(package, "protect"),
                    style="Secondary.TButton",
                ).pack(side="right", padx=(0, 8))

    def _build_cleanup_cards(self, data: dict) -> None:
        for child in self.cleanup_card_body.winfo_children():
            child.destroy()
        items = data["items"]
        self._cleanup_items = list(items)
        if any(item["supported"] for item in items):
            self.cleanup_run_all.state(["!disabled"])
        else:
            self.cleanup_run_all.state(["disabled"])
        for index, item in enumerate(items):
            supported = bool(item["supported"])
            card_style = (
                "CleanupCard.TFrame"
                if supported
                else "CleanupCardUnavailable.TFrame"
            )
            title_style = (
                "CleanupTitle.TLabel"
                if supported
                else "CleanupTitleUnavailable.TLabel"
            )
            muted_style = (
                "CleanupMuted.TLabel"
                if supported
                else "CleanupMutedUnavailable.TLabel"
            )
            card = ttk.Frame(
                self.cleanup_card_body,
                style=card_style,
                padding=(16, 14),
            )
            row, column = divmod(index, 4)
            card.grid(
                row=row,
                column=column,
                sticky="nsew",
                padx=5,
                pady=(0, 10),
            )
            card.columnconfigure(1, weight=1)
            icon_background = (
                THEME["surface"]
                if supported
                else THEME["surface_variant"]
            )
            icon = tk.Canvas(
                card,
                width=28,
                height=28,
                background=icon_background,
                borderwidth=0,
                highlightthickness=0,
            )
            icon.grid(row=0, column=0, sticky="nw", padx=(0, 10), pady=(1, 0))
            _draw_cleanup_icon(
                icon,
                item["id"],
                THEME["primary"] if supported else THEME["muted"],
            )
            ttk.Label(
                card,
                text=item["name"],
                style=title_style,
                wraplength=120,
                justify="left",
            ).grid(row=0, column=1, sticky="nw")
            ttk.Label(
                card,
                text=item["description"],
                style=muted_style,
                wraplength=155,
                justify="left",
            ).grid(row=1, column=0, columnspan=2, sticky="w", pady=(8, 6))
            details = (
                f"{item['item_count']} items"
                if item["item_count"] is not None
                else "Size reported during cleanup"
            )
            if item["size_bytes"] is not None:
                details += f" · {self._format_bytes(item['size_bytes'])}"
            ttk.Label(
                card,
                text=details,
                style=muted_style,
            ).grid(row=2, column=0, columnspan=2, sticky="w")
            action = ttk.Button(
                card,
                text="Run",
                command=lambda item=item: self._preview_maintenance(
                    [{"kind": "cleanup", **item}]
                ),
                style="Primary.TButton",
            )
            action.grid(
                row=3, column=0, columnspan=2, sticky="e", pady=(10, 0)
            )
            if not supported:
                action.state(["disabled"])
        self.selection_count.set(
            f"{len(items)} cleanup categor{'y' if len(items) == 1 else 'ies'}"
        )

    def _run_all_cleanup(self) -> None:
        actions = [
            {"kind": "cleanup", **item}
            for item in self._cleanup_items
            if item["supported"]
        ]
        if actions:
            self._preview_maintenance(actions)

    def _selected_rows(self) -> list[dict]:
        rows = [self._row_data[row] for row in self.table.selection() if row in self._row_data]
        if not rows:
            messagebox.showerror("No selection", "Select one or more rows first.", parent=self.root)
        return rows

    def _start_operation(self, label: str, operation: Callable[[], dict],
                         done: Callable[[dict], None] | None = None, *,
                         done_on_close: bool = False) -> None:
        if self._worker is not None:
            self.status.set("Wait for the current operation to finish.")
            return
        self.error.set("")
        self.status.set(label)
        self._operation_done = done
        self._operation_done_on_close = done_on_close

        def run() -> None:
            try:
                data = operation()
            except (OSError, ValueError, TypeError) as exc:
                self._results.put(("Operation", None, str(exc)))
            else:
                self._results.put(("Operation", data, None))

        self._worker_page = "Operation"
        self._worker = threading.Thread(target=run, daemon=True)
        self._worker.start()
        self.root.after(50, self._poll_results)

    def _registry_selection(self, selected: bool) -> None:
        rows = self._selected_rows()
        if rows:
            ids = list(dict.fromkeys(row["tweak"]["id"] for row in rows))
            self._start_operation("Saving registry selections...", lambda: self.service.select_registry(ids, selected))

    def _appx_decision(self, action: str) -> None:
        rows = self._selected_rows()
        if rows:
            names = list(dict.fromkeys(row["name"] for row in rows))
            self._start_operation("Saving AppX decisions...", lambda: self.service.decide_appx(names, action))

    def _one_registry_row(self) -> dict | None:
        rows = self._selected_rows()
        if len(rows) > 1:
            messagebox.showerror("Select one value", "This action requires one registry value.", parent=self.root)
            return None
        return rows[0] if rows else None

    def _edit_registry_value(self) -> None:
        row = self._one_registry_row()
        if not row:
            return
        tweak, value = row["tweak"], row["value"]
        if "desired" not in value:
            messagebox.showerror("Value unavailable", "Refresh this value before editing.", parent=self.root)
            return
        result = RegistryValueDialog(self.root, tweak, value).result
        if result is None:
            return
        self._start_operation("Saving value override...",
                              lambda: self.service.set_registry_value(tweak["id"], value["name"], result["value"]))

    def _reset_registry_value(self) -> None:
        row = self._one_registry_row()
        if row:
            self._start_operation("Resetting value override...",
                                  lambda: self.service.set_registry_value(
                                      row["tweak"]["id"], row["value"]["name"], reset=True))

    def _preview_selected(self) -> None:
        rows = (
            [data for data in self._row_data.values()
             if data.get("selected_for_removal") and not data.get("is_result_only")]
            if self.page.get() == "Apps"
            else self._selected_rows()
        )
        if not rows:
            if self.page.get() == "Apps":
                messagebox.showerror(
                    "No removals marked",
                    "Mark one or more apps for removal before reviewing.",
                    parent=self.root,
                )
            return
        page = self.page.get()
        if page == "Startup":
            self._preview_maintenance(rows)
            return
        tweaks = list(dict.fromkeys(row["tweak"]["id"] for row in rows)) if page == "Registry" else []
        apps = list(dict.fromkeys(row["name"] for row in rows)) if page == "Apps" else []
        self._start_operation("Checking selected changes...",
                              lambda: self.service.query(tweaks, appx_names=apps),
                              lambda preview: self._confirm_apply(tweaks, apps, preview))

    def _preview_maintenance(self, rows: list[dict] | None = None) -> None:
        if rows is None:
            rows = self._selected_rows()
        actions = []
        lines = []
        for row in rows:
            if row["kind"] == "service":
                self.error.set(
                    f"{row.get('display_name') or row['name']} is information-only; "
                    "service startup changes require an explicit compatibility review."
                )
                return
            if row["kind"] == "startup":
                if not row["can_toggle"]:
                    self.error.set(
                        f"{row['name']} is inventory-only; Windows Tweaks cannot change its startup method."
                    )
                    return
                enabled = not row["enabled"]
                actions.append({"kind": "startup", "id": row["id"], "enabled": enabled})
                lines.append(f"{'Enable' if enabled else 'Disable'} startup: {row['name']}")
                lines.append(f"  Source: {row['source']}")
                if row.get("target_exists") is False:
                    lines.append("  The configured target could not be found; disable only after review.")
            else:
                if not row["supported"]:
                    self.error.set(f"{row['name']} is not supported on this Windows installation.")
                    return
                actions.append({"kind": "cleanup", "id": row["id"]})
                lines.append(f"Clean: {row['name']}")
                lines.append(f"  {row['description']}")
                if row["reversible"]:
                    lines.append("  Items remain recoverable until the Recycle Bin is cleared.")
                else:
                    lines.append("  This cleanup is not reversible.")
        if not actions:
            return
        cleanup_only = all(action["kind"] == "cleanup" for action in actions)
        notice = (
            "Recent temporary files are excluded. Locked files will be skipped. "
            "Generic dead registry-key deletion is intentionally not offered."
            if cleanup_only
            else "Only supported startup providers are changed. The prior state is recorded."
        )
        text = "\n".join(lines) + "\n\n" + notice
        action_name = "cleanup action" if cleanup_only else "startup change"
        if not self._text_dialog(
            f"Review {action_name}{'s' if len(actions) != 1 else ''}",
            text,
            confirm=True,
            confirm_label=f"Run {len(actions)} {action_name}{'s' if len(actions) != 1 else ''}",
        ):
            self.status.set("Actions cancelled.")
            return
        if not self._require_admin_for_change():
            return
        self._start_operation(
            f"Running selected {action_name}{'s' if len(actions) != 1 else ''}...",
            lambda: self.service.apply_maintenance(actions),
            self._show_maintenance_result,
            done_on_close=True,
        )

    def _show_maintenance_result(self, result: dict) -> None:
        lines = []
        for item in result["results"]:
            label = item.get("name", item["id"])
            if item.get("status") == "failed":
                lines.append(f"{label}: failed - {item['error']}")
            elif item["kind"] == "startup":
                lines.append(f"{label}: {'enabled' if item['enabled'] else 'disabled'}")
            else:
                deleted = item.get("deleted")
                summary = "completed" if deleted is None else f"{deleted} files removed"
                lines.append(f"{label}: {summary}" + (
                    f"; {item.get('failed', 0)} skipped" if item.get("failed") else ""
                ))
        self._text_dialog("Action results", "\n".join(lines))

    def _confirm_apply(self, tweaks: list[str], apps: list[str], preview: dict) -> None:
        if not self._require_admin_for_change():
            return
        lines = []
        for item in preview["registry"]["results"]:
            lines.append(f"{item['id']}:")
            for value in item["values"]:
                if "exists" in value:
                    current, desired = registry_value_text(value)
                    lines.append(f"  {value['name'] or '(Default)'}: {current} -> {desired} [{value['status']}]")
                else:
                    lines.append(f"  {value['name'] or '(Default)'}: {value['status']} {value.get('error', '')}")
        for item in preview["appx"]["results"]:
            lines.append(f"{item['name']}: {item['status']} {item.get('error', '')}")
        if operation_has_failures(preview):
            self._text_dialog("Preflight failed", "\n".join(lines))
            return
        notice = ("All values in each selected tweak are included and backed up before writes."
                  if tweaks else
                  "AppX removal affects all users. Apps and their data are not backed up.")
        action_label = (
            f"Remove {len(apps)} app{'s' if len(apps) != 1 else ''}"
            if apps
            else f"Apply {len(tweaks)} registry tweak{'s' if len(tweaks) != 1 else ''}"
        )
        self._confirmation_action_label = action_label
        if not self._confirm_preview("\n".join(lines) + "\n\n" + notice):
            self.status.set("Changes cancelled.")
            return
        self._start_operation("Applying selected changes...",
                              lambda: self.service.apply(tweaks, expected=preview, appx_names=apps),
                              self._show_apply_result, done_on_close=True)

    def _confirm_preview(self, text: str) -> bool:
        return self._text_dialog(
            "Review selected changes",
            text,
            confirm=True,
            confirm_label=getattr(self, "_confirmation_action_label", "Apply"),
        )

    def _text_dialog(
        self, title: str, text: str, *, confirm: bool = False,
        confirm_label: str = "Apply",
    ) -> bool:
        dialog = tk.Frame(
            self.root,
            name="command_palette",
            background=THEME["outline"],
            padx=1,
            pady=1,
        )
        self._command_palette = dialog
        dialog.place(relx=0.5, rely=0.08, anchor="n", relwidth=0.72)
        panel = ttk.Frame(dialog, style="CommandPalette.TFrame", padding=(20, 18))
        panel.pack(fill="both", expand=True)
        panel.columnconfigure(0, weight=1)
        header = ttk.Frame(panel, style="CommandPalette.TFrame")
        header.grid(row=0, column=0, sticky="ew")
        header.columnconfigure(0, weight=1)
        ttk.Label(
            header,
            text=title,
            style="CommandPaletteTitle.TLabel",
        ).grid(row=0, column=0, sticky="w")
        ttk.Label(
            header,
            text="Esc cancel",
            style="CommandPaletteHint.TLabel",
        ).grid(row=0, column=1, sticky="e")
        preview = tk.Text(
            panel,
            wrap="word",
            width=78,
            height=16,
            borderwidth=0,
            highlightthickness=0,
            background=THEME["surface"],
            foreground=THEME["text"],
            insertbackground=THEME["text"],
        )
        preview.grid(row=1, column=0, sticky="nsew", padx=(0, 8), pady=(14, 12))
        scrollbar = MaterialScrollbar(
            panel, orient="vertical", command=preview.yview,
            grid_row=1, grid_column=1, sticky="ns",
        )
        scrollbar.grid_configure(pady=(14, 12))
        preview.configure(yscrollcommand=scrollbar.set)
        preview.insert("1.0", text)
        preview.configure(state="disabled")
        buttons = ttk.Frame(panel, style="CommandPalette.TFrame")
        buttons.grid(row=2, column=0, columnspan=2, sticky="e")
        accepted = {"value": False}

        def finish(accept: bool) -> None:
            accepted["value"] = accept
            dialog.grab_release()
            dialog.destroy()
            self._command_palette = None

        ttk.Button(buttons, text="Cancel" if confirm else "Close",
                   command=lambda: finish(False), style="Secondary.TButton").pack(side="right")
        if confirm:
            ttk.Button(
                buttons,
                text=confirm_label,
                command=lambda: finish(True),
                style="Primary.TButton",
            ).pack(side="right", padx=(0, 8))
        dialog.bind("<Escape>", lambda _event: finish(False))
        dialog.bind("<Return>", lambda _event: finish(confirm))
        self.root.update_idletasks()
        dialog.focus_set()
        dialog.grab_set()
        self.root.wait_window(dialog)
        return accepted["value"]

    def _show_apply_result(self, result: dict) -> None:
        lines = []
        for section in ("registry", "appx"):
            for item in result[section]["results"]:
                label = item.get("id", item.get("name", ""))
                lines.append(f"{label}: {item['status']}" + (f" - {item['error']}" if item.get("error") else ""))
                for value in item.get("values", []):
                    lines.append(f"  {value['name'] or '(Default)'}: {value['status']}" +
                                 (f" - {value['error']}" if value.get("error") else ""))
        if result["registry"]["backup_path"]:
            lines.append(f"Registry backup: {result['registry']['backup_path']}")
        failed = operation_has_failures(result)
        self._text_dialog("Changes partially failed" if failed else "Changes completed", "\n".join(lines))

    def _restore_selected(self) -> None:
        rows = self._selected_rows()
        if len(rows) != 1:
            if rows:
                messagebox.showerror("Select one backup", "Select one backup to restore.", parent=self.root)
            return
        backup = rows[0]
        if not backup["complete"]:
            messagebox.showerror("Incomplete backup", "This backup cannot be restored.", parent=self.root)
            return
        if not self._require_admin_for_change():
            return
        if not messagebox.askyesno(
            "Restore registry backup",
            f"Restore all registry values in:\n{backup['path']}\n\n"
            "This overwrites current values and does not create another backup. Continue?",
            parent=self.root,
        ):
            return
        def show_restored(result: dict) -> None:
            messagebox.showinfo("Restore complete", result["backup_path"], parent=self.root)

        self._start_operation("Restoring backup...", lambda: self.service.restore(Path(backup["path"])),
                              show_restored, done_on_close=True)

    def _export_selected_backup(self) -> None:
        rows = self._selected_rows()
        if len(rows) != 1:
            if rows:
                messagebox.showerror(
                    "Select one registry backup",
                    "Select one registry backup to export.",
                    parent=self.root,
                )
            return
        backup = rows[0]
        if not backup["complete"]:
            messagebox.showerror(
                "Incomplete registry backup",
                "Only complete registry backups can be exported.",
                parent=self.root,
            )
            return
        output = filedialog.asksaveasfilename(
            parent=self.root,
            title="Export registry backup",
            defaultextension=".zip",
            filetypes=[("Registry backup archive", "*.zip")],
            initialfile=f"{Path(backup['path']).name}.zip",
        )
        if not output:
            return

        def show_exported(result: dict) -> None:
            messagebox.showinfo(
                "Registry backup exported",
                result["output_path"],
                parent=self.root,
            )

        self._start_operation(
            "Exporting registry backup...",
            lambda: self.service.export_backup(Path(backup["path"]), Path(output)),
            show_exported,
        )

    def _import_backup(self) -> None:
        archive_path = filedialog.askopenfilename(
            parent=self.root,
            title="Import registry backup",
            filetypes=[("Registry backup archive", "*.zip")],
        )
        if not archive_path:
            return

        def show_imported(result: dict) -> None:
            messagebox.showinfo(
                "Registry backup imported",
                f"Imported {result['registry_values']} registry values.\n\n"
                "The backup was not restored. Open Registry backups to review it.",
                parent=self.root,
            )

        self._start_operation(
            "Importing registry backup...",
            lambda: self.service.import_backup(Path(archive_path)),
            show_imported,
        )

    def _setup_preferences(self) -> dict[str, bool]:
        preferences = {}
        for key, var in self.setup_preference_vars.items():
            preferences[key] = preference_from_answer(key, bool(var.get()))
        return preferences

    def _setup_preferences_changed(self) -> None:
        if not self._setup_loaded:
            return
        try:
            preferences = self._setup_preferences()
            count = sum(
                not _protected_tweak(tweak, preferences)
                and tweak.get("default_selected", True)
                for tweak in self._setup_tweaks
            )
            package_by_name = {package["name"].casefold(): package for package in self._setup_packages}
            for check in self.setup_appx_frame.winfo_children():
                if not isinstance(check, ttk.Checkbutton):
                    continue
                text = check.cget("text")
                name = text.rsplit(" (", 1)[0]
                package = package_by_name.get(name.casefold())
                if package is None:
                    continue
                protected = (any(source in ("system", "user") for source in package.get("protection_sources", []))
                             or _user_protected_app(name, preferences))
                if protected:
                    var = self.setup_appx_vars.get(name)
                    if var is not None:
                        var.set(False)
                    check.state(["disabled"])
                else:
                    check.state(["!disabled"])
            appx_count = sum(bool(var.get()) for var in self.setup_appx_vars.values())
            self.setup_review.set(
                f"Registry defaults selected: {count}\n"
                f"AppX removals selected: {appx_count}\n"
                "Saving choices does not apply changes."
            )
        except (OSError, ValueError, TypeError) as exc:
            self.error.set(f"Setup: {exc}")
            self.status.set("Preferences could not be evaluated.")

    def _clear_setup_appx(self) -> None:
        for var in self.setup_appx_vars.values():
            var.set(False)
        self._setup_preferences_changed()

    def _select_setup_recommended(self) -> None:
        preferences = self._setup_preferences()

        def select(data: dict) -> None:
            if self.page.get() != "Setup" or self._setup_preferences() != preferences:
                self.status.set("Preferences changed; review recommendations again.")
                return
            for package in data["packages"]:
                if package["classification"] == "recommended":
                    var = self.setup_appx_vars.get(package["name"])
                    if var is not None:
                        var.set(True)
            self._setup_preferences_changed()

        self._start_operation("Checking app recommendations...",
                              lambda: self.service.list_appx(preferences=preferences), select)

    def _load_setup(self) -> None:
        if self._worker is not None:
            self._setup_pending = True
            self.status.set("Waiting for the current operation to finish...")
            return
        self._setup_pending = False
        self._setup_loaded = False
        self.status.set("Loading setup choices...")
        self.setup_save.state(["disabled"])
        self.error.set("")
        self._error_page = None

        def read() -> None:
            try:
                previous = self.service.preferences()
                base = previous["preferences"] if previous is not None else dict(PREFERENCES)
                tweaks = self.service.list_tweaks(base)["tweaks"]
                appx_error = None
                try:
                    appx = self.service.list_appx(preferences=base)["packages"]
                except (OSError, ValueError) as exc:
                    appx = []
                    appx_error = str(exc)
                self._results.put(("Setup", {
                    "previous": previous,
                    "tweaks": tweaks,
                    "packages": appx,
                    "appx_error": appx_error,
                }, None))
            except (OSError, ValueError, TypeError) as exc:
                self._results.put(("Setup", None, str(exc)))

        self._worker_page = "Setup"
        self._worker = threading.Thread(target=read, daemon=True)
        self._worker.start()
        self.root.after(50, self._poll_results)

    def _display_setup(self, data: dict) -> None:
        previous = data["previous"]
        preferences = previous["preferences"] if previous is not None else dict(PREFERENCES)
        for key, var in self.setup_preference_vars.items():
            var.set(preference_to_answer(key, bool(preferences[key])))

        for widget in self.setup_appx_frame.winfo_children():
            widget.destroy()
        self.setup_appx_vars = {}
        packages = data["packages"]
        self._setup_packages = packages
        self._setup_tweaks = data["tweaks"]
        old_apps = previous["selected_appx_names"] if previous is not None else []
        seen = set()
        choices = []
        for package in packages:
            name = package["name"]
            casefold = name.casefold()
            if casefold not in seen:
                seen.add(casefold)
                choices.append(package)
        for name in old_apps:
            if name.casefold() not in seen:
                seen.add(name.casefold())
                choices.append({
                    "name": name,
                    "classification": "selected",
                    "protected_by": None,
                    "description": "Previously selected",
                })

        row = 0
        for package in choices:
            name = package["name"]
            protected = package["classification"] == "protected" or package["protected_by"] is not None
            var = tk.BooleanVar(self.root)
            var.set(name.casefold() in {item.casefold() for item in old_apps})
            if protected:
                var.set(False)
            self.setup_appx_vars[name] = var
            text = f"{name} ({package['classification']})"
            check = ttk.Checkbutton(self.setup_appx_frame, text=text, variable=var,
                                    command=self._setup_preferences_changed)
            check.grid(row=row, column=0, sticky="w", pady=2)
            if protected:
                check.state(["disabled"])
            row += 1
        if not choices:
            ttk.Label(self.setup_appx_frame, text="No installed apps to review.").grid(
                row=0, column=0, sticky="w"
            )
        self._setup_previous = previous
        self._setup_loaded = True
        count = sum(
            not tweak["protected_by"] and tweak.get("default_selected", True)
            for tweak in data["tweaks"]
        )
        appx_count = sum(bool(var.get()) for var in self.setup_appx_vars.values())
        self.setup_review.set(
            f"Registry defaults selected: {count}\n"
            f"AppX removals selected: {appx_count}\n"
            "Saving choices does not apply changes."
        )
        self.setup_save.state(["!disabled"])
        self.status.set("Setup choices ready.")
        if previous is not None:
            self.status.set("Previous choices loaded.")
        if data.get("appx_error"):
            self.error.set(f"App list unavailable: {data['appx_error']}. Previous selections are shown.")
        else:
            self.error.set("")

    @staticmethod
    def _merge_optional_setup_fields(previous: dict | None, profile: dict) -> dict:
        return {**(previous or {}), **profile}

    def _save_setup(self) -> None:
        if not self._setup_loaded:
            self.error.set("Setup: choices are not loaded yet.")
            return
        if not messagebox.askyesno(
            "Save setup choices",
            "Save these choices? No registry settings or apps will be changed.",
        ):
            self.status.set("Setup changes were not saved.")
            return
        if self._worker is not None:
            self.status.set("Waiting for the current operation to finish...")
            return
        self.status.set("Saving setup choices...")
        self.error.set("")
        self.setup_save.state(["disabled"])
        preferences = self._setup_preferences()
        selected_apps = [name for name, var in self.setup_appx_vars.items() if var.get()]
        previous = self._setup_previous

        def save() -> None:
            try:
                if self.service.preferences() != previous:
                    raise ValueError("Saved choices changed; reload setup before saving.")
                tweaks = self.service.list_tweaks(preferences)["tweaks"]
                selected_tweaks = [
                    item["id"] for item in tweaks
                    if not item["protected_by"] and item.get("default_selected", True)
                ]
                profile = self.service.profile(preferences, selected_tweaks, selected_apps)
                choices = self._merge_optional_setup_fields(previous, profile)
                saved = self.service.save_preferences(choices)
                self._results.put(("Setup", {"saved": saved}, None))
            except (OSError, ValueError, TypeError) as exc:
                self._results.put(("Setup", None, str(exc)))

        self._worker_page = "Setup"
        self._worker = threading.Thread(target=save, daemon=True)
        self._worker.start()
        self.root.after(50, self._poll_results)

    def refresh_page(self) -> None:
        page = self.page.get()
        if page == "Setup":
            self._load_setup()
            return
        if page not in TABLES:
            return
        if self._worker is not None:
            self.status.set("Waiting for the current read to finish...")
            return
        if self._error_page == page:
            self.error.set("")
            self._error_page = None
        self.table.delete(*self.table.get_children())
        self._row_data.clear()
        self.details.set("")
        self.status.set(f"Loading {page}...")
        self.refresh.state(["disabled"])

        def read() -> None:
            try:
                if page == "Registry":
                    data = self.service.query(all_registry=True)["registry"]
                elif page == "Apps":
                    data = self.service.query(all_appx=True, include_appx_manifest=True)["appx"]
                elif page == "Startup":
                    data = self.service.list_startup()
                elif page == "Cleanup":
                    data = self.service.list_cleanup()
                elif page == "Services":
                    data = self.service.list_services()
                elif page == "Registry backups":
                    data = self.service.list_backups()
                else:
                    data = self.service.list_audit()
            except (OSError, ValueError, TypeError) as exc:
                self._results.put((page, None, str(exc)))
            else:
                self._results.put((page, data, None))

        self._worker_page = page
        self._worker = threading.Thread(target=read, daemon=True)
        self._worker.start()
        self.root.after(50, self._poll_results)

    def _poll_results(self) -> None:
        if self._closing and self._worker is not None and self._worker.is_alive():
            self.root.after(50, self._poll_results)
            return
        try:
            page, data, error = self._results.get_nowait()
        except queue.Empty:
            if self._worker is not None and self._worker.is_alive():
                self.root.after(50, self._poll_results)
                return
            page, data, error = self._worker_page or self.page.get(), None, "Unexpected error. See the terminal for details."
        self._worker = None
        self._worker_page = None
        self.refresh.state(["!disabled"])
        if page == "Operation":
            done, self._operation_done = self._operation_done, None
            if self._closing and not self._operation_done_on_close:
                done = None
            self._operation_done_on_close = False
            if error is not None:
                self.status.set("Operation failed.")
                self.error.set(error)
                messagebox.showerror("Operation failed", error, parent=self.root)
            elif data is None:
                self.status.set("Operation failed.")
                self.error.set("No result was returned.")
                messagebox.showerror("Operation failed", "No result was returned.", parent=self.root)
            else:
                self.status.set("Operation complete.")
                if done is not None:
                    done(data)
            if self._closing:
                self.root.destroy()
                return
            if self._worker is None:
                if self.page.get() in TABLES:
                    self.refresh_page()
                elif self.page.get() == "Setup" and self._setup_pending:
                    self._setup_pending = False
                    self._load_setup()
            return
        if page == "Setup":
            self.setup_save.state(["!disabled"])
            if error is not None:
                self.status.set("Setup failed.")
                self.error.set(f"Setup: {error}")
                self._error_page = "Setup"
            elif data is None:
                self.status.set("Setup failed.")
                self.error.set("Setup: No data was returned.")
                self._error_page = "Setup"
            elif "saved" in data:
                self.status.set("Preferences saved. No registry settings or apps were changed.")
                self.error.set("")
                self._error_page = None
                self._setup_previous = data["saved"]
                self._setup_loaded = True
            elif self.page.get() == "Setup":
                self._display_setup(data)
                self._error_page = None
            if self._closing:
                if error is not None:
                    messagebox.showerror("Setup failed", error, parent=self.root)
                self.root.destroy()
                return
            if self._setup_pending:
                self._setup_pending = False
                if self.page.get() == "Setup":
                    self._load_setup()
            elif self.page.get() in TABLES:
                self.refresh_page()
            return
        if error is not None:
            self.status.set(f"{page} failed.")
            self.error.set(f"{page}: {error}")
            self._error_page = page
        elif data is None:
            self.status.set(f"{page} failed.")
            self.error.set(f"{page}: No data was returned.")
            self._error_page = page
        elif page == self.page.get():
            self._display_results(page, data)
        else:
            self.status.set(f"{page} read complete.")
        if self._closing:
            if error is not None:
                messagebox.showerror(f"{page} failed", error, parent=self.root)
            self.root.destroy()
            return
        if page != self.page.get() and self.page.get() in TABLES:
            self.refresh_page()
        elif self._setup_pending:
            self._setup_pending = False
            if self.page.get() == "Setup":
                self._load_setup()

    def _display_results(self, page: str, data: dict) -> None:
        rows = []
        if page == "Registry":
            for item in data["results"]:
                for value in item["values"]:
                    current, configured = (registry_value_text(value) if "exists" in value
                                           else ("(unavailable)", "(unavailable)"))
                    status = value["status"]
                    if "error" in value:
                        status += f": {value['error']}"
                    rows.append(((item.get("description") or item["id"],
                                  value["name"] or "(Default)", current, configured, status,
                                  "yes" if item["selected_for_apply"] else "no",
                                  ", ".join(item["protected_by"]) or "no"),
                                 {"tweak": item, "value": value},
                                 _status_tag(value["status"], protected=bool(item["protected_by"]))))
            summary = data["summary"]
            notice = (f" {summary['failed']} failed; {summary['disabled_tweaks_skipped']} "
                      "disabled tweaks skipped.")
        elif page == "Apps":
            selected = {item["name"].casefold(): item for item in data["results"]}
            installed = set()
            for item in data["packages"]:
                name = item["name"]
                installed.add(name.casefold())
                result = selected.get(name.casefold())
                status = result["status"] if result else "-"
                if result and "error" in result:
                    status += f": {result['error']}"
                rows.append(((name, item["version"], item["classification"],
                              "yes" if item["selected_for_removal"] else "no",
                              item["protected_by"] or "no", status), item,
                             _status_tag(result["status"] if result else "",
                                         protected=item["classification"] == "protected")))
            for item in data["results"]:
                if item["name"].casefold() not in installed:
                    status = item["status"]
                    if "error" in item:
                        status += f": {item['error']}"
                    rows.append(((item["name"], "-", "-", "yes", "-", status),
                                 {"is_result_only": True, **item},
                                 _status_tag(item["status"])))
            notice = " Choose Keep, Mark for removal, or Always keep for each installed app."
        elif page == "Services":
            for item in data["items"]:
                state = item["state"]
                if item["delayed_auto"]:
                    state += " · delayed auto"
                description = item["description"] or "No local service description was reported."
                compatibility = item.get("compatibility", {})
                if compatibility.get("state") == "not_applicable":
                    description += (
                        f" Protected by {', '.join(compatibility.get('conflicts', []))}."
                    )
                rows.append((
                    (
                        item["display_name"] or item["name"],
                        description,
                        item["start_mode"],
                        state,
                        ", ".join(item["dependencies"]) or "None reported",
                    ),
                    {"kind": "service", **item},
                    "good" if item["state"].casefold() == "running" else "",
                ))
            notice = (
                f" {data['summary'].get('services', len(data['items']))} services inspected; "
                "service changes are not available in this area."
            )
        elif page == "Startup":
            for item in data["items"]:
                state = "Enabled" if item["enabled"] else "Disabled"
                if item.get("target_exists") is False:
                    state += " · broken reference"
                action = "Disable startup" if item["enabled"] else "Enable startup"
                rows.append((
                    (item["name"], item["source"], state, action, item["provider"]),
                    {"kind": "startup", **item},
                    "attention" if item.get("target_exists") is False else "",
                ))
            notice = (
                f" {data['summary']['broken_references']} broken startup references "
                "are review-only."
            )
        elif page == "Cleanup":
            self._build_cleanup_cards(data)
            known_size = data["summary"]["known_size_bytes"]
            self.status.set(
                f"Loaded {len(data['items'])} cleanup categories. "
                f"{self._format_bytes(known_size)} of known data can be reviewed."
            )
            return
        elif page == "Audit log":
            rows = [(
                (
                    item["timestamp"],
                    item["operation"],
                    item["result"],
                    json.dumps(item["changes"], ensure_ascii=False, sort_keys=True),
                ),
                item,
                "failed" if item["result"] == "failed" else "good",
            ) for item in data["entries"]]
            notice = " Newest entries appear first."
        else:
            rows = [(
                (
                    item["created_at"],
                    item["source"],
                    str(item["value_count"]) if item["value_count"] is not None else "-",
                    "yes" if item["complete"] else "no",
                    item["path"],
                ),
                item,
                _status_tag("complete" if item["complete"] else "incomplete"),
            ) for item in data["backups"]]
            notice = (
                f" Stored in {data['location']}. "
                f"The newest {data['retention_limit']} complete registry backups are retained."
            )
        for values, data, tag in rows:
            row = self.table.insert("", "end", values=values, tags=(tag,) if tag else ())
            self._row_data[row] = data
        if page == "Apps":
            self._build_app_cards()
        self.status.set(f"Loaded {len(rows)} rows.{notice}")

def main() -> None:
    _enable_windows_dpi_awareness()
    root = tk.Tk()
    _configure_tk_scaling(root)
    root.withdraw()
    try:
        require_admin()
    except OSError as exc:
        try:
            relaunch_gui_as_admin()
        except OSError as relaunch_error:
            messagebox.showerror(
                "Administrator privileges required",
                f"{exc}\n\nThe elevated launch could not be started: {relaunch_error}",
                parent=root,
            )
        root.destroy()
        return
    root.deiconify()
    WindowsTweaksApp(root, check_updates=True)
    root.mainloop()


if __name__ == "__main__":
    main()
