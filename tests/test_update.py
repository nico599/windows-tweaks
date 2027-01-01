import json
import subprocess
import sys
from datetime import datetime, timezone
import pytest

from windows_tweaks import update as updater


OFFICIAL = "https://github.com/nico599/windows-tweaks.git"


def git(*args):
    return subprocess.run(["git", *map(str, args)], check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def checkout(tmp_path, monkeypatch):
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(tmp_path / "empty-git-config"))
    remote = tmp_path / "remote.git"
    seed = tmp_path / "seed"
    project = tmp_path / "checkout"
    git("init", "--bare", remote)
    git("init", "-b", "main", seed)
    git("-C", seed, "config", "user.name", "Update test")
    git("-C", seed, "config", "user.email", "update-test@example.invalid")
    package = seed / "src" / "windows_tweaks"
    package.mkdir(parents=True)
    (package / "__init__.py").write_text("version = 1\n", encoding="utf-8")
    (seed / "pyproject.toml").write_text("[project]\nname = 'windows-tweaks'\n", encoding="utf-8")
    git("-C", seed, "add", ".")
    git("-C", seed, "commit", "-m", "initial")
    git("-C", seed, "remote", "add", "origin", remote)
    git("-C", seed, "push", "origin", "main")
    git("-C", seed, "push", "origin", "main:refs/heads/dev")
    git("clone", "--branch", "main", remote, project)
    git("-C", project, "config", "user.name", "Update test")
    git("-C", project, "config", "user.email", "update-test@example.invalid")
    git("-C", project, "remote", "set-url", "origin", OFFICIAL)
    git("-C", project, "config", f"url.{remote.as_uri()}.insteadOf", OFFICIAL)

    class Installed:
        version = "0.2.0"

        def read_text(self, name):
            assert name == "direct_url.json"
            return json.dumps({"url": project.as_uri(), "dir_info": {"editable": True}})

    monkeypatch.setattr(updater, "distribution", lambda name: Installed())
    monkeypatch.setattr(updater, "__file__", str(project / "src" / "windows_tweaks" / "update.py"))
    original_git = updater._git

    def local_git(path, *args, **kwargs):
        if args == ("remote", "get-url", "origin"):
            return subprocess.CompletedProcess(["git", *args], 0, OFFICIAL + "\n", "")
        return original_git(path, *args, **kwargs)

    monkeypatch.setattr(updater, "_git", local_git)
    return project, seed


def advance(seed, text="version = 2\n"):
    (seed / "src" / "windows_tweaks" / "__init__.py").write_text(text, encoding="utf-8")
    git("-C", seed, "add", ".")
    git("-C", seed, "commit", "-m", "update")
    git("-C", seed, "push", "origin", "main")
    return git("-C", seed, "rev-parse", "HEAD")


def fake_pip(monkeypatch, *, fail=False):
    calls = []
    original_run = updater._run

    def run(args, **kwargs):
        if args[0] == sys.executable:
            calls.append(args)
            if fail:
                raise updater.UpdateError("pip failed")
            return subprocess.CompletedProcess(args, 0, "installed", "installer warning")
        return original_run(args, **kwargs)

    monkeypatch.setattr(updater, "_run", run)
    return calls


def test_check_is_read_only_and_update_fast_forwards_and_refreshes(checkout, monkeypatch, tmp_path):
    project, seed = checkout
    before = git("-C", project, "rev-parse", "HEAD")
    target = advance(seed)
    calls = fake_pip(monkeypatch)
    state = tmp_path / "user-state.json"
    state.write_text("unchanged", encoding="utf-8")

    status = updater.check_update()
    assert status["current_commit"] == before and status["remote_commit"] == target
    assert status["revisions_differ"] and status["worktree_clean"]
    assert status["relationship"] == "behind"
    assert status["ahead_by"] == 0 and status["behind_by"] == 1
    assert status["commits"] == [{
        "commit": target,
        "subject": "update",
        "author": "Update test",
        "date": status["commits"][0]["date"],
    }]
    assert status["current_branch"] == status["branch"] == "main"
    assert git("-C", project, "rev-parse", "HEAD") == before
    assert not (project / ".git" / "FETCH_HEAD").exists() and not calls

    result = updater.update("main", expected=status)
    assert result["updated"] and result["warnings"] == "installer warning"
    assert "installer_output" not in result
    assert git("-C", project, "rev-parse", "HEAD") == target
    assert (project / "src" / "windows_tweaks" / "__init__.py").read_text() == "version = 2\n"
    assert calls == [[sys.executable, "-m", "pip", "install", "--no-input",
                      "--disable-pip-version-check", "--quiet", "--editable", str(project)]]
    assert state.read_text() == "unchanged"


