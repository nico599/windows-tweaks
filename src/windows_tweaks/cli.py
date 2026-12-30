"""Command-line interface for the central service."""

from __future__ import annotations

import ctypes
import json
import os
from importlib.metadata import PackageNotFoundError, version as distribution_version
from pathlib import Path
from typing import Any, Callable

import click

from .service import PREFERENCE_QUESTIONS, PREFERENCES, REGISTRY_TYPES, TweaksService


def _version() -> str:
    try:
        release = distribution_version("windows-tweaks")
    except PackageNotFoundError:
        release = "0.2.0"
    return f"{release} ({os.environ.get('WT_ENV', 'dev')})"


def _banner(as_json: bool) -> None:
    if not as_json:
        logo = r"""  __    __  ____  ____   ______  __    __    ___   ____  __  _    ___  ____
|  |__|  ||    ||    \ |      ||  |__|  |  /  _] /    ||  |/ ]  /  _]|    \
|  |  |  | |  | |  _  ||      ||  |  |  | /  [_ |  o  ||  ' /  /  [_ |  D  )
|  |  |  | |  | |  |  ||_|  |_||  |  |  ||    _]|     ||    \ |    _]|    /
|  `  '  | |  | |  |  |  |  |  |  `  '  ||   [_ |  _  ||     \|   [_ |    \
 \      /  |  | |  |  |  |  |   \      / |     ||  |  ||  .  ||     ||  .  \
  \_/\_/  |____||__|__|  |__|    \_/\_/  |_____||__|__||__|\_||_____||__|\_|"""
        lines = logo.splitlines()
        width = max(map(len, lines))
        border = "+" + "-" * (width + 2) + "+"
        click.echo("\n".join([border, *(f"| {line:<{width}} |" for line in lines), border]))
        click.echo(f"Version {_version()}\n")


def _show_version(ctx: click.Context, param: click.Parameter, value: bool) -> None:
    if value and not ctx.resilient_parsing:
        click.echo(f"wintweaks, version {_version()}")
        ctx.exit()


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
        if key == "skipped_disabled" and not value:
            continue
        if key == "skipped_disabled":
            click.echo(f"{indent}Disabled registry tweaks skipped: {', '.join(value)}")
            continue
        if isinstance(value, dict):
            click.echo(f"{indent}{key}:")
            _show(value, False, indent + "  ")
        elif key == "backup_path" and value is None:
            click.echo(f"{indent}{key}: (none; no registry backup was created)")
        elif not isinstance(value, list):
            click.echo(f"{indent}{key}: {_text(value)}")
        elif not value:
            click.echo(f"{indent}{key}: (none)")
        elif all(isinstance(item, dict) for item in value):
            columns = [name for name in ("id", "name", "description", "classification", "selected_for_apply", "protected_by",
                                         "selected_for_removal", "status", "error", "path", "complete")
                       if any(name in item for item in value)]
            rows = [[_text(item.get(column)) for column in columns] for item in value]
            widths = [max(len(column), *(len(row[index]) for row in rows))
                      for index, column in enumerate(columns)]
            click.echo(f"{indent}{key}:")
            click.echo(indent + "  " + "  ".join(column.ljust(widths[index]) for index, column in enumerate(columns)))
            for item, row in zip(value, rows):
                click.echo(indent + "  " + "  ".join(text.ljust(widths[index]) for index, text in enumerate(row)))
                if "hive" in item and "subkey" in item:
                    click.echo(f"{indent}    {item['hive']}\\{item['subkey']}")
                if key == "packages":
                    for field in ("family", "package_full_name", "publisher", "publisher_id", "version",
                                  "architecture", "install_location", "package_status", "is_framework",
                                  "is_resource_package", "is_bundle", "is_development_mode", "is_partially_staged",
                                  "manifest_display_name", "manifest_description", "manifest_logo",
                                  "applications", "dependencies", "manifest_error"):
                        if field in item and (field != "manifest_error" or item[field]):
                            text = _text(item[field]) if item[field] is not None else "(not reported)"
                            click.echo(f"{indent}    {field}: {text}")
                for detail in item.get("values", []):
                    name = detail["name"] or "(Default)"
                    if "exists" in detail:
                        kinds = {number: name for name, number in REGISTRY_TYPES.items()}
                        current_type = kinds.get(detail["current_type"], str(detail["current_type"]))
                        desired_type = kinds.get(detail["desired_type"], str(detail["desired_type"]))
                        current = f"{_text(detail['current'])} ({current_type})" if detail["exists"] else "(not set)"
                        click.echo(f"{indent}      {name}: {current} -> {_text(detail['desired'])} "
                                   f"({desired_type}) [{detail['status']}]")
                    else:
                        error = f": {detail['error']}" if "error" in detail else ""
                        click.echo(f"{indent}      {name}: {detail['status']}{error}")
        else:
            click.echo(f"{indent}{key}:")
            for item in value:
                click.echo(f"{indent}  {_text(item)}")


