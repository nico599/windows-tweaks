import json
from pathlib import Path
from unittest.mock import Mock

import pytest

from windows_tweaks.web_gui import WebApi, _launch_assets


@pytest.fixture
def service(tmp_path):
    backend = Mock()
    backend.state_dir = tmp_path / "state"
    backend.preferences.return_value = {
        "preferences": {"use_windows_search": True},
        "selected_tweak_ids": ["privacy_test"],
        "selected_appx_names": ["Contoso.App"],
    }
    backend.list_backups.return_value = {
        "backups": [{"complete": True}, {"complete": False}],
        "location": "local",
        "retention_limit": 20,
    }
    backend.list_tweaks.return_value = {
        "tweaks": [{
            "id": "privacy_test",
            "default_selected": True,
            "protected_by": [],
        }],
    }
    backend.list_appx.return_value = {"packages": [{"name": "Contoso.App"}]}
    backend.list_device_profile.return_value = {
        "computer_name": "WORKSTATION",
        "operating_system": "Windows 11 Pro",
    }
    backend.query.side_effect = lambda *args, **kwargs: (
        {"registry": {"results": [{"id": "privacy_test", "values": []}]}, "appx": {}}
        if not kwargs.get("all_appx")
        else {"appx": {"packages": [{"name": "Contoso.App"}], "results": []}}
    )
    backend.list_services.return_value = {"items": [], "summary": {"services": 0}}
    backend.list_visual_effects.return_value = {
        "items": [{
            "id": "window_shadows",
            "name": "Show shadows under windows",
            "description": "Window drop shadows",
            "enabled": True,
        }],
        "summary": {"effects": 1, "enabled": 1, "disabled": 0},
    }
    backend.list_power_settings.return_value = {
        "active_plan": "balanced",
        "plans": [{"id": "balanced", "name": "Balanced"}],
        "settings": [],
    }
    backend.list_startup.return_value = {
        "items": [],
        "summary": {"startup_items": 0, "enabled": 0, "disabled": 0, "broken_references": 0},
    }
    backend.list_cleanup.return_value = {
        "items": [],
        "summary": {"categories": 0, "known_size_bytes": 0, "known_item_count": 0},
    }
    backend.analyze_app_data.return_value = {
        "items": [],
        "summary": {"items": 0, "total_bytes": 0, "known_cache_bytes": 0},
    }
    backend.list_audit.return_value = {"entries": []}
    backend.profile.return_value = {
        "preferences": {"use_windows_search": True},
        "selected_tweak_ids": ["privacy_test"],
        "selected_appx_names": [],
    }
    backend.apply.return_value = {"registry": {"results": []}}
    return backend


def test_web_api_loads_core_workspaces(service):
    api = WebApi(service)

    assert api.load_page("Overview") == {
        "setup_saved": True,
        "selected_tweaks": 1,
        "selected_apps": 1,
        "backups": 1,
    }
    assert api.load_page("Setup")["selected_tweaks"] == ["privacy_test"]
    assert api.load_page("Setup")["device_profile"]["computer_name"] == "WORKSTATION"
    assert api.load_page("Registry") == {"results": [{"id": "privacy_test", "values": []}]}
    assert api.load_page("Apps") == {"packages": [{"name": "Contoso.App"}], "results": []}
    assert api.load_page("Services")["summary"]["services"] == 0
    assert api.load_page("Visual effects")["items"][0]["id"] == "window_shadows"
    assert api.load_page("Power & sleep")["active_plan"] == "balanced"
    assert api.load_page("Startup")["items"] == []
    assert api.load_page("Cleanup")["items"] == []
    assert api.load_page("Registry backups")["backups"][0]["complete"]
    assert api.load_page("Audit log")["entries"] == []
    assert api.load_page("About")["frontend"] == "Lit"
    assert api.analyze_app_data()["summary"]["total_bytes"] == 0


def test_web_api_setup_preview_recalculates_defaults(service):
    tweaks = service.list_tweaks.return_value
    tweaks["tweaks"][0]["protected_by"] = []
    api = WebApi(service)

    preview = api.setup_preview({"use_windows_search": True})

    assert preview == {
        "selected_tweaks": ["privacy_test"],
        "registry_defaults": 1,
    }


