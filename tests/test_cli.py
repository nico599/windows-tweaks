import json
import os
from pathlib import Path

import pytest
import yaml
from click.testing import CliRunner

from windows_tweaks import cli
from windows_tweaks.service import TweaksService


def output_table(output, label="results"):
    lines = output.splitlines()
    start = lines.index(f"  {label}:") + 1
    end = next(index for index in range(start, len(lines)) if lines[index].startswith("    └"))
    table = lines[start:end + 1]
    groups, group = [], []
    for line in table:
        if line.startswith("    │"):
            group.append(line.split("│")[1:-1])
        elif group:
            groups.append(["".join(row[index].strip() for row in group) for index in range(len(group[0]))])
            group = []
    return table, groups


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


@pytest.mark.parametrize("output_format", ["json", "yaml"])
def test_update_output_and_confirmation_without_setup(monkeypatch, output_format):
    status = {"installation": "editable", "branch": "main", "current_branch": "main",
              "current_commit": "old", "remote_commit": "new",
              "revisions_differ": True, "worktree_clean": True}
    checks, updates = [], []

    def check(branch):
        checks.append(branch)
        return {**status, "branch": branch}

    def update(branch, expected, *, include_diagnostics=False):
        updates.append((branch, expected, include_diagnostics))
        return {**expected, "updated": True}

    def fail_if_setup_is_read(*args, **kwargs):
        pytest.fail("update must not read setup preferences")

    monkeypatch.setattr(cli, "TweaksService", fail_if_setup_is_read)
    monkeypatch.setattr(cli.updater, "check_update", check)
    monkeypatch.setattr(cli.updater, "update", update)
    runner = CliRunner()
    parse = json.loads if output_format == "json" else yaml.safe_load
    result = runner.invoke(cli.main, ["update", "--dry-run", "--branch", "dev", "--output", output_format])
    assert result.exit_code == 0, result.output
    assert parse(result.output)["dry_run"] is True and checks[-1] == "dev"
    assert not updates
    result = runner.invoke(cli.main, ["update", "--output", output_format])
    assert result.exit_code != 0 and "--yes" in result.output and not updates
    result = runner.invoke(cli.main, ["update", "--yes", "--output", output_format])
    assert result.exit_code == 0, result.output
    assert parse(result.output)["updated"] is True
    assert updates == [("main", status, False)] and checks[-1] == "main"


def test_update_text_confirmation_can_be_declined(monkeypatch):
    status = {"branch": "main", "current_branch": "main", "current_commit": "old",
              "remote_commit": "new", "revisions_differ": True, "worktree_clean": True}
    monkeypatch.setattr(cli.updater, "check_update", lambda branch: status)
    monkeypatch.setattr(cli.updater, "update", lambda *args, **kwargs: pytest.fail("update was not confirmed"))
    result = CliRunner().invoke(cli.main, ["update"], input="n\n")
    assert result.exit_code != 0 and "Aborted" in result.output
    assert "fast-forward" in result.output


def test_update_notice_copy_is_actionable_and_preserves_dirty_warning():
    status = {
        "branch": "dev",
        "current_commit": "a" * 40,
        "remote_commit": "b" * 40,
        "revisions_differ": True,
        "worktree_clean": False,
    }
    lines = cli._update_notice_lines(status)
    assert "Update available on dev" in lines[0]
    assert "wintweaks update --branch dev --dry-run" in lines[1]
    assert "local checkout has changes" in lines[2]


def test_update_text_is_concise_and_verbose_diagnostics_are_optional(monkeypatch):
    status = {"branch": "main", "current_branch": "main", "current_commit": "a" * 40,
              "remote_commit": "b" * 40, "revisions_differ": True, "worktree_clean": True}
    monkeypatch.setattr(cli.updater, "check_update", lambda branch: status)

    def update(branch, expected, *, include_diagnostics=False):
        result = {**expected, "updated": True}
        if include_diagnostics:
            result["installer_output"] = {"stdout": "build details", "stderr": ""}
        return result

    monkeypatch.setattr(cli.updater, "update", update)
    runner = CliRunner()
    result = runner.invoke(cli.main, ["update", "--yes"])
    assert result.exit_code == 0, result.output
    assert "Checking main" in result.output and "Update complete" in result.output
    assert "installer_output" not in result.output and "build details" not in result.output
    result = runner.invoke(cli.main, ["update", "--yes", "--verbose"])
    assert result.exit_code == 0 and "build details" in result.output


