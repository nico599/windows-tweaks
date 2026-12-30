"""Tests for the command-line interface."""

from click.testing import CliRunner

from windows_tweaks.cli import main


def test_help_command_prints_root_help():
    result = CliRunner().invoke(main, ["help"])

    assert result.exit_code == 0
    assert "Usage:" in result.output
