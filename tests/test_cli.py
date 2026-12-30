import json
from pathlib import Path

import pytest
import yaml
from click.testing import CliRunner

from windows_tweaks import cli
from windows_tweaks.service import TweaksService


@pytest.mark.parametrize("args", [
    ["query"], ["apply"], ["profile"], ["appx", "list"],
    ["backups", "list"], ["backups", "restore", "backup"],
])
def test_all_commands_require_first_run_setup(args, tmp_path, monkeypatch):
    monkeypatch.setenv("WT_STATE_DIR", str(tmp_path / "state"))
    result = CliRunner().invoke(cli.main, args)
    assert result.exit_code != 0
    assert "wintweaks setup" in result.output


def test_help_and_version_remain_available_before_setup(tmp_path, monkeypatch):
    monkeypatch.setenv("WT_STATE_DIR", str(tmp_path / "state"))
    runner = CliRunner()
    assert runner.invoke(cli.main, ["--help"]).exit_code == 0
    assert runner.invoke(cli.main, ["--version"]).exit_code == 0
    result = runner.invoke(cli.main, [])
    assert result.exit_code == 0 and "|  |__|  ||    |" in result.output


def test_banner_and_version_show_environment_without_contaminating_json(config, registry, tmp_path, monkeypatch):
    monkeypatch.setenv("WT_ENV", "testing")
    monkeypatch.setattr(cli, "distribution_version", lambda name: "5.1.2")
    service = TweaksService(config, tmp_path / "state", registry=registry)
    service.save_preferences(service.profile())
    monkeypatch.setattr(cli, "TweaksService", lambda path=None: service)
    runner = CliRunner()
    result = runner.invoke(cli.main, ["query"])
    assert result.exit_code == 0, result.output
    box = result.output.splitlines()[:9]
    assert box[0] == box[-1] and box[0].startswith("+") and box[0].endswith("+")
    assert len({len(line) for line in box}) == 1
    assert all(line.startswith("| ") and line.endswith(" |") for line in box[1:-1])
    assert "|  |__|  ||    |" in box[2] and r"\_/\_/" in box[-2]
    assert "5.1.2 (testing)" in result.output
    result = runner.invoke(cli.main, ["query", "--json"])
    assert result.exit_code == 0, result.output
    assert "registry" in json.loads(result.output)
    result = runner.invoke(cli.main, ["--version"])
    assert result.exit_code == 0 and "5.1.2 (testing)" in result.output


@pytest.mark.parametrize("flag", ["--execute", "--y", "--yes"])
def test_apply_execution_flags_skip_confirmation(config, registry, tmp_path, monkeypatch, flag):
    service = TweaksService(config, tmp_path / "state", registry=registry)
    service.save_preferences(service.profile(selected_tweak_ids=["test"]))
    monkeypatch.setattr(cli, "TweaksService", lambda path=None: service)
    result = CliRunner().invoke(cli.main, ["apply", flag, "--json"])
    assert result.exit_code == 0, result.output
    assert json.loads(result.output)["registry"]["backup_path"]
    assert registry.writes


def test_query_json_and_human_output(config, registry, tmp_path, monkeypatch):
    instance = TweaksService(config, tmp_path, registry=registry)
    instance.save_preferences(instance.profile(selected_tweak_ids=["test"]))
    monkeypatch.setattr(cli, "TweaksService", lambda path=None: TweaksService(path, tmp_path, registry=registry))
    runner = CliRunner()
    result = runner.invoke(cli.main, ["query", "--config", str(config), "--json"])
    assert result.exit_code == 0, result.output
    data = json.loads(result.output)["registry"]
    assert data["results"][0]["values"][1]["exists"] is False
    assert data["results"][0]["status"] == "pending" and data["summary"]["pending"] == 2
    assert "differs" not in data["summary"]
    result = runner.invoke(cli.main, ["query", "--config", str(config)])
    assert result.exit_code == 0, result.output
    assert "test" in result.output and "pending" in result.output and "Existing" in result.output
    assert "skipped_disabled" not in result.output


def test_query_reports_disabled_tweaks_only_when_present(config, registry, tmp_path, monkeypatch):
    service = TweaksService(config, tmp_path / "state", registry=registry)
    service.save_preferences(service.profile())
    monkeypatch.setattr(cli, "TweaksService", lambda path=None: service)
    profile = tmp_path / "profile.json"
    profile.write_text(json.dumps({"selected_tweak_ids": ["disabled"]}), encoding="utf-8")
    runner = CliRunner()
    result = runner.invoke(cli.main, ["query", "--profile", str(profile)])
    assert result.exit_code == 0, result.output
    assert "Disabled registry tweaks skipped: disabled" in result.output
    result = runner.invoke(cli.main, ["query", "--profile", str(profile), "--json"])
    assert json.loads(result.output)["registry"]["skipped_disabled"] == ["disabled"]