def test_web_api_performs_reviewed_actions(service):
    api = WebApi(service)

    assert "saved" in api.perform(
        "save_setup",
        {
            "preferences": {"use_windows_search": True},
            "selected_apps": [],
        },
    )["message"].casefold()
    api.perform("cleanup", {"ids": ["old-user-temp"]})
    api.perform("startup", {"id": "task:Example", "enabled": False})
    api.perform("service", {"name": "WSearch", "action": "start"})
    api.perform("visual_effect", {"id": "window_shadows", "enabled": False})
    api.perform("power_plan", {"plan": "balanced"})
    api.perform(
        "power_timeout",
        {"id": "sleep_timeout", "ac_minutes": 15, "dc_minutes": 10},
    )
    api.perform(
        "registry_selection",
        {"ids": ["privacy_test"], "selected": True},
    )
    api.perform(
        "set_registry_values",
        {
            "values": [{
                "tweak_id": "privacy_test",
                "name": "AllowTelemetry",
                "value": 1,
            }],
        },
    )
    api.perform("apply_registry", {"ids": ["privacy_test"]})
    api.perform(
        "app_decision",
        {"names": ["Contoso.App"], "decision": "protect"},
    )

    service.save_preferences.assert_called_once_with(service.profile.return_value)
    service.apply_maintenance.assert_called_once()
    service.set_startup.assert_called_once_with("task:Example", False)
    service.set_service.assert_called_once_with("WSearch", "start")
    service.set_visual_effect.assert_called_once_with("window_shadows", False)
    service.set_power_plan.assert_called_once_with("balanced")
    service.set_power_timeout.assert_called_once_with("sleep_timeout", 15, 10)
    service.select_registry.assert_called_once_with(["privacy_test"], True)
    service.set_registry_value.assert_called_once_with(
        "privacy_test",
        "AllowTelemetry",
        1,
    )
    service.apply.assert_called_once()
    service.decide_appx.assert_called_once_with(["Contoso.App"], "protect")


def test_web_api_rejects_unknown_pages_and_actions(service):
    api = WebApi(service)

    with pytest.raises(ValueError, match="Unknown page"):
        api.load_page("Unknown")
    with pytest.raises(ValueError, match="Unknown action"):
        api.perform("unknown")


def test_web_api_reports_update_notices(service, monkeypatch):
    notice = {"revisions_differ": True, "branch": "dev"}
    monkeypatch.setattr("windows_tweaks.web_gui.updater.update_notice", lambda: notice)

    assert WebApi(service).update_notice() == notice


def test_web_api_reports_package_version(service, monkeypatch):
    monkeypatch.setattr("windows_tweaks.web_gui.current_version", lambda: "0.3.0")

    assert WebApi(service).app_version() == "0.3.0"


def test_web_api_ports_backup_workflows(service, monkeypatch):
    service.restore.return_value = {"backup_path": "restored"}
    service.export_backup.return_value = {"archive": "archive.zip"}
    service.import_backup.return_value = {"backup_path": "imported"}
    window = Mock()
    window.create_file_dialog.side_effect = [
        (str(Path("registry-backup.zip")),),
        (str(Path("portable.zip")),),
    ]
    monkeypatch.setattr("windows_tweaks.web_gui._ACTIVE_WINDOW", window)
    api = WebApi(service)

    assert api.restore_backup("source")["backup_path"] == "restored"
    assert api.export_backup("source")["archive"] == "archive.zip"
    assert api.import_backup()["backup_path"] == "imported"
    assert api.perform(
        "reset_registry_value",
        {"tweak_id": "privacy_test", "name": "AllowTelemetry"},
    )

    service.set_registry_value.assert_called_once_with(
        "privacy_test",
        "AllowTelemetry",
        reset=True,
    )


def test_web_api_loads_only_requested_app_details(service):
    service.list_appx_details.return_value = {
        "packages": [{"name": "Contoso.App", "install_size_bytes": 42}]
    }

    result = WebApi(service).app_details(["Contoso.App"])

    assert result["packages"][0]["install_size_bytes"] == 42
    service.list_appx_details.assert_called_once_with(["Contoso.App"])
    service.inspect_appx_live.return_value = {
        "running": True,
        "process_count": 1,
        "memory_bytes": 1024,
        "cpu_percent": 1.25,
        "package_bytes": 2048,
        "data_bytes": 512,
        "sampled_at": "2027-01-01T00:00:00Z",
    }

    assert WebApi(service).app_live("Contoso.App")["cpu_percent"] == 1.25
    service.list_app_live_history.return_value = {
        "days": 30,
        "samples": {"Contoso.App": []},
    }
    assert WebApi(service).app_live_histories(["Contoso.App"], 30)["days"] == 30
    service.list_app_firewall.return_value = {"blocked": False, "rules": [], "executables": []}
    assert WebApi(service).app_firewall("Contoso.App")["blocked"] is False
    WebApi(service).set_app_firewall("Contoso.App", True)
    service.set_app_firewall.assert_called_once_with("Contoso.App", True)


def test_web_api_applies_update_and_restarts(service, monkeypatch):
    expected = {
        "branch": "dev",
        "current_branch": "dev",
        "current_commit": "a" * 40,
        "remote_commit": "b" * 40,
        "revisions_differ": True,
        "worktree_clean": True,
    }
    monkeypatch.setattr(
        "windows_tweaks.web_gui.updater.check_update",
        lambda branch: expected,
    )
    monkeypatch.setattr("windows_tweaks.web_gui.updater.validate_update", lambda status: None)
    launched = Mock()
    monkeypatch.setattr("windows_tweaks.web_gui.subprocess.Popen", launched)
    window = Mock()
    monkeypatch.setattr("windows_tweaks.web_gui._ACTIVE_WINDOW", window)
    api = WebApi(service)

    result = api.perform("update", {"expected": expected})
    api.restart()

    assert result["restart_required"] is True
    launched.assert_called_once()
    assert launched.call_args.args[0][2] == "windows_tweaks.update_helper"
    window.destroy.assert_called_once_with()


