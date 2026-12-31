"""Command-line interface for the central service."""

from __future__ import annotations

import json
import ntpath
import os
import shutil
import sys
import unicodedata
from importlib.metadata import PackageNotFoundError, version as distribution_version
from pathlib import Path
from typing import Any, Callable

import click
import yaml

from . import update as updater
from .formatting import registry_value_text as _registry_value_text, text as _text
from .service import (
    PREFERENCE_QUESTIONS,
    PREFERENCES,
    TweaksService,
    operation_has_failures,
    preference_from_answer,
    preference_to_answer,
)
from .windows import require_admin


def _version() -> str:
    try:
        release = distribution_version("windows-tweaks")
    except PackageNotFoundError:
        release = "0.2.0"
    return f"{release} ({os.environ.get('WT_ENV', 'dev')})"


def _banner(output_format: str) -> None:
    if output_format == "text":
        logo = r""" __    __  ____  ____   ______  __    __    ___   ____  __  _    ___  ____
|  |__|  ||    ||    \ |      ||  |__|  |  /  _] /    ||  |/ ]  /  _]|    \
|  |  |  | |  | |  _  ||      ||  |  |  | /  [_ |  o  ||  ' /  /  [_ |  D  )
|  |  |  | |  | |  |  ||_|  |_||  |  |  ||    _]|     ||    \ |    _]|    /
|  `  '  | |  | |  |  |  |  |  |  `  '  ||   [_ |  _  ||     \|   [_ |    \
 \      /  |  | |  |  |  |  |   \      / |     ||  |  ||  .  ||     ||  .  \
  \_/\_/  |____||__|__|  |__|    \_/\_/  |_____||__|__||__|\_||_____||__|\_|"""
        lines = logo.splitlines()
        width = max(map(len, lines))
        border = "─" * (width + 2)
        click.echo("\n".join([f"┌{border}┐", *(f"│ {line:<{width}} │" for line in lines), f"└{border}┘"]))
        click.echo(f"Version {_version()}\n")
        _show_update_notice()


def _show_update_notice() -> None:
    if not sys.stdout.isatty():
        return
    try:
        context = click.get_current_context(silent=True)
        if context is not None and context.find_root().invoked_subcommand == "update":
            return
        status = updater.update_notice()
    except (OSError, updater.UpdateError, ValueError, TypeError):
        return
    if not status or not status.get("revisions_differ"):
        return
    for line in _update_notice_lines(status):
        click.echo(line)


def _update_notice_lines(status: dict) -> list[str]:
    branch = status.get("branch", status.get("current_branch", "current branch"))
    current = str(status.get("current_commit", ""))[:12]
    remote = str(status.get("remote_commit", ""))[:12]
    lines = [
        f"↻ Update available on {branch}: {current} → {remote}.",
        f"Review it with: wintweaks update --branch {branch} --dry-run",
    ]
    if not status.get("worktree_clean", True):
        lines.append("The local checkout has changes; resolve them before updating.")
    return lines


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


def _character_width(char: str) -> int:
    if unicodedata.combining(char) or unicodedata.category(char) in ("Cf", "Cc"):
        return 0
    return 2 if unicodedata.east_asian_width(char) in ("F", "W") else 1


def _width(text: str) -> int:
    return sum(_character_width(char) for char in text)


def _wrap_cell(text: str, width: int) -> list[str]:
    lines = []
    for source in text.split("\n"):
        line, size = "", 0
        for char in source:
            char_width = _character_width(char)
            if line and size + char_width > width:
                lines.append(line)
                line, size = "", 0
            line += char
            size += char_width
        lines.append(line)
    return lines