@pytest.mark.parametrize("launcher", [
    r"C:\Python\Scripts\wintweaks.exe",
    r"C:\Python\Scripts\wintweaks",
    r"C:\Python\Scripts\wintweaks-script.py",
])
def test_windows_running_launcher_is_rejected_before_update(monkeypatch, launcher):
    status = {"branch": "dev", "current_branch": "dev", "current_commit": "a" * 40,
              "remote_commit": "b" * 40, "revisions_differ": True, "worktree_clean": True}
    monkeypatch.setattr(cli.updater, "check_update", lambda branch: status)
    monkeypatch.setattr(cli.updater, "update", lambda *args, **kwargs: pytest.fail("update must not run"))
    monkeypatch.setattr(cli.sys, "platform", "win32")
    monkeypatch.setattr(cli.sys, "argv", [launcher])
    result = CliRunner().invoke(cli.main, ["update", "--branch", "dev", "--yes"])
    assert result.exit_code != 0 and "No changes were made" in result.output
    assert "python -m windows_tweaks.cli update --branch dev" in result.output


def test_windows_module_update_is_allowed_inside_wintweaks_folder(monkeypatch):
    status = {"branch": "dev", "current_branch": "dev", "current_commit": "a" * 40,
              "remote_commit": "b" * 40, "revisions_differ": True, "worktree_clean": True}
    monkeypatch.setattr(cli.updater, "check_update", lambda branch: status)
    monkeypatch.setattr(cli.updater, "update",
                        lambda branch, expected, **kwargs: {**expected, "updated": True})
    monkeypatch.setattr(cli.sys, "platform", "win32")
    monkeypatch.setattr(cli.sys, "argv", [r"C:\wintweaks\src\windows_tweaks\cli.py"])
    result = CliRunner().invoke(cli.main, ["update", "--branch", "dev", "--yes", "--output", "json"])
    assert result.exit_code == 0, result.output
    assert json.loads(result.output)["updated"] is True


def test_update_failure_shows_diagnostics_only_when_requested(monkeypatch):
    status = {"branch": "main", "current_branch": "main", "current_commit": "a" * 40,
              "remote_commit": "b" * 40, "revisions_differ": True, "worktree_clean": True}
    monkeypatch.setattr(cli.updater, "check_update", lambda branch: status)

    def fail(*args, **kwargs):
        raise cli.updater.UpdateError("Checkout advanced; install failed", details="long installer output")

    monkeypatch.setattr(cli.updater, "update", fail)
    runner = CliRunner()
    result = runner.invoke(cli.main, ["update", "--yes"])
    assert result.exit_code != 0 and "Checkout advanced; install failed" in result.output
    assert "long installer output" not in result.output
    result = runner.invoke(cli.main, ["update", "--yes", "--verbose"])
    assert result.exit_code != 0 and "long installer output" in result.output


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
    assert box[0] == "┌" + "─" * (len(box[0]) - 2) + "┐"
    assert box[-1] == "└" + "─" * (len(box[-1]) - 2) + "┘"
    assert len({len(line) for line in box}) == 1
    assert all(line.startswith("│ ") and line.endswith(" │") for line in box[1:-1])
    assert "|  |__|  ||    |" in box[2] and r"\_/\_/" in box[-2]
    assert "5.1.2 (testing)" in result.output
    result = runner.invoke(cli.main, ["query", "--output", "json"])
    assert result.exit_code == 0, result.output
    assert "registry" in json.loads(result.output)
    result = runner.invoke(cli.main, ["--version"])
    assert result.exit_code == 0 and "5.1.2 (testing)" in result.output


@pytest.mark.parametrize("flag", ["--execute", "--y", "--yes"])
def test_apply_execution_flags_skip_confirmation(config, registry, tmp_path, monkeypatch, flag):
    service = TweaksService(config, tmp_path / "state", registry=registry)
    service.save_preferences(service.profile(selected_tweak_ids=["test"]))
    monkeypatch.setattr(cli, "TweaksService", lambda path=None: service)
    result = CliRunner().invoke(cli.main, ["apply", flag, "--output", "json"])
    assert result.exit_code == 0, result.output
    assert json.loads(result.output)["registry"]["backup_path"]
    assert registry.writes