@pytest.mark.parametrize("kind", ["modified", "staged"])
def test_update_rejects_dirty_checkout(checkout, monkeypatch, kind):
    project, seed = checkout
    advance(seed)
    calls = fake_pip(monkeypatch)
    path = project / ("new-file" if kind == "untracked" else "pyproject.toml")
    path.write_text("local work\n", encoding="utf-8")
    if kind == "staged":
        git("-C", project, "add", path)
    status = updater.check_update()
    assert not status["worktree_clean"]
    with pytest.raises(updater.UpdateError, match="local tracked changes"):
        updater.update("main", expected=status)
    assert path.read_text() == "local work\n" and not calls
    assert not (project / ".git" / "FETCH_HEAD").exists()


def test_update_allows_runtime_untracked_files(checkout, monkeypatch):
    project, seed = checkout
    advance(seed)
    calls = fake_pip(monkeypatch)
    runtime = project / "runtime-cache.json"
    runtime.write_text("local runtime state\n", encoding="utf-8")

    status = updater.check_update()
    result = updater.update("main", expected=status)

    assert status["worktree_clean"] is True
    assert result["updated"] is True and calls
    assert runtime.read_text(encoding="utf-8") == "local runtime state\n"


def test_update_retries_transient_pip_file_lock(checkout, monkeypatch):
    project, seed = checkout
    advance(seed)
    calls = []
    original_run = updater._run

    def run(args, **kwargs):
        if args[0] == sys.executable:
            calls.append(args)
            if len(calls) == 1:
                raise updater.UpdateError(
                    "pip failed",
                    details="WinError 32: The process cannot access the file because it is being used by another process",
                )
            return subprocess.CompletedProcess(args, 0, "installed", "")
        return original_run(args, **kwargs)

    monkeypatch.setattr(updater, "_run", run)
    monkeypatch.setattr(updater.time, "sleep", lambda seconds: None)
    status = updater.check_update()

    result = updater.update("main", expected=status)

    assert result["updated"] is True
    assert len(calls) == 2


def test_update_rejects_branch_mismatch_and_divergence(checkout, monkeypatch):
    project, seed = checkout
    calls = fake_pip(monkeypatch)
    other_branch = updater.check_update("dev")
    with pytest.raises(updater.UpdateError, match="Checkout is on 'main'"):
        updater.update("dev", expected=other_branch)

    (project / "local-file").write_text("local commit", encoding="utf-8")
    git("-C", project, "add", "local-file")
    git("-C", project, "commit", "-m", "local commit")
    local_commit = git("-C", project, "rev-parse", "HEAD")
    advance(seed)
    status = updater.check_update()
    assert status["relationship"] == "diverged"
    assert status["ahead_by"] == 1 and status["behind_by"] == 1
    with pytest.raises(updater.UpdateError, match="diverged"):
        updater.update("main", expected=status)
    assert git("-C", project, "rev-parse", "HEAD") == local_commit and not calls


def test_check_reports_local_branch_ahead_without_offering_update(checkout):
    project, _ = checkout
    (project / "local-file").write_text("local commit", encoding="utf-8")
    git("-C", project, "add", "local-file")
    git("-C", project, "commit", "-m", "local ahead")

    status = updater.check_update()

    assert status["relationship"] == "ahead"
    assert status["ahead_by"] == 1 and status["behind_by"] == 0
    assert status["commits"] == []
    assert status["revisions_differ"] is False
    with pytest.raises(updater.UpdateError, match="ahead"):
        updater.validate_update(status)


