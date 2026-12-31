"""Desktop interface for Windows Tweaks."""

from __future__ import annotations

import queue
import json
import threading
import tkinter as tk
from pathlib import Path
from tkinter import font, messagebox, simpledialog, ttk
from typing import Callable

from .formatting import registry_value_text
from .service import PREFERENCE_QUESTIONS, PREFERENCES, TweaksService, _protected_tweak, _user_protected_app
from .windows import require_admin


PAGES = {
    "Overview": "A desktop home for Windows Tweaks.",
    "Setup": "Manage first-run choices and preferences.",
    "Registry": "Review registry tweaks and their configured values.",
    "Apps": "Review installed AppX packages and selections.",
    "Backups": "Inspect registry backups.",
    "Batch processing": "A future workspace for bulk and batch workflows.",
    "About": "About this desktop application.",
}

TABLES = {
    "Registry": ("Tweak / key", "Value", "Current", "Configured", "Status", "Selected", "Protected"),
    "Apps": ("App", "Version", "Category", "Selected", "Protected", "Status"),
    "Backups": ("Path", "Complete"),
}
TABLE_WIDTHS = {
    "Tweak / key": 210, "Path": 340, "App": 220, "Value": 120, "Current": 130,
    "Configured": 130, "Status": 120, "Selected": 70, "Protected": 100,
    "Version": 90, "Category": 100, "Complete": 90,
}

