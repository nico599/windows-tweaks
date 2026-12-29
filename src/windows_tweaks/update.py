"""Auto-update mechanism using Git clone to fetch latest code."""

import os
import shutil
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Optional


class UpdateError(Exception):
    """Raised when an update operation fails."""
    pass


def _run_git_command(args: list[str]) -> subprocess.CompletedProcess:
    """Run a git command and return the result (raises on timeout)."""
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
        return result
    except subprocess.TimeoutExpired:
        raise UpdateError("Git operation timed out")


def get_current_branch() -> Optional[str]:
    """Get the current Git branch name."""
    try:
        result = _run_git_command(["rev-parse", "--abbrev-ref", "HEAD"])
        return result.stdout.strip()
    except Exception:
        pass
    return None


def _find_git_repo_root() -> Path:
    """Find the root of the Git repository."""
    try:
        result = _run_git_command(["rev-parse", "--show-toplevel"])
        return Path(result.stdout.strip())
    except Exception:
        pass
    return Path.cwd()


def get_remote_url(repo_root: Path) -> Optional[str]:
    """Get the remote origin URL for the repo."""
    try:
        result = _run_git_command(["remote", "get-url", "origin"])
        return result.stdout.strip()
    except Exception:
        return None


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

    # Check for remote
    remote_url = get_remote_url(repo_root)
    if remote_url:
        result["has_remote"] = True
        result["remote_url"] = remote_url
    else:
        return result

    # Get local commit hash
    try:
        result["local_commit"] = _get_commit_hash(repo_root, "HEAD")
    except UpdateError:
        result["error"] = "Failed to get local commit hash"
        return result

    # Get remote commit hash
    remote_ref = f"origin/{current_branch}" if current_branch else "origin/main"
    try:
        result["remote_commit"] = _get_commit_hash(repo_root, remote_ref)
    except UpdateError:
        result["error"] = f"Failed to get remote commit for {remote_ref}"
        return result

    # Compare commits
    result["update_available"] = (
        result["local_commit"] != result["remote_commit"]
    )

    return result


def _get_commit_hash(repo_root: Path, ref: str) -> Optional[str]:
    """Get the commit hash for a reference."""
    try:
        result = _run_git_command(["-C", str(repo_root), "rev-parse", ref])
        return result.stdout.strip()
    except Exception:
        return None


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


def _backup_package(backup_path: Path) -> None:
    """Create a timestamped backup of the current package."""
    src_pkg = Path(__file__).parent.parent
    backup_pkg = backup_path / "windows_tweaks"

    # Copy the entire package structure
    if src_pkg.exists():
        shutil.copytree(src_pkg, backup_pkg, dirs_exist_ok=True)


def _validate_clone(clone_dir: Path) -> tuple[bool, str]:
    """Validate that the cloned code is compatible and complete.

    Returns:
        Tuple of (is_valid, message).
    """
    errors = []

    # Check that core modules exist
    required_modules = [
        "src/windows_tweaks/__init__.py",
        "src/windows_tweaks/cli/__init__.py",
        "src/windows_tweaks/registry/operations.py",
        "src/windows_tweaks/core/gpo.py",
    ]

    for module in required_modules:
        if not (clone_dir / module).exists():
            errors.append(f"Missing required file: {module}")

    # Validate YAML config exists
    config_path = clone_dir / "config/tweaks.yaml"
    if not config_path.exists():
        errors.append("Missing config/tweaks.yaml")

    # Validate Python syntax of core modules
    import py_compile
    python_files = list((clone_dir / "src").rglob("*.py"))
    for py_file in python_files:
        try:
            py_compile.compile(str(py_file), doraise=True)
        except py_compile.PyCompileError as e:
            errors.append(f"Syntax error in {py_file}: {e}")

    if errors:
        return False, "\n".join(errors)
    return True, "All validations passed"


def update(branch: str = "dev", backup: bool = True, dry_run: bool = False) -> bool:
    """Update the tool from a Git branch.

    Args:
        branch: The Git branch to update from (default: dev).
        backup: Create a backup before updating (default: True).
        dry_run: Preview changes without applying (default: False).

    Returns:
        True if the update was successful.

    Raises:
        UpdateError: If the update process fails.
    """
    print(f"Updating wintweaks from '{branch}' branch...")

    # Check if git is available
    try:
        _run_git_command(["--version"])
    except FileNotFoundError:
        raise UpdateError("Git is not installed on this system. Please install Git first.")

    repo_root = _find_git_repo_root()
    temp_dir = _clone_repo(branch)

    try:
        # Validate the clone before applying
        is_valid, validation_msg = _validate_clone(temp_dir)
        if not is_valid:
            print(f"Validation failed:\n{validation_msg}")
            return False

        if dry_run:
            print("DRY RUN - No changes will be applied.")
            print(f"Validated code from {temp_dir}")
            print("Changes would be applied to the installed package.")
            return True

        # Create backup before replacing
        if backup:
            backup_dir = repo_root / ".wintweaks_backup"
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            _backup_package(backup_dir / f"wintweaks_{timestamp}")
            print(f"Backup created at {backup_dir}")

        # Replace the package
        _replace_package_from_temp(temp_dir)

        print("Update complete! Restart wintweaks to use the new version.")
        return True
    finally:
        # Clean up temp directory
        if temp_dir.exists():
            shutil.rmtree(temp_dir)


def _replace_package_from_temp(temp_dir: Path) -> None:
    """Replace the installed package with the updated code from temp directory.

    This function is designed to be safe for user data. It only replaces the
    Python package (src/windows_tweaks/) and copies config/docs if they don't
    already exist. User data such as backups, GPO backups, state, cache, and
    profiles are never touched.
    """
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
