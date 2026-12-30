"""Tests for the command-line interface."""

from unittest.mock import MagicMock, patch

from click.testing import CliRunner

from windows_tweaks.cli import main
from windows_tweaks.cli import _run_elevated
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