def _table(items: list[dict], indent: str) -> None:
    columns = [("id", "Tweak")] if any("id" in item for item in items) else [("name", "App")]
    for key, label in (("status", "Status"), ("classification", "Category"),
                       ("selected_for_apply", "Selected"), ("selected_for_removal", "Selected"),
                       ("protected_by", "Protected")):
        if any(key in item for item in items):
            columns.append((key, label))
    if any(item.get("error") or item.get("manifest_error") for item in items):
        columns.append(("error", "Error"))

    def cell(item: dict, key: str) -> str:
        value = item.get(key)
        if key == "error":
            value = value or item.get("manifest_error")
        if key == "protected_by" and not value:
            return "no"
        if isinstance(value, bool):
            return "yes" if value else "no"
        if isinstance(value, list):
            return ", ".join(str(entry) for entry in value) or "no"
        return _text(value) if value is not None else "-"

    rows = [[cell(item, key) for key, _ in columns] for item in items]
    _render_table([label for _, label in columns], rows, indent)


def _render_table(headers: list[str], rows: list[list[str]], indent: str, *, separate_rows: bool = False) -> None:
    rows = [["".join(f"\\x{ord(char):02x}" if unicodedata.category(char) == "Cc" and char != "\n" else char
                     for char in cell) for cell in row] for row in rows]
    terminal_width = shutil.get_terminal_size((100, 24)).columns
    widths = [min(terminal_width, max(_width(line) for value in [header, *(row[index] for row in rows)]
                                       for line in value.split("\n")))
              for index, header in enumerate(headers)]
    minimums = [_width(header) for header in headers]
    available = terminal_width - len(indent) - 3 * len(headers) - 1
    if available < sum(minimums):
        minimums = [min(width, 2) for width in minimums]
    widths = [max(width, minimum) for width, minimum in zip(widths, minimums)]
    available = max(sum(minimums), available)
    while sum(widths) > available:
        index = max(range(len(widths)), key=lambda index: widths[index] - minimums[index])
        widths[index] -= 1

    def border(left: str, middle: str, right: str) -> str:
        return indent + left + middle.join("─" * (width + 2) for width in widths) + right

    def print_row(row: list[str]) -> None:
        wrapped = [_wrap_cell(value, width) for value, width in zip(row, widths)]
        for index in range(max(len(lines) for lines in wrapped)):
            cells = [lines[index] if index < len(lines) else "" for lines in wrapped]
            click.echo(indent + "│ " + " │ ".join(
                value + " " * (width - _width(value)) for value, width in zip(cells, widths)
            ) + " │")

    click.echo(border("┌", "┬", "┐"))
    print_row(headers)
    click.echo(border("├", "┼", "┤"))
    for index, row in enumerate(rows):
        if index and separate_rows:
            click.echo(border("├", "┼", "┤"))
        print_row(row)
    click.echo(border("└", "┴", "┘"))


def _registry_table(items: list[dict], indent: str) -> None:
    rows = []
    inspection = "selected_for_apply" in items[0]
    has_values = inspection or any("exists" in value for item in items for value in item["values"])
    for item in items:
        key = f"{item['id']}\n{item['hive']}\\{item['subkey']}"
        for detail in item["values"]:
            status = detail["status"]
            if "error" in detail:
                status += f": {detail['error']}"
            row = [key, detail["name"] or "(Default)"]
            if has_values:
                current, configured = (_registry_value_text(detail) if "exists" in detail
                                       else ("(unavailable)", "(unavailable)"))
                row.extend([current, configured])
            row.append(status)
            if inspection:
                row.extend(["yes" if item["selected_for_apply"] else "no",
                            ", ".join(item["protected_by"]) or "no"])
            rows.append(row)
    headers = ["Tweak / key", "Value"]
    if has_values:
        headers.extend(["Current", "Configured"])
    headers.append("Status")
    if inspection:
        headers.extend(["Selected", "Protected"])
    _render_table(headers, rows, indent, separate_rows=True)


_APPX_DETAIL_FIELDS = ("family", "package_full_name", "publisher", "publisher_id", "version",
                       "architecture", "install_location", "package_status", "is_framework",
                       "is_resource_package", "is_bundle", "is_development_mode", "is_partially_staged",
                       "manifest_display_name", "manifest_description", "manifest_logo",
                       "applications", "dependencies", "manifest_error")


