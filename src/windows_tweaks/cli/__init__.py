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

from ..appx import AppxManager, PackageStatus
from ..core.gpo import GroupPolicy, PolicyError, TweakResult
from ..core.registry import HKEY_CURRENT_USER, HKEY_LOCAL_MACHINE, Registry
from ..profile import ProfileGenerator
from ..registry.operations import (
    apply_tweak,
    cache_current_state,
    load_results,
    query_tweak,
    RegistryTweak,
    save_results,
)
from ..state import StateManager, TransactionLog
from .output import status, supports_color


def _load_tweaks(config_path: Path) -> List[dict]:
    """Load tweaks from YAML config."""
    with open(config_path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return data.get("tweaks", [])


def _registry_for_hive(hive_name: str) -> Registry:
    """Get a Registry instance for the specified hive."""
    if hive_name == "HKEY_CURRENT_USER":
        return Registry(HKEY_CURRENT_USER)
    return Registry(HKEY_LOCAL_MACHINE)


def _make_tweak(tweak_def: dict) -> RegistryTweak:
    """Convert a YAML tweak definition into a RegistryTweak object."""
    hive_name = tweak_def.get("hive", "HKEY_LOCAL_MACHINE")
    hive_value = getattr(Registry, hive_name, HKEY_LOCAL_MACHINE)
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
    command = "& " + " ".join([_ps_quote(executable)] + [_ps_quote(arg) for arg in args])
    encoded_command = base64.b64encode(command.encode("utf-16le")).decode("ascii")

    output_path = None
    error_path = None
    try:
        output_handle = tempfile.NamedTemporaryFile(delete=False)
        output_path = output_handle.name
        output_handle.close()
        error_handle = tempfile.NamedTemporaryFile(delete=False)
        error_path = error_handle.name
        error_handle.close()

        elevated_script = (
            "$p = Start-Process "
            "-FilePath powershell.exe "
            "-ArgumentList @('-NoProfile','-EncodedCommand'," + _ps_quote(encoded_command) + ") "
            "-Verb RunAs -Wait -PassThru "
            "-RedirectStandardOutput " + _ps_quote(output_path) + " "
            "-RedirectStandardError " + _ps_quote(error_path) + "; "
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

        for path in (output_path, error_path):
            try:
                with open(path, "r", encoding="utf-8", errors="replace") as stream:
                    click.echo(stream.read(), nl=False)
            except OSError:
                pass

        return result.returncode
    finally:
        for path in (output_path, error_path):
            if path:
                try:
                    os.unlink(path)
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
    type=click.Path(exists=True),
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
    type=click.Path(exists=True),
    default="config/tweaks.yaml",
    help="Path to tweaks YAML config (default: config/tweaks.yaml)",
)
@click.option(
    "-o",
    "--output",
    type=click.Path(),
    help="Save results to JSON file (optional)",
)
def query(config, output, skip_disabled: bool = False):
    """Query current values of all defined tweaks."""
    config_path = Path(config)
    tweaks = _load_tweaks(config_path)

    click.echo(f"Querying {len(tweaks)} tweaks from {config_path}...")
    results = []

    for tweak in tweaks:
        if skip_disabled and tweak.get("disabled", False):
            continue
        registry = _registry_for_hive(tweak.get("hive", "HKEY_LOCAL_MACHINE"))
        result = query_tweak(_make_tweak(tweak))
        results.append(result)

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
        click.echo(f"{status_icon} {r.id}: {r.description}", color=supports_color())
        if r.error:
            click.echo(f"     Error: {r.error}")

    # Save to file if requested
    if output:
        out_path = Path(output)
        save_results(results, out_path)
        click.echo(f"\nResults saved to {out_path}")


@main.command()
@click.option(
    "-c",
    "--config",
    type=click.Path(exists=True),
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
    help="Skip disabled tweaks (domain-only settings)",
)
def apply(config: str, output: Optional[str], dry_run: bool, skip_disabled: bool):
    """Apply all defined tweaks to the system."""
    if not dry_run and os.name == "nt" and not _is_admin():
        args = ["apply"]
        if config != "config/tweaks.yaml":
            args.extend(["--config", config])
        if output:
            args.extend(["--output", output])
        if skip_disabled:
            args.append("--skip-disabled")
        raise click.exceptions.Exit(_run_elevated(args))

    config_path = Path(config)
    tweaks = _load_tweaks(config_path)
    gpo_obj = None
    gpo_settings = []
    if not dry_run:
        gpo_obj = GroupPolicy(use_powershell=True)
        if gpo_obj.is_domain_joined():
            gpo_settings = [
                {
                    "Path": f"HKLM\\{tweak['subkey']}",
                    "Name": value_def["name"],
                    "Type": {
                        "REG_DWORD": "DWord",
                        "REG_QWORD": "QWord",
                        "REG_SZ": "String",
                        "REG_EXPAND_SZ": "ExpandString",
                        "REG_BINARY": "Binary",
                    }.get(str(value_def.get("type", "REG_SZ")).upper(), "String"),
                    "Value": value_def.get("value"),
                }
                for tweak in tweaks
                if not tweak.get("disabled", False)
                for value_def in tweak.get("values", [])
            ]
        else:
            gpo_obj = None

    if not dry_run:
        click.echo("Applying tweaks... (requires admin privileges)")
    else:
        click.echo("DRY RUN: Previewing changes without applying")

    results = []
    for tweak in tweaks:
        if tweak.get("disabled", False):
            continue
        if skip_disabled and tweak.get("disabled", False):
            continue
        registry = _registry_for_hive(tweak.get("hive", "HKEY_LOCAL_MACHINE"))
        result = apply_tweak(_make_tweak(tweak))
        results.append(result)

    if gpo_obj is not None:
        click.echo(f"[GPO] Applying {len(gpo_settings)} settings...")
        if not gpo_obj.apply_settings(gpo_settings):
            click.echo("[GPO] GPO application failed.", err=True)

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
        click.echo(f"{status_icon} {r.id}: {r.description}", color=supports_color())
        if r.error:
            click.echo(f"     Error: {r.error}")

    # Save to file if requested
    if output:
        out_path = Path(output)
        save_results(results, out_path)
        click.echo(f"\nResults saved to {out_path}")


@main.command()
@click.argument("profile_path", type=click.Path(exists=True))
def load(profile_path: str):
    """Load a previously saved tweak results profile."""
    results = load_results(Path(profile_path))
    click.echo(f"Loaded {len(results)} results from {profile_path}")

    for r in results:
        status_icon = {
            "applied": status("applied"),
            "already_set": status("already_set"),
            "failed": status("failed"),
        }.get(
            r.status.value, "[?]"
        )
        click.echo(
            f"{status_icon} {r.id}: {r.description} ({r.status.value})",
            color=supports_color(),
        )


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
    type=click.Path(exists=True),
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
def save(config: str, output_path: str, skip_disabled: bool = False):
    """Save current tweak state to a profile file."""
    config_path = Path(config)
    tweaks = _load_tweaks(config_path)

    results = []
    for tweak in tweaks:
        if skip_disabled and tweak.get("disabled", False):
            continue
        registry = _registry_for_hive(tweak.get("hive", "HKEY_LOCAL_MACHINE"))
        result = query_tweak(_make_tweak(tweak))
        results.append(result)

    out_path = Path(output_path)
    save_results(results, out_path)
    click.echo(f"Saved current tweak state to {out_path}")


@main.command(hidden=True)
@click.option(
    "-c",
    "--config",
    type=click.Path(exists=True),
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
    config_path = Path(config)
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
        click.echo(f"{status_icon} {r.id}: {r.description}", color=supports_color())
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
    type=click.Path(exists=True),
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
    config_path = Path(config)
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
        click.echo(f"{status_icon} {r.id}: {r.description}", color=supports_color())
        if r.error:
            click.echo(f"     Error: {r.error}")


@main.command(hidden=True)
@click.option(
    "-c",
    "--config",
    type=click.Path(exists=True),
    default="config/tweaks.yaml",
    help="Path to tweaks YAML config (default: config/tweaks.yaml)",
)
def gpo_report(config: str):
    """Generate a Group Policy report using gpresult."""
    config_path = Path(config)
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
    type=click.Path(exists=True),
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
    config_path = Path(config)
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
def appx_list_all(category: str, online: bool):
    """List AppX packages, optionally filtered and online-enriched.

    Use --online to query winget's Microsoft Store source for descriptions.
    Online lookup is opt-in to avoid network calls and delays for large lists.
    """
    manager = AppxManager()
    packages = manager.list_all_packages()

    if not packages:
        click.echo("No AppX packages found.")
        return

    if category != "all":
        packages = [
            package
            for package in packages
            if manager.classify_package(package) == category
        ]

    click.echo(f"Found {len(packages)} AppX packages:\n")
    for pkg in packages:
        marker = "SYS" if pkg.is_system else "USR"
        classification = manager.classify_package(pkg)
        description = manager.description_for(pkg, online=online)
        click.echo(
            f"[{marker}][{classification}] {pkg.name} | {description} | "
            f"{pkg.publisher} | v{pkg.version}"
        )


@appx.command("bloatware")
def appx_list_bloatware():
    """List bloatware packages that can be removed."""
    manager = AppxManager()
    bloatware = manager.list_bloatware_packages()

    if not bloatware:
        click.echo("No removable bloatware packages found.")
        return

    click.echo(f"Found {len(bloatware)} bloatware packages:\n")
    for pkg in bloatware:
        click.echo(
            f"{status('candidate')} {pkg.name} | {manager.describe_package(pkg)}",
            color=supports_color(),
        )


@appx.command("remove-all")
def appx_remove_all():
    """Remove all identified bloatware packages."""
    manager = AppxManager()
    results = manager.remove_all_bloatware()

    removed = sum(1 for r in results if r.status == PackageStatus.REMOVED)
    failed = sum(1 for r in results if r.status == PackageStatus.FAILED)

    click.echo(f"\nRemoval complete:")
    click.echo(f"  Removed: {removed}")
    click.echo(f"  Failed: {failed}")

    for r in results:
        if r.status == PackageStatus.FAILED:
            click.echo(f"  {status('failed')} {r.name}: {r.error}", color=supports_color())


@appx.command("remove")
@click.argument("package_name")
def appx_remove(package_name: str):
    """Remove a specific AppX package."""
    manager = AppxManager()
    result = manager.remove_package(package_name)

    if result.status == PackageStatus.REMOVED:
        click.echo(
            f"{status('removed')} Successfully removed: {result.name}",
            color=supports_color(),
        )
    else:
        click.echo(
            f"{status('failed')} Failed to remove {result.name}: {result.error}",
            err=True,
            color=supports_color(),
        )


@appx.command("remove-bloatware")
def appx_remove_bloatware():
    """Interactively remove detected bloatware packages."""
    manager = AppxManager()
    bloatware = manager.list_bloatware_packages()

    if not bloatware:
        click.echo("No removable bloatware packages found.")
        return

    for pkg in bloatware:
        description = manager.describe_package(pkg)
        if click.confirm(f"Remove {pkg.name} ({description})?", default=False):
            result = manager.remove_package(pkg.name)
            if result.status == PackageStatus.REMOVED:
                click.echo(f"{status('removed')} Removed {pkg.name}", color=supports_color())
            else:
                click.echo(
                    f"{status('failed')} Failed to remove {pkg.name}: {result.error}",
                    err=True,
                    color=supports_color(),
                )


@main.command("appx-list-all", hidden=True)
def appx_list_all_alias():
    """Compatibility alias for appx list."""
    appx_list_all.callback()


@main.command("appx-list-bloatware", hidden=True)
def appx_list_bloatware_alias():
    """Compatibility alias for appx bloatware."""
    appx_list_bloatware.callback()


@main.command("appx-remove-all", hidden=True)
def appx_remove_all_alias():
    """Compatibility alias for appx remove-all."""
    appx_remove_all.callback()


@main.command("appx-remove", hidden=True)
@click.argument("package_name")
def appx_remove_alias(package_name: str):
    """Compatibility alias for appx remove."""
    appx_remove.callback(package_name)


@main.command()
@click.option(
    "-o",
    "--output",
    type=click.Path(),
    help="Save profile to JSON file (optional)",
)
def profile_generate(output: Optional[str]):
    """Generate a tailored profile based on user preferences."""
    generator = ProfileGenerator()

    # Non-interactive mode: use defaults
    profile = generator.generate_profile(
        name="Custom Profile",
        description="Generated from CLI wizard",
    )

    click.echo(f"\nGenerated profile: {profile.name}")
    click.echo(f"Selected tweaks ({len(profile.selected_tweak_ids)}):")
    for tweak_id in profile.selected_tweak_ids:
        click.echo(f"  - {tweak_id}")

    if profile.excluded_tweak_ids:
        click.echo(f"\nExcluded tweaks ({len(profile.excluded_tweak_ids)}):")
        for tweak_id in profile.excluded_tweak_ids:
            click.echo(f"  - {tweak_id}")

    # Save to file if requested
    if output:
        out_path = Path(output)
        import json

        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(profile.to_dict(), f, indent=2)
        click.echo(f"\nProfile saved to {out_path}")


@main.command()
def profile_interactive():
    """Run the interactive profile wizard."""
    generator = ProfileGenerator()
    profile = generator.interactive_generate()

    click.echo("\nProfile generated successfully!")
    click.echo(f"Name: {profile.name}")
    click.echo(f"Selected tweaks: {len(profile.selected_tweak_ids)}")
    click.echo(f"Excluded tweaks: {len(profile.excluded_tweak_ids)}")


@main.group(hidden=True)
def state():
    """Manage state snapshots, cache, and audit logs."""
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
def list_backups():
    """List all state backup directories."""
    sm = StateManager()
    backups = sm.list_backups()

    if not backups:
        click.echo("No backups found.")
        return

    click.echo(f"Found {len(backups)} backups:\n")
    for b in backups:
        click.echo(f"  [{b['timestamp']}] {b['path']}")
        click.echo(f"      Files: {', '.join(b['files'])}")


@state.command("restore")
@click.argument("backup_path")
def restore_backup(backup_path: str):
    """Restore state from a backup directory."""
    sm = StateManager()
    if sm.restore(backup_path):
        click.echo(f"Successfully restored from {backup_path}")
    else:
        click.echo(f"Failed to restore from {backup_path}", err=True)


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
    """Clear all cached state."""
    sm = StateManager()
    removed = sm.clear_cache()
    click.echo(f"Cleared {len(removed)} cache files.")


if __name__ == "__main__":
    main()
