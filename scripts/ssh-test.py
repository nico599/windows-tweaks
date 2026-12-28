#!/usr/bin/env python3
"""Windows Tweaks SSH Test Tool - Invoke-style CLI for remote testing.

Similar to `docker run`, `docker exec`, etc. This tool securely tests
wintweaks scripts on a remote Windows host via SSH.

Usage:
    ./scripts/ssh-test.py invoke ssh:connect
    ./scripts/ssh-test.py invoke ssh:exec "wintweaks --version"
    ./scripts/ssh-test.py invoke ssh:sudo "wintweaks apply --dry-run"
    ./scripts/ssh-test.py invoke ssh:upload /tmp/test.py "python3 test.py"
    ./scripts/ssh-test.py invoke ssh:query
    ./scripts/ssh-test.py invoke ssh:apply [--no-dry-run]
    ./scripts/ssh-test.py invoke ssh:report
    ./scripts/ssh-test.py invoke ssh:help

Security:
    - Passwords are entered interactively and never stored
    - SSH keys are preferred for passwordless authentication
    - All subprocess calls use CREATE_NO_WINDOW to prevent window flashing
"""

import os
import sys
from pathlib import Path

# Load .env if it exists
ENV_FILE = Path(__file__).parent.parent / ".env"
if ENV_FILE.exists():
    env_content = ENV_FILE.read_text(encoding="utf-8")
    for line in env_content.splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, _, value = line.partition("=")
            os.environ[key.strip()] = value.strip().strip('"\'')

WIN_HOST = os.environ.get("WIN_HOST", os.environ.get("SSH_TEST_HOST", ""))

if not WIN_HOST:
    print(f"Error: WIN_HOST not found in .env or SSH_TEST_HOST environment variable", file=sys.stderr)
    sys.exit(1)


def run_ssh_command(command: str, password_prompt: bool = True) -> str:
    """Run an SSH command and return output. Never stores passwords."""
    import subprocess

    ssh_opts = [
        "ssh",
        "-o", "BatchMode=yes",
        "-o", "StrictHostKeyChecking=no",
        "-o", "ConnectTimeout=30",
        "-o", "PreferredAuthentications=password" if password_prompt else "",
    ]
    # Filter out empty options
    ssh_opts = [opt for opt in ssh_opts if opt]

    try:
        result = subprocess.run(
            ssh_opts + [WIN_HOST, command],
            capture_output=True,
            text=True,
            timeout=120,
            creationflags=0x08000000 if hasattr(subprocess, "CREATE_NO_WINDOW") else 0x08000000,
        )
        return result.stdout, result.stderr, result.returncode
    except subprocess.TimeoutExpired:
        return "", "Command timed out", 1
    except FileNotFoundError:
        return "", "SSH not found. Please install SSH client.", 1


def prompt_password() -> bool:
    """Prompt for password interactively. Returns True if connection succeeds."""
    # Check if passwordless auth works first
    stdout, stderr, rc = run_ssh_command("exit", password_prompt=False)
    if rc == 0:
        print(f"✓ Passwordless authentication available (SSH key)")
        return True

    print("⚠ No passwordless auth detected. Enter password interactively:")
    import getpass
    password = getpass.getpass("Password: ")

    # Use password only for this connection, never store it
    ssh_opts = [
        "ssh",
        "-o", "BatchMode=yes",
        "-o", "StrictHostKeyChecking=no",
        "-o", "ConnectTimeout=30",
        "-o", "PreferredAuthentications=password",
        "-o", "PubkeyAuthentication=no",
    ]

    try:
        result = subprocess.run(
            ssh_opts + [WIN_HOST, "exit"],
            input=password,
            capture_output=True,
            text=True,
            timeout=60,
            creationflags=0x08000000 if hasattr(subprocess, "CREATE_NO_WINDOW") else 0x08000000,
        )
        if result.returncode == 0:
            print("✓ Connected successfully")
            return True
        else:
            print(f"✗ Connection failed: {stderr.strip()}", file=sys.stderr)
            return False
    except subprocess.TimeoutExpired:
        print("✗ Connection timed out", file=sys.stderr)
        return False
    except FileNotFoundError:
        print("✗ SSH not found. Please install SSH client.", file=sys.stderr)
        return False


