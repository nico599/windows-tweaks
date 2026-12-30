"""Tests for the central v2 service and CLI."""

import json
import subprocess
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest
import yaml
from click.testing import CliRunner

from windows_tweaks.appx import AppxPackage
from windows_tweaks.core.registry import HKEY_CURRENT_USER, RegistryValue
from windows_tweaks.registry import operations
from windows_tweaks.state import StateManager
from windows_tweaks.v2 import TweaksService
from windows_tweaks.v2_cli import main


@pytest.fixture
def definitions():
    return [
        {
            "id": "enabled",
            "description": "Enabled tweak",
            "category": "privacy",
            "hive": "HKEY_CURRENT_USER",
            "subkey": "Software\\Example",
            "values": [
                {"name": "Existing", "value": 1, "type": "REG_DWORD"},
                {"name": "New", "value": "new", "type": "REG_SZ"},
            ],
        },
        {
            "id": "disabled",
            "description": "Disabled tweak",
            "category": "security",
            "hive": "HKEY_CURRENT_USER",
            "subkey": "Software\\Example",
            "values": [{"name": "Invalid", "value": "not a list", "type": "REG_MULTI_SZ"}],
            "disabled": True,
        },
    ]


@pytest.fixture
def config(tmp_path, definitions):
    path = tmp_path / "tweaks.yaml"
    path.write_text(yaml.safe_dump({"tweaks": definitions}), encoding="utf-8")
    return path


@pytest.fixture
def fake_registry(monkeypatch, tmp_path):
    store = {(HKEY_CURRENT_USER, "Software\\Example", "Existing"): (b"\x00\xff", 3)}

    class FakeRegistry:
        def __init__(self, hive):
            self.hive = hive
            self.last_error = 0

        def get_value(self, subkey, name):
            data = store.get((self.hive, subkey, name))
            if data is None:
                self.last_error = 2
                return None
            self.last_error = 0
            return RegistryValue(name, *data)

        def exists(self, subkey):
            return True

        def set_value(self, subkey, name, data, vtype):
            types = {"REG_DWORD": 4, "REG_SZ": 1}
            store[(self.hive, subkey, name)] = (data, types.get(vtype, vtype))
            return True

        def delete_value(self, subkey, name):
            del store[(self.hive, subkey, name)]
            return True

    monkeypatch.setattr(operations, "Registry", FakeRegistry)
    monkeypatch.setenv("WT_STATE_DIR", str(tmp_path / "state"))
    monkeypatch.setattr(operations, "_state_manager", StateManager(str(tmp_path / "state")))
    return store


def test_query_apply_backup_restore_and_binary_report(config, fake_registry, tmp_path):
    service = TweaksService(config)
    query = service.query()
    assert query["skipped_disabled"] == ["disabled"]
    values = query["results"][0]["values"]
    assert values[0]["current_value"] == {"encoding": "base64", "data": "AP8="}
    assert values[1]["exists"] is False
    assert query["results"][0]["current_value"]["New"] is None

    dry_run = service.apply(dry_run=True)
    assert dry_run["backup_path"] is None
    assert fake_registry[(HKEY_CURRENT_USER, "Software\\Example", "Existing")] == (b"\x00\xff", 3)
    assert service.list_backups()["backups"] == []

    applied = service.apply()
    assert applied["results"][0]["status"] == "applied"
    assert len(service.list_backups()["backups"]) == 1
    assert fake_registry[(HKEY_CURRENT_USER, "Software\\Example", "Existing")] == (1, 4)
    assert fake_registry[(HKEY_CURRENT_USER, "Software\\Example", "New")] == ("new", 1)

    service.restore_backup(Path(applied["backup_path"]))
    assert fake_registry == {(HKEY_CURRENT_USER, "Software\\Example", "Existing"): (b"\x00\xff", 3)}

    report = tmp_path / "report.json"
    service.save_query(report)
    assert service.load_query(report)["results"][0]["values"] == values
    report.write_text(json.dumps(query["results"]), encoding="utf-8")
    assert service.load_query(report)["results"] == query["results"]