def test_query_reg_inspects_unselected_and_protected_values(config, definitions, registry, tmp_path, monkeypatch):
    definitions.append({
        "id": "privacy_onedrive_backup", "description": "OneDrive", "category": "privacy",
        "hive": "HKEY_CURRENT_USER", "subkey": "Software\\OneDrive",
        "values": [{"name": "Enabled", "type": "REG_DWORD", "value": 0}],
    })
    config.write_text(yaml.safe_dump({"tweaks": definitions}), encoding="utf-8")
    registry.store[("HKEY_CURRENT_USER", "Software\\Example", "Existing")] = (1, 4)
    registry.store[("HKEY_CURRENT_USER", "Software\\OneDrive", "Enabled")] = (0, 11)
    service = TweaksService(config, tmp_path / "state", registry=registry)
    service.save_preferences(service.profile(selected_tweak_ids=["test"]))
    monkeypatch.setattr(cli, "TweaksService", lambda path=None: service)
    runner = CliRunner()
    result = runner.invoke(cli.main, ["query", "--reg", "--json"])
    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    assert set(data) == {"registry"}
    summary = data["registry"]["summary"]
    assert summary["tweaks_checked"] == 2 and summary["values_attempted"] == 3
    assert summary["already_set"] == 1 and summary["differs"] == 2
    assert "pending" not in summary
    assert summary["disabled_tweaks_skipped"] == 1
    selected, protected = data["registry"]["results"]
    assert selected["selected_for_apply"] and not protected["selected_for_apply"]
    assert protected["protected_by"] == ["use_onedrive"]
    assert [value["status"] for value in selected["values"]] == ["already_set", "differs"]
    assert protected["status"] == protected["values"][0]["status"] == "differs"
    assert protected["values"][0]["current"] == protected["values"][0]["desired"]
    assert protected["values"][0]["current_type"] != protected["values"][0]["desired_type"]
    assert not registry.writes
    result = runner.invoke(cli.main, ["query", "--reg"])
    assert result.exit_code == 0, result.output
    assert "HKEY_CURRENT_USER\\Software\\Example" in result.output
    assert "Existing: 1 (REG_DWORD) -> 1 (REG_DWORD) [already_set]" in result.output
    assert "New: (not set) -> new (REG_SZ) [differs]" in result.output
    assert "Disabled registry tweaks skipped: disabled" in result.output
    assert "does not mean a change is selected" in result.output


def test_apply_reports_each_value_and_idempotent_rerun(config, registry, tmp_path, monkeypatch):
    registry.store[("HKEY_CURRENT_USER", "Software\\Example", "Existing")] = (1, 4)
    service = TweaksService(config, tmp_path / "state", registry=registry)
    service.save_preferences(service.profile(selected_tweak_ids=["test"]))
    monkeypatch.setattr(cli, "TweaksService", lambda path=None: service)
    runner = CliRunner()
    first = runner.invoke(cli.main, ["apply", "--execute"])
    assert first.exit_code == 0, first.output
    assert "Existing: already_set" in first.output and "New: applied" in first.output
    assert len(registry.writes) == 1
    second = runner.invoke(cli.main, ["apply", "--execute", "--json"])
    assert second.exit_code == 0, second.output
    data = json.loads(second.output)["registry"]
    assert [item["status"] for item in data["results"][0]["values"]] == ["already_set", "already_set"]
    assert data["summary"]["values_attempted"] == 2 and data["summary"]["already_set"] == 2
    assert len(registry.writes) == 1 and len(service.list_backups()["backups"]) == 2


