import json
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import Mock, patch

import pytest
import yaml

from windows_tweaks.service import TweaksService
from windows_tweaks.windows import Appx


@pytest.fixture
def service(config, tmp_path, registry):
    instance = TweaksService(config, tmp_path / "state", registry=registry)
    instance.save_preferences(instance.profile(selected_tweak_ids=["test"]))
    return instance


class FakeMaintenance:
    def __init__(self):
        self.tasks = {}
        self.cleaned = []

    def list_startup(self):
        return [{
            "id": "task:Example", "provider": "task", "name": "Example task",
            "command": "C:\\Example.exe", "source": "Task Scheduler", "enabled": True,
            "can_toggle": True, "target_exists": True,
            "task_name": "Example", "task_path": "\\",
        }]

    def set_startup_task(self, item, enabled):
        self.tasks[item["id"]] = enabled

    def list_cleanup(self, days=7):
        return [
            {"id": "old-user-temp", "name": "Old user temp", "description": "Old files",
             "item_count": 3, "size_bytes": 4096, "reversible": False, "supported": True},
            {"id": "delivery-optimization", "name": "Delivery Optimization",
             "description": "Windows cache", "item_count": None, "size_bytes": None,
             "reversible": False, "supported": False},
        ]

    def list_services(self):
        return [{
            "name": "WSearch", "display_name": "Windows Search",
            "description": "Provides content indexing and search.",
            "state": "Running", "start_mode": "Auto", "delayed_auto": True,
            "dependencies": ["RPCSS"], "service_type": "Win32ShareProcess",
        }]

    def clean(self, category_ids, days=7):
        self.cleaned.extend(category_ids)
        return [{"id": item, "deleted": 3, "failed": 0} for item in category_ids]


def test_startup_registry_disable_enable_is_reversible(config, registry, tmp_path):
    backend = FakeMaintenance()
    value_id = "registry:HKCU:Startup helper"
    backend.list_startup = lambda: [] if (
        "HKEY_CURRENT_USER", "Software\\Startup", "Startup helper"
    ) not in registry.store else [{
        "id": value_id, "provider": "registry", "name": "Startup helper",
        "command": "C:\\Missing\\helper.exe", "source": "HKEY_CURRENT_USER\\Software\\Startup",
        "enabled": True, "can_toggle": True, "target_exists": False,
        "hive": "HKEY_CURRENT_USER", "subkey": "Software\\Startup",
    }]
    registry.store[("HKEY_CURRENT_USER", "Software\\Startup", "Startup helper")] = ("command", 1)
    service = TweaksService(config, tmp_path / "state", registry=registry, maintenance=backend)
    inventory = service.list_startup()
    assert inventory["summary"]["broken_references"] == 1
    service.set_startup(value_id, False)
    assert ("HKEY_CURRENT_USER", "Software\\Startup", "Startup helper") not in registry.store
    disabled = service.list_startup()["items"][0]
    assert not disabled["enabled"] and disabled["target_exists"] is False
    service.set_startup(value_id, True)
    assert registry.store[("HKEY_CURRENT_USER", "Software\\Startup", "Startup helper")] == ("command", 1)
    assert service._disabled_startup() == []


def test_startup_shortcut_disable_survives_reload_and_restores_exact_file(
    config, registry, tmp_path
):
    startup = tmp_path / "Startup"
    startup.mkdir()
    shortcut = startup / "Example.lnk"
    payload = b"binary-shortcut-content"
    shortcut.write_bytes(payload)
    item = {
        "id": "shortcut:user:Example.lnk",
        "provider": "shortcut",
        "name": "Example",
        "command": r"C:\Tools\Example.exe",
        "source": str(startup),
        "path": str(shortcut),
        "enabled": True,
        "can_toggle": True,
        "target_exists": True,
    }
    backend = FakeMaintenance()
    backend.list_startup = lambda: [item] if shortcut.exists() else []
    service = TweaksService(
        config,
        tmp_path / "state",
        registry=registry,
        maintenance=backend,
    )

    service.set_startup(item["id"], False)

    disabled_path = shortcut.with_name("Example.lnk.windows-tweaks-disabled")
    assert not shortcut.exists() and disabled_path.read_bytes() == payload
    disabled_item = service.list_startup()["items"][0]
    assert disabled_item["provider"] == "shortcut"
    assert disabled_item["enabled"] is False
    assert disabled_item["can_toggle"] is True

    reloaded = TweaksService(
        config,
        tmp_path / "state",
        registry=registry,
        maintenance=backend,
    )
    reloaded.set_startup(item["id"], True)

    assert shortcut.read_bytes() == payload
    assert not disabled_path.exists()
    assert reloaded._disabled_startup() == []


