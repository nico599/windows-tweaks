"""Update editable installations without replacing files behind a package manager."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError, distribution
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import url2pathname


_REPOSITORY_URLS = {
    "https://github.com/nico599/windows-tweaks",
    "https://github.com/nico599/windows-tweaks.git",
    "git@github.com:nico599/windows-tweaks",
    "git@github.com:nico599/windows-tweaks.git",
    "ssh://git@github.com/nico599/windows-tweaks",
    "ssh://git@github.com/nico599/windows-tweaks.git",
}
_COMMIT = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})\Z")
_UPDATE_NOTICE_MAX_AGE = 24 * 60 * 60


class UpdateError(ValueError):
    """An update cannot be checked or completed safely."""

    def __init__(self, message: str, *, details: str = "") -> None:
        super().__init__(message)
        self.details = details


def _run(args: list[str], *, allowed: tuple[int, ...] = (0,), timeout: int = 120) -> subprocess.CompletedProcess:
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "PIP_NO_INPUT": "1"}
    try:
        result = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace",
                                timeout=timeout, env=env)
    except FileNotFoundError as exc:
        raise UpdateError(f"Required command not found: {args[0]}") from exc
    except subprocess.TimeoutExpired as exc:
        raise UpdateError(f"Command timed out: {args[0]}") from exc
    except OSError as exc:
        raise UpdateError(f"Could not run {args[0]}: {exc}") from exc
    if result.returncode not in allowed:
        details = "\n".join(part for part in (result.stderr.strip(), result.stdout.strip()) if part)
        lines = result.stderr.strip().splitlines() or result.stdout.strip().splitlines()
        errors = [line for line in lines if line.lstrip().lower().startswith(("error:", "fatal:"))]
        summary = "\n".join(errors[-3:]) if errors else (lines[-1] if lines else f"exit code {result.returncode}")
        raise UpdateError(f"{args[0]} failed: {summary}", details=details)
    return result


def _git(
    path: Path,
    *args: str,
    allowed: tuple[int, ...] = (0,),
    timeout: int = 120,
) -> subprocess.CompletedProcess:
    return _run(
        ["git", "--no-optional-locks", "-C", str(path), *args],
        allowed=allowed,
        timeout=timeout,
    )


def _source() -> tuple[Path, str]:
    if getattr(sys, "frozen", False):
        raise UpdateError("This packaged installation must be updated by its package manager.")
    try:
        installed = distribution("windows-tweaks")
    except PackageNotFoundError as exc:
        raise UpdateError("Install this project with 'pip install -e .' before using the updater.") from exc
    metadata = installed.read_text("direct_url.json")
    try:
        direct = json.loads(metadata) if metadata else {}
    except json.JSONDecodeError as exc:
        raise UpdateError("Installation source metadata is invalid.") from exc
    if not isinstance(direct, dict) or not isinstance(direct.get("dir_info"), dict):
        raise UpdateError("This installation is not an editable checkout; use its package manager to update it.")
    if direct["dir_info"].get("editable") is not True or not isinstance(direct.get("url"), str):
        raise UpdateError("This installation is not an editable checkout; use its package manager to update it.")
    source = urlsplit(direct["url"])
    if source.scheme != "file" or source.netloc not in ("", "localhost") or source.query or source.fragment:
        raise UpdateError("Editable installation source is not a supported local directory.")
    path = Path(url2pathname(source.path))
    if not path.is_absolute():
        raise UpdateError("Editable installation source must be an absolute local path.")
    path = path.resolve()
    if (path / "src" / "windows_tweaks").resolve() != Path(__file__).resolve().parent:
        raise UpdateError("Editable installation metadata does not match the running application.")
    return path, installed.version


def check_update(branch: str = "main", *, timeout: int = 120) -> dict:
    """Check the official branch without changing the checkout or installation."""
    if branch not in ("main", "dev"):
        raise UpdateError("Update branch must be 'main' or 'dev'.")
    path, version = _source()
    root = Path(_git(path, "rev-parse", "--show-toplevel", timeout=timeout).stdout.strip()).resolve()
    if root != path:
        raise UpdateError("The editable project must be the root of its Git checkout.")
    remote = _git(path, "remote", "get-url", "origin", timeout=timeout).stdout.strip()
    if remote not in _REPOSITORY_URLS:
        raise UpdateError("The checkout's origin is not the official windows-tweaks repository.")
    current_branch = _git(
        path, "symbolic-ref", "--quiet", "--short", "HEAD",
        allowed=(0, 1), timeout=timeout,
    )
    if current_branch.returncode == 1:
        raise UpdateError("The checkout is detached; switch to a branch before updating.")
    current = _git(path, "rev-parse", "--verify", "HEAD", timeout=timeout).stdout.strip()
    if not _COMMIT.fullmatch(current):
        raise UpdateError("Git returned an invalid current commit.")
    clean = not _git(
        path, "status", "--porcelain=v1", "--untracked-files=no", timeout=timeout
    ).stdout.strip()
    ref = f"refs/heads/{branch}"
    remote_lines = _git(
        path, "ls-remote", "--heads", "origin", ref, timeout=timeout
    ).stdout.splitlines()
    if len(remote_lines) != 1:
        raise UpdateError(f"Could not resolve the remote {branch} branch.")
    fields = remote_lines[0].split()
    if len(fields) != 2 or fields[1] != ref or not _COMMIT.fullmatch(fields[0]):
        raise UpdateError(f"Git returned an invalid remote {branch} commit.")
    remote_commit = fields[0]
    _git(
        path,
        "fetch",
        "--no-tags",
        "--no-write-fetch-head",
        "origin",
        branch,
        timeout=timeout,
    )
    local_is_ancestor = not _git(
        path,
        "merge-base",
        "--is-ancestor",
        current,
        remote_commit,
        allowed=(0, 1),
        timeout=timeout,
    ).returncode
    remote_is_ancestor = not _git(
        path,
        "merge-base",
        "--is-ancestor",
        remote_commit,
        current,
        allowed=(0, 1),
        timeout=timeout,
    ).returncode
    if current == remote_commit:
        relationship = "equal"
    elif local_is_ancestor:
        relationship = "behind"
    elif remote_is_ancestor:
        relationship = "ahead"
    else:
        relationship = "diverged"
    current_tree = _git(
        path, "rev-parse", f"{current}^{{tree}}", timeout=timeout
    ).stdout.strip()
    remote_tree = _git(
        path, "rev-parse", f"{remote_commit}^{{tree}}", timeout=timeout
    ).stdout.strip()
    if current != remote_commit and current_tree == remote_tree:
        relationship = "equivalent"
    count_output = _git(
        path,
        "rev-list",
        "--left-right",
        "--count",
        f"{current}...{remote_commit}",
        timeout=timeout,
    ).stdout.split()
    if len(count_output) != 2 or not all(value.isdigit() for value in count_output):
        raise UpdateError("Git returned an invalid ahead/behind count.")
    ahead_by, behind_by = (int(value) for value in count_output)
    commits = []
    if relationship == "behind":
        log = _git(
            path,
            "log",
            "--reverse",
            "--format=%H%x1f%s%x1f%an%x1f%cI",
            f"{current}..{remote_commit}",
            timeout=timeout,
        ).stdout
        for line in log.splitlines():
            fields = line.split("\x1f", 3)
            if len(fields) != 4 or not _COMMIT.fullmatch(fields[0]):
                raise UpdateError("Git returned an invalid update commit list.")
            commits.append({
                "commit": fields[0],
                "subject": fields[1],
                "author": fields[2],
                "date": fields[3],
            })
    return {
        "installation": "editable",
        "version": version,
        "checkout": str(path),
        "remote": remote,
        "branch": branch,
        "current_branch": current_branch.stdout.strip(),
        "current_commit": current,
        "remote_commit": remote_commit,
        "relationship": relationship,
        "ahead_by": ahead_by,
        "behind_by": behind_by,
        "commits": commits,
        "revisions_differ": relationship == "behind",
        "worktree_clean": clean,
    }


def check_current_update(*, timeout: int = 10) -> dict:
    """Check the current official branch without changing the checkout."""
    path, _ = _source()
    branch = _git(
        path, "symbolic-ref", "--quiet", "--short", "HEAD", timeout=timeout
    ).stdout.strip()
    if branch not in ("main", "dev"):
        raise UpdateError(f"Update notices are unavailable on branch '{branch}'.")
    return check_update(branch, timeout=timeout)


def _notice_path() -> Path:
    root = Path(
        os.environ.get(
            "WT_STATE_DIR",
            str(Path.home() / ".config" / "windows-tweaks" / "refactor"),
        )
    )
    return root / "update-notice.json"


def update_notice(*, force: bool = False, max_age: int = _UPDATE_NOTICE_MAX_AGE) -> dict | None:
    """Return a cached/current update notice, never an exception."""
    if os.environ.get("WT_UPDATE_CHECK", "1").strip().casefold() in ("0", "false", "no", "off"):
        return None
    path = _notice_path()
    if not force and path.is_file():
        try:
            cached = json.loads(path.read_text(encoding="utf-8"))
            checked_at = datetime.fromisoformat(cached["checked_at"])
            status = cached.get("status")
            if status is not None:
                source, _ = _source()
                current_branch = _git(
                    source,
                    "symbolic-ref",
                    "--quiet",
                    "--short",
                    "HEAD",
                    allowed=(0, 1),
                    timeout=2,
                ).stdout.strip()
                current_commit = _git(
                    source,
                    "rev-parse",
                    "--verify",
                    "HEAD",
                    timeout=2,
                ).stdout.strip()
                if (
                    current_branch != status.get("current_branch")
                    or current_branch != status.get("branch")
                    or current_commit != status.get("current_commit")
                ):
                    raise ValueError("Cached update belongs to another checkout state")
            if datetime.now(timezone.utc).timestamp() - checked_at.timestamp() < max_age:
                return status
        except (OSError, UpdateError, ValueError, TypeError, KeyError, json.JSONDecodeError):
            pass
    try:
        status = check_current_update(timeout=5)
    except (OSError, UpdateError, ValueError, TypeError):
        status = None
    payload = {
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "status": status,
    }
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(".json.tmp")
        temporary.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        temporary.replace(path)
    except OSError:
        pass
    return status


def validate_update(status: dict) -> None:
    """Reject changes that would switch branches or overwrite local work."""
    if status["current_branch"] != status["branch"]:
        raise UpdateError(f"Checkout is on '{status['current_branch']}'; update its current branch explicitly.")
    if not status["worktree_clean"]:
        raise UpdateError("Checkout has local tracked changes; resolve them before updating.")
    relationship = status.get("relationship")
    if relationship == "ahead":
        raise UpdateError(
            "Local branch is ahead of the remote branch; there is no update to install."
        )
    if relationship == "diverged":
        raise UpdateError(
            "Local and remote branches have diverged; review and reconcile the Git history manually."
        )


def update(branch: str, expected: dict, *, include_diagnostics: bool = False) -> dict:
    """Fast-forward the confirmed checkout and refresh its editable installation."""
    status = check_update(branch)
    validate_update(status)
    if status != expected:
        raise UpdateError("Checkout or remote branch changed; review the update and try again.")
    if not status["revisions_differ"]:
        return {**status, "updated": False}
    path = Path(status["checkout"])
    _git(path, "fetch", "--no-tags", "origin", branch)
    fetched = _git(path, "rev-parse", "--verify", "FETCH_HEAD").stdout.strip()
    if fetched != status["remote_commit"]:
        raise UpdateError("Remote branch changed during fetch; review the update and try again.")
    if _git(path, "merge-base", "--is-ancestor", status["current_commit"], fetched, allowed=(0, 1)).returncode:
        raise UpdateError("The remote branch is not a fast-forward; resolve the Git history manually.")
    if _git(path, "rev-parse", "--verify", "HEAD").stdout.strip() != status["current_commit"]:
        raise UpdateError("Checkout changed during fetch; review the update and try again.")
    current_branch = _git(path, "symbolic-ref", "--quiet", "--short", "HEAD", allowed=(0, 1))
    if current_branch.returncode or current_branch.stdout.strip() != status["current_branch"]:
        raise UpdateError("Checkout branch changed during fetch; review the update and try again.")
    if _git(path, "remote", "get-url", "origin").stdout.strip() != status["remote"]:
        raise UpdateError("Checkout origin changed during fetch; review the update and try again.")
    if _git(path, "status", "--porcelain=v1", "--untracked-files=no").stdout.strip():
        raise UpdateError("Checkout changed during fetch; resolve local changes before updating.")
    _git(path, "merge", "--ff-only", "--no-edit", "--no-overwrite-ignore", fetched)
    try:
        args = [sys.executable, "-m", "pip", "install", "--no-input", "--disable-pip-version-check"]
        if not include_diagnostics:
            args.append("--quiet")
        installed = None
        lock_error = None
        for attempt in range(3):
            try:
                installed = _run([*args, "--editable", str(path)], timeout=600)
                break
            except UpdateError as exc:
                lock_error = exc
                lock_text = f"{exc}\n{exc.details}".casefold()
                if not any(marker in lock_text for marker in (
                    "being used by another process",
                    "permission denied",
                    "access is denied",
                    "could not install",
                    "winerror 5",
                    "winerror 32",
                )):
                    raise
                if attempt == 2:
                    break
                time.sleep(2 * (attempt + 1))
        if installed is None:
            raise lock_error or UpdateError("Editable install failed")
    except UpdateError as exc:
        raise UpdateError(f"Checkout advanced from {status['current_commit']} to {fetched}, "
                          f"but the editable install refresh failed: {exc}. "
                          f"After the command exits, run 'python -m pip install -e .' "
                          f"from '{path}' using the same Python environment ({sys.executable}).",
                          details=exc.details) from exc
    result = {**status, "updated": True}
    if installed.stderr.strip():
        result["warnings"] = installed.stderr.strip()
    if include_diagnostics:
        result["installer_output"] = {"stdout": installed.stdout.strip(), "stderr": installed.stderr.strip()}
    return result