def test_query_appx_displays_all_package_metadata_and_counts(config, registry, tmp_path, monkeypatch):
    class Apps:
        def list(self, *, include_manifest=False):
            assert include_manifest
            return [
                {"name": "Microsoft.BingNews", "family": "Bing_family", "publisher": "Microsoft",
                 "package_full_name": "Bing_full", "version": "1.0", "is_framework": False,
                 "manifest_display_name": "News", "applications": [{"id": "App"}], "dependencies": []},
                {"name": "Microsoft.WindowsStore", "family": "Store_family", "publisher": "Microsoft",
                 "package_full_name": "Store_full", "version": "2.0", "is_framework": False,
                 "manifest_display_name": "Store", "applications": [], "dependencies": []},
            ]

    monkeypatch.setattr(Path, "home", lambda: tmp_path / "home")
    service = TweaksService(config, tmp_path / "state", registry=registry, appx=Apps())
    service.save_preferences(service.profile(selected_appx_names=["Microsoft.BingNews"]))
    monkeypatch.setattr(cli, "TweaksService", lambda path=None: service)
    runner = CliRunner()
    result = runner.invoke(cli.main, ["query", "--appx", "--json"])
    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    assert set(data) == {"appx"}
    assert data["appx"]["summary"]["packages_found"] == 2
    assert data["appx"]["summary"]["protected"] == 1
    packages = data["appx"]["packages"]
    assert packages[0]["selected_for_removal"] and not packages[1]["selected_for_removal"]
    assert packages[1]["classification"] == "protected"
    assert packages[0]["applications"] == [{"id": "App"}]
    result = runner.invoke(cli.main, ["query", "--appx"])
    assert result.exit_code == 0, result.output
    assert "family: Bing_family" in result.output and "package_full_name: Store_full" in result.output
    assert "manifest_display_name: News" in result.output and "selected_for_removal" in result.output
    result = runner.invoke(cli.main, ["query", "--reg", "--appx", "--json"])
    assert result.exit_code == 0, result.output
    assert set(json.loads(result.output)) == {"registry", "appx"}
    assert not registry.writes


def test_query_appx_reports_manifest_failures(config, registry, tmp_path, monkeypatch):
    class Apps:
        def list(self, *, include_manifest=False):
            assert include_manifest
            return [{"name": "Example.App", "manifest_error": "Access denied"}]

    monkeypatch.setattr(Path, "home", lambda: tmp_path / "home")
    service = TweaksService(config, tmp_path / "state", registry=registry, appx=Apps())
    service.save_preferences(service.profile())
    monkeypatch.setattr(cli, "TweaksService", lambda path=None: service)
    result = CliRunner().invoke(cli.main, ["query", "--appx", "--json"])
    assert result.exit_code == 1
    data = json.loads(result.output)["appx"]
    assert data["packages"][0]["manifest_error"] == "Access denied"
    assert data["summary"]["packages_found"] == 1 and data["summary"]["manifest_errors"] == 1


def test_cli_confirmation_and_failure_exit(config, registry, monkeypatch, tmp_path):
    class Apps:
        def list(self):
            return [{"name": "Microsoft.BingNews"}]

        def remove(self, name):
            raise AssertionError("App removal should not run")

    service = TweaksService(config, tmp_path, registry=registry, appx=Apps())
    service.save_preferences(service.profile(selected_tweak_ids=["test"], selected_appx_names=["Microsoft.BingNews"]))
    monkeypatch.setattr(cli, "TweaksService", lambda path=None: service)
    runner = CliRunner()
    declined = runner.invoke(cli.main, ["apply"], input="n\n")
    assert declined.exit_code != 0
    assert "not backed up" in declined.output
    assert "Microsoft.BingNews" in declined.output and "test" in declined.output
    assert "Proposed changes" in declined.output
    assert "no registry backup was created" in declined.output
    assert not registry.writes
    no_confirmation = runner.invoke(cli.main, ["apply", "--json"])
    assert no_confirmation.exit_code != 0 and "--yes" in no_confirmation.output
    registry.write_error = "access denied"
    failed = runner.invoke(cli.main, ["apply", "--yes", "--json"])
    assert failed.exit_code != 0 and "access denied" in failed.output
    assert json.loads(failed.output)["appx"]["results"][0]["status"] == "skipped"


def test_combined_apply_json_and_dry_run(config, registry, monkeypatch, tmp_path):
    class Apps:
        def __init__(self):
            self.removed = []

        def list(self):
            return [{"name": "Microsoft.BingNews"}]

        def remove(self, name):
            assert registry.writes
            self.removed.append(name)

    backend = Apps()
    service = TweaksService(config, tmp_path, registry=registry, appx=backend)
    service.save_preferences(service.profile(selected_tweak_ids=["test"], selected_appx_names=["Microsoft.BingNews"]))
    monkeypatch.setattr(cli, "TweaksService", lambda path=None: service)
    runner = CliRunner()
    preview = runner.invoke(cli.main, ["apply", "--dry-run", "--json"])
    assert preview.exit_code == 0, preview.output
    data = json.loads(preview.output)
    assert data["dry_run"] and data["registry"]["results"][0]["status"] == "pending"
    assert data["appx"]["results"][0]["status"] == "pending"
    assert not registry.writes and not backend.removed

    applied = runner.invoke(cli.main, ["apply", "--yes", "--json"])
    assert applied.exit_code == 0, applied.output
    data = json.loads(applied.output)
    assert data["registry"]["backup_path"] and data["appx"]["results"][0]["status"] == "removed"
    assert backend.removed == ["Microsoft.BingNews"]