def test_startup_shortcut_restore_blocks_file_tampering(config, registry, tmp_path):
    startup = tmp_path / "Startup"
    startup.mkdir()
    shortcut = startup / "Example.lnk"
    shortcut.write_bytes(b"original")
    item = {
        "id": "shortcut:user:Example.lnk",
        "provider": "shortcut",
        "name": "Example",
        "command": r"C:\Tools\Example.exe",
        "source": str(startup),
        "path": str(shortcut),
        "enabled": True,
        "can_toggle": True,
        "target_exists": True,
    }
    backend = FakeMaintenance()
    backend.list_startup = lambda: [item] if shortcut.exists() else []
    service = TweaksService(
        config,
        tmp_path / "state",
        registry=registry,
        maintenance=backend,
    )
    service.set_startup(item["id"], False)
    shortcut.with_name("Example.lnk.windows-tweaks-disabled").write_bytes(b"changed")

    with pytest.raises(ValueError, match="changed"):
        service.set_startup(item["id"], True)

    assert not shortcut.exists()


def test_cleanup_inventory_and_execution_use_supported_categories(tmp_path):
    backend = FakeMaintenance()
    service = TweaksService(
        state_dir=tmp_path / "state", maintenance=backend, services=backend
    )
    result = service.list_cleanup()
    assert result["summary"]["known_size_bytes"] == 4096
    assert service.clean(["old-user-temp"])["results"][0]["deleted"] == 3
    assert backend.cleaned == ["old-user-temp"]
    with pytest.raises(ValueError, match="unavailable"):
        service.clean(["delivery-optimization"])
    services = service.list_services()
    assert services["summary"] == {
        "services": 1, "running": 1, "stopped": 0, "automatic": 1,
    }
    assert services["items"][0]["compatibility"]["state"] == "not_applicable"
    assert services["items"][0]["compatibility"]["conflicts"] == ["use_windows_search"]


def test_query_and_apply_skip_incompatible_registry_tweak(
    config, registry, tmp_path, monkeypatch
):
    definitions = yaml.safe_load(config.read_text(encoding="utf-8"))["tweaks"]
    definitions[0]["requires_components"] = ["Hyper-V"]
    config.write_text(yaml.safe_dump({"tweaks": definitions}), encoding="utf-8")
    service = TweaksService(config, tmp_path / "state", registry=registry)
    service.save_preferences(service.profile(selected_tweak_ids=["test"]))
    monkeypatch.setattr("windows_tweaks.service.get_windows_components", lambda: [])

    preview = service.query()
    item = preview["registry"]["results"][0]

    assert item["compatibility"]["state"] == "component_absent"
    assert item["status"] == "skipped"
    assert all(value["status"] == "skipped" for value in item["values"])
    assert preview["registry"]["summary"]["skipped"] == 2
    compatibility = preview["registry"]["compatibility_summary"]
    assert compatibility["total_tweaks_checked"] == 1
    assert compatibility["states"]["component_absent"] == 1
    assert "Hyper-V" in compatibility["reasons"][0]

    result = service.apply(expected=preview)

    assert registry.writes == []
    assert result["registry"]["results"][0]["status"] == "skipped"
    assert result["registry"]["results"][0]["compatibility"]["state"] == "component_absent"
    assert result["registry"]["summary"]["skipped"] == 2
    assert result["registry"]["compatibility_summary"]["states"]["component_absent"] == 1


def test_apply_allows_compatibility_warnings(config, registry, tmp_path):
    definitions = yaml.safe_load(config.read_text(encoding="utf-8"))["tweaks"]
    definitions[0]["confidence"] = "review"
    config.write_text(yaml.safe_dump({"tweaks": definitions}), encoding="utf-8")
    service = TweaksService(config, tmp_path / "state", registry=registry)
    service.save_preferences(service.profile(selected_tweak_ids=["test"]))

    preview = service.query()

    assert preview["registry"]["results"][0]["compatibility"]["state"] == "warning"
    assert preview["registry"]["results"][0]["status"] == "pending"
    result = service.apply(expected=preview)
    assert result["registry"]["results"][0]["status"] == "applied"
    assert result["registry"]["compatibility_summary"]["states"]["warning"] == 1
    assert result["registry"]["results"][0]["compatibility"]["state"] == "warning"
    assert registry.writes


def test_service_changes_respect_preferences(tmp_path):
    backend = FakeMaintenance()
    service = TweaksService(
        state_dir=tmp_path / "state",
        services=backend,
    )

    with pytest.raises(ValueError, match="protected"):
        service.set_service("WSearch", "disable")


def test_app_data_analysis_summarizes_without_deleting(tmp_path):
    backend = FakeMaintenance()
    backend.analyze_app_data = lambda limit=30: [
        {
            "name": "Cache",
            "path": "C:\\Cache",
            "root": "Local",
            "size_bytes": 100,
            "file_count": 2,
            "kind": "known-cache",
            "safe_to_delete": True,
            "note": "Regenerable",
        },
        {
            "name": "Vendor",
            "path": "C:\\Vendor",
            "root": "Roaming",
            "size_bytes": 900,
            "file_count": 20,
            "kind": "application-data",
            "safe_to_delete": False,
            "note": "Application-owned",
        },
    ]
    service = TweaksService(
        state_dir=tmp_path / "state",
        maintenance=backend,
    )

    report = service.analyze_app_data()

    assert report["summary"] == {
        "items": 2,
        "total_bytes": 1000,
        "known_cache_bytes": 100,
    }


