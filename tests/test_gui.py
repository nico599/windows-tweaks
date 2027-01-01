import subprocess
import sys
import threading
import time

import pytest

tk = pytest.importorskip("tkinter")
from tkinter import ttk

from windows_tweaks.gui import RegistryValueDialog, THEME, WindowsTweaksApp
from windows_tweaks.service import TweaksService


class FakeAppx:
    def list(self, *, include_manifest=False):
        package = {"name": "Contoso.App", "version": "1.0"}
        if include_manifest:
            package.update({
                "manifest_display_name": "Contoso",
                "manifest_description": "A sample application",
                "applications": [],
                "dependencies": [],
            })
        return [package]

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
    assert app.root.cget("menu") == ""
    assert "confirm" in app.message.cget("text")
    assert len(app.overview_cards) == 4
    app.show_page("Setup")
    assert app.page.get() == "Setup"
    assert set(app.navigation_icons) == set(app.navigation_buttons)
    assert all(icon.find_withtag("icon") for icon in app.navigation_icons.values())
    assert app.navigation_icons["Setup"].cget("background") == THEME["primary_container"]
    assert app.navigation_icons["Cleanup"].find_withtag("icon")
    assert app.section.cget("text") == "First-run choices"
    wait_for_read(app)
    app.show_page("Overview")
    assert app.section.cget("text") == "Your workspace"
    assert app.overview_setup_value.cget("text") == "Choices saved"
    assert int(app.vertical.cget("width")) == 8
    style = ttk.Style(app.root)
    assert style.lookup("Primary.TButton", "foreground", ("disabled",)) == (
        THEME["muted"]
    )
    assert style.lookup("Primary.TButton", "background") == THEME["primary"]
    assert style.lookup("Primary.TButton", "foreground") == THEME["primary_text"]
    assert style.lookup("Primary.TButton", "relief", ("active",)) == "raised"
    assert style.lookup("Secondary.TButton", "relief", ("pressed",)) == "sunken"
    assert str(style.lookup("Material.Treeview", "rowheight")) == "34"


def test_gui_update_notice_is_non_blocking(app, monkeypatch):
    app._update_results.put({
        "branch": "dev",
        "current_commit": "a" * 40,
        "remote_commit": "b" * 40,
        "revisions_differ": True,
        "worktree_clean": True,
    })
    app._poll_update_notice()
    app.root.update()
    assert app.update_button.grid_info()
    dialogs = []
    monkeypatch.setattr(app, "_text_dialog", lambda *args, **kwargs: dialogs.append(args))
    app.update_button.invoke()
    assert dialogs[0][0] == "Update available"
    assert "Nothing is downloaded or installed automatically" in dialogs[0][1]


def test_sidebar_navigation_and_exit(app):
    app.show_page("Registry")
    assert app.page.get() == "Registry"
    wait_for_read(app)
    app.show_page("About")
    assert app.page.get() == "About"
    assert "Python and Tkinter" in app.message.cget("text")
    closed = []
    app.root.bind("<Destroy>", lambda event: closed.append(True) if event.widget is app.root else None, add="+")
    app._request_close()
    assert closed == [True]


def test_window_close_waits_for_read_without_continuing_preview(app):
    started = threading.Event()
    release = threading.Event()
    closed = []
    callbacks = []
    app.root.bind("<Destroy>", lambda event: closed.append(True) if event.widget is app.root else None, add="+")

    def read():
        started.set()
        assert release.wait(3)
        return {"result": "preview"}

    app._start_operation("Reading...", read, callbacks.append)
    assert started.wait(1)
    app.root.tk.call(app.root.protocol("WM_DELETE_WINDOW"))
    app.root.update()
    assert not closed
    assert "before closing" in app.status.get()
    release.set()
    deadline = time.monotonic() + 3
    while not closed and time.monotonic() < deadline:
        app.root.update()
        time.sleep(0.01)
    assert closed == [True]
    assert callbacks == []


def test_exit_waits_for_mutation_and_reports_result(app):
    started = threading.Event()
    release = threading.Event()
    closed = []
    results = []
    app.root.bind("<Destroy>", lambda event: closed.append(True) if event.widget is app.root else None, add="+")

    def mutate():
        started.set()
        assert release.wait(3)
        return {"result": "complete"}

    app._start_operation("Applying...", mutate, results.append, done_on_close=True)
    assert started.wait(1)
    app._request_close()
    app.root.update()
    assert not closed
    release.set()
    deadline = time.monotonic() + 3
    while not closed and time.monotonic() < deadline:
        app.root.update()
        time.sleep(0.01)
    assert closed == [True]
    assert results == [{"result": "complete"}]