def test_query_json_and_human_output(config, registry, tmp_path, monkeypatch):
    instance = TweaksService(config, tmp_path, registry=registry)
    instance.save_preferences(instance.profile(selected_tweak_ids=["test"]))
    monkeypatch.setattr(cli, "TweaksService", lambda path=None: TweaksService(path, tmp_path, registry=registry))
    runner = CliRunner()
    result = runner.invoke(cli.main, ["query", "--config", str(config), "--output", "json"])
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
    result = runner.invoke(cli.main, ["query", "--profile", str(profile), "--output", "json"])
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
    monkeypatch.setattr(cli.shutil, "get_terminal_size", lambda fallback: os.terminal_size((200, 24)))
    runner = CliRunner()
    result = runner.invoke(cli.main, ["query", "--reg", "--output", "json"])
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
    assert "┌" in result.output and "┬" in result.output and "┼" in result.output
    assert "Selected" in result.output and "Protected" in result.output
    assert "privacy_onedrive_backup" in result.output and "use_onedrive" in result.output
    test_row = next(line for line in result.output.splitlines() if "│ test " in line)
    protected_row = next(line for line in result.output.splitlines() if "privacy_onedrive_backup" in line)
    assert "│ yes " in test_row and "│ no " in protected_row
    assert "HKEY_CURRENT_USER\\Software\\Example" not in result.output
    assert "Disabled registry tweaks skipped: disabled" in result.output
    assert "does not mean a change is selected" in result.output
    assert "Use --details" in result.output
    explicit_text = runner.invoke(cli.main, ["query", "--reg", "--output", "text"])
    assert explicit_text.exit_code == 0 and explicit_text.output == result.output
    result = runner.invoke(cli.main, ["query", "--reg", "--details"])
    assert result.exit_code == 0, result.output
    table, rows = output_table(result.output)
    assert sum(line.startswith("    ┌") for line in result.output.splitlines()) == 1
    assert rows[0] == ["Tweak / key", "Value", "Current", "Configured", "Status", "Selected", "Protected"]
    assert rows[1] == [
        "testHKEY_CURRENT_USER\\Software\\Example", "Existing",
        "1 (REG_DWORD)", "1 (REG_DWORD)", "already_set", "yes", "no"
    ]
    assert rows[2] == [
        "testHKEY_CURRENT_USER\\Software\\Example", "New",
        "(not set)", "new (REG_SZ)", "differs", "yes", "no"
    ]
    assert rows[3] == [
        "privacy_onedrive_backupHKEY_CURRENT_USER\\Software\\OneDrive", "Enabled",
        "0 (REG_QWORD)", "0 (REG_DWORD)", "differs", "no", "use_onedrive"
    ]
    assert len(rows) == 4 and len({cli._width(line) for line in table}) == 1
    preview = runner.invoke(cli.main, ["query"])
    assert preview.exit_code == 0
    assert "Existing: 1 (REG_DWORD) -> 1 (REG_DWORD) [already_set]" in preview.output
    assert "New: (not set) -> new (REG_SZ) [pending]" in preview.output
    for output_format, decode in (("json", json.loads), ("yaml", yaml.safe_load)):
        result = runner.invoke(cli.main, ["query", "--reg", "--details", "--output", output_format])
        assert result.exit_code == 0 and decode(result.output) == data


def test_apply_reports_each_value_and_idempotent_rerun(config, registry, tmp_path, monkeypatch):
    registry.store[("HKEY_CURRENT_USER", "Software\\Example", "Existing")] = (1, 4)
    service = TweaksService(config, tmp_path / "state", registry=registry)
    service.save_preferences(service.profile(selected_tweak_ids=["test"]))
    monkeypatch.setattr(cli, "TweaksService", lambda path=None: service)
    runner = CliRunner()
    first = runner.invoke(cli.main, ["apply", "--execute"])
    assert first.exit_code == 0, first.output
    preview, outcome = first.output.rsplit("\nregistry:\n", 1)
    _, preview_rows = output_table(preview)
    assert preview_rows[0] == ["Tweak / key", "Value", "Current", "Configured", "Status"]
    assert preview_rows[1][1:] == ["Existing", "1 (REG_DWORD)", "1 (REG_DWORD)", "already_set"]
    assert preview_rows[2][1:] == ["New", "(not set)", "new (REG_SZ)", "pending"]
    _, outcome_rows = output_table(outcome)
    assert outcome_rows[0] == ["Tweak / key", "Value", "Status"]
    assert outcome_rows[1][1:] == ["Existing", "already_set"]
    assert outcome_rows[2][1:] == ["New", "applied"]
    assert len(registry.writes) == 1
    second = runner.invoke(cli.main, ["apply", "--execute", "--output", "json"])
    assert second.exit_code == 0, second.output
    data = json.loads(second.output)["registry"]
    assert [item["status"] for item in data["results"][0]["values"]] == ["already_set", "already_set"]
    assert data["summary"]["values_attempted"] == 2 and data["summary"]["already_set"] == 2
    assert len(registry.writes) == 1 and len(service.list_backups()["backups"]) == 2


def test_apply_text_tables_preserve_failures_and_backup(config, registry, tmp_path, monkeypatch):
    class Apps:
        def list(self):
            return [{"name": "Microsoft.BingNews"}]

        def remove(self, name):
            raise AssertionError("App removal should not run")

    service = TweaksService(config, tmp_path / "state", registry=registry, appx=Apps())
    service.save_preferences(service.profile(selected_tweak_ids=["test"], selected_appx_names=["Microsoft.BingNews"]))
    monkeypatch.setattr(cli, "TweaksService", lambda path=None: service)
    monkeypatch.setattr(cli.shutil, "get_terminal_size", lambda fallback: os.terminal_size((200, 24)))
    registry.write_error = "access denied"
    result = CliRunner().invoke(cli.main, ["apply", "--execute"])
    assert result.exit_code == 1
    outcome = result.output.rsplit("\nregistry:\n", 1)[1]
    registry_output, appx_output = outcome.split("\nappx:\n", 1)
    _, registry_rows = output_table(registry_output)
    assert registry_rows[1][1:] == ["Existing", "failed: access denied"]
    assert registry_rows[2][1:] == ["New", "skipped"]
    _, appx_rows = output_table(appx_output)
    assert appx_rows[1] == ["Microsoft.BingNews", "skipped", "Registry changes failed"]
    backup = service.list_backups()["backups"][0]["path"]
    assert backup in registry_output and not registry.writes


