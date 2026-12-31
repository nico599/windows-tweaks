import pytest

tk = pytest.importorskip("tkinter")
from tkinter import ttk

from windows_tweaks.gui import WindowsTweaksApp


@pytest.fixture
def app():
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"Tk display unavailable: {exc}")
    root.withdraw()
    closed = []
    root.bind("<Destroy>", lambda event: closed.append(True) if event.widget is root else None)
    application = WindowsTweaksApp(root)
    yield application
    if not closed:
        root.destroy()


def test_sidebar_navigation_shows_placeholders_without_system_changes(app):
    assert app.page.get() == "Overview"
    assert "cannot inspect or modify" in app.message.cget("text")
    buttons = {
        child.cget("text"): child
        for child in app.navigation.winfo_children()
        if isinstance(child, ttk.Radiobutton)
    }
    for name in ("Setup", "Registry", "Apps", "Backups", "Batch processing"):
        buttons[name].invoke()
        assert app.page.get() == name
        assert app.title.cget("text") == name
        assert app.section.cget("text") == "Not available yet"
    buttons["Overview"].invoke()
    assert app.section.cget("text") == "Welcome"


def test_menu_navigation_and_exit(app):
    view = app.root.nametowidget(app.menu.entrycget("View", "menu"))
    view.invoke("Registry")
    assert app.page.get() == "Registry"
    help_menu = app.root.nametowidget(app.menu.entrycget("Help", "menu"))
    help_menu.invoke("About")
    assert app.page.get() == "About"
    assert "Python and Tkinter" in app.message.cget("text")
    file_menu = app.root.nametowidget(app.menu.entrycget("File", "menu"))
    closed = []
    app.root.bind("<Destroy>", lambda event: closed.append(True) if event.widget is app.root else None, add="+")
    file_menu.invoke("Exit")
    assert closed == [True]
