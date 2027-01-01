from pathlib import Path
from unittest.mock import Mock

import pytest

from windows_tweaks.web_gui import WebApi


@pytest.fixture
def service():
    backend = Mock()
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
    backend.query.side_effect = lambda *args, **kwargs: (
        {"registry": {"results": [{"id": "privacy_test", "values": []}]}, "appx": {}}
        if not kwargs.get("all_appx")
        else {"appx": {"packages": [{"name": "Contoso.App"}], "results": []}}
    )
    backend.list_services.return_value = {"items": [], "summary": {"services": 0}}
    backend.list_startup.return_value = {
        "items": [],
        "summary": {"startup_items": 0, "enabled": 0, "disabled": 0, "broken_references": 0},
    }
    backend.list_cleanup.return_value = {
        "items": [],
        "summary": {"categories": 0, "known_size_bytes": 0, "known_item_count": 0},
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
    assert api.load_page("Registry") == {"results": [{"id": "privacy_test", "values": []}]}
    assert api.load_page("Apps") == {"packages": [{"name": "Contoso.App"}], "results": []}
    assert api.load_page("Services")["summary"]["services"] == 0
    assert api.load_page("Startup")["items"] == []
    assert api.load_page("Cleanup")["items"] == []
    assert api.load_page("Registry backups")["backups"][0]["complete"]
    assert api.load_page("Audit log")["entries"] == []
    assert api.load_page("About")["frontend"] == "Lit"


def test_web_api_performs_reviewed_actions(service):
    api = WebApi(service)

    assert "saved" in api.perform(
        "save_setup",
        {
            "preferences": {"use_windows_search": True},
            "selected_tweaks": ["privacy_test"],
            "selected_apps": [],
        },
    )["message"].casefold()
    api.perform("cleanup", {"ids": ["old-user-temp"]})
    api.perform("startup", {"id": "task:Example", "enabled": False})
    api.perform("service", {"name": "WSearch", "action": "start"})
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


def test_lit_assets_are_packaged():
    root = Path(__file__).parents[1] / "src" / "windows_tweaks" / "web"

    assert (root / "index.html").is_file()
    assert (root / "brand-icon.png").is_file()
    bundle = (root / "app.js").read_text(encoding="utf-8")
    assert "customElements.define" in bundle
