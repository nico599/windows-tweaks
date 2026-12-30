"""TTY-aware status and table formatting helpers for CLI output."""

import os
import sys

import click


STATUS = {
    "applied": ("✅", "OK"),
    "already_set": ("==", "=="),
    "failed": ("❌", "FAILED"),
    "pending": ("⏳", "PENDING"),
    "not_set": ("◻", "NOT SET"),
    "removed": ("✅", "REMOVED"),
    "protected": ("🛡", "PROTECTED"),
    "candidate": ("⚠", "CANDIDATE"),
    "running": ("▶", "RUNNING"),
    "unknown": ("?", "UNKNOWN"),
}


def supports_color() -> bool:
    """Return whether status color should be emitted."""
    if os.environ.get("NO_COLOR"):
        return False
    stream = getattr(sys, "stdout", None)
    return bool(getattr(stream, "isatty", lambda: False)())


def status(status_name: str) -> str:
    """Format a status indicator for terminal or plain output."""
    emoji, plain = STATUS.get(status_name, ("?", "UNKNOWN"))
    if supports_color():
        color = {
            "applied": "green",
            "removed": "green",
            "already_set": "cyan",
            "failed": "red",
            "protected": "red",
            "candidate": "yellow",
            "running": "green",
            "not_set": "white",
            "pending": "cyan",
            "unknown": "yellow",
        }.get(status_name, "white")
        return click.style(emoji, fg=color)
    return plain


def table_row(columns: list[str], widths: list[int]) -> str:
    """Format a simple plain-text table row."""
    return "  ".join(str(value).ljust(width) for value, width in zip(columns, widths))