def test_visual_effect_changes_are_audited(tmp_path):
    backend = Mock()
    backend.list.return_value = [{
        "id": "window_shadows",
        "name": "Show shadows under windows",
        "description": "Window drop shadows",
        "enabled": True,
    }]
    service = TweaksService(
        state_dir=tmp_path / "state",
        visual_effects=backend,
    )

    assert service.list_visual_effects()["summary"] == {
        "effects": 1,
        "enabled": 1,
        "disabled": 0,
    }
    assert service.set_visual_effect("window_shadows", False) == {
        "id": "window_shadows",
        "enabled": False,
    }

    backend.set.assert_called_once_with("window_shadows", False)
    assert service.list_audit()["entries"][0]["operation"] == "visual_effect_changed"


def test_power_settings_are_audited(tmp_path):
    backend = Mock()
    backend.list.return_value = {
        "active_plan": "plan",
        "plans": [{"id": "plan", "name": "Balanced"}],
        "settings": [],
    }
    service = TweaksService(state_dir=tmp_path / "state", power_settings=backend)

    assert service.list_power_settings()["active_plan"] == "plan"
    service.set_power_plan("plan")
    service.set_power_timeout("sleep_timeout", 15, 10)

    backend.set_plan.assert_called_once_with("plan")
    backend.set_timeout.assert_called_once_with("sleep_timeout", 15, 10)
    assert [item["operation"] for item in service.list_audit()["entries"]] == [
        "power_timeout_changed",
        "power_plan_changed",
    ]


def test_registry_backup_export_import_and_audit(service, registry, tmp_path):
    backup = Path(service.apply()["registry"]["backup_path"])
    archive = tmp_path / "registry-backup.zip"
    exported = service.export_backup(backup, archive)
    assert exported["registry_values"] == 2 and archive.exists()
    imported = service.import_backup(archive)
    imported_path = Path(imported["backup_path"])
    assert (imported_path / "state.json").is_file()
    entries = service.list_audit()["entries"]
    assert [item["operation"] for item in entries[:2]] == [
        "registry_backup_imported",
        "registry_backup_exported",
    ]
    assert all("current" not in item["changes"] and "value" not in item["changes"]
               for item in entries)
    backups = service.list_backups()
    assert backups["backups"][0]["source"] == "imported"
    assert backups["backups"][0]["original_created_at"]
    assert backups["backups"][1]["source"] == "native"
    assert backups["backups"][0]["value_count"] == 2


def test_app_removal_history_keeps_identity_without_metadata(config, registry, tmp_path):
    class Apps:
        def list(self):
            return [{"name": "Contoso.Removable", "version": "1.0"}]

        def remove(self, name):
            return None

    service = TweaksService(
        config, tmp_path / "state", registry=registry, appx=Apps()
    )
    service.save_preferences(service.profile(selected_appx_names=["Contoso.Removable"]))
    service.apply()
    history = service.list_app_removals()
    assert history["removals"] == [{
        "timestamp": history["removals"][0]["timestamp"],
        "name": "Contoso.Removable",
        "result": "complete",
        "operation": "system_changes_applied",
        "scope": "all users",
        "backup_available": False,
        "rollback_available": False,
        "recovery": (
            "Reinstall only from Microsoft Store or another trusted package source; "
            "app data and availability are not guaranteed."
        ),
    }]


def test_registry_backups_are_limited_and_location_is_exposed(
    config, registry, tmp_path, monkeypatch
):
    monkeypatch.setenv("WT_BACKUP_LIMIT", "2")
    monkeypatch.setenv("WT_BACKUP_DIR", str(tmp_path / "shared-backups"))
    service = TweaksService(config, tmp_path / "state", registry=registry)
    service.save_preferences(service.profile(selected_tweak_ids=["test"]))
    for _ in range(3):
        service.apply()
    inventory = service.list_backups()
    assert len(inventory["backups"]) == 2
    assert inventory["location"] == str(tmp_path / "shared-backups")
    assert inventory["retention_limit"] == 2
    assert all(item["source"] == "native" for item in inventory["backups"])
    assert all(item["value_count"] == 2 for item in inventory["backups"])
    assert any(
        item["operation"] == "registry_backups_expired"
        for item in service.list_audit()["entries"]
    )