def _appx_table(packages: list[dict], results: list[dict], indent: str) -> None:
    results_by_name = {item["name"].casefold(): item for item in results}
    installed = {item["name"].casefold() for item in packages}
    rows = []
    for package in packages:
        result = results_by_name.get(package["name"].casefold())
        status = result["status"] if result else "-"
        if result and "error" in result:
            status += f": {result['error']}"
        details = []
        for field in ("description", *_APPX_DETAIL_FIELDS):
            if field in package and (field != "manifest_error" or package[field]):
                text = _text(package[field]) if package[field] is not None else "(not reported)"
                details.append(f"{field}: {text}")
        rows.append([package["name"], package["classification"],
                     "yes" if package["selected_for_removal"] else "no",
                     package["protected_by"] or "no", status, "\n".join(details)])
    for result in results:
        if result["name"].casefold() not in installed:
            status = result["status"]
            if "error" in result:
                status += f": {result['error']}"
            rows.append([result["name"], "-", "yes", "-", status, "(not installed)"])
    _render_table(["App", "Category", "Selected", "Protected", "Status", "Details"],
                  rows, indent, separate_rows=True)


def _show_item_details(item: dict, key: str, indent: str) -> None:
    if "hive" in item and "subkey" in item:
        click.echo(f"{indent}    {item['hive']}\\{item['subkey']}")
    if key == "packages":
        for field in _APPX_DETAIL_FIELDS:
            if field in item and (field != "manifest_error" or item[field]):
                text = _text(item[field]) if item[field] is not None else "(not reported)"
                click.echo(f"{indent}    {field}: {text}")
    for detail in item.get("values", []):
        name = detail["name"] or "(Default)"
        if "exists" in detail:
            current, configured = _registry_value_text(detail)
            click.echo(f"{indent}      {name}: {current} -> {configured} [{detail['status']}]")
        else:
            error = f": {detail['error']}" if "error" in detail else ""
            click.echo(f"{indent}      {name}: {detail['status']}{error}")


def _show(data: dict, output_format: str, indent: str = "", *, tables: bool = False, details: bool = False) -> None:
    if output_format == "json":
        click.echo(json.dumps(data, ensure_ascii=False, indent=2))
        return
    if output_format == "yaml":
        click.echo(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), nl=False)
        return
    for key, value in data.items():
        if key == "skipped_disabled" and not value:
            continue
        if key == "skipped_disabled":
            click.echo(f"{indent}Disabled registry tweaks skipped: {', '.join(value)}")
            continue
        if isinstance(value, dict):
            click.echo(f"{indent}{key}:")
            if key == "appx" and tables and details and "packages" in value:
                _show({name: data for name, data in value.items() if name not in ("results", "packages")},
                      "text", indent + "  ")
                if value["packages"] or value["results"]:
                    click.echo(f"{indent}  packages:")
                    _appx_table(value["packages"], value["results"], indent + "    ")
                else:
                    click.echo(f"{indent}  packages: (none)")
            else:
                _show(value, "text", indent + "  ", tables=tables, details=details)
        elif key == "backup_path" and value is None:
            click.echo(f"{indent}{key}: (none; no registry backup was created)")
        elif not isinstance(value, list):
            click.echo(f"{indent}{key}: {_text(value)}")
        elif not value:
            click.echo(f"{indent}{key}: (none)")
        elif all(isinstance(item, dict) for item in value):
            if tables and key in ("results", "packages"):
                click.echo(f"{indent}{key}:")
                if details and key == "results" and all("hive" in item and "subkey" in item for item in value):
                    _registry_table(value, indent + "  ")
                else:
                    _table(value, indent + "  ")
                continue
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
                _show_item_details(item, key, indent)
        else:
            click.echo(f"{indent}{key}:")
            for item in value:
                click.echo(f"{indent}  {_text(item)}")


def _finish(data: dict, output_format: str, *, tables: bool = False, details: bool = False) -> None:
    _show(data, output_format, tables=tables, details=details)
    if operation_has_failures(data):
        raise click.exceptions.Exit(1)


