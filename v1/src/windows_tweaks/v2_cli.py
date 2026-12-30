"""Command-line presentation for the v2 service."""

import json
import os
from pathlib import Path
from typing import Any, Callable, Optional

import click

from .appx import AppxError
from .cli import _is_admin
from .registry.operations import BackupError
from .v2 import PROFILE_PREFERENCES, TweaksService


def _call(operation: Callable[[], dict]) -> dict:
    try:
        return operation()
    except (OSError, ValueError, TypeError, KeyError, BackupError, AppxError) as exc:
        raise click.ClickException(str(exc)) from exc


def _cell(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)
    return str(value)


def _emit(data: dict, as_json: bool) -> None:
    if as_json:
        click.echo(json.dumps(data, indent=2, ensure_ascii=False))
        return
    for key, value in data.items():
        if isinstance(value, list):
            click.echo(f"{key}:")
            if not value:
                click.echo("  (none)")
            elif all(isinstance(item, dict) for item in value):
                preferred = ("id", "name", "classification", "status", "current_value",
                             "desired_value", "error", "path", "timestamp")
                columns = [column for column in preferred if any(column in item for item in value)]
                if not columns:
                    columns = list(value[0])
                rows = [[_cell(item.get(column)) for column in columns] for item in value]
                widths = []
                for i, column in enumerate(columns):
                    width = max(len(column), *(len(row[i]) for row in rows))
                    widths.append(width if column in ("id", "name", "path", "error") else min(40, width))
                click.echo("  " + "  ".join(column.ljust(widths[i]) for i, column in enumerate(columns)))
                for row in rows:
                    click.echo("  " + "  ".join(
                        (text if len(text) <= widths[i] else text[:widths[i] - 3] + "...").ljust(widths[i])
                        for i, text in enumerate(row)
                    ))
            else:
                for item in value:
                    click.echo(f"  {_cell(item)}")
        else:
            click.echo(f"{key}: {_cell(value)}")


def _finish(data: dict, as_json: bool) -> None:
    _emit(data, as_json)
    results = data.get("results", [data])
    if any(item.get("status") in ("failed", "not_found") for item in results):
        raise click.exceptions.Exit(1)


def _require_admin() -> None:
    if os.name == "nt" and not _is_admin():
        raise click.ClickException(
            "Run this command in an elevated terminal. HKCU refers to the account running that terminal."
        )


def _confirm(yes: bool, as_json: bool, message: str) -> None:
    if not yes and as_json:
        raise click.UsageError("--json requires --yes for this operation")
    if not yes:
        click.confirm(message, abort=True)


def _config_option(function):
    return click.option("--config", type=click.Path(path_type=Path, dir_okay=False), help="Tweak YAML configuration.")(function)


def _profile_option(function):
    return click.option("--profile", "profile_path", type=click.Path(path_type=Path, dir_okay=False),
                        help="Apply or query the selected IDs in a generated JSON profile.")(function)


def _json_option(function):
    return click.option("--json", "as_json", is_flag=True, help="Print machine-readable JSON.")(function)


@click.group()
@click.version_option(version="0.1.0", prog_name="wintweaks-v2")
def main() -> None:
    """Windows Tweaks v2: registry and AppX operations."""


@main.command()
@_config_option
@_profile_option
@_json_option
def query(config: Optional[Path], profile_path: Optional[Path], as_json: bool) -> None:
    """Query enabled registry tweaks."""
    data = _call(lambda: TweaksService(config).query(profile_path))
    _finish(data, as_json)


@main.command()
@_config_option
@_profile_option
@click.option("--dry-run", is_flag=True, help="Query changes without creating a backup or writing.")
@_json_option
def apply(config: Optional[Path], profile_path: Optional[Path], dry_run: bool, as_json: bool) -> None:
    """Back up and apply enabled registry tweaks."""
    if not dry_run:
        _require_admin()
    data = _call(lambda: TweaksService(config).apply(profile_path, dry_run))
    _finish(data, as_json)