def test_query_dry_run_apply_and_restore(service, registry):
    result = service.query()
    assert result["registry"]["skipped_disabled"] == []
    assert result["registry"]["results"][0]["status"] == "pending"
    assert result["registry"]["results"][0]["values"][0]["current"] == {"encoding": "base64", "data": "AP8="}
    assert result["registry"]["results"][0]["values"][1]["exists"] is False
    preview = service.apply(dry_run=True)
    assert preview["registry"]["backup_path"] is None and not registry.writes
    assert service.list_backups()["backups"] == []

    result = service.apply()
    assert result["registry"]["results"][0]["status"] == "applied"
    assert all(
        value["verification"] in ("verified", "already_set")
        for value in result["registry"]["results"][0]["values"]
    )
    assert result["registry"]["results"][0]["rollback_available"]
    assert service.list_backups()["backups"][0]["complete"]
    assert registry.store[("HKEY_CURRENT_USER", "Software\\Example", "Existing")] == (1, 4)
    assert registry.store[("HKEY_CURRENT_USER", "Software\\Example", "New")] == ("new", 1)

    assert service.restore(Path(result["registry"]["backup_path"]))["restored"]
    assert registry.store == {("HKEY_CURRENT_USER", "Software\\Example", "Existing"): (b"\x00\xff", 3)}


def test_equal_data_with_wrong_type_is_updated_and_restored(service, registry):
    key = ("HKEY_CURRENT_USER", "Software\\Example", "Existing")
    registry.store[key] = (1, 11)
    result = service.query()["registry"]["results"][0]
    assert result["status"] == "pending"
    assert result["values"][0]["current_type"] == 11
    assert result["values"][0]["desired_type"] == 4
    result = service.apply()
    assert registry.store[key] == (1, 4)
    service.restore(Path(result["registry"]["backup_path"]))
    assert registry.store[key] == (1, 11)


def test_backup_read_failure_prevents_all_writes(service, registry):
    registry.read_error = "access denied"
    result = service.apply()
    assert result["registry"]["results"][0]["status"] == "failed"
    assert "access denied" in result["registry"]["results"][0]["error"]
    assert registry.writes == []
    assert service.list_backups()["backups"] == []


def test_unrestorable_backup_value_prevents_all_writes(service, registry):
    registry.store[("HKEY_CURRENT_USER", "Software\\Example", "Existing")] = (1, 1)
    with pytest.raises(ValueError, match="backup value"):
        service.apply()
    assert registry.writes == []
    assert service.list_backups()["backups"] == []


def test_incomplete_backup_prevents_all_writes(service, registry, monkeypatch):
    def fail(*args):
        raise OSError("disk full")
    monkeypatch.setattr("windows_tweaks.service.os.replace", fail)
    with pytest.raises(OSError, match="disk full"):
        service.apply()
    assert registry.writes == []
    assert not service.list_backups()["backups"][0]["complete"]


def test_invalid_or_conflicting_tweaks_fail_before_backup(service, registry, definitions, config):
    definitions[1]["disabled"] = False
    config.write_text(yaml.safe_dump({"tweaks": definitions}), encoding="utf-8")
    with pytest.raises(ValueError, match="invalid data"):
        service.apply(["test", "disabled"])
    definitions[1] = {
        **definitions[0], "id": "conflict",
        "values": [{"name": "existing", "value": 3, "type": "REG_DWORD"}],
    }
    config.write_text(yaml.safe_dump({"tweaks": definitions}), encoding="utf-8")
    with pytest.raises(ValueError, match="conflicting"):
        service.apply(["test", "conflict"])
    assert registry.writes == []
    assert service.list_backups()["backups"] == []


def test_invalid_backup_is_validated_before_restoration(service, registry, tmp_path):
    directory = tmp_path / "bad"
    directory.mkdir()
    snapshot = {"format": "windows-tweaks-registry-1", "values": [
        {"hive": "HKEY_CURRENT_USER", "subkey": "Example", "name": "A", "exists": True,
         "type": 4, "data": 2},
        {"hive": "HKEY_CURRENT_USER", "subkey": "Example", "name": "B", "exists": True,
         "type": 3, "data": {"encoding": "base64", "data": "not-base64"}},
    ]}
    (directory / "state.json").write_text(json.dumps(snapshot), encoding="utf-8")
    with pytest.raises(ValueError, match="binary"):
        service.restore(directory)
    assert not registry.writes
    snapshot["values"][1]["type"] = 4
    snapshot["values"][1]["data"] = "not a DWORD"
    (directory / "state.json").write_text(json.dumps(snapshot), encoding="utf-8")
    with pytest.raises(ValueError, match="backup value"):
        service.restore(directory)
    assert not registry.writes


def test_apply_surfaces_item_failure_with_backup(service, registry):
    registry.write_error = "access denied"
    result = service.apply()
    assert result["registry"]["backup_path"]
    item = result["registry"]["results"][0]
    assert item["status"] == "failed" and item["error"] == "access denied"
    assert item["values"] == [{"name": "Existing", "status": "failed", "error": "access denied"},
                              {"name": "New", "status": "skipped"}]
    assert result["registry"]["summary"]["failed"] == 1
    assert result["registry"]["summary"]["skipped"] == 1