def test_check_treats_equal_trees_as_equivalent_despite_different_history(checkout):
    project, seed = checkout
    (project / "same-content.txt").write_text("same\n", encoding="utf-8")
    git("-C", project, "add", "same-content.txt")
    git("-C", project, "commit", "-m", "local history")
    (seed / "same-content.txt").write_text("same\n", encoding="utf-8")
    git("-C", seed, "add", "same-content.txt")
    git("-C", seed, "commit", "-m", "remote history")
    git("-C", seed, "push", "origin", "main")

    status = updater.check_update()

    assert status["relationship"] == "equivalent"
    assert status["ahead_by"] == 1 and status["behind_by"] == 1
    assert status["revisions_differ"] is False
    updater.validate_update(status)


def test_update_rejects_detached_head_and_does_not_refresh_unchanged_checkout(checkout, monkeypatch):
    project, _ = checkout
    calls = fake_pip(monkeypatch)
    status = updater.check_update()
    assert not updater.update("main", expected=status)["updated"]
    assert not calls and not (project / ".git" / "FETCH_HEAD").exists()
    git("-C", project, "checkout", "--detach")
    with pytest.raises(updater.UpdateError, match="detached"):
        updater.check_update()


def test_update_notice_is_cached_and_can_be_disabled(monkeypatch, tmp_path):
    monkeypatch.setenv("WT_STATE_DIR", str(tmp_path / "state"))
    calls = []
    status = {
        "branch": "dev",
        "current_branch": "dev",
        "current_commit": "a" * 40,
        "remote_commit": "b" * 40,
        "revisions_differ": True,
        "worktree_clean": True,
    }
    monkeypatch.setattr(
        updater, "check_current_update",
        lambda **kwargs: calls.append(kwargs) or status,
    )
    monkeypatch.setattr(updater, "_source", lambda: (tmp_path, "test"))
    monkeypatch.setattr(
        updater,
        "_git",
        lambda *args, **kwargs: subprocess.CompletedProcess(
            [],
            0,
            ("dev\n" if "symbolic-ref" in args else f"{status['current_commit']}\n"),
            "",
        ),
    )
    assert updater.update_notice() == status
    assert updater.update_notice() == status
    assert calls == [{"timeout": 5}]
    monkeypatch.setenv("WT_UPDATE_CHECK", "0")
    assert updater.update_notice(force=True) is None
    assert len(calls) == 1


def test_update_notice_discards_cache_after_branch_switch(monkeypatch, tmp_path):
    monkeypatch.setenv("WT_STATE_DIR", str(tmp_path / "state"))
    old = {
        "branch": "dev",
        "current_branch": "dev",
        "current_commit": "a" * 40,
        "remote_commit": "b" * 40,
        "revisions_differ": True,
        "worktree_clean": True,
    }
    current = {**old, "branch": "main", "current_branch": "main"}
    path = tmp_path / "state" / "update-notice.json"
    path.parent.mkdir(parents=True)
    path.write_text(
        json.dumps({
            "checked_at": datetime.now(timezone.utc).isoformat(),
            "status": old,
        }),
        encoding="utf-8",
    )
    monkeypatch.setattr(updater, "_source", lambda: (tmp_path, "test"))
    monkeypatch.setattr(
        updater,
        "_git",
        lambda *args, **kwargs: subprocess.CompletedProcess(
            [],
            0,
            ("main\n" if "symbolic-ref" in args else f"{current['current_commit']}\n"),
            "",
        ),
    )
    monkeypatch.setattr(
        updater,
        "check_current_update",
        lambda **kwargs: current,
    )

    assert updater.update_notice() == current


