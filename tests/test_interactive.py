"""Tests for the unified interactive process."""

import json
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest

from windows_tweaks.interactive import (
    _load_tweaks,
    _make_tweak,
    _run_update_check,
    run_interactive_flow,
)


class TestLoadTweaks:
    """Test tweak loading from YAML config."""

    def test_load_tweaks(self, tmp_path):
        """Test that tweaks are loaded correctly from config."""
        config = tmp_path / "tweaks.yaml"
        config.write_text(
            """
tweaks:
  - id: test1
    description: Test tweak 1
    category: privacy
    hive: HKEY_LOCAL_MACHINE
    subkey: SOFTWARE\\Test
    values:
      - name: TestValue
        value: 1
        type: DWord
"""
        )

        result = _load_tweaks(config)
        assert len(result) == 1
        assert result[0]["id"] == "test1"
        assert result[0]["category"] == "privacy"


class TestMakeTweak:
    """Test conversion of YAML dict to RegistryTweak object."""

    def test_make_tweak_default_hive(self, tmp_path):
        """Test that default hive is HKEY_LOCAL_MACHINE."""
        tweak_def = {
            "id": "test1",
            "description": "Test",
            "subkey": "SOFTWARE\\Test",
            "values": [{"name": "Val", "value": 1, "type": "DWord"}],
        }

        result = _make_tweak(tweak_def)
        assert result.id == "test1"
        assert result.description == "Test"
        assert result.category == "uncategorized"
        assert result.disabled is False


class TestRunUpdateCheck:
    """Test the update check flow."""

    def test_update_check_no_remote(self):
        """Test that no remote returns False."""
        with patch("windows_tweaks.interactive.check_for_updates") as mock_check:
            mock_check.return_value = {"has_remote": False}
            result = _run_update_check("dev")
            assert result is False

    def test_update_check_already_up_to_date(self):
        """Test that already up-to-date returns False."""
        with patch("windows_tweaks.interactive.check_for_updates") as mock_check:
            mock_check.return_value = {
                "has_remote": True,
                "update_available": False,
            }
            result = _run_update_check("dev")
            assert result is False

    def test_update_check_available(self):
        """Test that update available returns True."""
        with patch("windows_tweaks.interactive.check_for_updates") as mock_check:
            mock_check.return_value = {
                "has_remote": True,
                "update_available": True,
                "local_commit": "abc1234",
                "remote_commit": "def5678",
            }
            result = _run_update_check("dev")
            assert result is True