def _require_admin() -> None:
    try:
        require_admin()
    except OSError as exc:
        raise click.ClickException(str(exc)) from exc


def _confirm(yes: bool, output_format: str, message: str, flag: str = "--yes") -> None:
    if not yes and output_format != "text":
        raise click.UsageError(f"--output {output_format} requires {flag} for this operation")
    if not yes:
        click.confirm(message, abort=True)


def _setup_interactive(service: TweaksService) -> dict:
    previous = _call(service.preferences)
    click.echo("These answers help protect features you use and determine which registry, service")
    click.echo("and AppX changes are selected. They do not guarantee a change is safe.")
    click.echo("Enabled registry tweaks not protected by your answers will be selected by default.")
    click.echo("Defaults can change security settings or disable Windows features.")
    click.echo("They may affect camera access, Microsoft account sign-in and Defender cloud features.")
    click.echo("Setup makes no system changes; review the preview before applying.")
    if previous is not None:
        click.echo("Saving replaces your previous registry selections with the current defaults.")
    click.echo("You can review or modify your choices later with 'wintweaks setup'.\n")
    preferences = {}
    for key, question in PREFERENCE_QUESTIONS.items():
        default = previous["preferences"][key] if previous else PREFERENCES[key]
        if key == "use_windows_update":
            click.echo("\nYes selects this tool's Windows Update registry tweaks unless otherwise protected;")
            click.echo("No keeps them protected. Other protections may still apply.")
            click.echo("No changes are applied during setup; other policies may affect updates.")
        answer = click.confirm(question, default=preference_to_answer(key, default))
        preferences[key] = preference_from_answer(key, answer)

    old_apps = previous["selected_appx_names"] if previous else []
    if old_apps:
        click.echo("Previously selected apps remain selected unless you clear or review them.")
        if click.confirm("Clear previously selected apps?", default=False):
            old_apps = []
    selected_tweaks = [tweak["id"] for tweak in _call(lambda: service.list_tweaks(preferences))["tweaks"]
                       if not tweak["protected_by"] and tweak["default_selected"]]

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

    choices = {**(previous or {}), **_call(lambda: service.profile(preferences, selected_tweaks, selected_apps))}
    click.echo("\nReview your choices:")
    for key, question in PREFERENCE_QUESTIONS.items():
        answer = preference_to_answer(key, preferences[key])
        click.echo(f"  {question} {'Yes' if answer else 'No'}")
    click.echo(f"  Registry defaults selected: {len(selected_tweaks)}")
    click.echo("  Run 'wintweaks query' after saving to review the selected registry changes.")
    _show({"Apps selected for removal": selected_apps}, "text")
    if not selected_tweaks and not selected_apps:
        click.echo("No changes are selected.")
    click.confirm("Save these choices? No changes will be made yet.", default=False, abort=True)
    _call(lambda: service.save_preferences(choices))
    click.echo("Preferences saved. No registry settings or apps were changed.")
    if not selected_tweaks and not selected_apps:
        click.echo("Run 'wintweaks setup' again to change preferences or select apps.")
    return choices


def _output_option(function: Callable) -> Callable:
    return click.option("--output", "output_format", type=click.Choice(("text", "json", "yaml")),
                        default="text", show_default=True, help="Output format.")(function)


def _config_options(function: Callable) -> Callable:
    function = _output_option(function)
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
        _banner("text")
        click.echo(ctx.get_help())
    elif ctx.invoked_subcommand not in ("setup", "update", "maintenance", "audit") and _call(
        lambda: TweaksService().preferences()
    ) is None:
        raise click.ClickException("First-run setup is required; run 'wintweaks setup'")


@main.command()
@click.option("--config", type=click.Path(path_type=Path, dir_okay=False), help="Use a custom tweak YAML file.")
@click.option("--from", "input_path", type=click.Path(path_type=Path, dir_okay=False),
              help="Save explicit choices from a JSON file instead of prompting.")