def test_gui_process_waits_for_read_child_before_exiting(app, tmp_path):
    started = tmp_path / "started"
    finished = tmp_path / "finished"
    code = """
import subprocess
import sys
import tkinter as tk
from pathlib import Path
from windows_tweaks.gui import WindowsTweaksApp

class Service:
    def preferences(self):
        return None

    def list_backups(self):
        return {"backups": []}

    def query(self, **kwargs):
        Path(sys.argv[1]).touch()
        subprocess.run(
            [sys.executable, "-c",
             "import sys, time; from pathlib import Path; time.sleep(0.5); Path(sys.argv[1]).touch()",
             sys.argv[2]],
            capture_output=True, check=True,
        )
        return {"registry": {"results": [], "summary": {"failed": 0, "disabled_tweaks_skipped": 0}}}

root = tk.Tk()
app = WindowsTweaksApp(root, Service())
root.after(10, lambda: app.show_page("Registry"))
def close_when_started():
    if Path(sys.argv[1]).exists():
        app._request_close()
    else:
        root.after(10, close_when_started)
root.after(10, close_when_started)
root.mainloop()
"""
    result = subprocess.run([sys.executable, "-c", code, str(started), str(finished)],
                            capture_output=True, text=True, timeout=10)
    assert result.returncode == 0, result.stderr
    assert finished.exists(), "GUI exited while its read subprocess was still running"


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
    assert int(app.details_label.cget("wraplength")) == 222
    app.refresh.invoke()
    wait_for_read(app)
    assert len(app.table.get_children()) == 2

    app.show_page("Apps")
    wait_for_read(app)
    rows = [app.table.item(item, "values") for item in app.table.get_children()]
    assert rows == [("Contoso.App", "1.0", "other", "yes", "no", "pending")]
    assert "Choose Keep, Mark for removal, or Always keep" in app.status.get()
    assert len(app.app_card_body.winfo_children()) == 1
    assert all(
        "Live" not in child.cget("text") and "CPU" not in child.cget("text")
        for card in app.app_card_body.winfo_children()
        for child in card.winfo_children()
        if isinstance(child, ttk.Label)
    )

    directory = app.service.state_dir / "backups" / "example"
    directory.mkdir(parents=True)
    (directory / "state.json").write_text("{}", encoding="utf-8")
    app.show_page("Registry backups")
    wait_for_read(app)
    rows = [app.table.item(item, "values") for item in app.table.get_children()]
    assert rows[0][1:] == ("legacy", "-", "yes", str(directory))
    assert rows[0][0]
    assert not registry.writes


def test_startup_workspace_surfaces_broken_references(app, monkeypatch):
    monkeypatch.setattr(app.service, "list_startup", lambda: {
        "items": [{
            "id": "task:Missing", "provider": "task", "name": "Missing helper",
            "command": "C:\\Missing.exe", "source": "Task Scheduler",
            "enabled": True, "can_toggle": True, "target_exists": False,
        }],
        "summary": {"startup_items": 1, "enabled": 1, "disabled": 0,
                    "broken_references": 1},
    })
    app.show_page("Startup")
    wait_for_read(app)
    assert app.table.cget("columns")[2] == "State"
    rows = [app.table.item(item, "values") for item in app.table.get_children()]
    assert rows[0][0:4] == (
        "Missing helper",
        "Task Scheduler",
        "Enabled · broken reference",
        "Disable startup",
    )
    assert "broken startup references" in app.status.get()