STATUS_COLORS = {
    "failed": ("#a31621", "#ff8a80"),
    "protected": ("#174ea6", "#8ab4f8"),
    "attention": ("#805000", "#ffc65c"),
    "good": ("#176335", "#81c995"),
}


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
    def __init__(self, root: tk.Tk, service: TweaksService | None = None) -> None:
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
        root.title("Windows Tweaks")
        root.geometry("1000x660")
        root.minsize(720, 480)
        root.columnconfigure(1, weight=1)
        root.rowconfigure(0, weight=1)

        self.page = tk.StringVar(root, value="Overview")
        self.heading_font = font.nametofont("TkDefaultFont").copy()
        self.heading_font.configure(size=16, weight="bold")
        self.section_font = font.nametofont("TkDefaultFont").copy()
        self.section_font.configure(size=12, weight="bold")

        self.menu = tk.Menu(root)
        file_menu = tk.Menu(self.menu, tearoff=False)
        file_menu.add_command(label="Exit", command=self._request_close)
        root.protocol("WM_DELETE_WINDOW", self._request_close)
        self.menu.add_cascade(label="File", menu=file_menu)
        view_menu = tk.Menu(self.menu, tearoff=False)
        for name in PAGES:
            if name != "About":
                view_menu.add_command(label=name, command=lambda name=name: self.show_page(name))
        self.menu.add_cascade(label="View", menu=view_menu)
        help_menu = tk.Menu(self.menu, tearoff=False)
        help_menu.add_command(label="About", command=lambda: self.show_page("About"))
        self.menu.add_cascade(label="Help", menu=help_menu)
        root.configure(menu=self.menu)

        self.navigation = ttk.Frame(root, padding=16)
        self.navigation.grid(row=0, column=0, sticky="ns")
        ttk.Label(self.navigation, text="Windows Tweaks", font=self.section_font).pack(anchor="w")
        ttk.Label(self.navigation, text="DESKTOP PREVIEW").pack(anchor="w", pady=(2, 20))
        ttk.Label(self.navigation, text="WORKSPACES").pack(anchor="w", pady=(0, 6))
        for name in PAGES:
            ttk.Radiobutton(
                self.navigation, text=name, value=name, variable=self.page,
                command=lambda name=name: self.show_page(name),
            ).pack(anchor="w", pady=3)
        ttk.Separator(self.navigation).pack(fill="x", pady=12)
        ttk.Label(self.navigation, text="Desktop preview", font=self.section_font).pack(anchor="w")
        ttk.Label(self.navigation, text="Changes require confirmation.").pack(anchor="w")
        self.status = tk.StringVar(root)
        ttk.Label(self.navigation, textvariable=self.status, wraplength=205, justify="left").pack(
            anchor="w", pady=(12, 0)
        )
        self.error = tk.StringVar(root)
        self.error_label = ttk.Label(self.navigation, textvariable=self.error, wraplength=205, justify="left")
        self.error_label.pack(anchor="w")

        content = ttk.Frame(root, padding=24)
        content.grid(row=0, column=1, sticky="nsew")
        content.columnconfigure(0, weight=1)
        content.rowconfigure(5, weight=1)
        self.title = ttk.Label(content, font=self.heading_font)
        self.title.grid(row=0, column=0, sticky="w")
        self.description = ttk.Label(content)
        self.description.grid(row=1, column=0, sticky="w", pady=(4, 24))
        ttk.Separator(content).grid(row=2, column=0, sticky="ew")
        self.section = ttk.Label(content, font=self.section_font)
        self.section.grid(row=3, column=0, sticky="w", pady=(20, 8))
        self.message = ttk.Label(content, justify="left")
        self.message.grid(row=4, column=0, sticky="nw")
        self.results = ttk.Frame(content)
        self.results.grid(row=5, column=0, sticky="nsew", pady=(12, 0))
        self.results.columnconfigure(0, weight=1)
        self.results.rowconfigure(1, weight=1)
        self.table_actions = ttk.Frame(self.results)
        self.table_actions.grid(row=0, column=0, sticky="w", pady=(0, 8))
        self.refresh = ttk.Button(self.table_actions, text="Refresh", command=self.refresh_page)
        self.refresh.pack(side="left")
        self.actions_button = ttk.Menubutton(self.table_actions, text="Actions")
        self.actions_button.pack(side="left", padx=(8, 0))
        self.actions_menu = tk.Menu(self.actions_button, tearoff=False)
        self.actions_button.configure(menu=self.actions_menu)
        self.context_menu = tk.Menu(root, tearoff=False)
        self.table = ttk.Treeview(self.results, show="headings")
        self.table.grid(row=1, column=0, sticky="nsew")
        self.vertical = ttk.Scrollbar(self.results, orient="vertical", command=self.table.yview)
        self.vertical.grid(row=1, column=1, sticky="ns")
        self.horizontal = ttk.Scrollbar(self.results, orient="horizontal", command=self.table.xview)
        self.horizontal.grid(row=2, column=0, sticky="ew")
        self.table.configure(yscrollcommand=self.vertical.set, xscrollcommand=self.horizontal.set)
        self.details = tk.StringVar(root)
        self.details_label = ttk.Label(self.results, textvariable=self.details, justify="left")
        self.details_label.grid(row=3, column=0, sticky="w", pady=(8, 0))
        self.table.bind("<<TreeviewSelect>>", self._show_details)
        self.table.bind("<Button-3>", self._show_context_menu)
        self.table.bind("<Control-a>", self._select_all_rows)
        self.setup = ttk.Frame(self.results)
        self.setup.grid(row=1, column=0, sticky="nsew")
        self.setup.columnconfigure(0, weight=1)
        self.setup.rowconfigure(0, weight=1)
        setup_canvas = tk.Canvas(self.setup, highlightthickness=0)
        setup_canvas.grid(row=0, column=0, sticky="nsew")
        setup_scroll = ttk.Scrollbar(self.setup, orient="vertical", command=setup_canvas.yview)
        setup_scroll.grid(row=0, column=1, sticky="ns")
        setup_horizontal = ttk.Scrollbar(self.setup, orient="horizontal", command=setup_canvas.xview)
        setup_horizontal.grid(row=1, column=0, sticky="ew")
        setup_canvas.configure(yscrollcommand=setup_scroll.set, xscrollcommand=setup_horizontal.set)
        setup_body = ttk.Frame(setup_canvas)
        setup_window = setup_canvas.create_window(0, 0, window=setup_body, anchor="nw")
        def resize_setup(_event: tk.Event) -> None:
            setup_canvas.itemconfigure(setup_window, width=max(setup_canvas.winfo_width(), setup_body.winfo_reqwidth()))
            setup_canvas.configure(scrollregion=setup_canvas.bbox("all"))
        setup_body.bind("<Configure>", resize_setup)
        setup_canvas.bind("<Configure>", resize_setup)
        setup_body.columnconfigure(0, weight=1)
        self.setup.grid_remove()
        setup_left = ttk.Frame(setup_body)
        setup_left.grid(row=0, column=0, sticky="nsew")
        setup_right = ttk.Frame(setup_body)
        setup_right.grid(row=1, column=0, sticky="nsew", pady=(16, 0))
        ttk.Label(setup_left, text="Preferences", font=self.section_font).grid(
            row=0, column=0, sticky="w", pady=(0, 8)
        )
        self.setup_preference_vars = {}
        preference_row = 1
        for key, question in PREFERENCE_QUESTIONS.items():
            var = tk.BooleanVar(root)
            self.setup_preference_vars[key] = var
            label = question
            if key == "use_windows_update":
                label = "Automatic updates with notification before installation"
            check = ttk.Checkbutton(setup_left, text=label, variable=var,
                                    command=self._setup_preferences_changed)
            check.grid(row=preference_row, column=0, sticky="w", pady=3)
            preference_row += 1
        ttk.Label(setup_right, text="AppX removal selections", font=self.section_font).grid(
            row=0, column=0, sticky="w", pady=(0, 8)
        )
        appx_buttons = ttk.Frame(setup_right)
        appx_buttons.grid(row=1, column=0, sticky="ew", pady=(0, 6))
        ttk.Button(appx_buttons, text="Clear app selections",
                   command=self._clear_setup_appx).pack(side="left")
        ttk.Button(appx_buttons, text="Select recommended",
                   command=self._select_setup_recommended).pack(side="left", padx=(8, 0))
        self.setup_appx_frame = ttk.Frame(setup_right)
        self.setup_appx_frame.grid(row=2, column=0, sticky="nsew")
        self.setup_appx_vars = {}
        setup_actions = ttk.Frame(self.setup)
        setup_actions.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        self.setup_review = tk.StringVar(root)
        ttk.Label(setup_actions, textvariable=self.setup_review, justify="left").pack(
            anchor="w", pady=(0, 8)
        )
        self.setup_save = ttk.Button(setup_actions, text="Save choices",
                                     command=self._save_setup)
        self.setup_save.pack(side="left")
        ttk.Button(setup_actions, text="Reload", command=self._load_setup).pack(
            side="left", padx=(8, 0)
        )
        content.bind("<Configure>", self._resize_content)
        root.bind("<<ThemeChanged>>", self._configure_colors, add="+")
        self._configure_colors()
        self.show_page("Overview")

    def _configure_colors(self, _event: tk.Event | None = None) -> None:
        if _event is not None and _event.widget is not self.root:
            return
        style = ttk.Style(self.root)
        fallback = self.root.cget("background")
        table_background = style.lookup("Treeview", "background") or fallback
        label_background = style.lookup("TLabel", "background") or fallback
        for tag, colors in STATUS_COLORS.items():
            self.table.tag_configure(tag, foreground=_readable_color(self.root, table_background, colors))
        self.error_label.configure(foreground=_readable_color(self.root, label_background, STATUS_COLORS["failed"]))

    def _resize_content(self, event: tk.Event) -> None:
        wraplength = max(event.width - 48, 100)
        self.description.configure(wraplength=wraplength)
        self.message.configure(wraplength=wraplength)
        self.details_label.configure(wraplength=wraplength)

    def _request_close(self) -> None:
        if self._worker is None:
            self.root.destroy()
            return
        self._closing = True
        self.status.set("Finishing the current operation before closing...")

    def show_page(self, name: str) -> None:
        if self._closing:
            return
        description = PAGES[name]
        self.page.set(name)
        self.title.configure(text=name)
        self.description.configure(text=description)
        if name == "Overview":
            section = "Welcome"
            message = (
                "Review registry tweaks, apps and backups.\n\n"
                "Setup and decisions save choices; applying changes requires confirmation."
            )
        elif name == "About":
            section = "Desktop preview"
            message = (
                "Built with Python and Tkinter.\n"
                "The existing CLI remains the supported way to use Windows Tweaks."
            )
        elif name in TABLES:
            section = "Inspect and manage"
            message = "Select rows and use right-click for actions. Refresh reloads this view."
        elif name == "Setup":
            section = "First-run choices"
            message = (
                "Choose features to protect and optionally select AppX removals.\n"
                "Saving selects all unprotected registry defaults, replacing prior selections.\n"
                "Saving stores choices only; no registry settings or apps will change."
            )
        else:
            section = "Not available yet"
            message = "This workspace is a placeholder. Its workflow is not implemented."
        self.section.configure(text=section)
        self.message.configure(text=message)
        if name in TABLES:
            self.results.grid()
            self.setup.grid_remove()
            self.table.grid()
            self.vertical.grid()
            self.horizontal.grid()
            self.details_label.grid()
            self.table_actions.grid()
            self._configure_table(name)
            self.refresh_page()
        elif name == "Setup":
            self.results.grid()
            self.table.grid_remove()
            self.vertical.grid_remove()
            self.horizontal.grid_remove()
            self.details_label.grid_remove()
            self.table_actions.grid_remove()
            self.setup.grid()
            self._load_setup()
        else:
            self.results.grid_remove()

    def _configure_table(self, page: str) -> None:
        self.table.delete(*self.table.get_children())
        self._row_data.clear()
        self.details.set("")
        self.table.configure(columns=TABLES[page])
        for column in TABLES[page]:
            self.table.heading(column, text=column)
            self.table.column(column, width=TABLE_WIDTHS[column], minwidth=60, stretch=False)
        self._configure_actions(page)

    def _configure_actions(self, page: str) -> None:
        for menu in (self.actions_menu, self.context_menu):
            menu.delete(0, "end")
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
                    ("Select for removal", lambda: self._appx_decision("select")),
                    ("Deselect for removal", lambda: self._appx_decision("deselect")),
                    ("Add to protected", lambda: self._appx_decision("protect")),
                    ("Remove personal protection", lambda: self._appx_decision("unprotect")),
                    ("Add to safe-to-remove", lambda: self._appx_decision("recommend")),
                    ("Remove personal safe-to-remove", lambda: self._appx_decision("unrecommend")),
                    ("Preview and remove selected rows...", self._preview_selected),
                )
            else:
                entries = (("Restore selected backup...", self._restore_selected),)
            for label, command in entries:
                menu.add_command(label=label, command=command)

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
        if not selected or columns is None:
            self.details.set("")
            return
        values = self.table.item(selected[0], "values")
        details = "\n".join(f"{column}: {value}" for column, value in zip(columns, values))
        row = self._row_data.get(selected[0], {})
        if self.page.get() == "Registry":
            tweak, value = row.get("tweak", {}), row.get("value", {})
            for label, text in (("Description", tweak.get("description")), ("Note", tweak.get("note")),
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
        rows = self._selected_rows()
        if not rows:
            return
        page = self.page.get()
        tweaks = list(dict.fromkeys(row["tweak"]["id"] for row in rows)) if page == "Registry" else []
        apps = list(dict.fromkeys(row["name"] for row in rows)) if page == "Apps" else []
        self._start_operation("Checking selected changes...",
                              lambda: self.service.query(tweaks, appx_names=apps),
                              lambda preview: self._confirm_apply(tweaks, apps, preview))

    def _confirm_apply(self, tweaks: list[str], apps: list[str], preview: dict) -> None:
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
        if any(item["status"] == "failed" for section in preview.values() for item in section["results"]):
            self._text_dialog("Preflight failed", "\n".join(lines))
            return
        notice = ("All values in each selected tweak are included and backed up before writes."
                  if tweaks else
                  "AppX removal affects all users. Apps and their data are not backed up.")
        if not self._confirm_preview("\n".join(lines) + "\n\n" + notice):
            self.status.set("Changes cancelled.")
            return
        try:
            require_admin()
        except OSError as exc:
            messagebox.showerror("Administrator required", str(exc), parent=self.root)
            return
        self._start_operation("Applying selected changes...",
                              lambda: self.service.apply(tweaks, expected=preview, appx_names=apps),
                              self._show_apply_result, done_on_close=True)

    def _confirm_preview(self, text: str) -> bool:
        return self._text_dialog("Review selected changes", text, confirm=True)

    def _text_dialog(self, title: str, text: str, *, confirm: bool = False) -> bool:
        dialog = tk.Toplevel(self.root)
        dialog.title(title)
        dialog.transient(self.root)
        dialog.columnconfigure(0, weight=1)
        dialog.rowconfigure(0, weight=1)
        preview = tk.Text(dialog, wrap="word", width=90, height=20)
        preview.grid(row=0, column=0, sticky="nsew", padx=(12, 0), pady=12)
        scrollbar = ttk.Scrollbar(dialog, orient="vertical", command=preview.yview)
        scrollbar.grid(row=0, column=1, sticky="ns", padx=(0, 12), pady=12)
        preview.configure(yscrollcommand=scrollbar.set)
        preview.insert("1.0", text)
        preview.configure(state="disabled")
        buttons = ttk.Frame(dialog)
        buttons.grid(row=1, column=0, columnspan=2, sticky="e", padx=12, pady=(0, 12))
        confirmed = tk.BooleanVar(dialog, value=False)

        def finish(accept: bool) -> None:
            confirmed.set(accept)
            dialog.destroy()

        ttk.Button(buttons, text="Cancel" if confirm else "Close",
                   command=lambda: finish(False)).pack(side="right")
        if confirm:
            ttk.Button(buttons, text="Apply", command=lambda: finish(True)).pack(side="right", padx=(0, 8))
        dialog.protocol("WM_DELETE_WINDOW", lambda: finish(False))
        dialog.grab_set()
        self.root.wait_window(dialog)
        return bool(confirmed.get())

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
        failed = any(item["status"] == "failed" for section in ("registry", "appx")
                     for item in result[section]["results"])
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
        if not messagebox.askyesno(
            "Restore registry backup",
            f"Restore all registry values in:\n{backup['path']}\n\n"
            "This overwrites current values and does not create another backup. Continue?",
            parent=self.root,
        ):
            return
        try:
            require_admin()
        except OSError as exc:
            messagebox.showerror("Administrator required", str(exc), parent=self.root)
            return

        def show_restored(result: dict) -> None:
            messagebox.showinfo("Restore complete", result["backup_path"], parent=self.root)

        self._start_operation("Restoring backup...", lambda: self.service.restore(Path(backup["path"])),
                              show_restored, done_on_close=True)

    def _setup_preferences(self) -> dict[str, bool]:
        preferences = {}
        for key, var in self.setup_preference_vars.items():
            preferences[key] = not bool(var.get()) if key == "use_windows_update" else bool(var.get())
        return preferences

    def _setup_preferences_changed(self) -> None:
        if not self._setup_loaded:
            return
        try:
            preferences = self._setup_preferences()
            count = sum(not _protected_tweak(tweak, preferences) for tweak in self._setup_tweaks)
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
            if key == "use_windows_update":
                var.set(not bool(preferences[key]))
            else:
                var.set(bool(preferences[key]))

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
        count = sum(not tweak["protected_by"] for tweak in data["tweaks"])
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
                selected_tweaks = [item["id"] for item in tweaks if not item["protected_by"]]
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
                    data = self.service.query(all_appx=True, include_appx_manifest=False)["appx"]
                else:
                    data = self.service.list_backups()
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
                    rows.append(((f"{item['id']} | {item['hive']}\\{item['subkey']}",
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
                    rows.append(((item["name"], "-", "-", "yes", "-", status), item,
                                 _status_tag(item["status"])))
            notice = " App manifests were not checked."
        else:
            rows = [((item["path"], "yes" if item["complete"] else "no"), item,
                     _status_tag("complete" if item["complete"] else "incomplete"))
                    for item in data["backups"]]
            notice = ""
        for values, data, tag in rows:
            row = self.table.insert("", "end", values=values, tags=(tag,) if tag else ())
            self._row_data[row] = data
        self.status.set(f"Loaded {len(rows)} rows.{notice}")

def main() -> None:
    root = tk.Tk()
    WindowsTweaksApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