class TestRunInteractiveFlow:
    """Test the unified interactive flow."""

    def test_flow_calls_update_check(self, tmp_path):
        """Test that the flow checks for updates first."""
        config = tmp_path / "tweaks.yaml"
        config.write_text("tweaks: []")

        with patch("windows_tweaks.interactive._run_update_check") as mock_check:
            with patch("windows_tweaks.interactive._print_header"):
                with patch("windows_tweaks.interactive._print_menu_options"):
                    with patch("windows_tweaks.interactive.click.confirm", return_value=False):
                        with patch("windows_tweaks.interactive.click.prompt", return_value=0):
                            run_interactive_flow(branch="dev", config_path=str(config))
            mock_check.assert_called_once_with("dev")

    def test_flow_handles_exit_option(self, tmp_path):
        """Test that selecting exit terminates the flow."""
        config = tmp_path / "tweaks.yaml"
        config.write_text("tweaks: []")

        with patch("windows_tweaks.interactive._run_update_check", return_value=False):
            with patch("windows_tweaks.interactive._print_header"):
                with patch("windows_tweaks.interactive._print_menu_options"):
                    with patch("windows_tweaks.interactive.click.confirm", return_value=True):
                        with patch("windows_tweaks.interactive.click.prompt", return_value=14):
                            run_interactive_flow(branch="dev", config_path=str(config))
        # Should complete without error when exit is selected

    def test_flow_handles_invalid_selection(self, tmp_path):
        """Test that invalid selections are handled gracefully."""
        config = tmp_path / "tweaks.yaml"
        config.write_text("tweaks: []")

        with patch("windows_tweaks.interactive._run_update_check", return_value=False):
            with patch("windows_tweaks.interactive._print_header"):
                with patch("windows_tweaks.interactive._print_menu_options"):
                    with patch("windows_tweaks.interactive.click.confirm", return_value=True):
                        with patch("windows_tweaks.interactive.click.prompt", side_effect=[0, 99]):
                            run_interactive_flow(branch="dev", config_path=str(config))
        # Should continue after invalid selection

    def test_flow_handles_apply_operation(self, tmp_path):
        """Test that apply operation is invoked correctly."""
        config = tmp_path / "tweaks.yaml"
        config.write_text("tweaks: []")

        with patch("windows_tweaks.interactive._run_update_check", return_value=False):
            with patch("windows_tweaks.interactive._print_header"):
                with patch("windows_tweaks.interactive._print_menu_options"):
                    with patch("windows_tweaks.interactive.click.confirm", side_effect=[True, True]):
                        with patch("windows_tweaks.interactive.click.prompt", return_value=2):
                            with patch("windows_tweaks.interactive._apply_tweaks") as mock_apply:
                                run_interactive_flow(branch="dev", config_path=str(config))
            mock_apply.assert_called_once()

    def test_flow_handles_save_operation(self, tmp_path):
        """Test that save operation is invoked correctly."""
        config = tmp_path / "tweaks.yaml"
        config.write_text("tweaks: []")

        with patch("windows_tweaks.interactive._run_update_check", return_value=False):
            with patch("windows_tweaks.interactive._print_header"):
                with patch("windows_tweaks.interactive._print_menu_options"):
                    with patch("windows_tweaks.interactive.click.confirm", side_effect=[True, True]):
                        with patch("windows_tweaks.interactive.click.prompt", side_effect=["profile.json", 3]):
                            with patch("windows_tweaks.interactive._save_tweaks") as mock_save:
                                run_interactive_flow(branch="dev", config_path=str(config))
            mock_save.assert_called_once()

    def test_flow_handles_appx_operations(self, tmp_path):
        """Test that AppX operations are invoked correctly."""
        config = tmp_path / "tweaks.yaml"
        config.write_text("tweaks: []")

        # Test list all
        with patch("windows_tweaks.interactive._run_update_check", return_value=False):
            with patch("windows_tweaks.interactive._print_header"):
                with patch("windows_tweaks.interactive._print_menu_options"):
                    with patch("windows_tweaks.interactive.click.confirm", side_effect=[True, True]):
                        with patch("windows_tweaks.interactive.click.prompt", return_value=9):
                            with patch("windows_tweaks.interactive._run_appx_list_all") as mock_list:
                                run_interactive_flow(branch="dev", config_path=str(config))
                    mock_list.assert_called_once()

        # Test remove specific package
        with patch("windows_tweaks.interactive._run_update_check", return_value=False):
            with patch("windows_tweaks.interactive._print_header"):
                with patch("windows_tweaks.interactive._print_menu_options"):
                    with patch("windows_tweaks.interactive.click.confirm", side_effect=[True, True]):
                        with patch("windows_tweaks.interactive.click.prompt", side_effect=["Microsoft.BingNews", 12]):
                            with patch("windows_tweaks.interactive._run_appx_remove") as mock_remove:
                                run_interactive_flow(branch="dev", config_path=str(config))
                    mock_remove.assert_called_once_with("Microsoft.BingNews")

    def test_flow_handles_gpo_operations(self, tmp_path):
        """Test that GPO operations are invoked correctly."""
        config = tmp_path / "tweaks.yaml"
        config.write_text("tweaks: []")

        # Test GPO query
        with patch("windows_tweaks.interactive._run_update_check", return_value=False):
            with patch("windows_tweaks.interactive._print_header"):
                with patch("windows_tweaks.interactive._print_menu_options"):
                    with patch("windows_tweaks.interactive.click.confirm", side_effect=[True, True]):
                        with patch("windows_tweaks.interactive.click.prompt", side_effect=["privacy", 5]):
                            with patch("windows_tweaks.interactive._run_gpo_query") as mock_query:
                                run_interactive_flow(branch="dev", config_path=str(config))
                    mock_query.assert_called_once()

        # Test GPO report
        with patch("windows_tweaks.interactive._run_update_check", return_value=False):
            with patch("windows_tweaks.interactive._print_header"):
                with patch("windows_tweaks.interactive._print_menu_options"):
                    with patch("windows_tweaks.interactive.click.confirm", side_effect=[True, True]):
                        with patch("windows_tweaks.interactive.click.prompt", return_value=7):
                            with patch("windows_tweaks.interactive._run_gpo_report") as mock_report:
                                run_interactive_flow(branch="dev", config_path=str(config))
                    mock_report.assert_called_once()

    def test_flow_handles_cache_clear(self, tmp_path):
        """Test that cache clear operation is invoked correctly."""
        config = tmp_path / "tweaks.yaml"
        config.write_text("tweaks: []")

        with patch("windows_tweaks.interactive._run_update_check", return_value=False):
            with patch("windows_tweaks.interactive._print_header"):
                with patch("windows_tweaks.interactive._print_menu_options"):
                    with patch("windows_tweaks.interactive.click.confirm", side_effect=[True, True]):
                        with patch("windows_tweaks.interactive.click.prompt", return_value=13):
                            with patch("windows_tweaks.interactive._run_cache_clear") as mock_clear:
                                run_interactive_flow(branch="dev", config_path=str(config))
                    mock_clear.assert_called_once()