def test_cleanup_workspace_uses_action_cards_not_a_table(app, monkeypatch):
    monkeypatch.setattr(app.service, "list_cleanup", lambda: {
        "items": [
            {
                "id": "old-user-temp",
                "name": "Old user temporary files",
                "description": "Files older than 7 days",
                "item_count": 4,
                "size_bytes": 4096,
                "reversible": False,
                "supported": True,
            },
            {
                "id": "delivery-optimization",
                "name": "Delivery Optimization cache",
                "description": "Windows download cache",
                "item_count": None,
                "size_bytes": None,
                "reversible": False,
                "supported": False,
            },
            {
                "id": "old-windows-temp",
                "name": "Old Windows temporary files",
                "description": "Old Windows temporary data",
                "item_count": 2,
                "size_bytes": 2048,
                "reversible": False,
                "supported": True,
            },
            {
                "id": "old-crash-dumps",
                "name": "Old crash dumps",
                "description": "Old Windows crash reports",
                "item_count": 1,
                "size_bytes": 1024,
                "reversible": False,
                "supported": True,
            },
            {
                "id": "recycle-bin",
                "name": "Recycle Bin",
                "description": "Items in this account's Recycle Bin",
                "item_count": 3,
                "size_bytes": 3072,
                "reversible": False,
                "supported": True,
            },
        ],
        "summary": {
            "categories": 5,
            "known_size_bytes": 10240,
            "known_item_count": 10,
        },
    })

    app.show_page("Cleanup")
    wait_for_read(app)

    assert not app.table.grid_info()
    assert app.cleanup_cards.grid_info()
    cards = app.cleanup_card_body.winfo_children()
    assert len(cards) == 5
    assert [(card.grid_info()["row"], card.grid_info()["column"]) for card in cards] == [
        (0, 0), (0, 1), (0, 2), (0, 3), (1, 0),
    ]
    buttons = [
        child
        for card in cards
        for child in card.winfo_children()
        if isinstance(child, ttk.Button)
    ]
    assert [button.cget("text") for button in buttons] == ["Run"] * 5
    assert not buttons[0].instate(["disabled"])
    assert buttons[1].instate(["disabled"])
    icons = [
        child
        for card in cards
        for child in card.winfo_children()
        if isinstance(child, tk.Canvas)
    ]
    assert all(icon.find_withtag("icon") for icon in icons)
    labels = [
        child.cget("text")
        for card in cards
        for child in card.winfo_children()
        if isinstance(child, ttk.Label)
    ]
    assert "Available" not in labels and "Unavailable" not in labels
    previews = []
    monkeypatch.setattr(app, "_preview_maintenance", lambda rows: previews.append(rows))
    app.cleanup_run_all.invoke()
    assert [item["id"] for item in previews[0]] == [
        "old-user-temp",
        "old-windows-temp",
        "old-crash-dumps",
        "recycle-bin",
    ]


def test_services_workspace_is_separate_from_maintenance(app, monkeypatch):
    monkeypatch.setattr(app.service, "list_services", lambda: {
        "items": [{
            "name": "WSearch", "display_name": "Windows Search",
            "description": "Provides content indexing and search.",
            "state": "Running", "start_mode": "Auto", "delayed_auto": True,
            "dependencies": ["RPCSS"], "service_type": "Win32ShareProcess",
            "compatibility": {
                "state": "not_applicable",
                "conflicts": ["use_windows_search"],
            },
        }],
        "summary": {"services": 1, "running": 1, "stopped": 0, "automatic": 1},
    })
    monkeypatch.setattr(
        app.service,
        "list_startup",
        lambda: (_ for _ in ()).throw(AssertionError("Maintenance inventory was loaded")),
    )

    app.show_page("Services")
    wait_for_read(app)

    assert app.table.cget("columns")[0] == "Service"
    rows = [app.table.item(item, "values") for item in app.table.get_children()]
    assert rows[0][0] == "Windows Search"
    assert rows[0][1].endswith("Protected by use_windows_search.")
    assert not app.table_primary.grid_info()


def test_service_inventory_failure_does_not_block_startup(app, monkeypatch):
    monkeypatch.setattr(
        app.service,
        "list_services",
        lambda: (_ for _ in ()).throw(OSError("Get-CimInstance is unavailable")),
    )
    monkeypatch.setattr(app.service, "list_startup", lambda: {
        "items": [],
        "summary": {
            "startup_items": 0,
            "enabled": 0,
            "disabled": 0,
            "broken_references": 0,
        },
    })
    app.show_page("Startup")
    wait_for_read(app)

    assert app.error.get() == ""
    assert app.status.get().startswith("Loaded")


def test_audit_log_workspace_lists_safe_change_summaries(app):
    app.service._audit(
        "registry_backup_exported",
        "complete",
        changes={"registry_values": 2},
    )
    app.show_page("Audit log")
    wait_for_read(app)
    row = app.table.get_children()[0]
    assert app.table.item(row, "values")[1:3] == (
        "registry_backup_exported", "complete"
    )
    assert '"registry_values": 2' in app.table.item(row, "values")[3]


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