def test_apply_preflight_failure_is_tabular_without_backup(config, registry, tmp_path, monkeypatch):
    service = TweaksService(config, tmp_path / "state", registry=registry)
    service.save_preferences(service.profile(selected_tweak_ids=["test"]))
    monkeypatch.setattr(cli, "TweaksService", lambda path=None: service)
    registry.read_error = "access denied"
    result = CliRunner().invoke(cli.main, ["apply", "--execute"])
    assert result.exit_code == 1
    _, rows = output_table(result.output)
    assert rows[0] == ["Tweak / key", "Value", "Status"]
    assert rows[1][1:] == ["Existing", "failed: access denied"]
    assert rows[2][1:] == ["New", "skipped"]
    assert not registry.writes and service.list_backups()["backups"] == []


def test_query_appx_displays_all_package_metadata_and_counts(config, registry, tmp_path, monkeypatch):
    class Apps:
        def __init__(self):
            self.manifest_requests = []

        def list(self, *, include_manifest=False):
            self.manifest_requests.append(include_manifest)
            packages = [
                {"name": "Microsoft.BingNews", "family": "Bing_family", "publisher": "Microsoft",
                 "package_full_name": "Bing_full", "version": "1.0", "is_framework": False},
                {"name": "Microsoft.WindowsStore", "family": "Store_family", "publisher": "Microsoft",
                 "package_full_name": "Store_full", "version": "2.0", "is_framework": False},
            ]
            if include_manifest:
                packages[0].update(manifest_display_name="News", applications=[{"id": "App"}], dependencies=[])
                packages[1].update(manifest_display_name="Store", applications=[], dependencies=[])
            return packages

    monkeypatch.setattr(Path, "home", lambda: tmp_path / "home")
    apps = Apps()
    service = TweaksService(config, tmp_path / "state", registry=registry, appx=apps)
    service.save_preferences(service.profile(selected_appx_names=["Microsoft.BingNews", "Example.Missing"]))
    monkeypatch.setattr(cli, "TweaksService", lambda path=None: service)
    monkeypatch.setattr(cli.shutil, "get_terminal_size", lambda fallback: os.terminal_size((200, 24)))
    runner = CliRunner()
    result = runner.invoke(cli.main, ["query", "--appx", "--output", "json"])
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
    assert apps.manifest_requests[-1] is False
    assert "AppX manifests were not checked" in result.output
    assert "Microsoft.BingNews" in result.output and "Microsoft.WindowsStore" in result.output
    assert "Category" in result.output and "Selected" in result.output and "Protected" in result.output
    assert "manifest_errors:" not in result.output and "manifest_display_name:" not in result.output
    result = runner.invoke(cli.main, ["query", "--appx", "--details"])
    assert result.exit_code == 0, result.output
    assert apps.manifest_requests[-1] is True
    table, rows = output_table(result.output, "packages")
    assert sum(line.startswith("    ┌") for line in result.output.splitlines()) == 1
    assert rows[0] == ["App", "Category", "Selected", "Protected", "Status", "Details"]
    assert rows[1][:5] == ["Microsoft.BingNews", packages[0]["classification"], "yes", "no", "pending"]
    assert "family: Bing_family" in rows[1][5] and "manifest_display_name: News" in rows[1][5]
    assert '"id": "App"' in rows[1][5] and "dependencies: []" in rows[1][5]
    assert rows[2][:5] == ["Microsoft.WindowsStore", "protected", "no", "system", "-"]
    assert "package_full_name: Store_full" in rows[2][5]
    assert rows[3][:5] == ["Example.Missing", "-", "yes", "-", "absent"]
    assert len(rows) == 4 and len({cli._width(line) for line in table}) == 1
    result = runner.invoke(cli.main, ["query", "--appx", "--output", "yaml"])
    assert result.exit_code == 0, result.output
    assert apps.manifest_requests[-1] is True
    assert yaml.safe_load(result.output) == data
    result = runner.invoke(cli.main, ["query", "--appx", "--output", "json"])
    assert result.exit_code == 0, result.output
    assert json.loads(result.output) == data
    for output_format, decode in (("json", json.loads), ("yaml", yaml.safe_load)):
        result = runner.invoke(cli.main, ["query", "--appx", "--details", "--output", output_format])
        assert result.exit_code == 0 and decode(result.output) == data
    result = runner.invoke(cli.main, ["query", "--reg", "--appx"])
    assert result.exit_code == 0, result.output
    assert "Tweak" in result.output and "Category" in result.output
    assert "registry:" in result.output and "appx:" in result.output
    assert apps.manifest_requests[-1] is False
    result = runner.invoke(cli.main, ["query", "--reg", "--appx", "--details"])
    assert result.exit_code == 0, result.output
    registry_output, appx_output = result.output.split("\nappx:\n", 1)
    assert sum(line.startswith("    ┌") for line in registry_output.splitlines()) == 1
    _, appx_rows = output_table(appx_output, "packages")
    assert sum(line.startswith("    ┌") for line in appx_output.splitlines()) == 1
    assert "manifest_display_name: News" in appx_rows[1][5] and apps.manifest_requests[-1] is True
    result = runner.invoke(cli.main, ["query", "--reg", "--appx", "--output", "json"])
    assert result.exit_code == 0, result.output
    combined = json.loads(result.output)
    assert set(combined) == {"registry", "appx"}
    result = runner.invoke(cli.main, ["query", "--reg", "--appx", "--output", "yaml"])
    assert result.exit_code == 0 and yaml.safe_load(result.output) == combined
    assert not registry.writes


