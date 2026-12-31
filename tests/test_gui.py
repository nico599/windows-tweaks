import threading
import time

import pytest

tk = pytest.importorskip("tkinter")
from tkinter import ttk

from windows_tweaks.gui import WindowsTweaksApp
from windows_tweaks.service import TweaksService


class FakeAppx:
    def list(self):
        return [{"name": "Contoso.App", "version": "1.0"}]


@pytest.fixture
def app(config, registry, tmp_path):
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"Tk display unavailable: {exc}")
    root.withdraw()
    closed = []
    root.bind("<Destroy>", lambda event: closed.append(True) if event.widget is root else None)
    service = TweaksService(config, tmp_path / "state", registry=registry, appx=FakeAppx())
    service.save_preferences(service.profile(selected_tweak_ids=["test"], selected_appx_names=["Contoso.App"]))
    application = WindowsTweaksApp(root, service)
    yield application
    if not closed:
        root.destroy()


def wait_for_read(app):
    deadline = time.monotonic() + 3
    while app._worker is not None and time.monotonic() < deadline:
        app.root.update()
        time.sleep(0.01)
    assert app._worker is None, "GUI read did not finish"
    app.root.update()


def test_sidebar_navigation_shows_placeholders_without_system_changes(app):
    assert app.page.get() == "Overview"
    assert "read-only" in app.message.cget("text")
    buttons = {
        child.cget("text"): child
        for child in app.navigation.winfo_children()
        if isinstance(child, ttk.Radiobutton)
    }
    for name in ("Setup", "Batch processing"):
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
    wait_for_read(app)
    help_menu = app.root.nametowidget(app.menu.entrycget("Help", "menu"))
    help_menu.invoke("About")
    assert app.page.get() == "About"
    assert "Python and Tkinter" in app.message.cget("text")
    file_menu = app.root.nametowidget(app.menu.entrycget("File", "menu"))
    closed = []
    app.root.bind("<Destroy>", lambda event: closed.append(True) if event.widget is app.root else None, add="+")
    file_menu.invoke("Exit")
    assert closed == [True]


def test_read_only_service_views_and_refresh(app, registry):
    app.show_page("Registry")
    wait_for_read(app)
    rows = [app.table.item(item, "values") for item in app.table.get_children()]
    assert len(rows) == 2
    assert rows[1][2] == "(not set)" and rows[1][3] == "new (REG_SZ)"
    assert rows[1][4] == "differs" and rows[1][5] == "yes"
    assert "1 disabled tweaks skipped" in app.status.get()
    app.table.selection_set(app.table.get_children()[1])
    app.root.update()
    assert "HKEY_CURRENT_USER\\Software\\Example" in app.details.get()
    assert "Configured: new (REG_SZ)" in app.details.get()
    resize = tk.Event()
    resize.width = 350
    app._resize_content(resize)
    assert int(app.details_label.cget("wraplength")) == 302
    app.refresh.invoke()
    wait_for_read(app)
    assert len(app.table.get_children()) == 2

    app.show_page("Apps")
    wait_for_read(app)
    rows = [app.table.item(item, "values") for item in app.table.get_children()]
    assert rows == [("Contoso.App", "1.0", "other", "yes", "no", "pending")]
    assert "manifests were not checked" in app.status.get()

    directory = app.service.state_dir / "backups" / "example"
    directory.mkdir(parents=True)
    (directory / "state.json").write_text("{}", encoding="utf-8")
    app.show_page("Backups")
    wait_for_read(app)
    rows = [app.table.item(item, "values") for item in app.table.get_children()]
    assert rows == [(str(directory), "yes")]
    assert not registry.writes


def test_read_failure_is_visible_and_retry_clears_it(app, monkeypatch):
    original = app.service.query

    def fail(*args, **kwargs):
        raise ValueError("First-run setup is required")

    monkeypatch.setattr(app.service, "query", fail)
    app.show_page("Registry")
    wait_for_read(app)
    assert "failed" in app.status.get()
    assert "First-run setup is required" in app.error.get()
    assert not app.table.get_children()
    monkeypatch.setattr(app.service, "query", original)
    app.refresh.invoke()
    wait_for_read(app)
    assert app.error.get() == "" and len(app.table.get_children()) == 2


def test_registry_item_errors_are_visible(app, registry):
    registry.read_error = PermissionError("access denied")
    app.show_page("Registry")
    wait_for_read(app)
    rows = [app.table.item(item, "values") for item in app.table.get_children()]
    assert "failed: access denied" in rows[0][4]
    assert "1 failed" in app.status.get()


def test_navigation_during_read_keeps_errors_visible_and_loads_new_page(app, monkeypatch):
    started, release = threading.Event(), threading.Event()
    original = app.service.query

    def delayed(*args, **kwargs):
        if kwargs.get("all_registry"):
            started.set()
            assert release.wait(2)
            raise ValueError("registry unavailable")
        return original(*args, **kwargs)

    monkeypatch.setattr(app.service, "query", delayed)
    app.show_page("Registry")
    assert started.wait(1)
    app.show_page("Apps")
    assert "Waiting" in app.status.get()
    release.set()
    wait_for_read(app)
    assert app.page.get() == "Apps" and len(app.table.get_children()) == 1
    assert "registry unavailable" in app.error.get()