@main.command()
@click.argument("output_path", type=click.Path(path_type=Path, dir_okay=False))
@_config_option
@_profile_option
@_json_option
def save(output_path: Path, config: Optional[Path], profile_path: Optional[Path], as_json: bool) -> None:
    """Save a registry query report as JSON."""
    data = _call(lambda: TweaksService(config).save_query(output_path, profile_path))
    _finish(data, as_json)


@main.command()
@click.argument("input_path", type=click.Path(path_type=Path, dir_okay=False))
@_json_option
def load(input_path: Path, as_json: bool) -> None:
    """Read a saved registry query report."""
    data = _call(lambda: TweaksService().load_query(input_path))
    _finish(data, as_json)


@main.command("profile")
@click.option("--interactive", is_flag=True, help="Choose preferences interactively.")
@click.option("--output", type=click.Path(path_type=Path, dir_okay=False), help="Write the profile JSON to a file.")
@_json_option
def profile_command(interactive: bool, output: Optional[Path], as_json: bool) -> None:
    """Generate a registry tweak profile."""
    preferences = {}
    if interactive:
        if as_json:
            raise click.UsageError("Interactive prompts cannot be combined with --json")
        for key in PROFILE_PREFERENCES:
            default = key == "use_windows_update"
            preferences[key] = click.confirm(key.replace("_", " ").capitalize(), default=default)
    data = _call(lambda: TweaksService().generate_profile(preferences))
    if output is not None:
        def write_profile() -> dict:
            output.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
            return {"output_path": str(output), **data}
        data = _call(write_profile)
    _emit(data, as_json)


@main.group()
def appx() -> None:
    """List or remove AppX packages (not covered by backups)."""


@appx.command("list")
@click.option("--category", type=click.Choice(("all", "bloatware", "protected", "preserved", "other")),
              default="all", show_default=True)
@click.option("--online", is_flag=True, help="Look up descriptions with winget.")
@_json_option
def appx_list(category: str, online: bool, as_json: bool) -> None:
    """List packages and their classification."""
    data = _call(lambda: TweaksService().list_appx(category, online))
    _emit(data, as_json)


@appx.command("remove")
@click.argument("package_name")
@click.option("--yes", is_flag=True, help="Confirm removal without prompting.")
@_json_option
def appx_remove(package_name: str, yes: bool, as_json: bool) -> None:
    """Remove an exact, unprotected package name for all users."""
    _confirm(yes, as_json, "AppX and its data may not be recoverable. Remove this package for all users?")
    _require_admin()
    data = _call(lambda: TweaksService().remove_appx(package_name))
    _finish(data, as_json)


@appx.command("remove-bloatware")
@click.option("--yes", is_flag=True, help="Confirm removal without prompting.")
@_json_option
def appx_remove_bloatware(yes: bool, as_json: bool) -> None:
    """Remove all allowlisted, unprotected packages for all users."""
    _confirm(yes, as_json, "AppX and its data may not be recoverable. Remove all allowlisted packages?")
    _require_admin()
    data = _call(lambda: TweaksService().remove_bloatware())
    _finish(data, as_json)


@main.group()
def backups() -> None:
    """List or restore registry backups."""


@backups.command("list")
@_json_option
def backup_list(as_json: bool) -> None:
    """List available registry backups."""
    _emit(_call(lambda: TweaksService().list_backups()), as_json)


@backups.command("restore")
@click.argument("backup_path", type=click.Path(path_type=Path, file_okay=False))
@click.option("--yes", is_flag=True, help="Confirm restoration without prompting.")
@_json_option
def backup_restore(backup_path: Path, yes: bool, as_json: bool) -> None:
    """Restore a registry backup; AppX and GPOs are not restored."""
    _confirm(yes, as_json, "Restore the registry values in this backup?")
    _require_admin()
    _emit(_call(lambda: TweaksService().restore_backup(backup_path)), as_json)


if __name__ == "__main__":
    main()