def test_query_reports_failed_and_unread_values(service, registry):
    registry.read_error = "access denied"
    result = service.query()["registry"]
    assert result["results"][0]["values"] == [
        {"name": "Existing", "status": "failed", "error": "access denied"},
        {"name": "New", "status": "skipped"},
    ]
    assert result["summary"]["values_attempted"] == 1
    assert result["summary"]["failed"] == 1 and result["summary"]["skipped"] == 1


def test_apply_reports_values_written_before_failure(service, registry, monkeypatch):
    write = registry.write

    def fail_second(hive, subkey, name, data, kind):
        if name == "New":
            raise OSError("access denied")
        write(hive, subkey, name, data, kind)

    monkeypatch.setattr(registry, "write", fail_second)
    result = service.apply()["registry"]
    assert result["backup_path"]
    assert [value["status"] for value in result["results"][0]["values"]] == ["applied", "failed"]
    assert result["summary"]["applied"] == 1 and result["summary"]["failed"] == 1


def test_selected_ids_and_profile_preferences(service):
    assert service.query(["disabled"])["registry"]["skipped_disabled"] == ["disabled"]
    with pytest.raises(ValueError, match="Unknown tweak"):
        service.query(["unknown"])
    bundled = TweaksService()
    profile = bundled.profile()
    assert all(profile["preferences"].values())
    assert profile["selected_tweak_ids"] == []
    assert profile["selected_appx_names"] == []
    with pytest.raises(ValueError, match="use_onedrive"):
        bundled.profile(selected_tweak_ids=["privacy_onedrive_backup"])
    selected = bundled.profile({"use_onedrive": False}, ["privacy_onedrive_backup"])
    assert selected["selected_tweak_ids"] == ["privacy_onedrive_backup"]
    with pytest.raises(ValueError, match="Unsupported"):
        bundled.profile({"unknown": True})


class FakeAppx:
    def __init__(self):
        self.packages = [
            {"name": "Microsoft.BingNews"}, {"name": "microsoft.bingnews"},
            {"name": "Microsoft.BingNews.Extra"}, {"name": "Example.Other"},
            {"name": "Microsoft.WindowsStore"},
        ]
        self.removed = []
        self.error = None

    def list(self):
        return self.packages

    def remove(self, name):
        self.removed.append(name)
        if self.error:
            raise OSError(self.error)


def test_appx_inventory_cache_reuses_manifest_scan_and_can_be_invalidated(tmp_path):
    class Inventory:
        def __init__(self):
            self.calls = []

        def list(self, *, include_manifest=False):
            self.calls.append(include_manifest)
            return [{
                "name": "Contoso.App",
                "manifest_display_name": "Contoso" if include_manifest else "",
            }]

    backend = Inventory()
    service = TweaksService(state_dir=tmp_path / "state", appx=backend)

    first = service._appx_inventory(True)
    second = service._appx_inventory(True)

    assert first == second
    assert backend.calls == [True]
    service._invalidate_appx_inventory()
    service._appx_inventory(True)
    assert backend.calls == [True, True]


def test_appx_listing_reports_cache_age(tmp_path, monkeypatch):
    backend = type("Inventory", (), {
        "list": lambda self, **kwargs: [{"name": "Contoso.App"}],
    })()
    service = TweaksService(state_dir=tmp_path / "state", appx=backend)
    monkeypatch.setattr(Path, "home", lambda: tmp_path / "home")

    first = service.list_appx(include_manifest=True)
    second = service.list_appx(include_manifest=True)

    assert first["inventory_cache"]["cached"] is False
    assert second["inventory_cache"]["cached"] is True
    assert second["inventory_cache"]["ttl_seconds"] == 300


def test_registry_inventory_cache_reuses_reads_and_refreshes(config, registry, tmp_path):
    reads = 0
    original_read = registry.read

    def counted_read(*args, **kwargs):
        nonlocal reads
        reads += 1
        return original_read(*args, **kwargs)

    registry.read = counted_read
    service = TweaksService(config, tmp_path / "state", registry=registry)
    service.save_preferences(service.profile())

    service.query(all_registry=True)
    after_first = reads
    service.query(all_registry=True)
    assert reads == after_first

    service.query(all_registry=True, refresh_registry=True)
    assert reads > after_first


def test_service_inventory_cache_falls_back_when_refresh_fails(tmp_path):
    backend = FakeMaintenance()
    calls = 0

    def list_services():
        nonlocal calls
        calls += 1
        if calls > 1:
            raise OSError("service inventory failed")
        return [{
            "name": "WSearch",
            "display_name": "Windows Search",
            "description": "Search indexer",
            "state": "Stopped",
            "start_mode": "Disabled",
            "delayed_auto": False,
            "dependencies": [],
            "service_type": "Win32OwnProcess",
        }]

    backend.list_services = list_services
    service = TweaksService(state_dir=tmp_path / "state", services=backend)

    assert service.list_services()["items"][0]["start_mode"] == "Disabled"
    first = service.list_services(refresh=True)
    assert first["cached"] is True
    assert first["items"][0]["start_mode"] == "Disabled"


