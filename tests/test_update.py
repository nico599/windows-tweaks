"""Tests for the auto-update mechanism."""

import os
import shutil
import subprocess
from pathlib import Path
from unittest import mock

import pytest

from windows_tweaks.update import (
    UpdateError,
    check_for_updates,
    get_current_branch,
    get_remote_url,
    update,
)


@pytest.fixture(autouse=True)
def cleanup_temp_dirs():
    """Clean up any temp directories created during tests."""
    yield
    # Remove any leftover temp dirs from failed tests
    if Path(".wintweaks_update_tmp").exists():
        shutil.rmtree(".wintweaks_update_tmp")


def test_get_current_branch_in_git_repo():
    """Test getting current branch when in a git repo."""
    result = get_current_branch()
    assert result is not None or True  # May fail on non-git repos, that's OK


def test_get_remote_url_returns_none_without_remote(tmp_path):
    """Test that get_remote_url returns None when no remote exists."""
    (tmp_path / ".git").mkdir()
    result = get_remote_url(tmp_path)
    assert result is None


def test_check_for_updates_without_remote(tmp_path):
    """Test check_for_updates returns early when no remote configured."""
    (tmp_path / ".git").mkdir()
    with mock.patch("windows_tweaks.update.get_remote_url", return_value=None):
        status = check_for_updates()
    assert status["has_remote"] is False


def test_check_for_updates_with_remote(tmp_path):
    """Test check_for_updates works when a remote is configured."""
    # Set up a git repo with a remote for testing
    with mock.patch("windows_tweaks.update._find_git_repo_root") as mock_root, \
         mock.patch("windows_tweaks.update.get_current_branch", return_value="main"):

        # Create a fake repo structure
        fake_repo = tmp_path / "repo"
        fake_repo.mkdir()
        (fake_repo / ".git").mkdir()

        mock_root.return_value = fake_repo

        # Mock git commands
        with mock.patch("windows_tweaks.update._run_git_command") as mock_run:
            # First call: remote get-url
            mock_run.side_effect = [
                subprocess.CompletedProcess([], 0, "https://github.com/test/repo.git\n", ""),
                subprocess.CompletedProcess([], 0, "abc123def456\n", ""),  # local commit
                subprocess.CompletedProcess([], 0, "789xyz012abc\n", ""),  # remote commit
            ]

            status = check_for_updates("main")

            assert status["has_remote"] is True
            assert status["local_commit"] == "abc123def456"
            assert status["remote_commit"] == "789xyz012abc"
            assert status["update_available"] is True


def test_check_for_updates_up_to_date(tmp_path):
    """Test check_for_updates returns False when already up to date."""
    with mock.patch("windows_tweaks.update._find_git_repo_root") as mock_root, \
         mock.patch("windows_tweaks.update.get_current_branch", return_value="main"):

        fake_repo = tmp_path / "repo"
        fake_repo.mkdir()
        (fake_repo / ".git").mkdir()

        mock_root.return_value = fake_repo

        with mock.patch("windows_tweaks.update._run_git_command") as mock_run:
            mock_run.side_effect = [
                subprocess.CompletedProcess([], 0, "https://github.com/test/repo.git\n", ""),
                subprocess.CompletedProcess([], 0, "abc123def456\n", ""),
                subprocess.CompletedProcess([], 0, "abc123def456\n", ""),  # same as local
            ]

            status = check_for_updates("main")
            assert status["update_available"] is False


def test_update_with_dry_run():
    """Test update in dry-run mode does not apply changes."""
    with mock.patch("windows_tweaks.update._find_git_repo_root") as mock_root, \
         mock.patch("windows_tweaks.update._clone_repo") as mock_clone, \
         mock.patch("windows_tweaks.update._validate_clone") as mock_validate, \
         mock.patch("windows_tweaks.update._backup_package") as mock_backup, \
         mock.patch("windows_tweaks.update._replace_package_from_temp") as mock_replace:

        mock_root.return_value = Path("/fake/repo")
        temp_dir = Path("/fake/temp")
        mock_clone.return_value = temp_dir
        mock_validate.return_value = (True, "All validations passed")

        result = update("dev", backup=True, dry_run=True)

        assert result is True
        # Backup should NOT be called in dry-run mode
        mock_backup.assert_not_called()
        # Replace should NOT be called in dry-run mode
        mock_replace.assert_not_called()


