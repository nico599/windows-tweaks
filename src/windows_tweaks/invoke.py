"""Invoke API for running wintweaks commands on a remote Windows host via SSH.

This module provides a Python API to securely execute wintweaks commands on a
remote host, with verbose logging and structured result capture.

Usage:
    from windows_tweaks.invoke import run_command, run_with_logging, InvokeResult

    # Simple command execution
    result = run_command("wintweaks --version")

    # Verbose logging
    result = run_with_logging("wintweaks query", log_level="DEBUG")

    # With sudo
    result = run_command("sudo wintweaks apply --dry-run", sudo=True)
"""

import getpass
import json
import logging
import os
import subprocess
import sys
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

# Load .env if it exists
ENV_FILE = Path(__file__).parent.parent.parent / ".env"
if ENV_FILE.exists():
    env_content = ENV_FILE.read_text(encoding="utf-8")
    for line in env_content.splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, _, value = line.partition("=")
            os.environ[key.strip()] = value.strip().strip('"\'')

WIN_HOST = os.environ.get("WIN_HOST", os.environ.get("SSH_TEST_HOST", ""))


@dataclass
class InvokeResult:
    """Structured result of an SSH command execution."""

    command: str
    stdout: str
    stderr: str
    returncode: int
    success: bool
    elapsed_seconds: float
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    verbose_log: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "command": self.command,
            "stdout": self.stdout,
            "stderr": self.stderr,
            "returncode": self.returncode,
            "success": self.success,
            "elapsed_seconds": self.elapsed_seconds,
            "timestamp": self.timestamp,
            "verbose_log": self.verbose_log,
        }


class InvokeError(Exception):
    """Raised when an SSH command fails."""

    def __init__(self, message: str, result: Optional[InvokeResult] = None):
        super().__init__(message)
        self.result = result


def _get_ssh_options(password_prompt: bool = True) -> List[str]:
    """Get SSH command options based on authentication mode."""
    opts = [
        "-o",
        "BatchMode=yes",
        "-o",
        "StrictHostKeyChecking=no",
        "-o",
        "ConnectTimeout=30",
    ]

    if password_prompt:
        opts.extend(["-o", "PreferredAuthentications=password"])
    else:
        opts.extend(["-o", "PreferredAuthentications=publickey"])

    return opts


def _run_ssh_command(
    command: str, password_prompt: bool = True, verbose: bool = False
) -> subprocess.CompletedProcess:
    """Run an SSH command and return the completed process."""
    ssh_opts = _get_ssh_options(password_prompt=password_prompt)

    try:
        result = subprocess.run(
            ssh_opts + [WIN_HOST, command],
            capture_output=True,
            text=True,
            timeout=120,
            creationflags=0x08000000 if hasattr(subprocess, "CREATE_NO_WINDOW") else 0x08000000,
        )
        return result
    except subprocess.TimeoutExpired as e:
        raise InvokeError(f"Command timed out after 120 seconds: {command}") from e
    except FileNotFoundError:
        raise InvokeError("SSH client not found. Please install SSH.")


def _check_passwordless_auth() -> bool:
    """Check if passwordless authentication is available."""
    try:
        result = subprocess.run(
            _get_ssh_options(password_prompt=False) + [WIN_HOST, "exit"],
            capture_output=True,
            text=True,
            timeout=30,
            creationflags=0x08000000 if hasattr(subprocess, "CREATE_NO_WINDOW") else 0x08000000,
        )
        return result.returncode == 0
    except Exception:
        return False


def run_command(
    command: str,
    sudo: bool = False,
    password_prompt: bool = True,
    timeout: int = 120,
) -> InvokeResult:
    """Run a command on the remote host and return structured results.

    Args:
        command: The command to execute (e.g., "wintweaks --version").
        sudo: Whether to prefix with sudo.
        password_prompt: Whether to prompt for password if key auth fails.
        timeout: Timeout in seconds.

    Returns:
        InvokeResult with stdout, stderr, returncode, and elapsed time.

    Raises:
        InvokeError: If the command fails or SSH is unavailable.
    """
    start_time = datetime.now()
    verbose_log: List[str] = []

    verbose_log.append(f"[{start_time.isoformat()}] Starting command: {command}")

    full_command = f"sudo {command}" if sudo else command

    try:
        result = _run_ssh_command(full_command, password_prompt=password_prompt)
    except InvokeError as e:
        verbose_log.append(f"[{datetime.now().isoformat()}] ERROR: {e}")
        raise

    elapsed = (datetime.now() - start_time).total_seconds()

    verbose_log.append(
        f"[{datetime.now().isoformat()}] Return code: {result.returncode}"
    )
    verbose_log.append(f"[{datetime.now().isoformat()}] Output length: {len(result.stdout)} chars")

    success = result.returncode == 0

    return InvokeResult(
        command=command,
        stdout=result.stdout,
        stderr=result.stderr,
        returncode=result.returncode,
        success=success,
        elapsed_seconds=elapsed,
        verbose_log=verbose_log,
    )


