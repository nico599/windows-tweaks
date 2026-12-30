"""Command-line interface for the central service."""

from __future__ import annotations

import ctypes
import json
import os
from pathlib import Path
from typing import Any, Callable

import click

from .service import PREFERENCE_QUESTIONS, PREFERENCES, TweaksService


def _call(operation: Callable[[], Any]) -> Any:
    try:
        return operation()
    except (OSError, ValueError, TypeError) as exc:
        raise click.ClickException(str(exc)) from exc


def _selection(path: Path | None) -> list[str] | None:
    if path is None:
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("selected_tweak_ids"), list):
        raise ValueError("Profile must contain a selected_tweak_ids list")
    selected = data["selected_tweak_ids"]
    excluded = data.get("excluded_tweak_ids", [])
    if not all(isinstance(item, str) for item in selected) or not isinstance(excluded, list) or not all(
        isinstance(item, str) for item in excluded
    ):
        raise ValueError("Profile tweak IDs must be lists of strings")
    if set(selected) & set(excluded):
        raise ValueError("Profile selects and excludes the same tweak")
    return selected


def _text(value: Any) -> str:
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)
    return "" if value is None else str(value)


def _show(data: dict, as_json: bool, indent: str = "") -> None:
    if as_json:
        click.echo(json.dumps(data, ensure_ascii=False, indent=2))
        return
    for key, value in data.items():
        if isinstance(value, dict):
            click.echo(f"{indent}{key}:")
            _show(value, False, indent + "  ")
        elif not isinstance(value, list):
            click.echo(f"{indent}{key}: {_text(value)}")
        elif not value:
            click.echo(f"{indent}{key}: (none)")
        elif all(isinstance(item, dict) for item in value):
            columns = [name for name in ("id", "name", "description", "classification", "protected_by",
                                         "selected_for_removal", "status", "error", "path", "complete")
                       if any(name in item for item in value)]
            rows = [[_text(item.get(column)) for column in columns] for item in value]
            widths = [max(len(column), *(len(row[index]) for row in rows))
                      for index, column in enumerate(columns)]
            click.echo(f"{indent}{key}:")
            click.echo(indent + "  " + "  ".join(column.ljust(widths[index]) for index, column in enumerate(columns)))
            for item, row in zip(value, rows):
                click.echo(indent + "  " + "  ".join(text.ljust(widths[index]) for index, text in enumerate(row)))
                for detail in item.get("values", []):
                    current = _text(detail["current"]) if detail["exists"] else "(not set)"
                    click.echo(f"{indent}    {detail['name']}: {current} -> {_text(detail['desired'])}")
        else:
            click.echo(f"{indent}{key}:")
            for item in value:
                click.echo(f"{indent}  {_text(item)}")


def _finish(data: dict, as_json: bool) -> None:
    _show(data, as_json)
    sections = [data] + [value for value in data.values() if isinstance(value, dict)]
    if any(item.get("status") == "failed" for section in sections for item in section.get("results", [])):
        raise click.exceptions.Exit(1)


def _require_admin() -> None:
    if os.name == "nt":
        try:
            is_admin = ctypes.windll.shell32.IsUserAnAdmin()
        except (AttributeError, OSError) as exc:
            raise click.ClickException(f"Cannot check administrator privileges: {exc}") from exc
        if not is_admin:
            raise click.ClickException("Run in an elevated terminal; HKCU refers to that terminal's account.")


def _confirm(yes: bool, as_json: bool, message: str) -> None:
    if not yes and as_json:
        raise click.UsageError("--json requires --yes for this operation")
    if not yes:
        click.confirm(message, abort=True)


