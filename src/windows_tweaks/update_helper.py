"""Headless updater used after the desktop process has exited."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from . import update as updater


def _wait_for_parent(pid: int, *, timeout: int = 120) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            if os.name == "nt":
                import ctypes

                kernel32 = ctypes.windll.kernel32
                handle = kernel32.OpenProcess(0x00100000, False, pid)
                if not handle:
                    return
                try:
                    result = kernel32.WaitForSingleObject(handle, 250)
                    if result != 0x00000102:
                        return
                finally:
                    kernel32.CloseHandle(handle)
            else:
                os.kill(pid, 0)
                time.sleep(0.25)
        except (OSError, AttributeError):
            return
    raise updater.UpdateError("The previous GUI process did not exit in time.")


def _write_result(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".json.tmp")
    temporary.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    temporary.replace(path)


def _launch_gui(log_path: Path) -> None:
    flags = 0
    if os.name == "nt":
        flags = (
            subprocess.CREATE_NEW_PROCESS_GROUP
            | subprocess.DETACHED_PROCESS
        )
    with log_path.open("ab") as log:
        subprocess.Popen(
            [sys.executable, "-m", "windows_tweaks.web_gui"],
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=subprocess.STDOUT,
            cwd=os.getcwd(),
            close_fds=True,
            creationflags=flags,
        )


def run(request_path: Path, result_path: Path, parent_pid: int) -> int:
    try:
        request = json.loads(request_path.read_text(encoding="utf-8"))
        branch = request["branch"]
        expected = request["expected"]
        _wait_for_parent(parent_pid)
        result = updater.update(branch, expected)
        payload = {
            "updated": bool(result.get("updated")),
            "message": (
                "Windows Tweaks was updated and restarted."
                if result.get("updated")
                else "Windows Tweaks was already current."
            ),
        }
        exit_code = 0
    except (OSError, ValueError, KeyError, updater.UpdateError) as exc:
        payload = {
            "updated": False,
            "error": str(exc),
            "message": f"Update could not be completed: {exc}",
        }
        exit_code = 1
    finally:
        request_path.unlink(missing_ok=True)
        _write_result(result_path, payload)
        _launch_gui(result_path.parent / "update-helper.log")
    return exit_code


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--request", required=True, type=Path)
    parser.add_argument("--result", required=True, type=Path)
    parser.add_argument("--parent-pid", required=True, type=int)
    arguments = parser.parse_args()
    return run(arguments.request, arguments.result, arguments.parent_pid)


if __name__ == "__main__":
    raise SystemExit(main())