def _finish(data: dict, as_json: bool) -> None:
    _show(data, as_json)
    sections = [data] + [value for value in data.values() if isinstance(value, dict)]
    if (any(item.get("status") == "failed" for section in sections for item in section.get("results", []))
        or any(item.get("manifest_error") for section in sections for item in section.get("packages", []))):
        raise click.exceptions.Exit(1)


def _require_admin() -> None:
    if os.name == "nt":
        try:
            is_admin = ctypes.windll.shell32.IsUserAnAdmin()
        except (AttributeError, OSError) as exc:
            raise click.ClickException(f"Cannot check administrator privileges: {exc}") from exc
        if not is_admin:
            raise click.ClickException("Run in an elevated terminal; HKCU refers to that terminal's account.")


def _confirm(yes: bool, as_json: bool, message: str, flag: str = "--yes") -> None:
    if not yes and as_json:
        raise click.UsageError(f"--json requires {flag} for this operation")
    if not yes:
        click.confirm(message, abort=True)


def _setup_interactive(service: TweaksService) -> dict:
    previous = _call(service.preferences)
    click.echo("These answers help protect features you use and determine which registry, service")
    click.echo("and AppX changes are offered for review. They do not guarantee a change is safe.")
    click.echo("No changes are selected automatically; review each one before applying.")
    click.echo("You can review or modify your choices later with 'wintweaks setup'.\n")
    preferences = {}
    for key, question in PREFERENCE_QUESTIONS.items():
        default = previous["preferences"][key] if previous else PREFERENCES[key]
        if key == "use_windows_update":
            click.echo("\nYes makes this tool's Windows Update registry tweaks available for review;")
            click.echo("No keeps them protected. Other protections may still apply.")
            click.echo("This answer does not select or apply a change; other policies may affect updates.")
            preferences[key] = not click.confirm(question, default=not default)
        else:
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
            click.echo("No unprotected installed apps match the removal recommendations.")
        if click.confirm("Review matching installed apps one by one?", default=False):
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
    for key, question in PREFERENCE_QUESTIONS.items():
        answer = not preferences[key] if key == "use_windows_update" else preferences[key]
        click.echo(f"  {question} {'Yes' if answer else 'No'}")
    _show({"Registry changes selected": selected_tweaks, "Apps selected for removal": selected_apps}, False)
    if not selected_tweaks and not selected_apps:
        click.echo("No changes are selected.")
    click.confirm("Save these choices? No changes will be made yet.", default=False, abort=True)
    _call(lambda: service.save_preferences(choices))
    click.echo("Preferences saved. No registry settings or apps were changed.")
    if not selected_tweaks and not selected_apps:
        click.echo("Run 'wintweaks setup' again to select changes.")
    return choices


def _config_options(function: Callable) -> Callable:
    function = click.option("--json", "as_json", is_flag=True, help="Print JSON.")(function)
    function = click.option("--profile", type=click.Path(path_type=Path, dir_okay=False),
                            help="Use the selected IDs in a profile.")(function)
    return click.option("--config", type=click.Path(path_type=Path, dir_okay=False),
                        help="Use a custom tweak YAML file.")(function)


@click.group(invoke_without_command=True)
@click.option("--version", is_flag=True, is_eager=True, expose_value=False, callback=_show_version,
              help="Show the version and exit.")
@click.pass_context
def main(ctx: click.Context) -> None:
    """Inspect and change Windows registry settings and AppX packages."""
    if ctx.invoked_subcommand is None:
        _banner(False)
        click.echo(ctx.get_help())
    elif ctx.invoked_subcommand != "setup" and _call(lambda: TweaksService().preferences()) is None:
        raise click.ClickException("First-run setup is required; run 'wintweaks setup'")


