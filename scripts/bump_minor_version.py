"""Bump the package minor version before a main-branch release."""

from __future__ import annotations

import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PYPROJECT = ROOT / "pyproject.toml"
LOCK = ROOT / "uv.lock"
VERSION_MODULE = ROOT / "src" / "windows_tweaks" / "version.py"
VERSION_PATTERN = re.compile(r'^version = "(\d+)\.(\d+)\.(\d+)"$', re.MULTILINE)


def read_version(text: str) -> tuple[int, int, int]:
    match = VERSION_PATTERN.search(text)
    if not match:
        raise ValueError("Version was not found")
    return tuple(int(part) for part in match.groups())


def main() -> int:
    pyproject = PYPROJECT.read_text(encoding="utf-8")
    major, minor, _ = read_version(pyproject)
    updated = f"{major}.{minor + 1}.0"
    PYPROJECT.write_text(
        VERSION_PATTERN.sub(f'version = "{updated}"', pyproject, count=1),
        encoding="utf-8",
    )

    lock = LOCK.read_text(encoding="utf-8")
    package_pattern = re.compile(
        r'(name = "windows-tweaks"\nversion = ")(\d+\.\d+\.\d+)(")'
    )
    match = package_pattern.search(lock)
    if not match:
        raise ValueError("windows-tweaks version was not found in uv.lock")
    LOCK.write_text(
        lock[:match.start()]
        + match.group(1)
        + updated
        + match.group(3)
        + lock[match.end():],
        encoding="utf-8",
    )
    version_module = VERSION_MODULE.read_text(encoding="utf-8")
    VERSION_MODULE.write_text(
        re.sub(
            r'^_SOURCE_VERSION = "\d+\.\d+\.\d+"$',
            f'_SOURCE_VERSION = "{updated}"',
            version_module,
            count=1,
            flags=re.MULTILINE,
        ),
        encoding="utf-8",
    )
    print(updated)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