def test_appx_first_observation_is_marked_new_once(tmp_path, monkeypatch):
    backend = type("Inventory", (), {
        "list": lambda self, **kwargs: [{"name": "Contoso.App"}],
    })()
    monkeypatch.setattr(Path, "home", lambda: tmp_path / "home")
    service = TweaksService(state_dir=tmp_path / "state", appx=backend)

    first = service.list_appx()
    second = service.list_appx()

    assert first["packages"][0]["is_new"] is True
    assert second["packages"][0]["is_new"] is True
    assert second["packages"][0]["first_seen_at"] == first["packages"][0]["first_seen_at"]


def test_appx_firewall_actions_are_audited(tmp_path):
    backend = Mock()
    backend.firewall.side_effect = [
        {"name": "Contoso.App", "blocked": False, "executables": [], "rules": []},
        {"name": "Contoso.App", "blocked": True},
    ]
    service = TweaksService(state_dir=tmp_path / "state", appx=backend)

    assert service.list_app_firewall("Contoso.App")["blocked"] is False
    assert service.set_app_firewall("Contoso.App", True)["blocked"] is True
    backend.firewall.assert_called_with("Contoso.App", blocked=True)
    assert service.list_audit()["entries"][0]["operation"] == "appx_firewall_changed"


def test_appx_inventory_cache_tracks_requested_detail_level(tmp_path):
    class Inventory:
        def __init__(self):
            self.calls = []

        def list(self, *, include_manifest=False):
            self.calls.append(include_manifest)
            return [{"name": "Contoso.App", "detailed": include_manifest}]

    backend = Inventory()
    service = TweaksService(state_dir=tmp_path / "state", appx=backend)

    service._appx_inventory(True)
    assert service._appx_inventory(False)[0]["detailed"] is False
    assert service._appx_inventory(False)[0]["detailed"] is False
    assert backend.calls == [True, False]


def test_combined_query_apply_and_rerun(config, registry, tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "home", lambda: tmp_path / "home")
    backend = FakeAppx()
    service = TweaksService(config, tmp_path / "state", registry=registry, appx=backend)
    service.save_preferences(service.profile(selected_tweak_ids=["test"], selected_appx_names=["Microsoft.BingNews"]))
    preview = service.query()
    assert preview["registry"]["results"][0]["status"] == "pending"
    assert preview["appx"]["results"] == [{"name": "Microsoft.BingNews", "status": "pending"}]
    assert not registry.writes and not backend.removed
    result = service.apply(expected=preview)
    assert result["registry"]["backup_path"]
    assert result["appx"]["results"] == [{"name": "Microsoft.BingNews", "status": "removed"}]
    backend.packages = [item for item in backend.packages if item["name"].casefold() != "microsoft.bingnews"]
    rerun = service.apply()
    assert rerun["registry"]["results"][0]["status"] == "already_set"
    assert rerun["registry"]["backup_path"]
    assert rerun["appx"]["results"] == [{"name": "Microsoft.BingNews", "status": "absent"}]
    assert backend.removed == ["Microsoft.BingNews"]


def test_appx_only_apply_has_no_registry_backup(config, registry, tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "home", lambda: tmp_path / "home")
    backend = FakeAppx()
    service = TweaksService(config, tmp_path / "state", registry=registry, appx=backend)
    service.save_preferences(service.profile(selected_appx_names=["Microsoft.BingNews"]))
    result = service.apply()
    assert result["registry"]["backup_path"] is None
    assert not result["appx"]["backup_available"]
    assert result["appx"]["results"][0]["status"] == "removed"
    assert not registry.writes


def test_changed_preview_aborts_before_mutations(config, registry, tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "home", lambda: tmp_path / "home")
    backend = FakeAppx()
    service = TweaksService(config, tmp_path / "state", registry=registry, appx=backend)
    service.save_preferences(service.profile(selected_tweak_ids=["test"], selected_appx_names=["Microsoft.BingNews"]))
    preview = service.query()
    backend.packages = []
    with pytest.raises(ValueError, match="changed"):
        service.apply(expected=preview)
    assert not registry.writes and not backend.removed
    assert service.list_backups()["backups"] == []


def test_registry_failure_skips_selected_apps(config, registry, tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "home", lambda: tmp_path / "home")
    backend = FakeAppx()
    service = TweaksService(config, tmp_path / "state", registry=registry, appx=backend)
    service.save_preferences(service.profile(selected_tweak_ids=["test"], selected_appx_names=["Microsoft.BingNews"]))
    registry.write_error = "access denied"
    result = service.apply()
    assert result["registry"]["backup_path"]
    assert result["registry"]["results"][0]["status"] == "failed"
    assert result["appx"]["results"][0]["status"] == "skipped"
    assert not backend.removed