def test_query_rejects_retired_and_invalid_output_options(config, registry, tmp_path, monkeypatch):
    service = TweaksService(config, tmp_path / "state", registry=registry)
    service.save_preferences(service.profile())
    monkeypatch.setattr(cli, "TweaksService", lambda path=None: service)
    result = CliRunner().invoke(cli.main, ["query", "--json"])
    assert result.exit_code != 0
    assert "No such option" in result.output and "--json" in result.output
    result = CliRunner().invoke(cli.main, ["query", "--output", "xml"])
    assert result.exit_code != 0 and "Invalid value" in result.output


def test_query_table_wraps_unicode_and_surfaces_errors(config, definitions, registry, tmp_path, monkeypatch):
    tweak_id = "非常に長い設定" * 8
    definitions[0]["id"] = tweak_id
    config.write_text(yaml.safe_dump({"tweaks": definitions}, allow_unicode=True), encoding="utf-8")
    registry.read_error = "Access denied\t错误"
    service = TweaksService(config, tmp_path / "state", registry=registry)
    service.save_preferences(service.profile())
    monkeypatch.setattr(cli, "TweaksService", lambda path=None: service)
    monkeypatch.setattr(cli.shutil, "get_terminal_size", lambda fallback: os.terminal_size((64, 24)))
    result = CliRunner().invoke(cli.main, ["query", "--reg"])
    assert result.exit_code == 1
    lines = result.output.splitlines()
    start = lines.index("  results:") + 1
    end = next(index for index in range(start, len(lines)) if lines[index].startswith("    └"))
    table = lines[start:end + 1]
    assert all(cli._width(line) <= 64 for line in table)
    assert len({cli._width(line) for line in table}) == 1
    assert "".join(line.split("│")[1].strip() for line in table[3:-1]) == tweak_id
    errors = "".join(line.split("│")[-2].strip() for line in table[3:-1])
    assert "Accessdenied\\x09错误" in errors.replace(" ", "")
    assert not registry.writes

    machine = CliRunner().invoke(cli.main, ["query", "--reg", "--output", "yaml"])
    assert machine.exit_code == 1
    data = yaml.safe_load(machine.output)
    assert data["registry"]["results"][0]["error"] == registry.read_error
    assert data["registry"]["summary"]["failed"] == 1

    details = CliRunner().invoke(cli.main, ["query", "--reg", "--details"])
    assert details.exit_code == 1
    table, rows = output_table(details.output)
    assert all(cli._width(line) <= 64 for line in table)
    assert len({cli._width(line) for line in table}) == 1
    assert len(rows) == 3
    assert rows[1][1:4] == ["Existing", "(unavailable)", "(unavailable)"]
    assert rows[1][4].replace(" ", "") == "failed:Accessdenied\\x09错误"
    assert rows[2][1:5] == ["New", "(unavailable)", "(unavailable)", "skipped"]


def test_registry_details_wrap_default_name_and_long_values(config, definitions, registry, tmp_path, monkeypatch):
    definitions[0]["values"] = [{"name": "", "value": "長い値" * 20 + "\tend", "type": "REG_SZ"}]
    config.write_text(yaml.safe_dump({"tweaks": definitions}, allow_unicode=True), encoding="utf-8")
    service = TweaksService(config, tmp_path / "state", registry=registry)
    service.save_preferences(service.profile())
    monkeypatch.setattr(cli, "TweaksService", lambda path=None: service)
    monkeypatch.setattr(cli.shutil, "get_terminal_size", lambda fallback: os.terminal_size((64, 24)))
    result = CliRunner().invoke(cli.main, ["query", "--reg", "--details"])
    assert result.exit_code == 0, result.output
    table, rows = output_table(result.output)
    assert all(cli._width(line) <= 64 for line in table)
    assert len({cli._width(line) for line in table}) == 1
    assert len(rows) == 2
    assert rows[1][0] == "testHKEY_CURRENT_USER\\Software\\Example"
    assert rows[1][1] == "(Default)"
    assert rows[1][2].replace(" ", "") == "(notset)"
    assert rows[1][3].replace(" ", "") == "長い値" * 20 + "\\x09end(REG_SZ)"
    assert rows[1][4:] == ["differs", "no", "no"]