def test_web_api_tolerates_checkout_catching_up_before_update(service, monkeypatch):
    expected = {
        "branch": "dev",
        "current_branch": "dev",
        "current_commit": "a" * 40,
        "remote_commit": "b" * 40,
        "revisions_differ": True,
        "worktree_clean": True,
    }
    current = {
        **expected,
        "current_commit": "b" * 40,
        "revisions_differ": False,
    }
    monkeypatch.setattr(
        "windows_tweaks.web_gui.updater.check_update",
        lambda branch: current,
    )
    monkeypatch.setattr("windows_tweaks.web_gui.updater.validate_update", lambda status: None)
    launched = Mock()
    monkeypatch.setattr("windows_tweaks.web_gui.subprocess.Popen", launched)

    result = WebApi(service).perform("update", {"expected": expected})

    assert result["update_not_needed"] is True
    assert result["restart_required"] is False
    launched.assert_not_called()


def test_web_api_tolerates_local_branch_ahead_of_remote(service, monkeypatch):
    status = {
        "branch": "dev",
        "current_branch": "dev",
        "current_commit": "a" * 40,
        "remote_commit": "b" * 40,
        "relationship": "ahead",
        "revisions_differ": False,
        "worktree_clean": True,
    }
    monkeypatch.setattr(
        "windows_tweaks.web_gui.updater.check_update",
        lambda branch: status,
    )
    launched = Mock()
    monkeypatch.setattr("windows_tweaks.web_gui.subprocess.Popen", launched)

    result = WebApi(service).perform("update", {"expected": status})

    assert result["update_not_needed"] is True
    assert "ahead" in result["message"]
    launched.assert_not_called()


def test_web_api_surfaces_update_helper_result(service):
    result = {
        "updated": False,
        "error": "fast-forward failed",
        "message": "Update could not be completed: fast-forward failed",
    }
    path = service.state_dir / "update-helper-result.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(result), encoding="utf-8")
    api = WebApi(service)

    assert api.update_result() == result
    assert api.update_result() is None


def test_update_helper_relaunches_after_waiting(monkeypatch, tmp_path):
    from windows_tweaks import update_helper

    expected = {"branch": "dev", "current_branch": "dev"}
    request = tmp_path / "request.json"
    result_path = tmp_path / "result.json"
    request.write_text(
        json.dumps({"branch": "dev", "expected": expected}),
        encoding="utf-8",
    )
    waited = []
    launched = []
    monkeypatch.setattr(
        update_helper,
        "_wait_for_parent",
        lambda pid: waited.append(pid),
    )
    monkeypatch.setattr(
        update_helper.updater,
        "update",
        lambda branch, payload: {**expected, "updated": True},
    )
    monkeypatch.setattr(
        update_helper,
        "_launch_gui",
        lambda path: launched.append(path),
    )

    assert update_helper.run(request, result_path, 1234) == 0
    assert waited == [1234]
    assert json.loads(result_path.read_text(encoding="utf-8"))["updated"] is True
    assert not request.exists()
    assert launched


def test_web_api_does_not_expose_native_window_to_bridge(service):
    api = WebApi(service)

    assert not hasattr(api, "window")


def test_web_api_opens_only_known_repository_urls(service, monkeypatch):
    opened = []
    monkeypatch.setattr("windows_tweaks.web_gui.webbrowser.open", lambda url: opened.append(url) or True)

    api = WebApi(service)
    assert api.open_repository()
    assert api.open_repository(True)
    assert opened == [
        "https://github.com/nico599/windows-tweaks",
        "https://github.com/nico599/windows-tweaks/stargazers",
    ]


def test_lit_assets_are_packaged():
    root = Path(__file__).parents[1] / "src" / "windows_tweaks" / "web"

    assert (root / "index.html").is_file()
    assert (root / "brand-icon.png").is_file()
    bundle = (root / "app.js").read_text(encoding="utf-8")
    assert "customElements.define" in bundle


def test_launch_assets_use_content_hash_directory(tmp_path):
    source = tmp_path / "package"
    source.mkdir()
    (source / "app.js").write_text("const version = 1;", encoding="utf-8")
    (source / "index.html").write_text("<script src=\"./app.js\"></script>", encoding="utf-8")
    (source / "brand-icon.png").write_bytes(b"png")
    state = tmp_path / "state"

    launch = _launch_assets(source / "index.html", state)

    assert launch.parent.name
    assert launch.read_text(encoding="utf-8").startswith("<script")
    assert (launch.parent / "app.js").read_text(encoding="utf-8") == "const version = 1;"
    assert (launch.parent / "brand-icon.png").read_bytes() == b"png"