@_output_option
def setup(config: Path | None, input_path: Path | None, output_format: str) -> None:
    """Choose what you use and explicitly select any changes."""
    _banner(output_format)
    service = TweaksService(config)
    if input_path is None:
        if output_format != "text":
            raise click.UsageError(f"--output {output_format} requires --from")
        _setup_interactive(service)
    else:
        def save() -> dict:
            choices = json.loads(input_path.read_text(encoding="utf-8"))
            return service.save_preferences(choices)
        _show(_call(save), output_format)


@main.command("update")
@click.option("--branch", type=click.Choice(("main", "dev")), default="main", show_default=True,
              help="Official branch to check and update.")
@click.option("--dry-run", is_flag=True, help="Check the remote revision without making changes.")
@click.option("--yes", is_flag=True, help="Confirm without prompting.")
@click.option("--verbose", is_flag=True, help="Include installer diagnostic output.")
@_output_option
def update_command(branch: str, dry_run: bool, yes: bool, verbose: bool, output_format: str) -> None:
    """Update an editable Git installation from its current branch."""
    _banner(output_format)
    if output_format == "text":
        click.echo(f"Checking {branch} for updates...")
    status = _call(lambda: updater.check_update(branch))
    if dry_run:
        if output_format == "text":
            click.echo(f"Current: {status['current_commit'][:12]}  Remote: {status['remote_commit'][:12]}")
            click.echo("Revisions differ." if status["revisions_differ"] else "Already up to date.")
            if status["current_branch"] != branch:
                click.echo(f"Checkout is on {status['current_branch']}, not {branch}; updating will be refused.")
            if not status["worktree_clean"]:
                click.echo("Checkout has local changes or untracked files; updating will be refused.")
        else:
            _show({**status, "dry_run": True}, output_format)
        return
    _call(lambda: updater.validate_update(status))
    if not status["revisions_differ"]:
        if output_format == "text":
            click.echo("Already up to date.")
        else:
            _show({**status, "updated": False}, output_format)
        return
    invocation = ntpath.normpath(sys.argv[0])
    launcher = ntpath.basename(invocation).casefold()
    if launcher == "__main__.py":
        launcher = ntpath.basename(ntpath.dirname(invocation)).casefold()
    if sys.platform == "win32" and launcher in (
        "wintweaks", "wintweaks.exe", "wintweaks-script.py", "wintweaks-script.pyw"
    ):
        raise click.ClickException(
            "Windows cannot refresh the running wintweaks launcher. No changes were made. "
            f"Run: python -m windows_tweaks.cli update --branch {branch}"
        )
    if output_format == "text":
        click.echo(f"Current: {status['current_commit'][:12]}  Remote: {status['remote_commit'][:12]}")
        click.echo("Only a fast-forward is allowed; the editable installation will be refreshed.")
    _confirm(yes, output_format, "Update this installation?")
    if output_format == "text":
        click.echo("Updating checkout and refreshing the installation...")
    try:
        result = updater.update(branch, expected=status, include_diagnostics=verbose)
    except updater.UpdateError as exc:
        if verbose and exc.details:
            click.echo(f"Installer diagnostics:\n{exc.details}", err=True)
        raise click.ClickException(str(exc)) from exc
    except (OSError, ValueError, TypeError) as exc:
        raise click.ClickException(str(exc)) from exc
    if output_format == "text":
        click.echo("Update complete." if result["updated"] else "Already up to date.")
        if result.get("warnings"):
            click.echo(f"Warnings:\n{result['warnings']}", err=True)
        if verbose and result.get("installer_output"):
            _show({"installer_output": result["installer_output"]}, "text")
    else:
        _show(result, output_format)