def test_query_appx_reports_manifest_failures(config, registry, tmp_path, monkeypatch):
    class Apps:
        def list(self, *, include_manifest=False):
            assert include_manifest
            return [{"name": "Example.App", "manifest_error": "Access denied"}]

    monkeypatch.setattr(Path, "home", lambda: tmp_path / "home")
    service = TweaksService(config, tmp_path / "state", registry=registry, appx=Apps())
    service.save_preferences(service.profile())
    monkeypatch.setattr(cli, "TweaksService", lambda path=None: service)
    monkeypatch.setattr(cli.shutil, "get_terminal_size", lambda fallback: os.terminal_size((64, 24)))
    result = CliRunner().invoke(cli.main, ["query", "--appx", "--output", "json"])
    assert result.exit_code == 1
    data = json.loads(result.output)["appx"]
    assert data["packages"][0]["manifest_error"] == "Access denied"
    assert data["summary"]["packages_found"] == 1 and data["summary"]["manifest_errors"] == 1
    result = CliRunner().invoke(cli.main, ["query", "--appx", "--details"])
    assert result.exit_code == 1
    table, rows = output_table(result.output, "packages")
    assert all(cli._width(line) <= 64 for line in table)
    assert len({cli._width(line) for line in table}) == 1
    assert "manifest_error:Accessdenied" in rows[1][5].replace(" ", "")
    result = CliRunner().invoke(cli.main, ["query", "--appx", "--output", "yaml"])
    assert result.exit_code == 1 and yaml.safe_load(result.output)["appx"] == data


def test_appx_detail_table_preserves_protected_selection_failure(config, registry, tmp_path, monkeypatch):
    class Apps:
        def list(self, *, include_manifest=False):
            return [{"name": "Example.App", "version": "1"}, {"name": "example.app", "version": "2"}]

    monkeypatch.setattr(Path, "home", lambda: tmp_path / "home")
    service = TweaksService(config, tmp_path / "state", registry=registry, appx=Apps())
    service.save_preferences(service.profile(selected_appx_names=["Example.App"]))
    monkeypatch.setattr(service, "_appx_protection", lambda: ["example.app"])
    monkeypatch.setattr(cli, "TweaksService", lambda path=None: service)
    monkeypatch.setattr(cli.shutil, "get_terminal_size", lambda fallback: os.terminal_size((200, 24)))
    result = CliRunner().invoke(cli.main, ["query", "--appx", "--details"])
    assert result.exit_code == 1
    _, rows = output_table(result.output, "packages")
    assert len(rows) == 3
    for row in rows[1:]:
        assert row[1:5] == ["protected", "yes", "system", "failed: Package is protected"]
    assert "version: 1" in rows[1][5] and "version: 2" in rows[2][5]


@pytest.mark.parametrize("selected", [[], ["Example.Missing"]])
def test_appx_detail_output_without_installed_packages(config, registry, tmp_path, monkeypatch, selected):
    class Apps:
        def list(self, *, include_manifest=False):
            return []

    monkeypatch.setattr(Path, "home", lambda: tmp_path / "home")
    service = TweaksService(config, tmp_path / "state", registry=registry, appx=Apps())
    service.save_preferences(service.profile(selected_appx_names=selected))
    monkeypatch.setattr(cli, "TweaksService", lambda path=None: service)
    result = CliRunner().invoke(cli.main, ["query", "--appx", "--details"])
    assert result.exit_code == 0, result.output
    if selected:
        _, rows = output_table(result.output, "packages")
        assert rows[1][:5] == ["Example.Missing", "-", "yes", "-", "absent"]
    else:
        assert "packages: (none)" in result.output


@pytest.mark.parametrize(("output_format", "decode"), [("json", json.loads), ("yaml", yaml.safe_load)])
def test_cli_confirmation_and_failure_exit(config, registry, monkeypatch, tmp_path, output_format, decode):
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
    no_confirmation = runner.invoke(cli.main, ["apply", "--output", output_format])
    assert no_confirmation.exit_code != 0 and "--yes" in no_confirmation.output
    assert not registry.writes
    registry.write_error = "access denied"
    failed = runner.invoke(cli.main, ["apply", "--yes", "--output", output_format])
    assert failed.exit_code != 0 and "access denied" in failed.output
    assert decode(failed.output)["appx"]["results"][0]["status"] == "skipped"