def _setup_interactive(service: TweaksService) -> dict:
    previous = _call(service.preferences)
    click.echo("First choose what you use. No settings or apps are selected automatically.")
    click.echo("Answering no does not select anything for change or removal.")
    preferences = {}
    for key, question in PREFERENCE_QUESTIONS.items():
        default = previous["preferences"][key] if previous else PREFERENCES[key]
        preferences[key] = click.confirm(question, default=default)

    old_tweaks = previous["selected_tweak_ids"] if previous else []
    old_apps = previous["selected_appx_names"] if previous else []
    if old_tweaks or old_apps:
        click.echo("Previously selected changes remain selected unless you clear or review them.")
        if click.confirm("Clear all previous registry and app selections?", default=False):
            old_tweaks, old_apps = [], []
    selected_tweaks = list(old_tweaks)
    if click.confirm("Review individual registry changes now?", default=False):
        selected_tweaks = []
        for tweak in _call(lambda: service.list_tweaks(preferences))["tweaks"]:
            if tweak["protected_by"]:
                continue
            click.echo(f"\n{tweak['description']} [{tweak['id']}]")
            if tweak["note"]:
                click.echo(f"  Note: {tweak['note']}")
            click.echo(f"  {tweak['hive']}\\{tweak['subkey']}")
            for value in tweak["values"]:
                click.echo(f"  {value['name']} = {_text(value['value'])} ({value.get('type', 'REG_SZ')})")
                if value.get("note"):
                    click.echo(f"  Note: {value['note']}")
            if click.confirm("Select this change?", default=tweak["id"] in old_tweaks):
                selected_tweaks.append(tweak["id"])

    selected_apps = list(old_apps)
    if click.confirm("Check installed AppX apps for removal recommendations? App data may be lost.", default=False):
        packages = _call(lambda: service.list_appx(preferences=preferences))["packages"]
        seen = set()
        installed = []
        for package in packages:
            name = package["name"]
            if name.casefold() in seen or package["classification"] == "protected":
                continue
            seen.add(name.casefold())
            installed.append(package)
        recommended = [package for package in installed if package["classification"] == "recommended"]
        if recommended:
            click.echo("\nInstalled apps matching the repository's optional removal patterns:")
            for package in recommended:
                click.echo(f"  {package['name']}: {package['description']}")
            if click.confirm("Add these recommended apps to your removal selections?", default=False):
                selected_names = {item.casefold() for item in selected_apps}
                selected_apps.extend(package["name"] for package in recommended
                                     if package["name"].casefold() not in selected_names)
        else:
            click.echo("No installed apps match the removal recommendations.")
        if click.confirm("Review known installed apps individually?", default=False):
            for package in installed:
                if package["classification"] not in ("recommended", "candidate"):
                    continue
                name = package["name"]
                selected_names = {item.casefold() for item in selected_apps}
                click.echo(f"\n{name}: {package['description']}")
                chosen = click.confirm("Select this app for removal?", default=name.casefold() in selected_names)
                selected_apps = [item for item in selected_apps if item.casefold() != name.casefold()]
                if chosen:
                    selected_apps.append(name)

    choices = _call(lambda: service.profile(preferences, selected_tweaks, selected_apps))
    click.echo("\nReview your choices:")
    _show(choices, False)
    click.confirm("Save these choices? No changes will be made yet.", default=False, abort=True)
    _call(lambda: service.save_preferences(choices))
    click.echo("Preferences saved. No registry settings or apps were changed.")
    return choices


def _ensure_setup(service: TweaksService, as_json: bool) -> bool:
    if _call(service.preferences) is not None:
        return False
    if as_json or not click.get_text_stream("stdin").isatty():
        raise click.ClickException("First-run setup is required; run 'wintweaks setup'")
    _setup_interactive(service)
    return True


def _config_options(function: Callable) -> Callable:
    function = click.option("--json", "as_json", is_flag=True, help="Print JSON.")(function)
    function = click.option("--profile", type=click.Path(path_type=Path, dir_okay=False),
                            help="Use the selected IDs in a profile.")(function)
    return click.option("--config", type=click.Path(path_type=Path, dir_okay=False),
                        help="Use a custom tweak YAML file.")(function)


@click.group()
@click.version_option(version="0.2.0", prog_name="wintweaks")
def main() -> None:
    """Inspect and change Windows registry settings and AppX packages."""


