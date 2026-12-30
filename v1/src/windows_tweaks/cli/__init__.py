"""Command-line interface for Windows Tweaks."""

import base64
import ctypes
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import List, Optional

import click
import yaml

from ..appx import AppxError, AppxManager, PackageStatus
from ..core.gpo import GroupPolicy, PolicyError, TweakResult
from ..core.registry import HKEY_CURRENT_USER, HKEY_LOCAL_MACHINE
from ..profile import ProfileGenerator
from ..registry.operations import (
    BackupError,
    apply_tweaks_with_backup,
    load_results,
    query_tweak,
    RegistryTweak,
    save_results,
    _json_value,
)
from ..state import StateManager
from .output import status


def _load_tweaks(config_path: Path) -> List[dict]:
    """Load tweaks from YAML config."""
    with open(config_path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return data.get("tweaks", [])


def _resolve_config_path(config_path: str) -> Path:
    """Resolve a config path from cwd or the repository's bundled config."""
    path = Path(config_path)
    if path.is_file():
        return path.resolve()

    bundled = Path(__file__).resolve().parents[2] / "config" / path.name
    if bundled.is_file():
        return bundled

    raise click.ClickException(f"Config file not found: {config_path}")


def _make_tweak(tweak_def: dict) -> RegistryTweak:
    """Convert a YAML tweak definition into a RegistryTweak object."""
    hive_name = tweak_def.get("hive", "HKEY_LOCAL_MACHINE")
    hives = {"HKEY_CURRENT_USER": HKEY_CURRENT_USER, "HKEY_LOCAL_MACHINE": HKEY_LOCAL_MACHINE}
    if hive_name not in hives:
        raise click.ClickException(f"Unsupported registry hive: {hive_name}")
    hive_value = hives[hive_name]
    return RegistryTweak(
        id=tweak_def["id"],
        description=tweak_def["description"],
        category=tweak_def.get("category", "uncategorized"),
        hive=hive_value,
        subkey=tweak_def["subkey"],
        values=tweak_def.get("values", []),
        note=tweak_def.get("note"),
        disabled=tweak_def.get("disabled", False),
    )


def _is_admin() -> bool:
    """Return whether the current Windows process is elevated."""
    if os.name != "nt":
        return False
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except (AttributeError, OSError):
        return False


def _ps_quote(value: str) -> str:
    """Quote a value for a PowerShell single-quoted string."""
    return "'" + value.replace("'", "''") + "'"


def _run_elevated(args: List[str]) -> int:
    """Re-run the command with a UAC elevation prompt and return its exit code."""
    executable = sys.argv[0] or "wintweaks"
    output_path = None
    try:
        output_handle = tempfile.NamedTemporaryFile(delete=False)
        output_path = output_handle.name
        output_handle.close()

        command = "$ErrorActionPreference = 'Stop'; try { & " + " ".join(
            [_ps_quote(executable)] + [_ps_quote(arg) for arg in args]
        )
        command += (
            " 2>&1 | Set-Content -LiteralPath " + _ps_quote(output_path)
            + " -Encoding utf8; exit $LASTEXITCODE } catch { $_ | Set-Content -LiteralPath "
            + _ps_quote(output_path) + " -Encoding utf8; exit 1 }"
        )
        encoded_command = base64.b64encode(
            command.encode("utf-16le")
        ).decode("ascii")

        elevated_script = (
            "$p = Start-Process "
            "-FilePath powershell.exe "
            "-ArgumentList @('-NoProfile','-EncodedCommand'," + _ps_quote(encoded_command) + ") "
            "-Verb RunAs -Wait -PassThru "
            "exit $p.ExitCode"
        )
        elevated_encoded = base64.b64encode(
            elevated_script.encode("utf-16le")
        ).decode("ascii")
        result = subprocess.run(
            [
                "powershell.exe",
                "-NoProfile",
                "-EncodedCommand",
                elevated_encoded,
            ],
            capture_output=True,
            text=True,
            timeout=600,
        )
        click.echo(result.stdout, nl=False)
        click.echo(result.stderr, err=True, nl=False)

        try:
            with open(output_path, "r", encoding="utf-8-sig", errors="replace") as stream:
                click.echo(stream.read(), nl=False)
        except OSError as exc:
            raise click.ClickException(f"Cannot read elevated command output: {exc}") from exc

        return result.returncode
    finally:
        if output_path:
            try:
                os.unlink(output_path)
            except OSError:
                pass


@click.group()
@click.version_option(version="0.1.0", prog_name="wintweaks")
def main():
    """Windows privacy, security, and performance tweaks."""
    pass


@main.command()
@click.option(
    "-c",
    "--config",
    type=click.Path(),
    default="config/tweaks.yaml",
    help="Path to tweaks YAML config (default: config/tweaks.yaml)",
)
@click.option(
    "-o",
    "--output",
    type=click.Path(),
    help="Save results to JSON file (optional)",
)
def help(config, output):
    """Show usage information and available commands."""
    config_path = _resolve_config_path(config)
    context = click.get_current_context()
    click.echo(context.parent.get_help())


@main.command()
def version():
    """Print the version of wintweaks."""
    click.echo("wintweaks 0.1.0")


@main.command()
@click.option(
    "-c",
    "--config",
    type=click.Path(),
    default="config/tweaks.yaml",
    help="Path to tweaks YAML config (default: config/tweaks.yaml)",
)
@click.option(
    "-o",
    "--output",
    type=click.Path(),
    help="Save results to JSON file (optional)",
)
@click.option("--json", "as_json", is_flag=True, help="Print machine-readable JSON.")
def query(config, output, as_json: bool):
    """Query current values of all defined tweaks."""
    config_path = _resolve_config_path(config)
    tweaks = _load_tweaks(config_path)

    if not as_json:
        click.echo(f"Querying {len(tweaks)} tweaks from {config_path}...")
    results = []

    for tweak in tweaks:
        result = query_tweak(_make_tweak(tweak))
        results.append(result)

    if output and not save_results(results, Path(output)):
        raise click.ClickException(f"Failed to save results to {output}")
    if as_json:
        click.echo(json.dumps({"results": [r.to_dict() for r in results]}, default=_json_value))
        if any(r.status.value == "failed" for r in results):
            raise click.exceptions.Exit(1)
        return

    # Print summary
    applied = sum(1 for r in results if r.status.value == "applied")
    skipped = sum(1 for r in results if r.status.value == "already_set")
    failed = sum(1 for r in results if r.status.value == "failed")

    click.echo("\n=== Query Results ===")
    click.echo(f"Total: {len(results)} | Applied: {applied} | Already set: {skipped} | Failed: {failed}")

    for r in results:
        status_icon = {
            "applied": status("applied"),
            "already_set": status("already_set"),
            "failed": status("failed"),
        }.get(
            r.status.value, "[?]"
        )
        click.echo(f"{status_icon} {r.id}: {r.description}")
        if r.error:
            click.echo(f"     Error: {r.error}")

    # Save to file if requested
    if output:
        out_path = Path(output)
        click.echo(f"\nResults saved to {out_path}")
    if failed:
        raise click.exceptions.Exit(1)


@main.command()
@click.option(
    "-c",
    "--config",
    type=click.Path(),
    default="config/tweaks.yaml",
    help="Path to tweaks YAML config (default: config/tweaks.yaml)",
)
@click.option(
    "-o",
    "--output",
    type=click.Path(),
    help="Save results to JSON file (optional)",
)
@click.option(
    "-d",
    "--dry-run",
    is_flag=True,
    default=False,
    help="Preview changes without applying them",
)
@click.option(
    "-s",
    "--skip-disabled",
    is_flag=True,
    default=False,
    help="Deprecated: disabled tweaks are always skipped.",
)
@click.option("--json", "as_json", is_flag=True, help="Print machine-readable JSON.")
def apply(config: str, output: Optional[str], dry_run: bool, skip_disabled: bool, as_json: bool):
    """Apply all defined tweaks to the system."""
    if not dry_run and os.name == "nt" and not _is_admin():
        args = ["apply"]
        if config != "config/tweaks.yaml":
            args.extend(["--config", config])
        if output:
            args.extend(["--output", output])
        if skip_disabled:
            args.append("--skip-disabled")
        if as_json:
            args.append("--json")
        raise click.exceptions.Exit(_run_elevated(args))

    config_path = _resolve_config_path(config)
    tweaks = [_make_tweak(t) for t in _load_tweaks(config_path) if not t.get("disabled", False)]
    backup_path = None
    try:
        if dry_run:
            results = [query_tweak(tweak) for tweak in tweaks]
        else:
            results, backup_path = apply_tweaks_with_backup(tweaks)
    except BackupError as exc:
        raise click.ClickException(f"Cannot create registry backup; no changes applied: {exc}") from exc

    if output and not save_results(results, Path(output)):
        raise click.ClickException(f"Failed to save results to {output}")
    if as_json:
        click.echo(json.dumps({
            "dry_run": dry_run,
            "scope": "registry",
            "backup_path": backup_path,
            "results": [r.to_dict() for r in results],
        }, default=_json_value))
        if any(r.status.value == "failed" for r in results):
            raise click.exceptions.Exit(1)
        return

    click.echo("DRY RUN: Previewing changes without applying" if dry_run else "Applying registry tweaks...")
    click.echo("Scope: registry values only; Group Policy objects are not modified.")
    if backup_path:
        click.echo(f"Registry backup: {backup_path}")

    # Print summary
    applied = sum(1 for r in results if r.status.value == "applied")
    skipped = sum(1 for r in results if r.status.value == "already_set")
    failed = sum(1 for r in results if r.status.value == "failed")

    click.echo("\n=== Apply Results ===")
    click.echo(f"Total: {len(results)} | Applied: {applied} | Already set: {skipped} | Failed: {failed}")

    for r in results:
        status_icon = {
            "applied": status("applied"),
            "already_set": status("already_set"),
            "failed": status("failed"),
        }.get(
            r.status.value, "[?]"
        )
        click.echo(f"{status_icon} {r.id}: {r.description}")
        if r.error:
            click.echo(f"     Error: {r.error}")

    # Save to file if requested
    if output:
        out_path = Path(output)
        click.echo(f"\nResults saved to {out_path}")
    if failed:
        raise click.exceptions.Exit(1)


@main.command()
@click.argument("profile_path", type=click.Path(exists=True))
@click.option("--json", "as_json", is_flag=True, help="Print machine-readable JSON.")
def load(profile_path: str, as_json: bool):
    """Load a previously saved tweak results profile."""
    try:
        results = load_results(Path(profile_path))
    except (OSError, ValueError, TypeError, KeyError) as exc:
        raise click.ClickException(f"Failed to load results: {exc}") from exc
    if as_json:
        click.echo(json.dumps({"results": [r.to_dict() for r in results]}, default=_json_value))
        return
    click.echo(f"Loaded {len(results)} results from {profile_path}")

    for r in results:
        status_icon = {
            "applied": status("applied"),
            "already_set": status("already_set"),
            "failed": status("failed"),
        }.get(
            r.status.value, "[?]"
        )
        click.echo(f"{status_icon} {r.id}: {r.description} ({r.status.value})")


@main.command()
@click.option(
    "-b",
    "--branch",
    type=click.Choice(["main", "dev"]),
    default="main",
    help="Branch to update from (default: main)",
)
@click.option(
    "-n",
    "--no-backup",
    is_flag=True,
    default=False,
    help="Skip creating a backup before updating",
)
@click.option(
    "-d",
    "--dry-run",
    is_flag=True,
    default=False,
    help="Preview changes without applying the update",
)
def update(branch: str, no_backup: bool, dry_run: bool):
    """Update wintweaks from a Git branch using auto-update mechanism."""
    from ..update import UpdateError, check_for_updates, update

    # Check for updates first
    status = check_for_updates(branch)

    if not status.get("has_remote"):
        click.echo("No remote repository configured. Cannot check for updates.", err=True)
        return

    if status.get("error"):
        click.echo(f"Error checking for updates: {status['error']}", err=True)
        return

    if not status.get("update_available"):
        click.echo(f"You are already up to date on branch '{branch}'.")
        return

    click.echo(f"Update available! Current: {status.get('local_commit')[:8]} -> Remote: {status.get('remote_commit')[:8]}")
    confirm = click.confirm("Proceed with update? This will replace the installed package.")
    if not confirm:
        click.echo("Update cancelled.")
        return

    try:
        success = update(branch, backup=not no_backup, dry_run=dry_run)
        if success:
            click.echo("Update completed successfully!")
        else:
            click.echo("Update failed.", err=True)
    except UpdateError as e:
        click.echo(f"Update error: {e}", err=True)


@main.command()
@click.argument("output_path", type=click.Path())
@click.option(
    "-c",
    "--config",
    type=click.Path(),
    default="config/tweaks.yaml",
    help="Path to tweaks YAML config (default: config/tweaks.yaml)",
)
@click.option(
    "-s",
    "--skip-disabled",
    is_flag=True,
    default=False,
    help="Skip disabled tweaks (domain-only settings)",
)
@click.option("--json", "as_json", is_flag=True, help="Print machine-readable JSON.")
def save(config: str, output_path: str, skip_disabled: bool, as_json: bool):
    """Save current tweak state to a profile file."""
    config_path = _resolve_config_path(config)
    tweaks = _load_tweaks(config_path)

    results = []
    for tweak in tweaks:
        if skip_disabled and tweak.get("disabled", False):
            continue
        result = query_tweak(_make_tweak(tweak))
        results.append(result)

    out_path = Path(output_path)
    if not save_results(results, out_path):
        raise click.ClickException(f"Failed to save results to {out_path}")
    if as_json:
        click.echo(json.dumps({
            "output_path": str(out_path), "results": [r.to_dict() for r in results],
        }, default=_json_value))
    else:
        click.echo(f"Saved current tweak state to {out_path}")
    if any(r.status.value == "failed" for r in results):
        raise click.exceptions.Exit(1)


@main.command(hidden=True)
@click.option(
    "-c",
    "--config",
    type=click.Path(),
    default="config/tweaks.yaml",
    help="Path to tweaks YAML config (default: config/tweaks.yaml)",
)
@click.option(
    "-o",
    "--output",
    type=click.Path(),
    help="Save results to JSON file (optional)",
)
@click.option(
    "-g",
    "--group",
    type=click.Choice(["privacy", "security", "performance"]),
    help="Filter tweaks by category",
)
def gpo(config: str, output: Optional[str], group: Optional[str]):
    """Query Group Policy settings for defined tweaks."""
    config_path = _resolve_config_path(config)
    tweaks = _load_tweaks(config_path)

    # Filter by category if specified
    if group:
        tweaks = [t for t in tweaks if t.get("category") == group]

    click.echo(f"Querying GPO settings for {len(tweaks)} tweaks...")
    gpo_obj = GroupPolicy(use_powershell=True)

    results = []
    for tweak in tweaks:
        setting = gpo_obj.get_effective_policy(tweak["id"])
        result = TweakResult(
            id=tweak["id"],
            description=tweak["description"],
            status="applied" if setting else "not_set",
            current_value=setting.value if setting else None,
            hive=tweak.get("hive", ""),
            subkey=tweak.get("subkey", ""),
        )
        results.append(result)

    applied = sum(1 for r in results if r.status == "applied")
    not_set = sum(1 for r in results if r.status == "not_set")

    click.echo("\n=== GPO Query Results ===")
    click.echo(f"Total: {len(results)} | Applied: {applied} | Not set: {not_set}")

    for r in results:
        status_icon = {"applied": status("applied"), "not_set": status("not_set")}.get(r.status, "[?]")
        click.echo(f"{status_icon} {r.id}: {r.description}")
        if r.current_value is not None:
            click.echo(f"     Current value: {r.current_value}")

    # Save to file if requested
    if output:
        out_path = Path(output)
        save_results(results, out_path)
        click.echo(f"\nResults saved to {out_path}")


@main.command(hidden=True)
@click.option(
    "-c",
    "--config",
    type=click.Path(),
    default="config/tweaks.yaml",
    help="Path to tweaks YAML config (default: config/tweaks.yaml)",
)
@click.option(
    "-g",
    "--group",
    type=click.Choice(["privacy", "security", "performance"]),
    help="Filter tweaks by category",
)
def gpo_apply(config: str, group: Optional[str]):
    """Apply Group Policy settings for defined tweaks."""
    click.echo("Warning: Group Policy changes are not covered by registry backups.", err=True)
    config_path = _resolve_config_path(config)
    tweaks = _load_tweaks(config_path)

    if not group:
        click.echo("Applying GPO settings... (requires admin privileges)")
    else:
        click.echo(f"Applying GPO settings for {group} category...")

    gpo_obj = GroupPolicy(use_powershell=True)
    results = []

    for tweak in tweaks:
        if group and tweak.get("category") != group:
            continue

        result = TweakResult(
            id=tweak["id"],
            description=tweak["description"],
            status="pending",
            hive=tweak.get("hive", ""),
            subkey=tweak.get("subkey", ""),
        )

        try:
            # Try to modify via GPO
            success = gpo_obj.modify_setting(
                0,
                f"HKLM\\{tweak['subkey']}",
                tweak["values"][0]["value"],
                str(tweak["values"][0].get("type", "DWord")),
                tweak["values"][0]["name"],
            )
            if success:
                result.status = "applied"
                result.desired_value = tweak["values"][0]["value"]
            else:
                result.status = "failed"
                result.error = "GPO modification failed"
        except PolicyError as e:
            result.status = "failed"
            result.error = str(e)

        results.append(result)

    applied = sum(1 for r in results if r.status == "applied")
    failed = sum(1 for r in results if r.status == "failed")

    click.echo("\n=== GPO Apply Results ===")
    click.echo(f"Total: {len(results)} | Applied: {applied} | Failed: {failed}")

    for r in results:
        status_icon = {"applied": status("applied"), "failed": status("failed")}.get(r.status, "[?]")
        click.echo(f"{status_icon} {r.id}: {r.description}")
        if r.error:
            click.echo(f"     Error: {r.error}")


@main.command(hidden=True)
@click.option(
    "-c",
    "--config",
    type=click.Path(),
    default="config/tweaks.yaml",
    help="Path to tweaks YAML config (default: config/tweaks.yaml)",
)
def gpo_report(config: str):
    """Generate a Group Policy report using gpresult."""
    config_path = _resolve_config_path(config)
    tweaks = _load_tweaks(config_path)

    click.echo("Generating policy report...")
    gpo_obj = GroupPolicy(use_powershell=True)

    try:
        report = gpo_obj.get_policy_report()
        click.echo("\n=== Policy Report Generated ===")
        click.echo(report)
    except PolicyError as e:
        click.echo(f"Error generating report: {e}", err=True)


@main.command(hidden=True)
@click.option(
    "-c",
    "--config",
    type=click.Path(),
    default="config/tweaks.yaml",
    help="Path to tweaks YAML config (default: config/tweaks.yaml)",
)
@click.option(
    "-g",
    "--group",
    type=click.Choice(["privacy", "security", "performance"]),
    help="Filter tweaks by category",
)
def gpo_registry(config: str, group: Optional[str]):
    """Enumerate all registry-based policies under SOFTWARE\\Policies."""
    config_path = _resolve_config_path(config)
    tweaks = _load_tweaks(config_path)

    if not group:
        click.echo("Enumerating registry policies...")
    else:
        click.echo(f"Enumerating registry policies for {group} category...")

    gpo_obj = GroupPolicy(use_powershell=True)
    settings = gpo_obj.query_registry_policies()

    click.echo(f"\nFound {len(settings)} registry policy entries:")

    # Filter to show only relevant policies
    if group:
        relevant_paths = [
            f"HKLM\\{t['subkey']}"
            for t in tweaks
            if t.get("category") == group
        ]
        settings = [
            s
            for s in settings
            if any(s.path.endswith(p) for p in relevant_paths)
        ]

    for s in settings:
        click.echo(f"  {s.path}")
        click.echo(f"    Name: {s.path.rsplit('\\', 1)[-1]}")
        click.echo(f"    Value: {s.value}")


@main.group()
def appx():
    """Manage installed AppX packages."""
    pass


@appx.command("list")
@click.option(
    "--category",
    type=click.Choice(["all", "bloatware", "protected", "preserved", "other"]),
    default="all",
    show_default=True,
)
@click.option(
    "--online",
    is_flag=True,
    default=False,
    help="Look up descriptions through the Microsoft Store winget source",
)
@click.option("--json", "as_json", is_flag=True, help="Print machine-readable JSON.")
def appx_list_all(category: str, online: bool, as_json: bool):
    """List AppX packages, optionally filtered and online-enriched.

    Use --online to query winget's Microsoft Store source for descriptions.
    Online lookup is opt-in to avoid network calls and delays for large lists.
    """
    manager = AppxManager()
    try:
        packages = manager.list_all_packages()
    except AppxError as exc:
        raise click.ClickException(str(exc)) from exc

    if not packages and not as_json:
        click.echo("No AppX packages found.")
        return

    if category != "all":
        packages = [
            package
            for package in packages
            if manager.classify_package(package) == category
        ]

    if as_json:
        click.echo(json.dumps({"packages": [
            {
                "name": pkg.name,
                "family": pkg.family,
                "publisher": pkg.publisher,
                "version": pkg.version,
                "architecture": pkg.architecture,
                "install_location": pkg.install_location,
                "classification": manager.classify_package(pkg),
                "description": manager.description_for(pkg, online=online),
            }
            for pkg in packages
        ]}))
        return
    click.echo(f"Found {len(packages)} AppX packages:\n")
    for pkg in packages:
        marker = "SYS" if pkg.is_system else "USR"
        classification = manager.classify_package(pkg)
        description = manager.description_for(pkg, online=online)
        click.echo(
            f"[{marker}][{classification}] {pkg.name} | {description} | "
            f"{pkg.publisher} | v{pkg.version}"
        )


@appx.command("bloatware", hidden=True)
def appx_list_bloatware():
    """Compatibility alias for appx list --category bloatware."""
    appx_list_all.callback(category="bloatware", online=False, as_json=False)


@appx.command("remove-all")
@click.option("--json", "as_json", is_flag=True, help="Print machine-readable JSON.")
def appx_remove_all(as_json: bool):
    """Remove all identified bloatware packages."""
    manager = AppxManager()
    try:
        results = manager.remove_all_bloatware()
    except AppxError as exc:
        raise click.ClickException(str(exc)) from exc

    removed = sum(1 for r in results if r.status == PackageStatus.REMOVED)
    failed = sum(1 for r in results if r.status != PackageStatus.REMOVED)

    if as_json:
        click.echo(json.dumps({"results": [
            {"name": r.name, "status": r.status.value, "error": r.error} for r in results
        ]}))
        if failed:
            raise click.exceptions.Exit(1)
        return
    click.echo(f"\nRemoval complete:")
    click.echo(f"  Removed: {removed}")
    click.echo(f"  Failed: {failed}")

    for r in results:
        if r.status != PackageStatus.REMOVED:
            click.echo(f"  {status('failed')} {r.name}: {r.error}")
    if failed:
        raise click.exceptions.Exit(1)


@appx.command("remove")
@click.argument("package_name")
@click.option("--json", "as_json", is_flag=True, help="Print machine-readable JSON.")
def appx_remove(package_name: str, as_json: bool):
    """Remove a specific AppX package."""
    manager = AppxManager()
    try:
        result = manager.remove_package(package_name)
    except AppxError as exc:
        raise click.ClickException(str(exc)) from exc

    if as_json:
        click.echo(json.dumps({"name": result.name, "status": result.status.value, "error": result.error}))
        if result.status != PackageStatus.REMOVED:
            raise click.exceptions.Exit(1)
    elif result.status == PackageStatus.REMOVED:
        click.echo(f"{status('removed')} Successfully removed: {result.name}")
    else:
        raise click.ClickException(f"Failed to remove {result.name}: {result.error}")


@appx.command("remove-bloatware")
def appx_remove_bloatware():
    """Interactively remove detected bloatware packages."""
    manager = AppxManager()
    try:
        bloatware = manager.list_bloatware_packages()
    except AppxError as exc:
        raise click.ClickException(str(exc)) from exc

    if not bloatware:
        click.echo("No removable bloatware packages found.")
        return

    for pkg in bloatware:
        description = manager.describe_package(pkg)
        if click.confirm(f"Remove {pkg.name} ({description})?", default=False):
            try:
                result = manager.remove_package(pkg.name)
            except AppxError as exc:
                raise click.ClickException(str(exc)) from exc
            if result.status == PackageStatus.REMOVED:
                click.echo(f"{status('removed')} Removed {pkg.name}")
            else:
                click.echo(f"{status('failed')} Failed to remove {pkg.name}: {result.error}", err=True)


@main.command("appx-list-all", hidden=True)
def appx_list_all_alias():
    """Compatibility alias for appx list."""
    appx_list_all.callback(category="all", online=False, as_json=False)


@main.command("appx-list-bloatware", hidden=True)
def appx_list_bloatware_alias():
    """Compatibility alias for appx bloatware."""
    appx_list_bloatware.callback()


@main.command("appx-remove-all", hidden=True)
def appx_remove_all_alias():
    """Compatibility alias for appx remove-all."""
    appx_remove_all.callback(as_json=False)


@main.command("appx-remove", hidden=True)
@click.argument("package_name")
def appx_remove_alias(package_name: str):
    """Compatibility alias for appx remove."""
    appx_remove.callback(package_name, as_json=False)


@main.command()
@click.option(
    "-o",
    "--output",
    type=click.Path(),
    help="Save profile to JSON file (optional)",
)
@click.option("--json", "as_json", is_flag=True, help="Print machine-readable JSON.")
def profile_generate(output: Optional[str], as_json: bool):
    """Generate a tailored profile based on user preferences."""
    generator = ProfileGenerator()

    # Non-interactive mode: use defaults
    profile = generator.generate_profile(
        name="Custom Profile",
        description="Generated from CLI wizard",
    )

    if output:
        try:
            with open(output, "w", encoding="utf-8") as f:
                json.dump(profile.to_dict(), f, indent=2)
        except OSError as exc:
            raise click.ClickException(f"Failed to save profile: {exc}") from exc
    if as_json:
        click.echo(json.dumps({"profile": profile.to_dict()}))
        return

    click.echo(f"\nGenerated profile: {profile.name}")
    click.echo(f"Selected tweaks ({len(profile.selected_tweak_ids)}):")
    for tweak_id in profile.selected_tweak_ids:
        click.echo(f"  - {tweak_id}")

    if profile.excluded_tweak_ids:
        click.echo(f"\nExcluded tweaks ({len(profile.excluded_tweak_ids)}):")
        for tweak_id in profile.excluded_tweak_ids:
            click.echo(f"  - {tweak_id}")

    if output:
        click.echo(f"\nProfile saved to {output}")


@main.command()
def profile_interactive():
    """Run the interactive profile wizard."""
    generator = ProfileGenerator()
    profile = generator.interactive_generate()

    click.echo("\nProfile generated successfully!")
    click.echo(f"Name: {profile.name}")
    click.echo(f"Selected tweaks: {len(profile.selected_tweak_ids)}")
    click.echo(f"Excluded tweaks: {len(profile.excluded_tweak_ids)}")


@main.group()
def state():
    """Manage registry backups and audit logs."""
    pass


@state.command()
@click.option(
    "-r",
    "--retention-days",
    type=int,
    default=30,
    help="Number of days to retain backups and logs (default: 30)",
)
def cleanup(retention_days: int):
    """Remove backups and logs older than retention_days."""
    sm = StateManager(retention_days=retention_days)
    removed_backups = sm.cleanup_old_backups()
    removed_logs = sm.cleanup_old_logs()

    click.echo(f"Cleanup complete:")
    click.echo(f"  Backups removed: {removed_backups}")
    click.echo(f"  Logs removed: {removed_logs}")


@state.command("list-backups")
@click.option("--json", "as_json", is_flag=True, help="Print machine-readable JSON.")
def list_backups(as_json: bool):
    """List all state backup directories."""
    sm = StateManager()
    backups = sm.list_backups()

    if as_json:
        click.echo(json.dumps({"backups": backups}))
        return
    if not backups:
        click.echo("No backups found.")
        return

    click.echo(f"Found {len(backups)} backups:\n")
    for b in backups:
        click.echo(f"  [{b['timestamp']}] {b['path']}")
        click.echo(f"      Files: {', '.join(b['files'])}")


@state.command("restore")
@click.argument("backup_path")
@click.option("--json", "as_json", is_flag=True, help="Print machine-readable JSON.")
def restore_backup(backup_path: str, as_json: bool):
    """Restore state from a backup directory."""
    if os.name == "nt" and not _is_admin():
        args = ["state", "restore", backup_path]
        if as_json:
            args.append("--json")
        raise click.exceptions.Exit(_run_elevated(args))
    sm = StateManager()
    try:
        sm.restore(backup_path)
    except (OSError, ValueError, TypeError) as exc:
        raise click.ClickException(f"Failed to restore {backup_path}: {exc}") from exc
    if as_json:
        click.echo(json.dumps({"backup_path": backup_path, "restored": True, "scope": "registry"}))
    else:
        click.echo(f"Successfully restored registry values from {backup_path}")


@state.command("logs")
@click.option(
    "-n",
    "--limit",
    type=int,
    default=10,
    help="Limit number of log lines to show (default: 10)",
)
def view_logs(limit: int):
    """View recent transaction logs."""
    sm = StateManager()
    log_files = sm.list_logs()

    if not log_files:
        click.echo("No log files found.")
        return

    click.echo(f"Found {len(log_files)} log files:\n")
    for log_file in log_files[:5]:  # Show first 5
        click.echo(f"  {log_file}")

    # Show last N lines from the most recent log
    if log_files:
        latest = sorted(log_files)[-1]
        try:
            with open(latest, "r", encoding="utf-8") as f:
                lines = f.readlines()
            click.echo(f"\nLast {min(limit, len(lines))} entries from {latest}:")
            for line in lines[-limit:]:
                entry = json.loads(line)
                click.echo(f"  [{entry['timestamp']}] {entry['operation']} - {entry['status']}")
        except (json.JSONDecodeError, IOError):
            click.echo("Failed to read log file.", err=True)


@state.command("cache-clear")
def clear_cache():
    """Remove files left by the legacy cache."""
    sm = StateManager()
    removed = sm.clear_cache()
    click.echo(f"Cleared {len(removed)} cache files.")


if __name__ == "__main__":
    main()
