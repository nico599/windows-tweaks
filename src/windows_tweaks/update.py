"""Auto-update mechanism using Git clone to fetch latest code."""

import os
import shutil
import subprocess
from pathlib import Path
from typing import Optional


class UpdateError(Exception):
    """Raised when an update operation fails."""
    pass


def _run_git_command(args: list[str]) -> None:
    """Run a git command and raise on failure."""
    try:
        result = subprocess.run(
            ["git"] + args,
            capture_output=True,
            text=True,
            timeout=120,
            creationflags=0x08000000 if hasattr(subprocess, "CREATE_NO_WINDOW") else 0x08000000,
        )
        if result.returncode != 0:
            raise UpdateError(f"Git command failed: {result.stderr.strip()}")
    except subprocess.TimeoutExpired:
        raise UpdateError("Git operation timed out")


def get_current_branch() -> Optional[str]:
    """Get the current Git branch name."""
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"],
            capture_output=True,
            text=True,
            timeout=30,
            creationflags=0x08000000 if hasattr(subprocess, "CREATE_NO_WINDOW") else 0x08000000,
        )
        if result.returncode == 0:
            return result.stdout.strip()
    except Exception:
        pass
    return None


def _find_git_repo_root() -> Path:
    """Find the root of the Git repository."""
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            capture_output=True,
            text=True,
            timeout=30,
            creationflags=0x08000000 if hasattr(subprocess, "CREATE_NO_WINDOW") else 0x08000000,
        )
        if result.returncode == 0:
            return Path(result.stdout.strip())
    except Exception:
        pass
    return Path.cwd()


def _clone_repo(branch: str) -> Path:
    """Clone the repository into a temporary location."""
    repo_root = _find_git_repo_root()
    temp_dir = repo_root / ".wintweaks_update_tmp"

    # Clean up any previous temp directory
    if temp_dir.exists():
        shutil.rmtree(temp_dir)

    try:
        _run_git_command(["clone", "--branch", branch, f"{repo_root}.git", str(temp_dir)])
        return temp_dir
    except UpdateError:
        if temp_dir.exists():
            shutil.rmtree(temp_dir)
        raise


def _replace_package_from_temp(temp_dir: Path) -> None:
    """Replace the installed package with the updated code from temp directory."""
    src_pkg = temp_dir / "src" / "windows_tweaks"
    dst_pkg = Path(__file__).parent.parent

    # Copy the entire package structure
    if src_pkg.exists():
        shutil.copytree(src_pkg, dst_pkg, dirs_exist_ok=True)

    # Also copy config and docs if they exist in the temp clone
    for item in ["config", "docs"]:
        src_item = temp_dir / item
        dst_item = Path(__file__).parent.parent.parent / item
        if src_item.exists() and not dst_item.exists():
            shutil.copytree(src_item, dst_item, dirs_exist_ok=True)


def update(branch: str = "dev") -> bool:
    """Update the tool from a Git branch.

    Args:
        branch: The Git branch to update from (default: dev).

    Returns:
        True if the update was successful.

    Raises:
        UpdateError: If the update process fails.
    """
    print(f"Updating wintweaks from '{branch}' branch...")

    # Check if git is available
    try:
        subprocess.run(
            ["git", "--version"],
            capture_output=True,
            timeout=10,
            creationflags=0x08000000 if hasattr(subprocess, "CREATE_NO_WINDOW") else 0x08000000,
        )
    except FileNotFoundError:
        raise UpdateError("Git is not installed on this system. Please install Git first.")

    # Clone the repository
    temp_dir = _clone_repo(branch)

    try:
        # Replace the package
        _replace_package_from_temp(temp_dir)

        print("Update complete! Restart wintweaks to use the new version.")
        return True
    finally:
        # Clean up temp directory
        if temp_dir.exists():
            shutil.rmtree(temp_dir)


def check_for_updates(branch: str = "dev") -> dict:
    """Check if there are updates available for the current branch.

    Returns:
        Dictionary with update status information.
    """
    current_branch = get_current_branch()
    repo_root = _find_git_repo_root()

    result = {
        "current_branch": current_branch,
        "has_remote": False,
        "remote_url": None,
        "local_commit": None,
        "remote_commit": None,
        "update_available": False,
    }

    try:
        # Check for remote
        result["has_remote"], result["remote_url"] = _check_remote(repo_root)

        if not result["has_remote"]:
            return result

        # Get local commit hash
        result["local_commit"] = _get_commit_hash(repo_root, "HEAD")

        # Get remote commit hash
        remote_branch = f"origin/{current_branch}" if current_branch else "origin/main"
        result["remote_commit"] = _get_commit_hash(repo_root, remote_branch)

        # Compare commits
        result["update_available"] = (
            result["local_commit"] != result["remote_commit"]
        )

    except UpdateError as e:
        result["error"] = str(e)

    return result


def _check_remote(repo_root: Path) -> tuple[bool, Optional[str]]:
    """Check if a remote is configured and return its URL."""
    try:
        result = subprocess.run(
            ["git", "remote", "get-url", "origin"],
            capture_output=True,
            text=True,
            timeout=30,
            creationflags=0x08000000 if hasattr(subprocess, "CREATE_NO_WINDOW") else 0x08000000,
        )
        if result.returncode == 0:
            return True, result.stdout.strip()
        return False, None
    except Exception:
        return False, None


def _get_commit_hash(repo_root: Path, ref: str) -> Optional[str]:
    """Get the commit hash for a reference."""
    try:
        result = subprocess.run(
            ["git", "-C", str(repo_root), "rev-parse", ref],
            capture_output=True,
            text=True,
            timeout=30,
            creationflags=0x08000000 if hasattr(subprocess, "CREATE_NO_WINDOW") else 0x08000000,
        )
        if result.returncode == 0:
            return result.stdout.strip()
        return None
    except Exception:
        return None
