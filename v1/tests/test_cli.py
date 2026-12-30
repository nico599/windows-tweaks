"""Tests for the command-line interface."""

import base64
import json
import re
from unittest.mock import MagicMock, patch

from click.testing import CliRunner

from windows_tweaks.cli import main
from windows_tweaks.cli import _run_elevated
from windows_tweaks.cli.output import status, table_row
from windows_tweaks.core.gpo import PolicySetting
from windows_tweaks.appx import AppxError, PackageStatus


def test_help_command_prints_root_help():
    result = CliRunner().invoke(main, ["help"])

    assert result.exit_code == 0
    assert "Usage:" in result.output


def test_gpo_registry_prints_policy_setting_fields():
    group_policy = MagicMock()
    group_policy.query_registry_policies.return_value = [
        PolicySetting(
            path=r"HKEY_LOCAL_MACHINE\SOFTWARE\Policies\Test\Setting",
            value=1,
            type="REG_DWORD",
        )
    ]

    with patch("windows_tweaks.cli.GroupPolicy", return_value=group_policy):
        result = CliRunner().invoke(main, ["gpo-registry"])

    assert result.exit_code == 0
    assert "Name: Setting" in result.output
    assert "Value: 1" in result.output


def test_default_help_only_shows_primary_workflows():
    result = CliRunner().invoke(main, ["--help"])

    assert result.exit_code == 0
    assert "apply" in result.output
    assert "query" in result.output
    assert "profile-interactive" in result.output
    assert "\n  gpo " not in result.output
    assert "appx-list-all" not in result.output
    assert "\n  state " in result.output


def test_hidden_specialized_commands_remain_available():
    result = CliRunner().invoke(main, ["appx-list-all", "--help"])

    assert result.exit_code == 0


def test_appx_command_group_exposes_management_subcommands():
    result = CliRunner().invoke(main, ["appx", "--help"])

    assert result.exit_code == 0
    assert "list" in result.output
    assert "\n  bloatware " not in result.output
    assert "remove" in result.output
    assert "remove-all" in result.output
    assert "remove-bloatware" in result.output


def test_appx_list_exposes_category_filter():
    result = CliRunner().invoke(main, ["appx", "list", "--help"])

    assert result.exit_code == 0
    assert "--category" in result.output


def test_status_output_is_visible_without_a_tty(monkeypatch):
    monkeypatch.setenv("NO_COLOR", "1")
    monkeypatch.setattr("windows_tweaks.cli.output.supports_color", lambda: False)

    assert status("applied") == "✓"
    assert status("failed") == "✗"


def test_query_resolves_config_from_current_directory(tmp_path, monkeypatch):
    repo_config = tmp_path / "config" / "tweaks.yaml"
    repo_config.parent.mkdir()
    repo_config.write_text("tweaks: []\n", encoding="utf-8")

    from windows_tweaks.cli import _resolve_config_path

    monkeypatch.chdir(tmp_path)
    assert _resolve_config_path("config/tweaks.yaml") == repo_config.resolve()


def test_table_row_formats_fixed_width_columns():
    assert table_row(["Package", "State"], [30, 10]) == "Package                         State     "


def test_elevated_apply_relaunches_with_requested_options():
    with patch("windows_tweaks.cli.os.name", "nt"), patch(
        "windows_tweaks.cli._is_admin", return_value=False
    ), patch("windows_tweaks.cli._run_elevated", return_value=0) as elevate:
        result = CliRunner().invoke(
            main,
            ["apply", "--config", "config/tweaks.yaml", "--skip-disabled"],
        )

    assert result.exit_code == 0
    elevate.assert_called_once_with(
        ["apply", "--skip-disabled"]
    )


def test_elevated_process_does_not_use_conflicting_redirect_arguments(tmp_path):
    with patch("windows_tweaks.cli.subprocess.run") as run, patch(
        "windows_tweaks.cli.tempfile.NamedTemporaryFile"
    ) as named_temp:
        temp_file = MagicMock(name="temp_file")
        temp_file.name = str(tmp_path / "wintweaks.log")
        (tmp_path / "wintweaks.log").write_text("")
        named_temp.return_value = temp_file
        run.return_value = MagicMock(returncode=0, stdout="", stderr="")

        from windows_tweaks.cli import _run_elevated

        result = _run_elevated(["apply"])

    assert result == 0
    elevated_script = run.call_args.args[0][-1]
    assert "RedirectStandardOutput" not in elevated_script
    assert "Start-Process" not in elevated_script


