"""Tests for the command-line interface."""

from unittest.mock import MagicMock, patch

from click.testing import CliRunner

from windows_tweaks.cli import main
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