@main.command()
@_config_options
@click.option("--reg", "all_registry", is_flag=True, help="Inspect all enabled registry tweaks.")
@click.option("--appx", "all_appx", is_flag=True, help="Inspect all installed AppX packages.")
@click.option("--details", is_flag=True, help="Show registry values and full AppX metadata, including manifests.")
def query(config: Path | None, profile: Path | None, output_format: str, all_registry: bool,
          all_appx: bool, details: bool) -> None:
    """Preview selected changes, or inspect registry tweaks and installed apps."""
    machine_readable = output_format != "text"
    _banner(output_format)
    inspection_option = "--reg" if all_registry else "--appx" if all_appx else None
    if profile is not None and inspection_option is not None:
        raise click.UsageError(f"{inspection_option} cannot be combined with --profile")
    service = TweaksService(config)
    if all_registry and not machine_readable:
        click.echo("Read-only inspection: differs means the value or type is different, or not set.")
        click.echo("It does not mean a change is selected. Protected and unselected tweaks will not be applied.")
    if (all_registry or all_appx) and not details and not machine_readable:
        click.echo("Use --details to show full information.")
        if all_appx:
            click.echo("AppX manifests were not checked.")
    data = _call(lambda: service.query(_selection(profile), all_registry=all_registry, all_appx=all_appx,
                                       include_appx_manifest=details or machine_readable))
    _finish(data, output_format, tables=all_registry or all_appx, details=details)


@main.command()
@_config_options
@click.option("--dry-run", is_flag=True, help="Query without writing or creating a backup.")
@click.option("--execute", "--yes", "--y", "yes", is_flag=True, help="Confirm without prompting.")
@click.option("--tweak", "tweak_ids", multiple=True, help="Apply only this tweak ID; repeat for more.")
@click.option("--app", "app_names", multiple=True, help="Remove only this exact AppX name; repeat for more.")
def apply(config: Path | None, profile: Path | None, output_format: str, dry_run: bool, yes: bool,
          tweak_ids: tuple[str, ...], app_names: tuple[str, ...]) -> None:
    """Apply selected registry and AppX changes."""
    _banner(output_format)
    if not dry_run:
        _require_admin()
    service = TweaksService(config)
    if profile is not None and (tweak_ids or app_names):
        raise click.UsageError("--profile cannot be combined with --tweak or --app")
    scoped = bool(tweak_ids or app_names)
    selected = list(tweak_ids) if scoped else _call(lambda: _selection(profile))
    apps = list(app_names) if scoped else None
    preview = _call(lambda: service.query(selected, appx_names=apps))
    if dry_run:
        _finish({**preview, "dry_run": True}, output_format, tables=True, details=True)
        return
    if operation_has_failures(preview):
        _finish(preview, output_format, tables=True, details=True)
        return
    if not any(section["results"] for section in preview.values()):
        if output_format != "text":
            _finish({**preview, "dry_run": False}, output_format)
        else:
            disabled = preview["registry"]["skipped_disabled"]
            if disabled:
                click.echo(f"No applicable changes. Disabled registry tweaks: {', '.join(disabled)}.")
            else:
                click.echo("No changes are selected. Run 'wintweaks setup' to select changes.")
                click.echo("To inspect configured registry values without selecting them, run 'wintweaks query --reg'.")
            click.echo("No changes were made.")
        return
    if output_format == "text":
        click.echo("Proposed changes (nothing has been changed yet):")
        _show(preview, "text", tables=True, details=True)
        click.echo("Selected registry values are backed up before writes. AppX apps and data are not backed up.")
    message = "Apply these changes?"
    if any(item["status"] == "pending" for item in preview["appx"]["results"]):
        message = "Apply these changes? AppX removal affects all users and is not backed up"
    _confirm(yes, output_format, message, "--execute (or --yes/--y)")
    result = _call(lambda: service.apply(selected, expected=preview, appx_names=apps))
    _finish(result, output_format, tables=True, details=True)


@main.command("profile")
@click.option("--file", "output_path", type=click.Path(path_type=Path, dir_okay=False),
              help="Write profile JSON to a file.")
@_output_option
def make_profile(output_path: Path | None, output_format: str) -> None:
    """Show or export your saved choices."""
    _banner(output_format)
    service = TweaksService()
    data = _call(service._require_preferences)
    if output_path is not None:
        def write() -> dict:
            output_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            return {"output_path": str(output_path), **data}
        data = _call(write)
    _show(data, output_format)