def run_with_logging(
    command: str,
    log_level: str = "INFO",
    password_prompt: bool = True,
    on_progress: Optional[Callable[[str], None]] = None,
) -> InvokeResult:
    """Run a command with verbose logging to the console.

    Args:
        command: The command to execute.
        log_level: Logging level ("DEBUG", "INFO", "WARNING", "ERROR").
        password_prompt: Whether to prompt for password if key auth fails.
        on_progress: Optional callback for progress messages.

    Returns:
        InvokeResult with captured output and verbose log.
    """
    levels = {"DEBUG": logging.DEBUG, "INFO": logging.INFO, "WARNING": logging.WARNING, "ERROR": logging.ERROR}
    level = levels.get(log_level.upper(), logging.INFO)

    # Configure logger
    logger = logging.getLogger("windows_tweaks.invoke")
    logger.setLevel(level)

    # Remove existing handlers
    logger.handlers.clear()

    handler = logging.StreamHandler(sys.stderr)
    formatter = logging.Formatter(
        "%(asctime)s [%(levelname)s] %(message)s", datefmt="%Y-%m-%d %H:%M:%S"
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)

    logger.info(f"╔════════════════════════════════════════════╗")
    logger.info(f"║     Windows Tweaks Invoke API              ║")
    logger.info(f"╚════════════════════════════════════════════╝")
    logger.info(f"Target: {WIN_HOST}")
    logger.info(f"Command: {command}")
    logger.info("-" * 50)

    try:
        result = run_command(command, password_prompt=password_prompt)
    except InvokeError as e:
        logger.error(f"Command failed: {e}")
        return InvokeResult(
            command=command,
            stdout="",
            stderr=str(e),
            returncode=-1,
            success=False,
            elapsed_seconds=0.0,
            verbose_log=[],
        )

    if result.success:
        logger.info("✓ Command completed successfully")
        if result.stdout:
            logger.info(f"\n--- STDOUT ({len(result.stdout)} chars) ---")
            logger.info(result.stdout)
            logger.info("--- END OUTPUT ---")
    else:
        logger.error("✗ Command failed")
        if result.stderr:
            logger.error(f"STDERR: {result.stderr}")

    logger.info(f"Elapsed: {result.elapsed_seconds:.3f}s")
    logger.info("-" * 50)

    if on_progress:
        on_progress(f"Completed: {command} (returncode={result.returncode})")

    return result


def run_interactive(
    command: str,
    password_prompt: bool = True,
    sudo: bool = False,
) -> InvokeResult:
    """Run a command interactively, prompting for password if needed.

    This is the primary entry point for testing wintweaks remotely. It handles
    passwordless auth detection and prompts for password only when necessary.

    Args:
        command: The command to execute.
        password_prompt: Whether to prompt for password if key auth fails.
        sudo: Whether to prefix with sudo.

    Returns:
        InvokeResult with captured output.

    Raises:
        InvokeError: If SSH connection fails.
    """
    full_command = f"sudo {command}" if sudo else command

    # Check if passwordless auth works
    if _check_passwordless_auth():
        print("✓ Passwordless authentication available (SSH key)")
    else:
        print("⚠ No passwordless auth detected. Enter password interactively:")
        password = getpass.getpass("Password: ")
        # Use password only for this connection, never store it
        subprocess.run(
            ["ssh", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=no", WIN_HOST, "exit"],
            input=password,
            capture_output=True,
            text=True,
            timeout=60,
            creationflags=0x08000000 if hasattr(subprocess, "CREATE_NO_WINDOW") else 0x08000000,
        )

    return run_command(full_command, password_prompt=False)


def check_connection() -> Dict[str, Any]:
    """Check SSH connectivity to the remote host.

    Returns:
        Dictionary with connection status information.
    """
    result = {
        "host": WIN_HOST,
        "passwordless_available": False,
        "ssh_available": False,
        "error": None,
    }

    try:
        # Check if SSH is available
        subprocess.run(
            ["ssh", "--version"],
            capture_output=True,
            timeout=10,
            creationflags=0x08000000 if hasattr(subprocess, "CREATE_NO_WINDOW") else 0x08000000,
        )
        result["ssh_available"] = True

        # Check passwordless auth
        result["passwordless_available"] = _check_passwordless_auth()

    except Exception as e:
        result["error"] = str(e)

    return result


# Predefined wintweaks commands for convenience
WINTWEAKS_COMMANDS = {
    "version": "wintweaks --version",
    "query": "wintweaks query",
    "apply": "wintweaks apply --dry-run",
    "report": "wintweaks gpo_report",
}