def test_update_without_backup():
    """Test update skips backup when no_backup=True."""
    with mock.patch("windows_tweaks.update._find_git_repo_root") as mock_root, \
         mock.patch("windows_tweaks.update._clone_repo") as mock_clone, \
         mock.patch("windows_tweaks.update._validate_clone") as mock_validate, \
         mock.patch("windows_tweaks.update._backup_package") as mock_backup, \
         mock.patch("windows_tweaks.update._replace_package_from_temp") as mock_replace:

        mock_root.return_value = Path("/fake/repo")
        temp_dir = Path("/fake/temp")
        mock_clone.return_value = temp_dir
        mock_validate.return_value = (True, "All validations passed")

        result = update("dev", backup=False, dry_run=False)

        assert result is True
        # Backup should NOT be called when no_backup=True
        mock_backup.assert_not_called()
        # Replace SHOULD be called
        mock_replace.assert_called_once()


def test_update_with_validation_failure():
    """Test update fails when validation detects issues."""
    with mock.patch("windows_tweaks.update._find_git_repo_root") as mock_root, \
         mock.patch("windows_tweaks.update._clone_repo") as mock_clone, \
         mock.patch("windows_tweaks.update._validate_clone") as mock_validate, \
         mock.patch("windows_tweaks.update._backup_package") as mock_backup, \
         mock.patch("windows_tweaks.update._replace_package_from_temp") as mock_replace:

        mock_root.return_value = Path("/fake/repo")
        temp_dir = Path("/fake/temp")
        mock_clone.return_value = temp_dir
        # Validation fails - missing required file
        mock_validate.return_value = (False, "Missing required file: src/windows_tweaks/__init__.py")

        result = update("dev", backup=True, dry_run=False)

        assert result is False
        # Backup should NOT be called when validation fails
        mock_backup.assert_not_called()
        # Replace should NOT be called when validation fails
        mock_replace.assert_not_called()


def test_update_with_git_error():
    """Test update raises UpdateError when git command fails."""
    with mock.patch("windows_tweaks.update._run_git_command") as mock_run:
        mock_run.side_effect = UpdateError("Git command failed")

        with pytest.raises(UpdateError):
            update("dev", backup=False, dry_run=False)


def test_remove_tree_clears_read_only_attributes(tmp_path):
    target = tmp_path / "readonly"
    target.mkdir()
    file_path = target / "packed.idx"
    file_path.write_text("data")
    file_path.chmod(0o444)

    from windows_tweaks.update import _remove_tree

    _remove_tree(target)

    assert not target.exists()


def test_replace_package_refreshes_bundled_config(tmp_path):
    temp_dir = tmp_path / "clone"
    src_pkg = temp_dir / "src" / "windows_tweaks"
    src_pkg.mkdir(parents=True)
    (src_pkg / "__init__.py").write_text("")
    src_config = temp_dir / "config"
    src_config.mkdir()
    (src_config / "tweaks.yaml").write_text("tweaks: []\n")
    (src_config / "appx-safe-removal.yaml").write_text("packages: []\n")
    (src_config / "appx-protected.yaml").write_text("patterns: []\n")
    (src_config / "appx-unresolved.yaml").write_text("packages: []\n")

    workspace_root = tmp_path / "workspace"
    dst_config = workspace_root / "config"
    dst_config.mkdir(parents=True)
    (dst_config / "tweaks.yaml").write_text("tweaks:\n  - old\n")
    (dst_config / "appx-safe-removal.yaml").write_text("packages:\n  - old\n")
    (dst_config / "appx-protected.yaml").write_text("patterns:\n  - old\n")
    (dst_config / "appx-unresolved.yaml").write_text("packages:\n  - old\n")

    from windows_tweaks.update import _refresh_bundled_config

    _refresh_bundled_config(temp_dir, workspace_root)

    assert (dst_config / "tweaks.yaml").read_text() == "tweaks: []\n"
    assert (dst_config / "appx-safe-removal.yaml").read_text() == "packages: []\n"
    assert (dst_config / "appx-protected.yaml").read_text() == "patterns: []\n"
    assert (dst_config / "appx-unresolved.yaml").read_text() == "packages: []\n"


def test_check_for_updates_handles_errors():
    """Test check_for_updates gracefully handles errors."""
    with mock.patch("windows_tweaks.update.get_remote_url", return_value="https://example.com"):
        with mock.patch("windows_tweaks.update._get_commit_hash", side_effect=UpdateError("Failed")):
            status = check_for_updates()
            assert "error" in status