def test_registry_status_colors_preserve_text_and_prioritize_failures(app):
    app.show_page("Registry")
    wait_for_read(app)
    labels = [child.cget("text") for frame in app.results.winfo_children()
              for child in frame.winfo_children() if isinstance(child, ttk.Label)]
    assert "Differs / pending / incomplete" not in labels
    assert "Already set / backup present" not in labels
    app._configure_table("Registry")
    statuses = [("failed", ["use_onedrive"]), ("differs", ["use_onedrive"]),
                ("differs", []), ("already_set", []), ("skipped", [])]
    results = []
    for index, (status, protected) in enumerate(statuses):
        value = {"name": f"Value{index}", "status": status, "exists": True,
                 "current": 0, "current_type": 4, "desired": 1, "desired_type": 4}
        if status == "failed":
            value["error"] = "access denied"
        results.append({"id": f"tweak{index}", "hive": "HKEY_CURRENT_USER", "subkey": "Example",
                        "selected_for_apply": False, "protected_by": protected, "values": [value]})
    app._display_results("Registry", {"results": results, "summary": {
        "failed": 1, "disabled_tweaks_skipped": 0,
    }})
    items = app.table.get_children()
    assert [app.table.item(item, "tags") for item in items] == [
        ("failed",), ("protected",), ("attention",), ("good",), "",
    ]
    assert "failed: access denied" in app.table.item(items[0], "values")[4]
    assert app.table.item(items[1], "values")[6] == "use_onedrive"
    app.table.selection_set(items[2])
    assert app.table.selection() == (items[2],)
    assert app.table.item(items[2], "values")[4] == "differs"


def test_app_and_backup_status_colors_show_existing_labels(app):
    app.show_page("Apps")
    wait_for_read(app)
    app._configure_table("Apps")
    packages = [
        {"name": "Example.Protected", "version": "1", "classification": "protected",
         "selected_for_removal": False, "protected_by": "system"},
        {"name": "Example.Pending", "version": "1", "classification": "other",
         "selected_for_removal": True, "protected_by": None},
        {"name": "Example.Normal", "version": "1", "classification": "recommended",
         "selected_for_removal": False, "protected_by": None},
    ]
    app._display_results("Apps", {"packages": packages, "results": [
        {"name": "Example.Pending", "status": "pending"},
        {"name": "Example.Missing", "status": "failed", "error": "inventory failed"},
    ]})
    rows = app.table.get_children()
    assert [app.table.item(row, "tags") for row in rows] == [
        ("protected",), ("attention",), "", ("failed",),
    ]
    assert app.table.item(rows[1], "values")[5] == "pending"
    assert app.table.item(rows[3], "values")[5] == "failed: inventory failed"

    app._configure_table("Registry backups")
    app._display_results("Registry backups", {
        "backups": [
            {"path": "complete", "complete": True, "created_at": "2026-01-02",
             "source": "native", "value_count": 2},
            {"path": "incomplete", "complete": False, "created_at": "2026-01-01",
             "source": "legacy", "value_count": None},
        ],
        "location": "C:\\ProgramData\\Windows Tweaks\\backups",
        "retention_limit": 20,
    })
    rows = app.table.get_children()
    assert [app.table.item(row, "tags") for row in rows] == [("good",), ("attention",)]
    assert [app.table.item(row, "values")[3] for row in rows] == ["yes", "no"]


@pytest.mark.parametrize("background", ["#ffffff", "#1a1a1a", "#777777"])
def test_status_colors_remain_readable_and_preserve_selection_style(app, background):
    style = ttk.Style(app.root)
    selected_foreground = style.map("Treeview", "foreground")
    style.configure("Treeview", background=background)
    app.root.event_generate("<<ThemeChanged>>")
    app.root.update()

    def luminance(color):
        rgb = [channel / 65535 for channel in app.root.winfo_rgb(color)]
        values = [value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4 for value in rgb]
        return sum(weight * value for weight, value in zip((0.2126, 0.7152, 0.0722), values))

    for tag in ("failed", "protected", "attention", "good"):
        foreground = app.table.tag_configure(tag)["foreground"]
        light, dark = sorted((luminance(background), luminance(foreground)), reverse=True)
        assert (light + 0.05) / (dark + 0.05) >= 4.5
    assert style.map("Treeview", "foreground") == selected_foreground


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