@pytest.mark.parametrize(("output_format", "decode"), [("json", json.loads), ("yaml", yaml.safe_load)])
def test_combined_apply_machine_output_and_dry_run(config, registry, monkeypatch, tmp_path, output_format, decode):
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
    preview = runner.invoke(cli.main, ["apply", "--dry-run", "--output", output_format])
    assert preview.exit_code == 0, preview.output
    data = decode(preview.output)
    assert data["dry_run"] and data["registry"]["results"][0]["status"] == "pending"
    assert data["appx"]["results"][0]["status"] == "pending"
    assert not registry.writes and not backend.removed

    applied = runner.invoke(cli.main, ["apply", "--yes", "--output", output_format])
    assert applied.exit_code == 0, applied.output
    data = decode(applied.output)
    assert data["registry"]["backup_path"] and data["appx"]["results"][0]["status"] == "removed"
    assert backend.removed == ["Microsoft.BingNews"]


def test_profile_file_and_invalid_selection(tmp_path, monkeypatch):
    monkeypatch.setenv("WT_STATE_DIR", str(tmp_path / "state"))
    service = TweaksService()
    service.save_preferences(service.profile())
    runner = CliRunner()
    path = tmp_path / "profile.json"
    result = runner.invoke(cli.main, ["profile", "--file", str(path), "--output", "json"])
    assert result.exit_code == 0, result.output
    assert json.loads(result.output)["selected_tweak_ids"] == json.loads(path.read_text())["selected_tweak_ids"]
    result = runner.invoke(cli.main, ["profile", "--output", "yaml"])
    assert result.exit_code == 0 and yaml.safe_load(result.output) == json.loads(path.read_text())
    path.write_text(json.dumps({"selected_tweak_ids": ["unknown"]}), encoding="utf-8")
    result = runner.invoke(cli.main, ["apply", "--dry-run", "--profile", str(path), "--output", "json"])
    assert result.exit_code != 0 and "Unknown tweak" in result.output


def test_dry_run_does_not_need_admin(config, registry, tmp_path, monkeypatch):
    instance = TweaksService(config, tmp_path, registry=registry)
    instance.save_preferences(instance.profile(selected_tweak_ids=["test"]))
    monkeypatch.setattr(cli, "TweaksService", lambda path=None: TweaksService(path, tmp_path, registry=registry))
    monkeypatch.setattr(cli, "_require_admin", lambda: (_ for _ in ()).throw(AssertionError("unexpected admin check")))
    result = CliRunner().invoke(cli.main, ["apply", "--dry-run", "--config", str(config), "--output", "json"])
    assert result.exit_code == 0, result.output
    assert not registry.writes


def test_noninteractive_apply_requires_setup_without_changes(config, registry, tmp_path, monkeypatch):
    monkeypatch.setattr(cli, "TweaksService", lambda path=None: TweaksService(path, tmp_path, registry=registry))
    result = CliRunner().invoke(cli.main, ["apply", "--output", "json"])
    assert result.exit_code != 0 and "wintweaks setup" in result.output
    assert not registry.writes


def test_apply_without_selections_explains_noop_without_confirmation(config, registry, tmp_path, monkeypatch):
    service = TweaksService(config, tmp_path / "state", registry=registry)
    service.save_preferences(service.profile())
    monkeypatch.setattr(cli, "TweaksService", lambda path=None: service)
    result = CliRunner().invoke(cli.main, ["apply"])
    assert result.exit_code == 0, result.output
    assert "No changes are selected" in result.output
    assert "wintweaks setup" in result.output
    assert "Apply these changes?" not in result.output
    assert not registry.writes and service.list_backups()["backups"] == []
    result = CliRunner().invoke(cli.main, ["apply", "--output", "json"])
    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    assert data["registry"]["results"] == [] and data["appx"]["results"] == []
    assert not data["dry_run"]


def test_apply_checks_admin_before_query_or_confirmation(config, registry, tmp_path, monkeypatch):
    service = TweaksService(config, tmp_path / "state", registry=registry)
    service.save_preferences(service.profile(selected_tweak_ids=["test"]))
    monkeypatch.setattr(cli, "TweaksService", lambda path=None: service)
    monkeypatch.setattr(service, "query", lambda *args, **kwargs: pytest.fail("query should not run"))
    monkeypatch.setattr(
        cli, "require_admin",
        lambda: (_ for _ in ()).throw(OSError("Administrator privileges are required. Reopen PowerShell.")),
    )
    result = CliRunner().invoke(cli.main, ["apply"])
    assert result.exit_code != 0
    assert "Administrator privileges are required" in result.output
    assert "Apply these changes?" not in result.output


def test_restore_checks_admin_before_confirmation_or_restore(config, registry, tmp_path, monkeypatch):
    service = TweaksService(config, tmp_path / "state", registry=registry)
    service.save_preferences(service.profile())
    monkeypatch.setattr(cli, "TweaksService", lambda path=None: service)
    monkeypatch.setattr(service, "restore", lambda path: pytest.fail("restore should not run"))
    monkeypatch.setattr(
        cli, "require_admin",
        lambda: (_ for _ in ()).throw(OSError("Administrator privileges are required. Reopen PowerShell.")),
    )
    result = CliRunner().invoke(cli.main, ["backups", "restore", str(tmp_path / "backup")])
    assert result.exit_code != 0
    assert "Administrator privileges are required" in result.output
    assert "Restore the registry values" not in result.output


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


