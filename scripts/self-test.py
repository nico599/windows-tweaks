#!/usr/bin/env python3
"""
wintweaks self-test runner

Invokes all wintweaks capabilities in a safe, read-only/dry-run manner
and writes a detailed log file for debugging on Windows.

Usage:
    python scripts/self-test.py [--log-file PATH] [--skip-commands LIST]

The log file will be created in the current directory by default.
All output is captured to the log file so you can scp it back.
"""

import argparse
import datetime
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

# Commands to test - all read-only or dry-run safe
# Note: click converts underscores to hyphens in command names
TEST_COMMANDS = [
    # Core queries (read-only)
    ("query", "Query all tweaks"),
    ("help", "Show help/usage"),
    ("version", "Print version"),
    ("state", "Show current state"),
    ("list-backups", "List backup files"),
    ("clear-cache", "Clear cache (safe operation)"),
    ("view-logs", "View logs"),
    ("gpo-report", "Generate GPO report"),
    ("gpo-registry", "Show GPO registry mappings"),
    ("appx-list-all", "List all AppX packages"),
    ("appx-list-bloatware", "List bloatware candidates"),
    # Dry-run safe operations
    ("apply --dry-run", "Apply tweaks in dry-run mode"),
    ("save --dry-run", "Save config in dry-run mode"),
    ("profile-generate", "Generate profile (read-only)"),
    # Update check (non-destructive)
    ("update --dry-run", "Check for updates (dry-run, no changes)"),
    # Additional safe operations
    ("load", "Load a profile (no args = show usage)"),
    ("gpo-apply --help", "Show gpo-apply help"),
]


def run_command(cmd: str, log_path: Path) -> bool:
    """Run a single wintweaks command and capture output to log. Returns True on success."""
    parts = cmd.split()
    try:
        result = subprocess.run(
            ["wintweaks"] + parts,
            capture_output=True,
            text=True,
            timeout=120,
        )
        status = "OK" if result.returncode == 0 else f"RC={result.returncode}"
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(f"\n{'='*60}\n")
            f.write(f"[{status}] Command: wintweaks {' '.join(parts)}\n")
            f.write("-"*60 + "\n")
            if result.stdout:
                f.write("STDOUT:\n" + result.stdout + "\n")
            else:
                f.write("STDOUT: (none)\n")
            if result.stderr:
                f.write("STDERR:\n" + result.stderr + "\n")
            else:
                f.write("STDERR: (none)\n")
        return result.returncode == 0
    except subprocess.TimeoutExpired:
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(f"\n[TIMEOUT] Command timed out: wintweaks {' '.join(parts)}\n")
        return False
    except Exception as e:
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(f"\n[ERROR] Command failed: wintweaks {' '.join(parts)}\n")
            f.write(f"Exception: {type(e).__name__}: {e}\n")
        return False


def main():
    parser = argparse.ArgumentParser(description="wintweaks self-test runner")
    parser.add_argument(
        "--log-file",
        type=str,
        default="wintweaks_selftest.log",
        help="Path to write the log file (default: wintweaks_selftest.log)",
    )
    parser.add_argument(
        "--skip-commands",
        type=str,
        default="",
        help="Comma-separated list of commands to skip (e.g. 'apply,update')",
    )
    args = parser.parse_args()

    log_path = Path(args.log_file)
    skipped = [c.strip() for c in args.skip_commands.split(",") if c.strip()]

    # Write header
    timestamp = datetime.datetime.now().isoformat()
    with open(log_path, "w", encoding="utf-8") as f:
        f.write(f"wintweaks Self-Test Report\n")
        f.write(f"Generated: {timestamp}\n")
        f.write(f"Python: {sys.version}\n")
        f.write(f"Platform: {sys.platform}\n")
        f.write(f"Working directory: {os.getcwd()}\n")
        f.write(f"Log file: {log_path}\n")
        f.write("="*60 + "\n\n")

        # Check wintweaks is available
        try:
            version_result = subprocess.run(
                ["wintweaks", "--version"],
                capture_output=True,
                text=True,
                timeout=30,
            )
            if version_result.returncode == 0:
                f.write(f"wintweaks version check: OK\n")
                f.write(version_result.stdout.strip() + "\n\n")
            else:
                f.write(f"wintweaks version check: FAILED (RC={version_result.returncode})\n")
                f.write(version_result.stderr.strip() + "\n\n")
        except Exception as e:
            f.write(f"wintweaks version check: ERROR - {e}\n\n")

        # Run each command
        passed = 0
        failed = 0
        for cmd, description in TEST_COMMANDS:
            if cmd.split()[0] in skipped:
                f.write(f"[SKIPPED] {description}: {cmd}\n")
                continue
            if run_command(cmd, log_path):
                passed += 1
            else:
                failed += 1

    # Write summary
    with open(log_path, "a", encoding="utf-8") as f:
        f.write("\n" + "="*60 + "\n")
        f.write("SELF-TEST SUMMARY\n")
        f.write("="*60 + "\n")
        f.write(f"Total commands tested: {len(TEST_COMMANDS)}\n")
        f.write(f"Passed: {passed}\n")
        f.write(f"Failed: {failed}\n")
        f.write(f"Skipped: {len(skipped)}\n")

    # Print summary to console too
    print(f"Self-test complete. Log written to: {log_path}")
    print(f"Commands passed: {passed}, failed: {failed}, skipped: {len(skipped)}")


if __name__ == "__main__":
    main()