@main.group()
def backups() -> None:
    """List and restore registry backups."""


@backups.command("list")
@_output_option
def list_backups(output_format: str) -> None:
    _banner(output_format)
    _show(_call(lambda: TweaksService().list_backups()), output_format)


@backups.command("restore")
@click.argument("path", type=click.Path(path_type=Path, file_okay=False))
@click.option("--yes", is_flag=True, help="Confirm without prompting.")
@_output_option
def restore(path: Path, yes: bool, output_format: str) -> None:
    _banner(output_format)
    _require_admin()
    _confirm(yes, output_format, "Restore the registry values in this backup?")
    _show(_call(lambda: TweaksService().restore(path)), output_format)


@backups.command("export")
@click.argument("path", type=click.Path(path_type=Path, file_okay=False))
@click.argument("output_path", type=click.Path(path_type=Path, dir_okay=False))
@_output_option
def export_backup(path: Path, output_path: Path, output_format: str) -> None:
    """Export a complete registry backup as a portable ZIP archive."""
    _banner(output_format)
    _show(_call(lambda: TweaksService().export_backup(path, output_path)), output_format)


@backups.command("import")
@click.argument("archive_path", type=click.Path(path_type=Path, dir_okay=False))
@_output_option
def import_backup(archive_path: Path, output_format: str) -> None:
    """Validate and import a registry backup archive without restoring it."""
    _banner(output_format)
    _show(_call(lambda: TweaksService().import_backup(archive_path)), output_format)


@main.group()
def appx() -> None:
    """Inspect installed AppX packages."""


@appx.command("list")
@click.option("--category", type=click.Choice(("all", "recommended", "candidate", "selected", "protected", "other")),
              default="all", show_default=True)
@_output_option
def list_appx(category: str, output_format: str) -> None:
    _banner(output_format)
    _show(_call(lambda: TweaksService().list_appx(category)), output_format)


@main.group()
def maintenance() -> None:
    """Inventory and maintain startup items and safe Windows caches."""


@maintenance.group("startup")
def maintenance_startup() -> None:
    """Inspect and control supported startup items."""


@maintenance.group("services")
def maintenance_services() -> None:
    """Inspect installed Windows services without bulk changes."""


@maintenance_services.command("list")
@_output_option
def list_services(output_format: str) -> None:
    """List local service identity, state, startup mode, and dependencies."""
    _banner(output_format)
    _show(_call(lambda: TweaksService().list_services()), output_format)


@maintenance_startup.command("list")
@_output_option
def list_startup(output_format: str) -> None:
    """List startup registry entries, scheduled tasks, and Startup shortcuts."""
    _banner(output_format)
    _show(_call(lambda: TweaksService().list_startup()), output_format)


@maintenance_startup.command("set")
@click.argument("action", type=click.Choice(("enable", "disable")))
@click.argument("item_id")
@_output_option
def set_startup(action: str, item_id: str, output_format: str) -> None:
    """Enable or disable one supported startup item."""
    _banner(output_format)
    _require_admin()
    _show(
        _call(lambda: TweaksService().set_startup(item_id, action == "enable")),
        output_format,
    )


@maintenance.group("cleanup")
def maintenance_cleanup() -> None:
    """Inspect and remove Windows-owned temporary data."""


@maintenance_cleanup.command("list")
@click.option("--older-than", "days", type=click.IntRange(min=0), default=7, show_default=True,
              help="Only include temporary files at least this many days old.")
@_output_option
def list_cleanup(days: int, output_format: str) -> None:
    """List safe cleanup categories and approximate sizes."""
    _banner(output_format)
    _show(_call(lambda: TweaksService().list_cleanup(days)), output_format)


@maintenance_cleanup.command("run")
@click.argument("category_ids", nargs=-1, required=True)
@click.option("--older-than", "days", type=click.IntRange(min=0), default=7, show_default=True,
              help="Only remove temporary files at least this many days old.")