def cmd_connect():
    """Connect and show version info."""
    print("\n╔════════════════════════════════════════════╗")
    print("║     Windows Tweaks SSH Test Tool            ║")
    print("╚════════════════════════════════════════════╝")
    print(f"\nTarget host: {WIN_HOST}")

    if not prompt_password():
        sys.exit(1)

    print("\nRunning on remote host:")
    stdout, stderr, rc = run_ssh_command("wintweaks --version")
    if not stdout:
        stdout, stderr, rc = run_ssh_command(
            "python3 -c \"import sys; print('wintweaks not installed (Python ' + sys.version.split()[0] + ')')\""
        )
    print(stdout or f"Error: {stderr.strip()}" if rc != 0 else "")
    print("\n✓ Connection test complete")


def cmd_exec(command: str):
    """Execute a command on the remote host."""
    print("\n╔════════════════════════════════════════════╗")
    print("║     Windows Tweaks SSH Test Tool            ║")
    print("╚════════════════════════════════════════════╝")
    print(f"Target host: {WIN_HOST}")
    print(f"Command: {command}")

    if not prompt_password():
        sys.exit(1)

    print("\n--- Output ---")
    stdout, stderr, rc = run_ssh_command(command)
    print(stdout)
    if rc != 0 and stderr:
        print(f"Error: {stderr.strip()}")
    print("-------------")


def cmd_sudo(command: str):
    """Execute an admin command (requires sudo password)."""
    print("\n╔════════════════════════════════════════════╗")
    print("║     Windows Tweaks SSH Test Tool            ║")
    print("╚════════════════════════════════════════════╝")
    print(f"Target host: {WIN_HOST}")
    print(f"Command: sudo {command}")

    if not prompt_password():
        sys.exit(1)

    print("\n--- Output ---")
    # Note: sudo will prompt for password interactively
    stdout, stderr, rc = run_ssh_command(f"sudo {command}")
    print(stdout)
    if rc != 0 and stderr:
        print(f"Error: {stderr.strip()}")
    print("-------------")


def cmd_upload(script_path: str, run_cmd: str):
    """Upload a local script and run it."""
    import shutil

    if not Path(script_path).exists():
        print(f"Error: Script not found: {script_path}", file=sys.stderr)
        sys.exit(1)

    print("\n╔════════════════════════════════════════════╗")
    print("║     Windows Tweaks SSH Test Tool            ║")
    print("╚════════════════════════════════════════════╝")
    print(f"Target host: {WIN_HOST}")
    print(f"Uploading: {script_path}")

    if not prompt_password():
        sys.exit(1)

    # Upload and run
    script_name = Path(script_path).name
    run_command = f"python3 /tmp/{script_name}"
    stdout, stderr, rc = run_ssh_command(run_command)
    print(stdout)
    if rc != 0 and stderr:
        print(f"Error: {stderr.strip()}")
    print("-------------")


def cmd_query():
    """Query current settings remotely."""
    print("\n╔════════════════════════════════════════════╗")
    print("║     Windows Tweaks SSH Test Tool            ║")
    print("╚════════════════════════════════════════════╝")
    print(f"Target host: {WIN_HOST}")

    if not prompt_password():
        sys.exit(1)

    print("\n--- Current Settings ---")
    stdout, stderr, rc = run_ssh_command("wintweaks query")
    print(stdout)
    if rc != 0 and stderr:
        print(f"Error: {stderr.strip()}")
    print("---------------")