def test_setup_load_preserves_choices_and_save_never_applies(app, registry, monkeypatch):
    app.service.set_registry_value("test", "Existing", 7)
    app.service.decide_appx(["Contoso.Protected"], "protect")
    app.show_page("Setup")
    wait_for_read(app)
    assert app._setup_loaded
    assert app.setup_preference_vars["use_office_365"].get()
    assert app.setup_appx_vars["Contoso.App"].get()
    assert "Registry defaults selected" in app.setup_review.get()

    app.setup_preference_vars["use_office_365"].set(False)
    app._setup_preferences_changed()
    app.setup_appx_vars["Contoso.App"].set(False)

    monkeypatch.setattr("windows_tweaks.gui.messagebox.askyesno",
                        lambda *args, **kwargs: True)
    app.setup_save.invoke()
    wait_for_read(app)
    saved = app.service.preferences()
    assert saved["preferences"]["use_office_365"] is False
    assert saved["selected_appx_names"] == []
    assert saved["registry_overrides"][0]["value"] == 7
    assert saved["appx_protected_names"] == ["Contoso.Protected"]
    assert "Preferences saved" in app.status.get()
    assert not registry.writes


def test_setup_save_requires_confirmation_and_reports_errors(app, monkeypatch):
    app.show_page("Setup")
    wait_for_read(app)
    monkeypatch.setattr("windows_tweaks.gui.messagebox.askyesno",
                        lambda *args, **kwargs: False)
    app.setup_save.invoke()
    assert "not saved" in app.status.get()
    previous = app.service.preferences()

    monkeypatch.setattr("windows_tweaks.gui.messagebox.askyesno",
                        lambda *args, **kwargs: True)
    monkeypatch.setattr(app.service, "save_preferences",
                        lambda choices: (_ for _ in ()).throw(ValueError("cannot save setup")))
    app.setup_save.invoke()
    wait_for_read(app)
    assert "cannot save setup" in app.error.get()
    assert app.service.preferences() == previous


def test_setup_merge_preserves_optional_service_fields(app):
    previous = {
        "appx_protected_names": ["Old.Protected"],
        "appx_safe_to_remove_names": ["Old.Removal"],
        "registry_overrides": [{"tweak_id": "test", "name": "Existing", "value": 2}],
    }
    profile = {"selected_tweak_ids": ["test"]}
    merged = app._merge_optional_setup_fields(previous, profile)
    assert merged == {**previous, **profile}


def test_gui_appx_bulk_decisions_and_registry_edit(app, registry, monkeypatch):
    app.show_page("Apps")
    wait_for_read(app)
    app.table.selection_set(app.table.get_children())
    app._appx_decision("protect")
    wait_for_read(app)
    assert app.service.preferences()["appx_protected_names"] == ["Contoso.App"]
    assert app.service.preferences()["selected_appx_names"] == []
    assert not registry.writes

    app.show_page("Registry")
    wait_for_read(app)
    app.table.selection_set(app.table.get_children()[0])
    class Dialog:
        result = {"value": 7}

        def __init__(self, *args, **kwargs):
            pass
    monkeypatch.setattr("windows_tweaks.gui.RegistryValueDialog", Dialog)
    app._edit_registry_value()
    wait_for_read(app)
    assert app.service.query()["registry"]["results"][0]["values"][0]["desired"] == 7
    app.table.selection_set(app.table.get_children()[0])
    app._reset_registry_value()
    wait_for_read(app)
    assert app.service.query()["registry"]["results"][0]["values"][0]["desired"] == 1
    assert not registry.writes


def test_gui_apply_previews_and_only_changes_selected_tweak(app, registry, monkeypatch):
    confirmations = []
    monkeypatch.setattr(app, "_confirm_preview", lambda message: confirmations.append(message) or True)
    monkeypatch.setattr(app, "_text_dialog", lambda *args, **kwargs: False)
    monkeypatch.setattr("windows_tweaks.gui.require_admin", lambda: None)
    app.show_page("Registry")
    wait_for_read(app)
    app.table.selection_set(app.table.get_children()[0])
    app._preview_selected()
    wait_for_read(app)
    assert "All values in each selected tweak" in confirmations[0]
    assert len(registry.writes) == 2
    assert app.service.list_backups()["backups"][0]["complete"]
    assert app.service.preferences()["selected_appx_names"] == ["Contoso.App"]


def test_gui_result_shows_partial_registry_outcomes_and_backup(app, monkeypatch):
    dialogs = []
    monkeypatch.setattr(app, "_text_dialog", lambda title, text: dialogs.append((title, text)))
    app._show_apply_result({
        "registry": {"backup_path": "backup-path", "results": [{
            "id": "test", "status": "failed", "error": "access denied",
            "values": [{"name": "First", "status": "applied"},
                       {"name": "Second", "status": "failed", "error": "access denied"}],
        }]},
        "appx": {"results": []},
    })
    assert dialogs[0][0] == "Changes partially failed"
    assert "First: applied" in dialogs[0][1] and "Second: failed - access denied" in dialogs[0][1]
    assert "Registry backup: backup-path" in dialogs[0][1]


