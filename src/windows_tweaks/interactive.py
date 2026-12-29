"""Unified interactive process for wintweaks.

This module provides a single entry point that guides users through the tool's
capabilities step-by-step, with clear explanations at each stage. The flow is:

1. Check for updates (can exit to update if desired)
2. Present options menu
3. Guide through selected operation with progress feedback
"""

import json
from pathlib import Path
from typing import List, Optional

import click
import yaml

from .appx import AppxManager, PackageStatus
from .core.gpo import GroupPolicy, PolicyError, TweakResult
from .core.registry import HKEY_CURRENT_USER, HKEY_LOCAL_MACHINE, Registry
from .profile import ProfileGenerator
from .registry.operations import (
    apply_tweak,
    cache_current_state,
    load_results,
    query_tweak,
    RegistryTweak,
    save_results,
)
from .state import StateManager, TransactionLog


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


def _print_separator(char: str = "=", width: int = 60) -> None:
    """Print a visual separator line."""
    click.echo(char * width)


def _print_header(title: str) -> None:
    """Print a formatted section header."""
    click.echo()
    _print_separator()
    click.echo(f"  {title}")
    _print_separator()


def _print_status(status: str, icon: str, message: str, error: Optional[str] = None) -> None:
    """Print a status line with an icon and optional error."""
    click.echo(f"{icon} {message}")
    if error:
        click.echo(f"     Error: {error}", err=True)


def _run_update_check(branch: str = "dev") -> bool:
    """Check for updates and return True if an update is available.

    Returns True if update available (user can choose to proceed or update).
    Returns False if no update available or no remote configured.
    """
    from .update import UpdateError, check_for_updates

    click.echo("Checking for updates...")
    status = check_for_updates(branch)

    if not status.get("has_remote"):
        click.echo("  No remote repository configured. Skipping update check.")
        return False

    if status.get("error"):
        click.echo(f"  Error checking for updates: {status['error']}", err=True)
        return False

    if not status.get("update_available"):
        click.echo(f"  Already up to date on branch '{branch}'.")
        return False

    click.echo(
        f"  Update available! Current: {status.get('local_commit')[:8]} -> "
        f"Remote: {status.get('remote_commit')[:8]}"
    )
    return True


def _query_tweaks(config_path: Path, skip_disabled: bool = False) -> List[TweakResult]:
    """Query current values of all defined tweaks."""
    tweaks = _load_tweaks(config_path)
    click.echo(f"Querying {len(tweaks)} tweaks...")

    results = []
    for tweak in tweaks:
        if skip_disabled and tweak.get("disabled", False):
            continue
        registry = _registry_for_hive(tweak.get("hive", "HKEY_LOCAL_MACHINE"))
        result = query_tweak(_make_tweak(tweak))
        results.append(result)

    return results


def _apply_tweaks(config_path: Path, dry_run: bool = False, skip_disabled: bool = False) -> List[TweakResult]:
    """Apply all defined tweaks to the system."""
    tweaks = _load_tweaks(config_path)

    if not dry_run:
        click.echo("Applying tweaks... (requires admin privileges)")
    else:
        click.echo("DRY RUN: Previewing changes without applying")

    results = []
    for tweak in tweaks:
        if skip_disabled and tweak.get("disabled", False):
            continue
        registry = _registry_for_hive(tweak.get("hive", "HKEY_LOCAL_MACHINE"))
        result = apply_tweak(_make_tweak(tweak))
        results.append(result)

    return results


def _save_tweaks(config_path: Path, output_path: Path, skip_disabled: bool = False) -> None:
    """Save current tweak state to a profile file."""
    tweaks = _load_tweaks(config_path)
    results = []

    for tweak in tweaks:
        if skip_disabled and tweak.get("disabled", False):
            continue
        registry = _registry_for_hive(tweak.get("hive", "HKEY_LOCAL_MACHINE"))
        result = query_tweak(_make_tweak(tweak))
        results.append(result)

    save_results(results, output_path)


def _generate_profile(output_path: Optional[Path] = None) -> ProfileGenerator:
    """Generate a tailored profile based on user preferences."""
    generator = ProfileGenerator()
    profile = generator.generate_profile(
        name="Custom Profile",
        description="Generated from interactive wizard",
    )

    click.echo(f"\nGenerated profile: {profile.name}")
    click.echo(f"Selected tweaks ({len(profile.selected_tweak_ids)}):")
    for tweak_id in profile.selected_tweak_ids:
        click.echo(f"  - {tweak_id}")

    if profile.excluded_tweak_ids:
        click.echo(f"\nExcluded tweaks ({len(profile.excluded_tweak_ids)}):")
        for tweak_id in profile.excluded_tweak_ids:
            click.echo(f"  - {tweak_id}")

    if output_path:
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(profile.to_dict(), f, indent=2)
        click.echo(f"\nProfile saved to {output_path}")

    return generator