@main.command()
@click.option("--config", type=click.Path(path_type=Path, dir_okay=False), help="Use a custom tweak YAML file.")
@click.option("--from", "input_path", type=click.Path(path_type=Path, dir_okay=False),
              help="Save explicit choices from a JSON file instead of prompting.")
@click.option("--json", "as_json", is_flag=True, help="Print saved choices as JSON (requires --from).")
def setup(config: Path | None, input_path: Path | None, as_json: bool) -> None:
    """Choose what you use and explicitly select any changes."""
    service = TweaksService(config)
    if input_path is None:
        if as_json:
            raise click.UsageError("--json requires --from")
        _setup_interactive(service)
    else:
        def save() -> dict:
            choices = json.loads(input_path.read_text(encoding="utf-8"))
            return service.save_preferences(choices)
        _show(_call(save), as_json)


@main.command()
@_config_options
def query(config: Path | None, profile: Path | None, as_json: bool) -> None:
    """Preview selected registry and AppX changes."""
    service = TweaksService(config)
    _ensure_setup(service, as_json)
    _finish(_call(lambda: service.query(_selection(profile))), as_json)


@main.command()
@_config_options
@click.option("--dry-run", is_flag=True, help="Query without writing or creating a backup.")
@click.option("--yes", is_flag=True, help="Confirm without prompting.")
def apply(config: Path | None, profile: Path | None, as_json: bool, dry_run: bool, yes: bool) -> None:
    """Apply selected registry and AppX changes."""
    service = TweaksService(config)
    just_configured = _ensure_setup(service, as_json)
    if just_configured and not dry_run:
        click.echo("Review your choices, then rerun apply to make changes.")
        raise click.exceptions.Exit(2)
    selected = _call(lambda: _selection(profile))
    preview = _call(lambda: service.query(selected))
    if dry_run:
        _finish({**preview, "dry_run": True}, as_json)
        return
    if any(item["status"] == "failed" for section in preview.values() for item in section["results"]):
        _finish(preview, as_json)
        return
    if not as_json:
        _show(preview, False)
    message = "Apply these changes?"
    if any(item["status"] == "pending" for item in preview["appx"]["results"]):
        message = "Apply these changes? AppX removal affects all users and is not backed up"
    _confirm(yes, as_json, message)
    _require_admin()
    _finish(_call(lambda: service.apply(selected, expected=preview)), as_json)


@main.command("profile")
@click.option("--output", type=click.Path(path_type=Path, dir_okay=False), help="Write profile JSON to a file.")
@click.option("--json", "as_json", is_flag=True, help="Print JSON.")
def make_profile(output: Path | None, as_json: bool) -> None:
    """Show or export your saved choices."""
    service = TweaksService()
    _ensure_setup(service, as_json)
    data = _call(service._require_preferences)
    if output is not None:
        def write() -> dict:
            output.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            return {"output_path": str(output), **data}
        data = _call(write)
    _show(data, as_json)


@main.group()
def backups() -> None:
    """List and restore registry backups."""


@backups.command("list")
@click.option("--json", "as_json", is_flag=True)
def list_backups(as_json: bool) -> None:
    _show(_call(lambda: TweaksService().list_backups()), as_json)


@backups.command("restore")
@click.argument("path", type=click.Path(path_type=Path, file_okay=False))
@click.option("--yes", is_flag=True, help="Confirm without prompting.")
@click.option("--json", "as_json", is_flag=True)
def restore(path: Path, yes: bool, as_json: bool) -> None:
    _confirm(yes, as_json, "Restore the registry values in this backup?")
    _require_admin()
    _show(_call(lambda: TweaksService().restore(path)), as_json)


@main.group()
def appx() -> None:
    """Inspect installed AppX packages."""


@appx.command("list")
@click.option("--category", type=click.Choice(("all", "recommended", "candidate", "selected", "protected", "other")),
              default="all", show_default=True)
@click.option("--json", "as_json", is_flag=True)
def list_appx(category: str, as_json: bool) -> None:
    _show(_call(lambda: TweaksService().list_appx(category)), as_json)


if __name__ == "__main__":
    main()
