"""Read-only desktop preview for Windows Tweaks."""

from __future__ import annotations

import queue
import threading
import tkinter as tk
from tkinter import font, ttk

from .formatting import registry_value_text
from .service import TweaksService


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


class WindowsTweaksApp:
    def __init__(self, root: tk.Tk, service: TweaksService | None = None) -> None:
        self.root = root
        self.service = service if service is not None else TweaksService()
        self._results: queue.Queue[tuple[str, dict | None, str | None]] = queue.Queue()
        self._worker: threading.Thread | None = None
        self._worker_page: str | None = None
        self._error_page: str | None = None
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
        file_menu.add_command(label="Exit", command=root.destroy)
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
        ttk.Label(self.navigation, text="Preview only", font=self.section_font).pack(anchor="w")
        ttk.Label(self.navigation, text="Read-only; no system changes.").pack(anchor="w")
        self.status = tk.StringVar(root)
        ttk.Label(self.navigation, textvariable=self.status, wraplength=205, justify="left").pack(
            anchor="w", pady=(12, 0)
        )
        self.error = tk.StringVar(root)
        ttk.Label(self.navigation, textvariable=self.error, wraplength=205, justify="left").pack(anchor="w")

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
        self.refresh = ttk.Button(self.results, text="Refresh", command=self.refresh_page)
        self.refresh.grid(row=0, column=0, sticky="w", pady=(0, 8))
        self.table = ttk.Treeview(self.results, show="headings")
        self.table.grid(row=1, column=0, sticky="nsew")
        vertical = ttk.Scrollbar(self.results, orient="vertical", command=self.table.yview)
        vertical.grid(row=1, column=1, sticky="ns")
        horizontal = ttk.Scrollbar(self.results, orient="horizontal", command=self.table.xview)
        horizontal.grid(row=2, column=0, sticky="ew")
        self.table.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        self.details = tk.StringVar(root)
        self.details_label = ttk.Label(self.results, textvariable=self.details, justify="left")
        self.details_label.grid(row=3, column=0, sticky="w", pady=(8, 0))
        self.table.bind("<<TreeviewSelect>>", self._show_details)
        content.bind("<Configure>", self._resize_content)
        self.show_page("Overview")

    def _resize_content(self, event: tk.Event) -> None:
        wraplength = max(event.width - 48, 100)
        self.description.configure(wraplength=wraplength)
        self.message.configure(wraplength=wraplength)
        self.details_label.configure(wraplength=wraplength)

    def show_page(self, name: str) -> None:
        description = PAGES[name]
        self.page.set(name)
        self.title.configure(text=name)
        self.description.configure(text=description)
        if name == "Overview":
            section = "Welcome"
            message = (
                "Registry, Apps and Backups provide read-only views.\n\n"
                "Setup and system changes are not yet available in the GUI; use the CLI."
            )
        elif name == "About":
            section = "Desktop preview"
            message = (
                "Built with Python and Tkinter.\n"
                "The existing CLI remains the supported way to use Windows Tweaks."
            )
        elif name in TABLES:
            section = "Read-only inspection"
            message = "No changes are made. Use Refresh to reload this view."
        else:
            section = "Not available yet"
            message = ("Run 'wintweaks setup' in a terminal to configure preferences."
                       if name == "Setup" else
                       "This workspace is a placeholder. Its workflow is not implemented.")
        self.section.configure(text=section)
        self.message.configure(text=message)
        if name in TABLES:
            self.results.grid()
            self._configure_table(name)
            self.refresh_page()
        else:
            self.results.grid_remove()

    def _configure_table(self, page: str) -> None:
        self.table.delete(*self.table.get_children())
        self.details.set("")
        self.table.configure(columns=TABLES[page])
        for column in TABLES[page]:
            self.table.heading(column, text=column)
            self.table.column(column, width=TABLE_WIDTHS[column], minwidth=60, stretch=False)

    def _show_details(self, _event: tk.Event) -> None:
        selected = self.table.selection()
        columns = TABLES.get(self.page.get())
        if not selected or columns is None:
            self.details.set("")
            return
        values = self.table.item(selected[0], "values")
        self.details.set("\n".join(f"{column}: {value}" for column, value in zip(columns, values)))

    def refresh_page(self) -> None:
        page = self.page.get()
        if page not in TABLES:
            return
        if self._worker is not None:
            self.status.set("Waiting for the current read to finish...")
            return
        if self._error_page == page:
            self.error.set("")
            self._error_page = None
        self.table.delete(*self.table.get_children())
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
        if page != self.page.get() and self.page.get() in TABLES:
            self.refresh_page()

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
                    rows.append((f"{item['id']} | {item['hive']}\\{item['subkey']}",
                                 value["name"] or "(Default)", current, configured, status,
                                 "yes" if item["selected_for_apply"] else "no",
                                 ", ".join(item["protected_by"]) or "no"))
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
                rows.append((name, item["version"], item["classification"],
                             "yes" if item["selected_for_removal"] else "no",
                             item["protected_by"] or "no", status))
            for item in data["results"]:
                if item["name"].casefold() not in installed:
                    rows.append((item["name"], "-", "-", "yes", "-", item["status"]))
            notice = " App manifests were not checked."
        else:
            rows = [(item["path"], "yes" if item["complete"] else "no") for item in data["backups"]]
            notice = ""
        for row in rows:
            self.table.insert("", "end", values=row)
        self.status.set(f"Loaded {len(rows)} rows.{notice}")

def main() -> None:
    root = tk.Tk()
    WindowsTweaksApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
