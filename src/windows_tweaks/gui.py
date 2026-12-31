"""Navigation-only desktop preview for Windows Tweaks."""

from __future__ import annotations

import tkinter as tk
from tkinter import font, ttk


PAGES = {
    "Overview": "A desktop home for Windows Tweaks.",
    "Setup": "Manage first-run choices and preferences.",
    "Registry": "Review registry tweaks and their configured values.",
    "Apps": "Review installed AppX packages and selections.",
    "Backups": "Inspect and restore registry backups.",
    "Batch processing": "A future workspace for bulk and batch workflows.",
    "About": "About this desktop application.",
}


class WindowsTweaksApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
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
        ttk.Label(self.navigation, text="No system changes are made.").pack(anchor="w")

        content = ttk.Frame(root, padding=24)
        content.grid(row=0, column=1, sticky="nsew")
        content.columnconfigure(0, weight=1)
        self.title = ttk.Label(content, font=self.heading_font)
        self.title.grid(row=0, column=0, sticky="w")
        self.description = ttk.Label(content)
        self.description.grid(row=1, column=0, sticky="w", pady=(4, 24))
        ttk.Separator(content).grid(row=2, column=0, sticky="ew")
        self.section = ttk.Label(content, font=self.section_font)
        self.section.grid(row=3, column=0, sticky="w", pady=(20, 8))
        self.message = ttk.Label(content, justify="left")
        self.message.grid(row=4, column=0, sticky="nw")
        content.bind("<Configure>", self._resize_content)
        self.show_page("Overview")

    def _resize_content(self, event: tk.Event) -> None:
        wraplength = max(event.width - 48, 100)
        self.description.configure(wraplength=wraplength)
        self.message.configure(wraplength=wraplength)

    def show_page(self, name: str) -> None:
        description = PAGES[name]
        self.page.set(name)
        self.title.configure(text=name)
        self.description.configure(text=description)
        if name == "Overview":
            section = "Welcome"
            message = (
                "Use the navigation to explore the planned workspaces.\n\n"
                "This preview is not connected to the Windows Tweaks service and "
                "cannot inspect or modify your system."
            )
        elif name == "About":
            section = "Desktop preview"
            message = (
                "Built with Python and Tkinter.\n"
                "The existing CLI remains the supported way to use Windows Tweaks."
            )
        else:
            section = "Not available yet"
            message = "This workspace is a placeholder. Its workflow and service integration are not implemented."
        self.section.configure(text=section)
        self.message.configure(text=message)


def main() -> None:
    root = tk.Tk()
    WindowsTweaksApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