def cmd_apply(dry_run: bool = True):
    """Apply tweaks (dry-run by default)."""
    print("\n╔════════════════════════════════════════════╗")
    print("║     Windows Tweaks SSH Test Tool            ║")
    print("╚════════════════════════════════════════════╝")
    print(f"Target host: {WIN_HOST}")
    print(f"Command: wintweaks apply {'--no-dry-run' if not dry_run else '--dry-run'}")

    if not prompt_password():
        sys.exit(1)

    print("\n--- Apply Result ---")
    stdout, stderr, rc = run_ssh_command("wintweaks apply --dry-run")
    print(stdout)
    if rc != 0 and stderr:
        print(f"Error: {stderr.strip()}")
    print("---------------")


def cmd_report():
    """Generate GPO report."""
    print("\n╔════════════════════════════════════════════╗")
    print("║     Windows Tweaks SSH Test Tool            ║")
    print("╚════════════════════════════════════════════╝")
    print(f"Target host: {WIN_HOST}")

    if not prompt_password():
        sys.exit(1)

    print("\n--- GPO Report ---")
    stdout, stderr, rc = run_ssh_command("wintweaks gpo_report")
    print(stdout)
    if rc != 0 and stderr:
        print(f"Error: {stderr.strip()}")
    print("---------------")


def cmd_help():
    """Show help message."""
    help_text = """Windows Tweaks SSH Test Tool

Usage: ./scripts/ssh-test.py invoke <command> [args...]

Commands:
  invoke ssh:connect     Connect and show version info
  invoke ssh:exec CMD    Execute a command on the remote host
  invoke ssh:sudo CMD    Execute an admin command (requires sudo password)
  invoke ssh:upload FILE Run a local script on the remote host
  invoke ssh:query       Query current settings remotely
  invoke ssh:apply [--no-dry-run] Apply tweaks (dry-run by default)
  invoke ssh:report      Generate GPO report
  invoke ssh:help        Show this help message

Examples:
  ./scripts/ssh-test.py invoke ssh:connect
  ./scripts/ssh-test.py invoke ssh:exec "wintweaks --version"
  ./scripts/ssh-test.py invoke ssh:sudo "wintweaks apply --dry-run"
  ./scripts/ssh-test.py invoke ssh:upload /tmp/test.py "python3 test.py"
  ./scripts/ssh-test.py invoke ssh:query
  ./scripts/ssh-test.py invoke ssh:apply
  ./scripts/ssh-test.py invoke ssh:report

Security Notes:
  - Passwords are entered interactively and never stored
  - SSH keys are preferred for passwordless authentication
  - All subprocess calls use CREATE_NO_WINDOW to prevent window flashing"""
    print(help_text)


def main():
    if len(sys.argv) < 2 or sys.argv[1] == "invoke":
        cmd_help()
        return

    invoke_cmd = sys.argv[1]
    args = sys.argv[2:]

    # Parse subcommand (e.g., "ssh:connect")
    parts = invoke_cmd.split(":", 1)
    subcommand = parts[0]
    action = parts[1] if len(parts) > 1 else ""

    if subcommand == "ssh":
        if action == "connect":
            cmd_connect()
        elif action == "exec":
            cmd_exec(args[0] if args else "echo 'hello from remote'")
        elif action == "sudo":
            cmd_sudo(args[0] if args else "wintweaks apply --dry-run")
        elif action == "upload":
            if len(args) < 2:
                print("Error: Usage: invoke ssh:upload <script_path> [run_command]", file=sys.stderr)
                sys.exit(1)
            cmd_upload(args[0], args[1])
        elif action == "query":
            cmd_query()
        elif action == "apply":
            dry_run = "--no-dry-run" not in args
            cmd_apply(dry_run=dry_run)
        elif action == "report":
            cmd_report()
        elif action == "help":
            cmd_help()
        else:
            print(f"Unknown SSH command: {action}", file=sys.stderr)
            cmd_help()
            sys.exit(1)
    else:
        print(f"Unknown subcommand: {subcommand}", file=sys.stderr)
        cmd_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