def test_preview_dialog_handles_bulk_text_and_confirmation(app):
    geometry = {}
    app.root.geometry("800x600+100+80")
    app.root.deiconify()
    app.root.update_idletasks()

    def accept():
        dialog = app._command_palette
        assert dialog is not None
        assert dialog.master is app.root
        geometry["dialog"] = (
            dialog.winfo_rootx(),
            dialog.winfo_rooty(),
            dialog.winfo_width(),
            dialog.winfo_height(),
        )
        panel = dialog.winfo_children()[0]
        buttons = next(
            child
            for child in panel.winfo_children()
            if isinstance(child, ttk.Frame)
            and any(isinstance(item, ttk.Button) for item in child.winfo_children())
        )
        next(child for child in buttons.winfo_children() if child.cget("text") == "Apply").invoke()

    app.root.after(50, accept)
    assert app._confirm_preview("\n".join(f"Item {number}" for number in range(500)))
    dialog_x, dialog_y, dialog_width, dialog_height = geometry["dialog"]
    root_x, root_y = app.root.winfo_rootx(), app.root.winfo_rooty()
    assert root_x <= dialog_x
    assert dialog_x + dialog_width <= root_x + app.root.winfo_width()
    assert root_y <= dialog_y
    assert dialog_y + dialog_height <= root_y + app.root.winfo_height()
    assert app._command_palette is None
    assert not any(
        isinstance(child, tk.Toplevel)
        for child in app.root.winfo_children()
    )


def test_registry_value_dialog_selects_documented_meaning(app):
    def select():
        dialog = next(child for child in app.root.winfo_children() if isinstance(child, RegistryValueDialog))
        dialog.combo.current(1)
        dialog._choose_option(tk.Event())
        dialog.ok()

    app.root.after(50, select)
    dialog = RegistryValueDialog(app.root, {"description": "Update mode"}, {
        "name": "AUOptions", "desired": 2, "options": [
            {"value": 2, "label": "Notify"}, {"value": 3, "label": "Download"},
        ],
    })
    assert dialog.result == {"value": 3}


def test_setup_can_save_when_app_listing_fails(app, monkeypatch):
    monkeypatch.setattr(app.service, "list_appx",
                        lambda **kwargs: (_ for _ in ()).throw(OSError("PowerShell unavailable")))
    monkeypatch.setattr("windows_tweaks.gui.messagebox.askyesno", lambda *args, **kwargs: True)
    app.show_page("Setup")
    wait_for_read(app)
    assert "PowerShell unavailable" in app.error.get()
    app.setup_save.invoke()
    wait_for_read(app)
    assert app.service.preferences()["selected_appx_names"] == ["Contoso.App"]


def test_setup_rechecks_recommendations_after_preference_change(app, monkeypatch):
    name = "Microsoft.MicrosoftOfficeHub"
    monkeypatch.setattr(app.service.appx, "list", lambda: [{"name": name, "version": "1"}])
    choices = app.service.preferences()
    choices["preferences"]["use_office_365"] = False
    app.service.save_preferences(choices)
    app.service.decide_appx([name], "recommend")
    choices = app.service.preferences()
    choices["preferences"]["use_office_365"] = True
    app.service.save_preferences(choices)
    app.show_page("Setup")
    wait_for_read(app)
    assert not app.setup_appx_vars[name].get()
    app.setup_preference_vars["use_office_365"].set(False)
    app._setup_preferences_changed()
    app._select_setup_recommended()
    wait_for_read(app)
    assert app.setup_appx_vars[name].get()


def test_setup_keeps_personal_protection_when_preference_is_changed(app, monkeypatch):
    name = "Microsoft.MicrosoftOfficeHub"
    monkeypatch.setattr(app.service.appx, "list", lambda: [{"name": name, "version": "1"}])
    app.service.decide_appx([name], "protect")
    app.show_page("Setup")
    wait_for_read(app)
    app.setup_preference_vars["use_office_365"].set(False)
    app._setup_preferences_changed()
    check = next(child for child in app.setup_appx_frame.winfo_children()
                 if isinstance(child, ttk.Checkbutton) and child.cget("text").startswith(name))
    assert check.instate(["disabled"])