def test_new_appx_protection_blocks_all_changes(config, registry, tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "home", lambda: tmp_path / "home")
    backend = FakeAppx()
    service = TweaksService(config, tmp_path / "state", registry=registry, appx=backend)
    service.save_preferences(service.profile(selected_tweak_ids=["test"], selected_appx_names=["Microsoft.BingNews"]))
    policy = Path.home() / ".config" / "windows-tweaks" / "appx-protected.yaml"
    policy.parent.mkdir(parents=True)
    policy.write_text("patterns: ['Microsoft.BingNews']", encoding="utf-8")
    result = service.apply()
    assert result["appx"]["results"][0]["status"] == "failed"
    assert result["registry"]["results"][0]["status"] == "skipped"
    assert result["registry"]["summary"]["values_attempted"] == 2
    assert result["registry"]["summary"]["skipped"] == 2
    assert not registry.writes and not backend.removed
    assert service.list_backups()["backups"] == []


def test_appx_refresh_failure_reports_registry_backup(config, registry, tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "home", lambda: tmp_path / "home")
    backend = FakeAppx()
    original_list = backend.list
    calls = []

    def failing_refresh():
        calls.append(True)
        if len(calls) > 1:
            raise OSError("AppX query failed")
        return original_list()

    backend.list = failing_refresh
    service = TweaksService(config, tmp_path / "state", registry=registry, appx=backend)
    service.save_preferences(service.profile(selected_tweak_ids=["test"], selected_appx_names=["Microsoft.BingNews"]))
    result = service.apply()
    assert result["registry"]["backup_path"] and registry.writes
    assert result["appx"]["results"][0] == {
        "name": "Microsoft.BingNews", "status": "failed", "error": "AppX query failed",
    }
    assert not backend.removed


def test_appx_classification_removal_and_duplicate_names(tmp_path, monkeypatch, appx_patterns):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    backend = FakeAppx()
    service = TweaksService(appx=backend)
    packages = service.list_appx()["packages"]
    assert [item["classification"] for item in packages] == [
        "candidate", "candidate", "candidate", "other", "protected",
    ]
    service.save_preferences(service.profile(selected_appx_names=["Microsoft.BingNews"]))
    with pytest.raises(ValueError, match="protected"):
        service.profile(selected_appx_names=["Microsoft.WindowsStore"])
    assert service.apply()["appx"]["results"][0]["status"] == "removed"
    assert backend.removed == ["Microsoft.BingNews"]
    backend.error = "access denied"
    result = service.apply()
    assert result["appx"]["results"] == [{"name": "Microsoft.BingNews", "status": "failed", "error": "access denied"}]
    assert backend.removed == ["Microsoft.BingNews", "Microsoft.BingNews"]