def test_validation_and_backup_failure_prevent_writes(config, definitions, fake_registry, monkeypatch):
    service = TweaksService(config)
    definitions[1]["disabled"] = False
    config.write_text(yaml.safe_dump({"tweaks": definitions}), encoding="utf-8")
    with pytest.raises(ValueError, match="invalid data"):
        service.apply()
    assert len(fake_registry) == 1
    assert service.list_backups()["backups"] == []

    definitions[1]["disabled"] = True
    config.write_text(yaml.safe_dump({"tweaks": definitions}), encoding="utf-8")
    monkeypatch.setattr(operations, "backup_tweaks", lambda _: (_ for _ in ()).throw(OSError("disk full")))
    with pytest.raises(operations.BackupError, match="disk full"):
        service.apply()
    assert len(fake_registry) == 1


def test_same_data_with_wrong_registry_type_is_corrected_and_restored(config, fake_registry):
    key = (HKEY_CURRENT_USER, "Software\\Example", "Existing")
    fake_registry[key] = (1, 1)
    service = TweaksService(config)
    result = service.query()["results"][0]
    assert result["status"] == "pending"
    assert result["values"][0]["current_type"] == 1
    assert result["values"][0]["desired_type"] == 4
    applied = service.apply()
    assert fake_registry[key] == (1, 4)
    service.restore_backup(Path(applied["backup_path"]))
    assert fake_registry[key] == (1, 1)


def test_conflicting_writes_are_rejected_before_backup(config, definitions, fake_registry):
    conflict = dict(definitions[0])
    conflict["id"] = "conflict"
    conflict["values"] = [{"name": "existing", "value": 2, "type": "REG_DWORD"}]
    definitions.append(conflict)
    config.write_text(yaml.safe_dump({"tweaks": definitions}), encoding="utf-8")
    with pytest.raises(ValueError, match="conflicting registry values"):
        TweaksService(config).apply()
    assert len(fake_registry) == 1


def test_profile_rejects_unknown_conflicting_and_malformed_selections(config, tmp_path):
    service = TweaksService(config)
    profile = tmp_path / "profile.json"
    profile.write_text(json.dumps({"selected_tweak_ids": ["unknown"]}), encoding="utf-8")
    with pytest.raises(ValueError, match="unknown"):
        service.query(profile)
    profile.write_text(json.dumps({"selected_tweak_ids": ["enabled"], "excluded_tweak_ids": ["enabled"]}), encoding="utf-8")
    with pytest.raises(ValueError, match="both selected and excluded"):
        service.query(profile)
    profile.write_text(json.dumps({"selected_tweak_ids": "enabled"}), encoding="utf-8")
    with pytest.raises(ValueError, match="list of strings"):
        service.query(profile)
    profile.write_text(json.dumps({"selected_tweak_ids": [], "excluded_tweak_ids": ["unknown"]}), encoding="utf-8")
    with pytest.raises(ValueError, match="unknown"):
        service.query(profile)


def test_invalid_config_fails_before_registry_access(config, fake_registry):
    config.write_text("tweaks: [", encoding="utf-8")
    with pytest.raises(ValueError, match="Invalid YAML"):
        TweaksService(config).apply()
    assert len(fake_registry) == 1


def test_enabled_tweak_without_values_is_rejected(config, definitions, fake_registry):
    definitions[0]["values"] = []
    config.write_text(yaml.safe_dump({"tweaks": definitions}), encoding="utf-8")
    with pytest.raises(ValueError, match="no registry values"):
        TweaksService(config).apply()
    assert len(fake_registry) == 1


def test_generated_profile_roundtrip_and_preferences(tmp_path, monkeypatch):
    monkeypatch.setattr(operations, "query_tweaks", lambda tweaks: [])
    service = TweaksService()
    profile = service.generate_profile({"use_onedrive": True, "disable_all_telemetry": True})
    assert "privacy_onedrive_backup" not in profile["selected_tweak_ids"]
    assert "use_office_365" not in profile["preferences"]
    path = tmp_path / "profile.json"
    path.write_text(json.dumps(profile), encoding="utf-8")
    enabled, disabled = service._tweaks(path)
    assert set(profile["selected_tweak_ids"]) == {item.id for item in enabled} | set(disabled)
    with pytest.raises(ValueError, match="Unsupported"):
        service.generate_profile({"use_xbox": True})


def _package(name):
    return AppxPackage(name=name, publisher="", family="", version="1", install_location="",
                       is_system=False, is_non_business=False, architecture="x64")


