"""Require the dev branch to advance the minor version before merging to main."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
VERSION_PATTERN = re.compile(r'^version = "(\d+)\.(\d+)\.(\d+)"$', re.MULTILINE)


def version_from(text: str) -> tuple[int, int, int]:
    match = VERSION_PATTERN.search(text)
    if not match:
        raise ValueError("Version was not found")
    return tuple(int(part) for part in match.groups())


def main() -> int:
    base = sys.argv[1] if len(sys.argv) > 1 else "origin/main"
    base_text = subprocess.run(
        ["git", "show", f"{base}:pyproject.toml"],
        check=True,
        cwd=ROOT,
        capture_output=True,
        text=True,
    ).stdout
    base_version = version_from(base_text)
    current_version = version_from(
        (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    )
    expected = (base_version[0], base_version[1] + 1, 0)
    if current_version != expected:
        print(
            f"Current version is {'.'.join(map(str, current_version))}; "
            f"expected {'.'.join(map(str, expected))} before merging to main.",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
