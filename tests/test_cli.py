"""Tests for the command-line interface."""

from unittest.mock import MagicMock, patch

from click.testing import CliRunner

from windows_tweaks.cli import main
from windows_tweaks.cli import _run_elevated
from windows_tweaks.cli.output import status, table_row
from windows_tweaks.core.gpo import PolicySetting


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
    assert "\n  state " not in result.output


def test_hidden_specialized_commands_remain_available():
    result = CliRunner().invoke(main, ["appx-list-all", "--help"])

    assert result.exit_code == 0


def test_appx_command_group_exposes_management_subcommands():
    result = CliRunner().invoke(main, ["appx", "--help"])

    assert result.exit_code == 0
    assert "list" in result.output
    assert "bloatware" in result.output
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


def test_elevated_process_does_not_use_conflicting_redirect_arguments():
    with patch("windows_tweaks.cli.subprocess.run") as run, patch(
        "windows_tweaks.cli.tempfile.NamedTemporaryFile"
    ) as named_temp:
        temp_file = MagicMock(name="temp_file")
        temp_file.name = "C:\\Temp\\wintweaks.log"
        named_temp.return_value = temp_file
        run.return_value = MagicMock(returncode=0, stdout="", stderr="")

        from windows_tweaks.cli import _run_elevated

        result = _run_elevated(["apply"])

    assert result == 0
    elevated_script = run.call_args.args[0][-1]
    assert "RedirectStandardOutput" not in elevated_script
    assert "Start-Process" not in elevated_script


def test_apply_uses_both_registry_and_gpo():
    tweak = {
        "id": "test",
        "description": "Test",
        "category": "privacy",
        "hive": "HKEY_LOCAL_MACHINE",
        "subkey": "SOFTWARE\\Test",
        "values": [{"name": "Enabled", "value": 1, "type": "REG_DWORD"}],
    }

    with patch("windows_tweaks.cli._load_tweaks", return_value=[tweak]), patch(
        "windows_tweaks.cli.apply_tweak"
    ) as apply_registry, patch("windows_tweaks.cli.GroupPolicy") as group_policy, patch(
        "windows_tweaks.cli._registry_for_hive"
    ):
        apply_registry.return_value = MagicMock(status=MagicMock(value="applied"))
        group_policy.return_value.is_domain_joined.return_value = True
        group_policy.return_value.apply_settings.return_value = True

        result = CliRunner().invoke(main, ["apply"])

    assert result.exit_code == 0
    apply_registry.assert_called_once()
    group_policy.return_value.apply_settings.assert_called_once()
    settings = group_policy.return_value.apply_settings.call_args.args[0]
    assert settings[0]["Path"] == r"HKLM\SOFTWARE\Test"
    assert settings[0]["Name"] == "Enabled"
    assert settings[0]["Type"] == "DWord"