def test_appx_invalid_protection_fails_closed(tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    local = tmp_path / ".config" / "windows-tweaks" / "appx-protected.yaml"
    local.parent.mkdir(parents=True)
    local.write_text("patterns: [", encoding="utf-8")
    backend = FakeAppx()
    with pytest.raises(ValueError, match="Invalid YAML"):
        TweaksService(appx=backend).list_appx()
    assert backend.removed == []


def test_missing_bundled_protection_fails_closed_even_with_local_rules(tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    local = tmp_path / ".config" / "windows-tweaks" / "appx-protected.yaml"
    local.parent.mkdir(parents=True)
    local.write_text("patterns: [Example.*]", encoding="utf-8")
    from windows_tweaks import service as module
    original = module._data_file
    monkeypatch.setattr(module, "_data_file",
                        lambda name: tmp_path / "missing.yaml" if name == "appx-protected.yaml" else original(name))
    with pytest.raises(FileNotFoundError):
        TweaksService(appx=FakeAppx()).list_appx()


def test_appx_powershell_uses_exact_escaped_name_and_surfaces_errors():
    with patch("windows_tweaks.windows.subprocess.run") as run:
        run.return_value = subprocess.CompletedProcess([], 3, "", "Package not found")
        with pytest.raises(OSError, match="Package not found"):
            Appx().remove("Example.O'Brien*")
        command = run.call_args.args[0][-1]
        assert "'Example.O''Brien*'" in command
        assert "$_.Name -ieq $name" in command
        assert "-ErrorAction Stop" in command


def test_appx_inspection_parses_package_and_manifest_metadata():
    output = json.dumps([
        {"Name": "Example.App", "PackageFullName": "Example.App_1", "PackageFamilyName": "Example_family",
         "Publisher": "Example", "PublisherId": "publisher", "Version": "1.0", "Architecture": "X64",
         "InstallLocation": "C:\\Apps\\Example", "Status": "Ok", "IsFramework": False,
         "InstallSizeBytes": 1048576, "InstallFileCount": 25,
         "InstalledAt": "2027-01-01T00:00:00Z", "DataSizeBytes": 524288,
         "DataLocations": [{"name": "LocalState", "path": "C:\\Data",
                            "size_bytes": 524288, "file_count": 4}],
         "PackageUsers": [{"user": "S-1-5-21", "state": "Installed"}],
         "ManifestDisplayName": "Example", "ManifestDescription": "Description", "ManifestLogo": "logo.png",
         "ManifestPublisherDisplayName": "Example Publisher",
         "OSMinVersion": "10.0.19041.0", "OSMaxVersionTested": "10.0.26100.0",
         "Applications": [{"id": "App"}], "Dependencies": [{"name": "Framework"}],
         "Capabilities": ["internetClient", "runFullTrust"],
         "Extensions": ["windows.startupTask"]},
        {"Name": "Example.Failed", "ManifestError": "Access denied"},
    ])
    with patch("windows_tweaks.windows.subprocess.run") as run:
        run.return_value = subprocess.CompletedProcess([], 0, output, "")
        packages = Appx().list(include_manifest=True)
        command = run.call_args.args[0][-1]
    assert "Get-AppxPackageManifest -Package $p.PackageFullName -ErrorAction Stop" in command
    assert packages[0]["package_full_name"] == "Example.App_1"
    assert packages[0]["family"] == "Example_family" and packages[0]["is_framework"] is False
    assert packages[0]["applications"] == [{"id": "App"}]
    assert packages[0]["dependencies"] == [{"name": "Framework"}]
    assert packages[0]["install_size_bytes"] == 1048576
    assert packages[0]["data_locations"][0]["size_bytes"] == 524288
    assert packages[0]["manifest_publisher_display_name"] == "Example Publisher"
    assert packages[0]["capabilities"] == ["internetClient", "runFullTrust"]
    assert packages[1]["manifest_error"] == "Access denied"


def test_appx_live_sampling_parses_usage_metrics():
    output = json.dumps({
        "running": True,
        "process_count": 2,
        "memory_bytes": 4096,
        "cpu_percent": 3.5,
        "package_bytes": 8192,
        "data_bytes": 2048,
        "sampled_at": "2027-01-01T00:00:00Z",
    })
    with patch("windows_tweaks.windows.subprocess.run") as run:
        run.return_value = subprocess.CompletedProcess([], 0, output, "")
        result = Appx().live_details("Example.App")

    assert result["cpu_percent"] == 3.5
    assert result["package_bytes"] == 8192
    assert "Start-Sleep -Milliseconds 1000" in run.call_args.args[0][-1]


def test_appx_firewall_queries_and_reverses_rules():
    with patch("windows_tweaks.windows.subprocess.run") as run:
        run.side_effect = [
            subprocess.CompletedProcess(
                [],
                0,
                json.dumps({
                    "executables": [r"C:\Apps\Example.exe"],
                    "rules": [{
                        "name": "Windows Tweaks - Block Example.App - 1",
                        "enabled": True,
                        "action": "Block",
                        "program": r"C:\Apps\Example.exe",
                    }],
                }),
                "",
            ),
            subprocess.CompletedProcess([], 0, '"ok"', ""),
            subprocess.CompletedProcess([], 0, '"ok"', ""),
        ]
        appx = Appx()

        state = appx.firewall("Example.App")
        assert state["blocked"] is True
        assert appx.firewall("Example.App", blocked=True)["blocked"] is True
        assert appx.firewall("Example.App", blocked=False)["blocked"] is False
        scripts = [call.args[0][-1] for call in run.call_args_list]
        assert "New-NetFirewallRule" in scripts[1]
        assert "Remove-NetFirewallRule" in scripts[2]


def test_appx_live_history_persists_and_filters_by_range(tmp_path):
    backend = Mock()
    recent = {
        "sampled_at": datetime.now(timezone.utc).isoformat(),
        "cpu_percent": 2.5,
    }
    old = {
        "sampled_at": (datetime.now(timezone.utc) - timedelta(days=20)).isoformat(),
        "cpu_percent": 1.0,
    }
    backend.live_details.return_value = recent
    service = TweaksService(state_dir=tmp_path / "state", appx=backend)

    service.inspect_appx_live("Contoso.App")
    history = service.list_app_live_history(["Contoso.App"], 7)
    assert history["samples"]["Contoso.App"] == [recent]

    path = service._app_live_history_path()
    path.write_text(json.dumps({"Contoso.App": [recent, old]}), encoding="utf-8")
    assert len(service.list_app_live_history(["Contoso.App"], 30)["samples"]["Contoso.App"]) == 2


def test_appx_inspection_rejects_malformed_manifest_data():
    with patch("windows_tweaks.windows.subprocess.run") as run:
        run.return_value = subprocess.CompletedProcess([], 0, '[{"Name":"Example.App","Applications":{}}]', "")
        with pytest.raises(ValueError, match="malformed manifest"):
            Appx().list(include_manifest=True)


@pytest.mark.parametrize("output", ["", "not json", '[{"Name": "Good"}, 1]', '[{"Name": ""}]'])
def test_appx_rejects_malformed_powershell_data(output):
    with patch("windows_tweaks.windows.subprocess.run") as run:
        run.return_value = subprocess.CompletedProcess([], 0, output, "")
        with pytest.raises(ValueError):
            Appx().list()