def test_elevated_process_preserves_arguments_and_utf8_output(tmp_path, capsys):
    output = tmp_path / "output.txt"
    output.write_text('{"name": "café"}', encoding="utf-8-sig")
    handle = MagicMock()
    handle.name = str(output)
    with patch("windows_tweaks.cli.tempfile.NamedTemporaryFile", return_value=handle), patch(
        "windows_tweaks.cli.subprocess.run", return_value=MagicMock(returncode=0, stdout="", stderr="")
    ) as run, patch("windows_tweaks.cli.sys.argv", ["wintweaks"]):
        assert _run_elevated(["apply", "--json", "O'Brien"]) == 0
    outer = base64.b64decode(run.call_args.args[0][-1]).decode("utf-16le")
    encoded = re.search(r"-EncodedCommand','([^']+)'", outer).group(1)
    inner = base64.b64decode(encoded).decode("utf-16le")
    assert "'O''Brien'" in inner
    assert "Set-Content -LiteralPath" in inner
    assert json.loads(capsys.readouterr().out) == {"name": "café"}


def test_apply_uses_registry_backup_without_automatic_gpo():
    tweak = {
        "id": "test",
        "description": "Test",
        "category": "privacy",
        "hive": "HKEY_LOCAL_MACHINE",
        "subkey": "SOFTWARE\\Test",
        "values": [{"name": "Enabled", "value": 1, "type": "REG_DWORD"}],
    }

    with patch("windows_tweaks.cli._load_tweaks", return_value=[tweak]), patch(
        "windows_tweaks.cli.apply_tweaks_with_backup"
    ) as apply_registry, patch("windows_tweaks.cli.GroupPolicy") as group_policy:
        apply_registry.return_value = ([MagicMock(status=MagicMock(value="applied"))], "/backup")

        result = CliRunner().invoke(main, ["apply"])

    assert result.exit_code == 0
    apply_registry.assert_called_once()
    group_policy.assert_not_called()
    assert "Registry backup: /backup" in result.output


def test_apply_dry_run_never_calls_apply_or_creates_backup():
    tweak = {"id": "test", "description": "Test", "subkey": "Test", "values": []}
    result_value = MagicMock(status=MagicMock(value="pending"))
    result_value.to_dict.return_value = {"id": "test", "status": "pending"}
    with patch("windows_tweaks.cli._load_tweaks", return_value=[tweak]), patch(
        "windows_tweaks.cli.apply_tweaks_with_backup"
    ) as apply, patch("windows_tweaks.cli.query_tweak", return_value=result_value):
        result = CliRunner().invoke(main, ["apply", "--dry-run", "--json"])
    assert result.exit_code == 0
    assert json.loads(result.output) == {
        "dry_run": True, "scope": "registry", "backup_path": None,
        "results": [{"id": "test", "status": "pending"}]
    }
    apply.assert_not_called()


def test_appx_list_json_and_legacy_alias():
    package = MagicMock(name="package")
    package.name, package.family, package.publisher = "Example.App", "family", "publisher"
    package.version, package.architecture, package.install_location = "1", "x64", "C:\\app"
    with patch("windows_tweaks.cli.AppxManager") as manager:
        manager.return_value.list_all_packages.return_value = [package]
        manager.return_value.classify_package.return_value = "other"
        manager.return_value.description_for.return_value = "Example"
        result = CliRunner().invoke(main, ["appx", "list", "--json"])
        alias = CliRunner().invoke(main, ["appx-list-all"])
    assert result.exit_code == 0
    assert json.loads(result.output)["packages"][0]["name"] == "Example.App"
    assert alias.exit_code == 0
    assert "Example.App" in alias.output


def test_appx_json_failure_is_not_reported_as_empty_list():
    with patch("windows_tweaks.cli.AppxManager") as manager:
        manager.return_value.list_all_packages.side_effect = AppxError("query failed")
        result = CliRunner().invoke(main, ["appx", "list", "--json"])
    assert result.exit_code != 0
    assert "query failed" in result.output


def test_appx_remove_json_reports_failure():
    package = MagicMock()
    package.name = "Example.App"
    package.status = PackageStatus.FAILED
    package.error = "not removed"
    with patch("windows_tweaks.cli.AppxManager") as manager:
        manager.return_value.remove_package.return_value = package
        result = CliRunner().invoke(main, ["appx", "remove", "Example.App", "--json"])
    assert result.exit_code != 0
    assert json.loads(result.output) == {
        "name": "Example.App", "status": "failed", "error": "not removed"
    }


def test_restore_json_reports_result():
    with patch("windows_tweaks.cli.StateManager") as state:
        result = CliRunner().invoke(main, ["state", "restore", "/backup", "--json"])
    state.return_value.restore.assert_called_once_with("/backup")
    assert result.exit_code == 0
    assert json.loads(result.output) == {
        "backup_path": "/backup", "restored": True, "scope": "registry"
    }


def test_profile_generate_json_is_machine_readable():
    result = CliRunner().invoke(main, ["profile-generate", "--json"])
    assert result.exit_code == 0
    assert "selected_tweak_ids" in json.loads(result.output)["profile"]


def test_load_json_rejects_invalid_result_file(tmp_path):
    profile = tmp_path / "invalid.json"
    profile.write_text("{}")
    result = CliRunner().invoke(main, ["load", str(profile), "--json"])
    assert result.exit_code != 0
    assert "Expected a list" in result.output