def _run_gpo_query(config_path: Path, group: Optional[str] = None) -> List[TweakResult]:
    """Query Group Policy settings for defined tweaks."""
    tweaks = _load_tweaks(config_path)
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

    return results


def _run_gpo_apply(config_path: Path, group: Optional[str] = None) -> List[TweakResult]:
    """Apply Group Policy settings for defined tweaks."""
    tweaks = _load_tweaks(config_path)
    if group:
        tweaks = [t for t in tweaks if t.get("category") == group]

    click.echo(f"Applying GPO settings{' for ' + group if group else ''}... (requires admin privileges)")

    gpo_obj = GroupPolicy(use_powershell=True)
    results = []

    for tweak in tweaks:
        result = TweakResult(
            id=tweak["id"],
            description=tweak["description"],
            status="pending",
            hive=tweak.get("hive", ""),
            subkey=tweak.get("subkey", ""),
        )

        try:
            success = gpo_obj.modify_setting(
                0,
                f"HKLM\\{tweak['subkey']}",
                tweak["values"][0]["value"],
                str(tweak["values"][0].get("type", "DWord")),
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

    return results


def _run_gpo_report(config_path: Path) -> None:
    """Generate a Group Policy report using gpresult."""
    click.echo("Generating policy report...")
    gpo_obj = GroupPolicy(use_powershell=True)

    try:
        report = gpo_obj.get_policy_report()
        click.echo("\n=== Policy Report Generated ===")
        click.echo(report)
    except PolicyError as e:
        click.echo(f"Error generating report: {e}", err=True)


def _run_gpo_registry(config_path: Path, group: Optional[str] = None) -> None:
    """Enumerate all registry-based policies under SOFTWARE\\Policies."""
    tweaks = _load_tweaks(config_path)
    if group:
        tweaks = [t for t in tweaks if t.get("category") == group]

    click.echo(f"Enumerating registry policies{' for ' + group if group else ''}...")

    gpo_obj = GroupPolicy(use_powershell=True)
    settings = gpo_obj.query_registry_policies()

    click.echo(f"\nFound {len(settings)} registry policy entries:")

    if group:
        relevant_paths = [f"HKLM\\{t['subkey']}" for t in tweaks]
        settings = [s for s in settings if any(s.path.endswith(p) for p in relevant_paths)]

    for s in settings:
        click.echo(f"  {s.path}")
        click.echo(f"    Name: {s.name}")
        click.echo(f"    Value: {s.value}")


def _run_appx_list_all() -> None:
    """List all installed AppX packages."""
    manager = AppxManager()
    packages = manager.list_all_packages()

    if not packages:
        click.echo("No AppX packages found.")
        return

    click.echo(f"Found {len(packages)} AppX packages:\n")
    for pkg in packages:
        marker = "SYS" if pkg.is_system else "USR"
        click.echo(f"[{marker}] {pkg.name} | {pkg.publisher} | v{pkg.version}")


def _run_appx_list_bloatware() -> None:
    """List bloatware packages that can be removed."""
    manager = AppxManager()
    bloatware = manager.list_bloatware_packages()

    if not bloatware:
        click.echo("No removable bloatware packages found.")
        return

    click.echo(f"Found {len(bloatware)} bloatware packages:\n")
    for pkg in bloatware:
        click.echo(f"[REMOVABLE] {pkg.name} | {pkg.description}")


def _run_appx_remove_all() -> None:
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
            click.echo(f"  [!] {r.name}: {r.error}")


def _run_appx_remove(package_name: str) -> None:
    """Remove a specific AppX package."""
    manager = AppxManager()
    result = manager.remove_package(package_name)

    if result.status == PackageStatus.REMOVED:
        click.echo(f"Successfully removed: {result.name}")
    else:
        click.echo(f"Failed to remove {result.name}: {result.error}", err=True)


def _run_cache_clear() -> None:
    """Clear all cached state."""
    sm = StateManager()
    removed = sm.clear_cache()
    click.echo(f"Cleared {len(removed)} cache files.")


def _print_menu_options(options: List[tuple]) -> None:
    """Print the available options menu."""
    click.echo("\nAvailable operations:")
    for idx, (key, title, desc) in enumerate(options, 1):
        click.echo(f"  [{idx}] {title}")
        click.echo(f"      {desc}")
    click.echo()


def run_interactive_flow(branch: str = "dev", config_path: str = "config/tweaks.yaml") -> None:
    """Run the unified interactive process.

    This is the main entry point for the guided wintweaks experience. It:
    1. Checks for updates first (can exit to update)
    2. Presents a menu of options
    3. Guides through the selected operation with clear feedback
    """
    from .update import UpdateError, update

    config = Path(config_path)

    # Step 1: Check for updates
    _print_header("wintweaks Unified Process")
    click.echo("Starting the unified wintweaks process...")
    click.echo()

    update_available = _run_update_check(branch)
    if update_available:
        click.echo("\nUpdate available. Do you want to update now?")
        if not click.confirm("Proceed with update?", default=False):
            click.echo("Continuing without update.")
            click.echo()

    # Step 2: Present options menu
    _print_header("Select an Operation")
    options = [
        ("query", "Query Current State", "Check current values of all defined tweaks"),
        ("apply", "Apply Tweaks", "Apply all defined registry/GPO tweaks to the system"),
        ("save", "Save Profile", "Save current tweak state to a JSON profile file"),
        ("generate", "Generate Profile", "Create a tailored profile based on defaults"),
        ("gpo_query", "GPO Query", "Query Group Policy settings for defined tweaks"),
        ("gpo_apply", "GPO Apply", "Apply Group Policy settings for defined tweaks"),
        ("gpo_report", "GPO Report", "Generate a full Group Policy report"),
        ("gpo_registry", "GPO Registry", "Enumerate registry-based policies under SOFTWARE\\Policies"),
        ("appx_list_all", "List AppX Packages", "List all installed AppX packages"),
        ("appx_bloatware", "List Bloatware", "List removable bloatware packages"),
        ("appx_remove_all", "Remove All Bloatware", "Remove all identified bloatware packages"),
        ("appx_remove", "Remove Specific Package", "Remove a specific AppX package by name"),
        ("cache_clear", "Clear Cache", "Clear all cached state files"),
        ("exit", "Exit", "Exit the unified process"),
    ]

    _print_menu_options(options)

    while True:
        choice = click.prompt("Select an option (1-14)", type=int, default=0)

        if choice == 0 or choice > len(options):
            click.echo("Invalid selection. Please choose a number between 1 and 14.")
            continue

        _, title, desc = options[choice - 1]
        click.echo(f"\n{title}: {desc}")
        click.echo()

        # Execute selected operation
        if choice == 1:
            _query_tweaks(config, skip_disabled=True)
        elif choice == 2:
            dry_run = click.confirm("Run in dry-run mode (preview only)?", default=False)
            _apply_tweaks(config, dry_run=dry_run, skip_disabled=True)
        elif choice == 3:
            output = click.prompt("Enter output filename (or press Enter to skip)", default="")
            out_path = Path(output) if output else None
            _save_tweaks(config, out_path, skip_disabled=True)
        elif choice == 4:
            _generate_profile()
        elif choice == 5:
            group = click.prompt("Filter by category (privacy/security/performance) or press Enter", default="")
            _run_gpo_query(config, group=group if group else None)
        elif choice == 6:
            group = click.prompt("Filter by category (privacy/security/performance) or press Enter", default="")
            _run_gpo_apply(config, group=group if group else None)
        elif choice == 7:
            _run_gpo_report(config)
        elif choice == 8:
            group = click.prompt("Filter by category (privacy/security/performance) or press Enter", default="")
            _run_gpo_registry(config, group=group if group else None)
        elif choice == 9:
            _run_appx_list_all()
        elif choice == 10:
            _run_appx_list_bloatware()
        elif choice == 11:
            _run_appx_remove_all()
        elif choice == 12:
            package = click.prompt("Enter package name to remove")
            _run_appx_remove(package)
        elif choice == 13:
            _run_cache_clear()
        elif choice == 14:
            click.echo("Exiting unified process. Goodbye!")
            break

        # Ask if user wants to continue
        click.echo("\nReturn to menu? (y/n)")
        if not click.confirm("Continue", default=True):
            click.echo("Exiting unified process. Goodbye!")
            break