def test_update_notice_discards_cache_after_manual_fast_forward(monkeypatch, tmp_path):
    monkeypatch.setenv("WT_STATE_DIR", str(tmp_path / "state"))
    old = {
        "branch": "dev",
        "current_branch": "dev",
        "current_commit": "a" * 40,
        "remote_commit": "b" * 40,
        "revisions_differ": True,
        "worktree_clean": True,
    }
    current = {
        **old,
        "current_commit": "b" * 40,
        "revisions_differ": False,
    }
    path = tmp_path / "state" / "update-notice.json"
    path.parent.mkdir(parents=True)
    path.write_text(
        json.dumps({
            "checked_at": datetime.now(timezone.utc).isoformat(),
            "status": old,
        }),
        encoding="utf-8",
    )
    monkeypatch.setattr(updater, "_source", lambda: (tmp_path, "test"))
    monkeypatch.setattr(
        updater,
        "_git",
        lambda *args, **kwargs: subprocess.CompletedProcess(
            [],
            0,
            ("dev\n" if "symbolic-ref" in args else f"{current['current_commit']}\n"),
            "",
        ),
    )
    monkeypatch.setattr(updater, "check_current_update", lambda **kwargs: current)

    assert updater.update_notice() == current


def test_update_preserves_ignored_file_that_conflicts_with_remote(checkout, monkeypatch):
    project, seed = checkout
    (project / ".git" / "info" / "exclude").write_text("local-file\n", encoding="utf-8")
    (project / "local-file").write_text("local", encoding="utf-8")
    (seed / "local-file").write_text("remote", encoding="utf-8")
    git("-C", seed, "add", "local-file")
    git("-C", seed, "commit", "-m", "add file")
    git("-C", seed, "push", "origin", "main")
    original = git("-C", project, "rev-parse", "HEAD")
    calls = fake_pip(monkeypatch)
    status = updater.check_update()
    assert status["worktree_clean"]
    with pytest.raises(updater.UpdateError):
        updater.update("main", expected=status)
    assert (project / "local-file").read_text() == "local"
    assert git("-C", project, "rev-parse", "HEAD") == original and not calls


def test_update_rechecks_remote_and_local_work_before_mutating(checkout, monkeypatch):
    project, seed = checkout
    advance(seed)
    calls = fake_pip(monkeypatch)
    status = updater.check_update()
    advance(seed, "version = 3\n")
    with pytest.raises(updater.UpdateError, match="changed"):
        updater.update("main", expected=status)
    status = updater.check_update()
    (project / "pyproject.toml").write_text("[project]\nname='changed'\n", encoding="utf-8")
    with pytest.raises(updater.UpdateError, match="local tracked changes"):
        updater.update("main", expected=status)
    assert not calls and not (project / ".git" / "FETCH_HEAD").exists()


@pytest.mark.parametrize("change", ["branch", "origin"])
def test_update_rechecks_branch_and_origin_after_fetch(checkout, monkeypatch, change):
    project, seed = checkout
    advance(seed)
    calls = fake_pip(monkeypatch)
    status = updater.check_update()
    original_git = updater._git
    fetched = False

    def changed_git(path, *args, **kwargs):
        nonlocal fetched
        if fetched and change == "origin" and args == ("remote", "get-url", "origin"):
            return subprocess.CompletedProcess(["git"], 0, "https://example.invalid/repo\n", "")
        result = original_git(path, *args, **kwargs)
        if args == ("fetch", "--no-tags", "origin", "main"):
            fetched = True
            if change == "branch":
                git("-C", project, "checkout", "-b", "other")
        return result

    monkeypatch.setattr(updater, "_git", changed_git)
    with pytest.raises(updater.UpdateError, match=f"{change} changed"):
        updater.update("main", expected=status)
    assert git("-C", project, "rev-parse", "HEAD") == status["current_commit"] and not calls