@main.command()
@click.option("--config", type=click.Path(path_type=Path, dir_okay=False), help="Use a custom tweak YAML file.")
@click.option("--from", "input_path", type=click.Path(path_type=Path, dir_okay=False),
              help="Save explicit choices from a JSON file instead of prompting.")
@click.option("--json", "as_json", is_flag=True, help="Print saved choices as JSON (requires --from).")
def setup(config: Path | None, input_path: Path | None, as_json: bool) -> None:
    """Choose what you use and explicitly select any changes."""
    _banner(as_json)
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
@click.option("--reg", "all_registry", is_flag=True, help="Inspect all enabled registry tweaks.")
@click.option("--appx", "all_appx", is_flag=True, help="Inspect all installed AppX packages and manifests.")
def query(config: Path | None, profile: Path | None, as_json: bool, all_registry: bool,
          all_appx: bool) -> None:
    """Preview selected changes, or inspect registry tweaks and installed apps."""
    _banner(as_json)
    if all_registry and profile is not None:
        raise click.UsageError("--reg cannot be combined with --profile")
    if all_appx and not all_registry and profile is not None:
        raise click.UsageError("--appx cannot be combined with --profile")
    service = TweaksService(config)
    if all_registry and not as_json:
        click.echo("Read-only inspection: differs means the value or type is different, or not set.")
        click.echo("It does not mean a change is selected. Protected and unselected tweaks will not be applied.")
    _finish(_call(lambda: service.query(_selection(profile), all_registry=all_registry, all_appx=all_appx)), as_json)


@main.command()
@_config_options
@click.option("--dry-run", is_flag=True, help="Query without writing or creating a backup.")
@click.option("--execute", "--yes", "--y", "yes", is_flag=True, help="Confirm without prompting.")
def apply(config: Path | None, profile: Path | None, as_json: bool, dry_run: bool, yes: bool) -> None:
    """Apply selected registry and AppX changes."""
    _banner(as_json)
    service = TweaksService(config)
    selected = _call(lambda: _selection(profile))
    preview = _call(lambda: service.query(selected))
    if dry_run:
        _finish({**preview, "dry_run": True}, as_json)
        return
    if any(item["status"] == "failed" for section in preview.values() for item in section["results"]):
        _finish(preview, as_json)
        return
    if not any(section["results"] for section in preview.values()):
        if as_json:
            _finish({**preview, "dry_run": False}, True)
        else:
            disabled = preview["registry"]["skipped_disabled"]
            if disabled:
                click.echo(f"No applicable changes. Disabled registry tweaks: {', '.join(disabled)}.")
            else:
                click.echo("No changes are selected. Run 'wintweaks setup' to select changes.")
                click.echo("To inspect configured registry values without selecting them, run 'wintweaks query --reg'.")
            click.echo("No changes were made.")
        return
    if not as_json:
        click.echo("Proposed changes (nothing has been changed yet):")
        _show(preview, False)
        click.echo("Selected registry values are backed up before writes. AppX apps and data are not backed up.")
    message = "Apply these changes?"
    if any(item["status"] == "pending" for item in preview["appx"]["results"]):
        message = "Apply these changes? AppX removal affects all users and is not backed up"
    _confirm(yes, as_json, message, "--execute (or --yes/--y)")
    _require_admin()
    _finish(_call(lambda: service.apply(selected, expected=preview)), as_json)


@main.command("profile")
@click.option("--output", type=click.Path(path_type=Path, dir_okay=False), help="Write profile JSON to a file.")
@click.option("--json", "as_json", is_flag=True, help="Print JSON.")
def make_profile(output: Path | None, as_json: bool) -> None:
    """Show or export your saved choices."""
    _banner(as_json)
    service = TweaksService()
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
    _banner(as_json)
    _show(_call(lambda: TweaksService().list_backups()), as_json)


@backups.command("restore")
@click.argument("path", type=click.Path(path_type=Path, file_okay=False))
@click.option("--yes", is_flag=True, help="Confirm without prompting.")
@click.option("--json", "as_json", is_flag=True)
def restore(path: Path, yes: bool, as_json: bool) -> None:
    _banner(as_json)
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
    _banner(as_json)
    _show(_call(lambda: TweaksService().list_appx(category)), as_json)


if __name__ == "__main__":
    main()