def test_maintenance_cli_lists_startup_without_setup(monkeypatch):
    class Service:
        def list_startup(self):
            return {
                "items": [{
                    "id": "registry:HKCU:Missing", "provider": "registry",
                    "name": "Missing app", "command": "C:\\Missing.exe",
                    "source": "HKCU Run", "enabled": True, "can_toggle": True,
                    "target_exists": False,
                }],
                "summary": {"startup_items": 1, "enabled": 1, "disabled": 0,
                            "broken_references": 1},
            }

    monkeypatch.setattr(cli, "TweaksService", Service)
    result = CliRunner().invoke(cli.main, ["maintenance", "startup", "list", "--output", "json"])
    assert result.exit_code == 0, result.output
    assert json.loads(result.output)["summary"]["broken_references"] == 1


def test_maintenance_service_inventory_without_setup(monkeypatch):
    class Service:
        def list_services(self):
            return {
                "items": [{
                    "name": "WSearch", "display_name": "Windows Search",
                    "description": "Search indexer", "state": "Running",
                    "start_mode": "Auto", "delayed_auto": True,
                    "dependencies": ["RPCSS"], "service_type": "Win32ShareProcess",
                }],
                "summary": {"services": 1, "running": 1, "stopped": 0, "automatic": 1},
            }

    monkeypatch.setattr(cli, "TweaksService", Service)
    result = CliRunner().invoke(
        cli.main, ["maintenance", "services", "list", "--output", "json"]
    )
    assert result.exit_code == 0, result.output
    assert json.loads(result.output)["items"][0]["name"] == "WSearch"


def test_cleanup_run_checks_admin_and_confirms(monkeypatch):
    class Service:
        def list_cleanup(self, days=7):
            return {
                "items": [{
                    "id": "old-user-temp", "name": "Old user temp",
                    "description": "Old files", "item_count": 2,
                    "size_bytes": 100, "reversible": False, "supported": True,
                }]
            }

        def clean(self, category_ids, days=7):
            return {"results": [{"id": "old-user-temp", "deleted": 2, "failed": 0}]}

    monkeypatch.setattr(cli, "TweaksService", Service)
    monkeypatch.setattr(cli, "_require_admin", lambda: None)
    runner = CliRunner()
    declined = runner.invoke(
        cli.main, ["maintenance", "cleanup", "run", "old-user-temp"], input="n\n"
    )
    assert declined.exit_code != 0 and "Aborted" in declined.output
    applied = runner.invoke(
        cli.main,
        ["maintenance", "cleanup", "run", "old-user-temp", "--yes", "--output", "json"],
    )
    assert applied.exit_code == 0, applied.output
    assert json.loads(applied.output)["results"][0]["deleted"] == 2


def test_audit_log_is_available_before_setup(tmp_path, monkeypatch):
    service = TweaksService(state_dir=tmp_path / "state")
    service._audit("registry_backup_exported", "complete", changes={"registry_values": 2})
    monkeypatch.setattr(cli, "TweaksService", lambda: service)
    result = CliRunner().invoke(cli.main, ["audit", "list", "--output", "json"])
    assert result.exit_code == 0, result.output
    assert json.loads(result.output)["entries"][0]["operation"] == "registry_backup_exported"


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


@pytest.mark.parametrize(("output_format", "decode"), [("json", json.loads), ("yaml", yaml.safe_load)])
def test_machine_output_for_lists_and_restore(monkeypatch, tmp_path, output_format, decode):
    class Service:
        restored = []

        def preferences(self):
            return {}

        def list_backups(self):
            return {"backups": [{"path": "example"}]}

        def list_appx(self, category):
            return {"packages": [{"name": "Example.App", "category": category}]}

        def restore(self, path):
            self.restored.append(path)
            return {"restored": str(path)}

    service = Service()
    monkeypatch.setattr(cli, "TweaksService", lambda: service)
    runner = CliRunner()
    result = runner.invoke(cli.main, ["backups", "list", "--output", output_format])
    assert result.exit_code == 0 and decode(result.output) == {"backups": [{"path": "example"}]}
    result = runner.invoke(cli.main, ["appx", "list", "--category", "selected", "--output", output_format])
    assert result.exit_code == 0 and decode(result.output) == {
        "packages": [{"name": "Example.App", "category": "selected"}]
    }

    backup = tmp_path / "backup"
    result = runner.invoke(cli.main, ["backups", "restore", str(backup), "--output", output_format])
    assert result.exit_code != 0 and "--yes" in result.output and not service.restored
    result = runner.invoke(cli.main, ["backups", "restore", str(backup), "--yes", "--output", output_format])
    assert result.exit_code == 0 and decode(result.output) == {"restored": str(backup)}
    assert service.restored == [backup]