def test_profile_file_and_invalid_selection(tmp_path, monkeypatch):
    monkeypatch.setenv("WT_STATE_DIR", str(tmp_path / "state"))
    service = TweaksService()
    service.save_preferences(service.profile())
    runner = CliRunner()
    path = tmp_path / "profile.json"
    result = runner.invoke(cli.main, ["profile", "--output", str(path), "--json"])
    assert result.exit_code == 0, result.output
    assert json.loads(result.output)["selected_tweak_ids"] == json.loads(path.read_text())["selected_tweak_ids"]
    path.write_text(json.dumps({"selected_tweak_ids": ["unknown"]}), encoding="utf-8")
    result = runner.invoke(cli.main, ["apply", "--dry-run", "--profile", str(path), "--json"])
    assert result.exit_code != 0 and "Unknown tweak" in result.output


def test_dry_run_does_not_need_admin(config, registry, tmp_path, monkeypatch):
    instance = TweaksService(config, tmp_path, registry=registry)
    instance.save_preferences(instance.profile(selected_tweak_ids=["test"]))
    monkeypatch.setattr(cli, "TweaksService", lambda path=None: TweaksService(path, tmp_path, registry=registry))
    monkeypatch.setattr(cli, "_require_admin", lambda: (_ for _ in ()).throw(AssertionError("unexpected admin check")))
    result = CliRunner().invoke(cli.main, ["apply", "--dry-run", "--config", str(config), "--json"])
    assert result.exit_code == 0, result.output
    assert not registry.writes


def test_noninteractive_apply_requires_setup_without_changes(config, registry, tmp_path, monkeypatch):
    monkeypatch.setattr(cli, "TweaksService", lambda path=None: TweaksService(path, tmp_path, registry=registry))
    result = CliRunner().invoke(cli.main, ["apply", "--json"])
    assert result.exit_code != 0 and "wintweaks setup" in result.output
    assert not registry.writes


def test_apply_without_selections_explains_noop_without_confirmation(config, registry, tmp_path, monkeypatch):
    service = TweaksService(config, tmp_path / "state", registry=registry)
    service.save_preferences(service.profile())
    monkeypatch.setattr(cli, "TweaksService", lambda path=None: service)
    monkeypatch.setattr(cli, "_require_admin", lambda: (_ for _ in ()).throw(AssertionError("unexpected admin check")))
    result = CliRunner().invoke(cli.main, ["apply"])
    assert result.exit_code == 0, result.output
    assert "No changes are selected" in result.output
    assert "wintweaks setup" in result.output
    assert "Apply these changes?" not in result.output
    assert not registry.writes and service.list_backups()["backups"] == []
    result = CliRunner().invoke(cli.main, ["apply", "--json"])
    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    assert data["registry"]["results"] == [] and data["appx"]["results"] == []
    assert not data["dry_run"]


def test_apply_with_only_disabled_profile_reports_skipped(config, registry, tmp_path, monkeypatch):
    service = TweaksService(config, tmp_path / "state", registry=registry)
    service.save_preferences(service.profile())
    monkeypatch.setattr(cli, "TweaksService", lambda path=None: service)
    profile = tmp_path / "profile.json"
    profile.write_text(json.dumps({"selected_tweak_ids": ["disabled"]}), encoding="utf-8")
    result = CliRunner().invoke(cli.main, ["apply", "--profile", str(profile)])
    assert result.exit_code == 0, result.output
    assert "Disabled registry tweaks: disabled" in result.output
    assert "No changes were made" in result.output
    assert not registry.writes


def test_appx_table_includes_description(monkeypatch):
    class Service:
        def preferences(self):
            return {}

        def list_appx(self, category):
            return {"packages": [{"name": "Example.App", "description": "Example application",
                                  "classification": "candidate"}]}
    monkeypatch.setattr(cli, "TweaksService", Service)
    result = CliRunner().invoke(cli.main, ["appx", "list"])
    assert result.exit_code == 0, result.output
    assert "Example application" in result.output
