"""Application version helpers."""

from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version


_SOURCE_VERSION = "0.3.0"


def current_version() -> str:
    try:
        return version("windows-tweaks")
    except PackageNotFoundError:
        return _SOURCE_VERSION