def test_update_rejects_remote_revision_changed_during_fetch(checkout, monkeypatch):
    project, seed = checkout
    advance(seed)
    calls = fake_pip(monkeypatch)
    status = updater.check_update()
    original_git = updater._git

    def changed_git(path, *args, **kwargs):
        if args == ("rev-parse", "--verify", "FETCH_HEAD"):
            return subprocess.CompletedProcess(["git"], 0, "f" * 40 + "\n", "")
        return original_git(path, *args, **kwargs)

    monkeypatch.setattr(updater, "_git", changed_git)
    with pytest.raises(updater.UpdateError, match="Remote branch changed during fetch"):
        updater.update("main", expected=status)
    assert git("-C", project, "rev-parse", "HEAD") == status["current_commit"] and not calls


def test_install_failure_reports_the_advanced_checkout(checkout, monkeypatch):
    project, seed = checkout
    target = advance(seed)
    calls = fake_pip(monkeypatch, fail=True)
    status = updater.check_update()
    with pytest.raises(updater.UpdateError, match="advanced from .*refresh failed") as error:
        updater.update("main", expected=status)
    assert target in str(error.value) and "python -m pip install -e ." in str(error.value)
    assert str(project) in str(error.value) and sys.executable in str(error.value)
    assert git("-C", project, "rev-parse", "HEAD") == target and calls


def test_installer_diagnostics_are_opt_in(checkout, monkeypatch):
    _, seed = checkout
    advance(seed)
    calls = fake_pip(monkeypatch)
    status = updater.check_update()
    result = updater.update("main", expected=status, include_diagnostics=True)
    assert result["installer_output"] == {"stdout": "installed", "stderr": "installer warning"}
    assert "--quiet" not in calls[0]


def test_run_error_summarizes_output_and_preserves_diagnostics(monkeypatch):
    def failed(*args, **kwargs):
        return subprocess.CompletedProcess(args[0], 1, "long build output", "ERROR: access denied\nextra context")

    monkeypatch.setattr(updater.subprocess, "run", failed)
    with pytest.raises(updater.UpdateError) as error:
        updater._run(["pip"])
    assert "access denied" in str(error.value)
    assert "long build output" not in str(error.value)
    assert "long build output" in error.value.details and "extra context" in error.value.details


@pytest.mark.parametrize("direct", [
    None, "{bad", "{}", '{"url":"file:relative","dir_info":{"editable":true}}',
    '{"url":"https://example.invalid","dir_info":{"editable":true}}',
    '{"url":"file:///tmp/other","dir_info":{"editable":true}}',
    '{"url":"file:///tmp/other","dir_info":{"editable":false}}',
])
def test_non_editable_installations_are_not_replaced(monkeypatch, direct):
    class Installed:
        version = "0.2.0"

        def read_text(self, name):
            return direct

    monkeypatch.setattr(updater, "distribution", lambda name: Installed())
    with pytest.raises(updater.UpdateError):
        updater.check_update()


def test_update_rejects_untrusted_origin_before_contacting_it(checkout, monkeypatch):
    project, _ = checkout
    calls = []

    def untrusted(path, *args, **kwargs):
        calls.append(args)
        if args == ("rev-parse", "--show-toplevel"):
            return subprocess.CompletedProcess(["git"], 0, str(project), "")
        if args == ("remote", "get-url", "origin"):
            return subprocess.CompletedProcess(["git"], 0, "https://example.invalid/repo", "")
        raise AssertionError("Unexpected Git command")

    monkeypatch.setattr(updater, "_git", untrusted)
    with pytest.raises(updater.UpdateError, match="not the official"):
        updater.check_update()
    assert calls == [("rev-parse", "--show-toplevel"), ("remote", "get-url", "origin")]


def test_missing_command_is_reported(monkeypatch):
    def missing(*args, **kwargs):
        raise FileNotFoundError("missing")

    monkeypatch.setattr(updater.subprocess, "run", missing)
    with pytest.raises(updater.UpdateError, match="Required command not found: git"):
        updater._run(["git", "--version"])


def test_frozen_installation_is_not_replaced(monkeypatch):
    monkeypatch.setattr(updater.sys, "frozen", True, raising=False)
    with pytest.raises(updater.UpdateError, match="package manager"):
        updater.check_update()