def test_appx_lists_and_removes_only_exact_unprotected_package(monkeypatch, tmp_path):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    packages = [_package("Microsoft.BingNews"), _package("Microsoft.BingNews.Extra"),
                _package("Microsoft.WindowsStore")]
    monkeypatch.setattr("windows_tweaks.appx.AppxManager.list_all_packages", lambda _: packages)
    with patch("windows_tweaks.appx.subprocess.run") as run:
        run.return_value = subprocess.CompletedProcess([], 0, "", "")
        service = TweaksService()
        assert [p["name"] for p in service.list_appx("bloatware")["packages"]] == ["Microsoft.BingNews"]
        with pytest.raises(ValueError, match="not found"):
            service.remove_appx("Microsoft.Bing")
        with pytest.raises(ValueError, match="protected"):
            service.remove_appx("Microsoft.WindowsStore")
        result = service.remove_appx("microsoft.bingnews")
        assert result["status"] == "removed"
        assert result["backup_available"] is False
        assert "$_.Name -ieq $name" in run.call_args.args[0][-1]


def test_appx_protection_config_fails_closed(monkeypatch, tmp_path):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    local = tmp_path / ".config" / "windows-tweaks" / "appx-protected.yaml"
    local.parent.mkdir(parents=True)
    local.write_text("patterns: [", encoding="utf-8")
    with pytest.raises(ValueError, match="Invalid YAML"):
        TweaksService().list_appx()


def test_bulk_removal_deduplicates_names_and_reports_failure(monkeypatch, tmp_path):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    monkeypatch.setattr("windows_tweaks.appx.AppxManager.list_all_packages",
                        lambda _: [_package("Microsoft.BingNews"), _package("microsoft.bingnews")])
    with patch("windows_tweaks.appx.subprocess.run") as run:
        run.return_value = subprocess.CompletedProcess([], 1, "", "access denied")
        result = TweaksService().remove_bloatware()
    assert len(result["results"]) == 1
    assert result["results"][0]["status"] == "failed"
    assert result["results"][0]["error"] == "access denied"
    assert run.call_count == 1


def test_cli_confirmation_json_and_failure_exit(monkeypatch):
    runner = CliRunner()
    remove = lambda self, name: {"name": name, "status": "failed", "error": "access denied"}
    monkeypatch.setattr(TweaksService, "remove_appx", remove)
    declined = runner.invoke(main, ["appx", "remove", "Example"], input="n\n")
    assert declined.exit_code != 0
    no_confirmation = runner.invoke(main, ["appx", "remove", "Example", "--json"])
    assert no_confirmation.exit_code != 0
    assert "--yes" in no_confirmation.output
    failed = runner.invoke(main, ["appx", "remove", "Example", "--yes", "--json"])
    assert failed.exit_code == 1
    assert json.loads(failed.output)["error"] == "access denied"


def test_cli_requires_pre_elevated_terminal(monkeypatch):
    import windows_tweaks.v2_cli as cli

    monkeypatch.setattr(cli, "os", SimpleNamespace(name="nt"))
    monkeypatch.setattr(cli, "_is_admin", lambda: False)
    result = CliRunner().invoke(main, ["appx", "remove", "Example", "--yes", "--json"])
    assert result.exit_code == 1
    assert "elevated terminal" in result.output
    assert "HKCU" in result.output


def test_cli_profile_and_report_json(tmp_path, config, fake_registry):
    runner = CliRunner()
    output = tmp_path / "profile.json"
    result = runner.invoke(main, ["profile", "--output", str(output), "--json"])
    assert result.exit_code == 0, result.output
    assert json.loads(result.output)["selected_tweak_ids"] == json.loads(output.read_text())["selected_tweak_ids"]
    query = runner.invoke(main, ["query", "--config", str(config), "--json"])
    assert query.exit_code == 0, query.output
    assert json.loads(query.output)["results"][0]["values"][1]["exists"] is False
    table = runner.invoke(main, ["query", "--config", str(config)])
    assert table.exit_code == 0, table.output
    assert "enabled" in table.output and "pending" in table.output


def test_appx_query_uses_package_family_name(monkeypatch):
    with patch("windows_tweaks.appx.subprocess.run") as run:
        run.return_value = subprocess.CompletedProcess([], 0, "[]", "")
        from windows_tweaks.appx import AppxManager
        AppxManager().list_all_packages()
    assert "$_.PackageFamilyName" in run.call_args.args[0][-1]