@click.option("--yes", is_flag=True, help="Confirm without prompting.")
@_output_option
def run_cleanup(category_ids: tuple[str, ...], days: int, yes: bool, output_format: str) -> None:
    """Clean one or more categories after an explicit review."""
    _banner(output_format)
    _require_admin()
    service = TweaksService()
    preview = _call(lambda: service.list_cleanup(days))
    selected = set(category_ids)
    items = [item for item in preview["items"] if item["id"] in selected]
    if len(items) != len(selected):
        unknown = sorted(selected - {item["id"] for item in items})
        raise click.UsageError(f"Unknown cleanup categories: {', '.join(unknown)}")
    unavailable = [item["id"] for item in items if not item["supported"]]
    if unavailable:
        raise click.ClickException(f"Cleanup is unavailable: {', '.join(unavailable)}")
    if output_format == "text":
        click.echo("Selected cleanup categories (nothing has been removed yet):")
        _show({"items": items}, "text")
        click.echo("Recent temporary files are excluded. Locked files will be skipped.")
    _confirm(yes, output_format, "Clean these Windows-owned categories?")
    _show(_call(lambda: service.clean(list(category_ids), days)), output_format)


@main.group()
def decisions() -> None:
    """Save selections and personal classifications without changing Windows."""


@decisions.command("registry")
@click.argument("action", type=click.Choice(("select", "deselect")))
@click.argument("tweak_ids", nargs=-1, required=True)
@click.option("--config", type=click.Path(path_type=Path, dir_okay=False), help="Use a custom tweak YAML file.")
@_output_option
def decide_registry(action: str, tweak_ids: tuple[str, ...], config: Path | None, output_format: str) -> None:
    """Select or deselect one or more registry tweaks."""
    _banner(output_format)
    _show(_call(lambda: TweaksService(config).select_registry(list(tweak_ids), action == "select")), output_format)


@decisions.command("value")
@click.argument("tweak_id")
@click.argument("name")
@click.option("--value", "value_json", help="New value as JSON, e.g. 1 or '\"text\"'.")
@click.option("--reset", is_flag=True, help="Discard the override and use the configured value.")
@click.option("--config", type=click.Path(path_type=Path, dir_okay=False), help="Use a custom tweak YAML file.")
@_output_option
def decide_value(tweak_id: str, name: str, value_json: str | None, reset: bool,
                 config: Path | None, output_format: str) -> None:
    """Set or reset one registry value override, without applying it."""
    if (value_json is None) == (not reset):
        raise click.UsageError("Provide either --value or --reset")
    _banner(output_format)
    value = _call(lambda: json.loads(value_json)) if value_json is not None else None
    _show(_call(lambda: TweaksService(config).set_registry_value(tweak_id, name, value, reset=reset)), output_format)


@decisions.command("appx")
@click.argument("action", type=click.Choice(("select", "deselect", "protect", "unprotect",
                                             "recommend", "unrecommend")))
@click.argument("names", nargs=-1, required=True)
@_output_option
def decide_appx(action: str, names: tuple[str, ...], output_format: str) -> None:
    """Change decisions for one or more exact AppX package names."""
    _banner(output_format)
    _show(_call(lambda: TweaksService().decide_appx(list(names), action)), output_format)


@main.group()
def audit() -> None:
    """Review the local record of executed Windows Tweaks operations."""


@audit.command("list")
@click.option("--limit", type=click.IntRange(min=1, max=5000), default=250, show_default=True)
@_output_option
def list_audit(limit: int, output_format: str) -> None:
    """List newest audit entries first."""
    _banner(output_format)
    _show(_call(lambda: TweaksService().list_audit(limit)), output_format)


@audit.command("apps")
@click.option("--limit", type=click.IntRange(min=1, max=5000), default=100, show_default=True)
@_output_option
def list_app_removals(limit: int, output_format: str) -> None:
    """List successfully removed AppX packages with execution scope."""
    _banner(output_format)
    _show(_call(lambda: TweaksService().list_app_removals(limit)), output_format)


if __name__ == "__main__":
    main()
