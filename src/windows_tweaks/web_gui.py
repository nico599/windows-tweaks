"""Lit desktop interface hosted by a native pywebview window."""

from __future__ import annotations

import json
import hashlib
import os
import shutil
import subprocess
import sys
import webbrowser
from importlib.resources import as_file, files
from pathlib import Path
from typing import Any

from . import update as updater
from .service import PREFERENCES, TweaksService
from .version import current_version
from .windows import relaunch_gui_as_admin, require_admin

_ACTIVE_WINDOW: Any = None


def _launch_assets(index_path: Path, state_dir: Path) -> Path:
    source_dir = index_path.parent
    app_path = source_dir / "app.js"
    digest = hashlib.sha256(app_path.read_bytes()).hexdigest()[:16]
    runtime_dir = state_dir / "web-runtime" / digest
    runtime_dir.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(app_path, runtime_dir / "app.js")
    shutil.copyfile(index_path, runtime_dir / "index.html")
    brand = source_dir / "brand-icon.png"
    if brand.is_file():
        shutil.copyfile(brand, runtime_dir / "brand-icon.png")
    return runtime_dir / "index.html"


class WebApi:
    def __init__(self, service: TweaksService | None = None) -> None:
        self.service = service if service is not None else TweaksService()

    def load_page(self, page: str) -> dict:
        if page == "Overview":
            choices = self.service.preferences()
            backups = self.service.list_backups()
            selected_tweaks = choices.get("selected_tweak_ids", []) if choices else []
            selected_apps = choices.get("selected_appx_names", []) if choices else []
            return {
                "setup_saved": choices is not None,
                "selected_tweaks": len(selected_tweaks),
                "selected_apps": len(selected_apps),
                "backups": sum(bool(item["complete"]) for item in backups["backups"]),
            }
        if page == "Setup":
            choices = self.service.preferences()
            preferences = choices["preferences"] if choices else dict(PREFERENCES)
            tweaks = self.service.list_tweaks(preferences)
            apps = self.service.list_appx(preferences=preferences)
            selected_tweaks = choices.get("selected_tweak_ids") if choices else None
            selected_apps = choices.get("selected_appx_names") if choices else None
            return {
                "preferences": preferences,
                "tweaks": tweaks["tweaks"],
                "apps": apps["packages"],
                "setup_saved": choices is not None,
                "device_profile": self.service.list_device_profile(),
                "selected_tweaks": selected_tweaks or [
                    item["id"]
                    for item in tweaks["tweaks"]
                    if item.get("default_selected", True) and not item["protected_by"]
                ],
                "selected_apps": selected_apps or [],
            }
        if page == "Registry":
            return self.service.query(all_registry=True)["registry"]
        if page == "Apps":
            return self.service.query(
                all_appx=True,
                include_appx_manifest=False,
            )["appx"]
        if page == "Services":
            return self.service.list_services()
        if page == "Visual effects":
            return self.service.list_visual_effects()
        if page == "Power & sleep":
            return self.service.list_power_settings()
        if page == "Startup":
            return self.service.list_startup()
        if page == "Cleanup":
            return self.service.list_cleanup()
        if page == "Registry backups":
            return self.service.list_backups()
        if page == "Audit log":
            return self.service.list_audit()
        if page == "About":
            return {
                "version": "2",
                "frontend": "Lit",
                "window": "pywebview",
            }
        raise ValueError(f"Unknown page: {page}")

    def refresh_page(self, page: str) -> dict:
        if page == "Registry":
            self.service.invalidate_registry_cache()
            return self.service.query(
                all_registry=True,
                refresh_registry=True,
            )["registry"]
        if page == "Services":
            path = self.service.state_dir / "services-inventory.json"
            path.unlink(missing_ok=True)
            return self.service.list_services(refresh=True)
        if page == "Apps":
            return self.service.query(
                all_appx=True,
                include_appx_manifest=True,
                refresh_appx=True,
            )["appx"]
        if page == "Startup":
            self.service.invalidate_inventory_cache("startup-inventory.json")
            return self.service.list_startup()
        if page == "Cleanup":
            self.service.invalidate_inventory_cache(
                "cleanup-inventory-7.json",
                "appdata-inventory-30.json",
            )
            return self.service.list_cleanup()
        if page == "Power & sleep":
            self.service.invalidate_inventory_cache("power-inventory.json")
            return self.service.list_power_settings()
        return self.load_page(page)

    def app_version(self) -> str:
        return current_version()

    def update_notice(self) -> dict | None:
        return updater.update_notice()

    def setup_preview(self, preferences: dict[str, bool]) -> dict:
        tweaks = self.service.list_tweaks(preferences)["tweaks"]
        selected_tweaks = [
            item["id"]
            for item in tweaks
            if item.get("default_selected", True) and not item["protected_by"]
        ]
        return {
            "selected_tweaks": selected_tweaks,
            "registry_defaults": len(selected_tweaks),
        }

    def check_update(self) -> dict | None:
        return updater.check_current_update(timeout=10)

    def update_result(self) -> dict | None:
        path = self.service.state_dir / "update-helper-result.json"
        try:
            result = json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return None
        except (OSError, json.JSONDecodeError, TypeError) as exc:
            raise ValueError(f"Invalid update helper result in {path}: {exc}") from exc
        path.unlink(missing_ok=True)
        return result

    def analyze_app_data(self) -> dict:
        return self.service.analyze_app_data()

    def _choose_file(
        self,
        *,
        save: bool = False,
        filename: str = "",
    ) -> Path:
        if _ACTIVE_WINDOW is None:
            raise OSError("File dialog is unavailable")
        import webview

        selected = _ACTIVE_WINDOW.create_file_dialog(
            webview.SAVE_DIALOG if save else webview.OPEN_DIALOG,
            allow_multiple=False,
            file_types=("Zip archive (*.zip)", "All files (*.*)"),
            save_filename=filename,
        )
        if not selected:
            raise ValueError("No file was selected")
        path = Path(selected[0] if isinstance(selected, tuple) else selected)
        return path

    def restore_backup(self, backup_path: str) -> dict:
        return self.service.restore(Path(backup_path))

    def export_backup(self, backup_path: str) -> dict:
        output = self._choose_file(save=True, filename="registry-backup.zip")
        return self.service.export_backup(Path(backup_path), output)

    def import_backup(self) -> dict:
        archive = self._choose_file()
        return self.service.import_backup(archive)

    def app_details(self, names: list[str]) -> dict:
        return self.service.list_appx_details(names)

    def app_live(self, name: str) -> dict:
        return self.service.inspect_appx_live(name)

    def app_live_histories(self, names: list[str], days: int = 7) -> dict:
        return self.service.list_app_live_history(names, days)

    def app_firewall(self, name: str) -> dict:
        return self.service.list_app_firewall(name)

    def service_live(self, name: str) -> dict:
        return self.service.inspect_service_live(name)

    def set_app_firewall(self, name: str, blocked: bool) -> dict:
        return self.service.set_app_firewall(name, blocked)

    def open_repository(self, stargazers: bool = False) -> bool:
        path = "/stargazers" if stargazers else ""
        return webbrowser.open(f"https://github.com/nico599/windows-tweaks{path}")

    def perform(self, action: str, payload: dict[str, Any] | None = None) -> dict:
        data = payload or {}
        if action == "backup_restore":
            path = data.get("path")
            if not isinstance(path, str):
                raise ValueError("Invalid registry backup")
            return self.restore_backup(path)
        if action == "backup_export":
            path = data.get("path")
            if not isinstance(path, str):
                raise ValueError("Invalid registry backup")
            return self.export_backup(path)
        if action == "backup_import":
            return self.import_backup()
        if action == "app_firewall":
            name = data.get("name")
            blocked = data.get("blocked")
            if not isinstance(name, str) or not isinstance(blocked, bool):
                raise ValueError("Invalid application firewall change")
            result = self.set_app_firewall(name, blocked)
            return {
                **result,
                "message": f"{'Blocked' if blocked else 'Allowed'} outbound network access for {name}.",
            }
        if action == "update":
            expected = data.get("expected")
            if not isinstance(expected, dict) or not isinstance(expected.get("branch"), str):
                raise ValueError("Invalid update preview")
            status = updater.check_update(expected["branch"])
            if status.get("relationship") == "ahead":
                return {
                    "scheduled": False,
                    "message": (
                        f"Local branch is ahead by {status.get('ahead_by', 0)} commit(s); "
                        "no remote update is needed."
                    ),
                    "restart_required": False,
                    "update_not_needed": True,
                }
            updater.validate_update(status)
            if not status["revisions_differ"]:
                return {
                    "scheduled": False,
                    "message": "Windows Tweaks is already up to date.",
                    "restart_required": False,
                    "update_not_needed": True,
                }
            if status != expected:
                raise updater.UpdateError(
                    "Checkout or remote branch changed; review the update and try again."
                )
            self.service.state_dir.mkdir(parents=True, exist_ok=True)
            request = self.service.state_dir / "pending-update.json"
            request.write_text(
                json.dumps(
                    {"branch": expected["branch"], "expected": expected},
                    indent=2,
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            result_path = self.service.state_dir / "update-helper-result.json"
            log_path = self.service.state_dir / "update-helper.log"
            flags = 0
            if os.name == "nt":
                flags = (
                    subprocess.CREATE_NEW_PROCESS_GROUP
                    | subprocess.DETACHED_PROCESS
                )
            with log_path.open("ab") as log:
                subprocess.Popen(
                    [
                        sys.executable,
                        "-m",
                        "windows_tweaks.update_helper",
                        "--request",
                        str(request),
                        "--result",
                        str(result_path),
                        "--parent-pid",
                        str(os.getpid()),
                    ],
                    stdin=subprocess.DEVNULL,
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    cwd=os.getcwd(),
                    close_fds=True,
                    creationflags=flags,
                )
            return {
                "scheduled": True,
                "message": "Update scheduled. Windows Tweaks is closing now.",
                "restart_required": True,
            }
        if action == "save_setup":
            preferences = data.get("preferences")
            selected_apps = data.get("selected_apps")
            if not isinstance(preferences, dict) or not isinstance(selected_apps, list):
                raise ValueError("Setup choices must be valid")
            selected_tweaks = self.setup_preview(preferences)["selected_tweaks"]
            profile = self.service.profile(
                preferences=preferences,
                selected_tweak_ids=selected_tweaks,
                selected_appx_names=selected_apps,
            )
            self.service.save_preferences(profile)
            return {"message": "Preferences saved. No system changes were made."}
        if action == "cleanup":
            ids = data.get("ids")
            if not isinstance(ids, list) or not ids:
                raise ValueError("Select one or more cleanup categories")
            self.service.apply_maintenance(
                [{"kind": "cleanup", "id": item_id} for item_id in ids]
            )
            return {"message": f"Completed {len(ids)} cleanup action(s)."}
        if action == "startup":
            item_id = data.get("id")
            enabled = data.get("enabled")
            if not isinstance(item_id, str) or not isinstance(enabled, bool):
                raise ValueError("Invalid startup action")
            self.service.set_startup(item_id, enabled)
            return {
                "message": f"{'Enabled' if enabled else 'Disabled'} startup item {item_id}."
            }
        if action == "service":
            name = data.get("name")
            service_action = data.get("action")
            if not isinstance(name, str) or not isinstance(service_action, str):
                raise ValueError("Invalid service action")
            self.service.set_service(name, service_action)
            return {"message": f"Completed {service_action} for service {name}."}
        if action == "visual_effect":
            setting_id = data.get("id")
            enabled = data.get("enabled")
            if not isinstance(setting_id, str) or not isinstance(enabled, bool):
                raise ValueError("Invalid visual effect decision")
            self.service.set_visual_effect(setting_id, enabled)
            return {
                "message": f"{'Enabled' if enabled else 'Disabled'} visual effect {setting_id}."
            }
        if action == "power_plan":
            plan_id = data.get("plan")
            if not isinstance(plan_id, str):
                raise ValueError("Invalid power plan")
            self.service.set_power_plan(plan_id)
            return {"message": "Power plan updated."}
        if action == "power_timeout":
            setting_id = data.get("id")
            ac_minutes = data.get("ac_minutes")
            dc_minutes = data.get("dc_minutes")
            if not isinstance(setting_id, str):
                raise ValueError("Invalid power timeout")
            self.service.set_power_timeout(setting_id, ac_minutes, dc_minutes)
            return {"message": f"Updated {setting_id.replace('_', ' ')}."}
        if action == "registry_selection":
            ids = data.get("ids")
            selected = data.get("selected")
            if not isinstance(ids, list) or not isinstance(selected, bool):
                raise ValueError("Invalid registry selection")
            self.service.select_registry(ids, selected)
            return {
                "message": f"{'Included' if selected else 'Excluded'} "
                f"{len(ids)} registry tweak(s)."
            }
        if action == "set_registry_values":
            values = data.get("values")
            if not isinstance(values, list) or not all(
                isinstance(item, dict)
                and isinstance(item.get("tweak_id"), str)
                and isinstance(item.get("name"), str)
                and "value" in item
                for item in values
            ):
                raise ValueError("Invalid registry value selections")
            for item in values:
                self.service.set_registry_value(
                    item["tweak_id"],
                    item["name"],
                    item["value"],
                )
            return {"message": f"Updated {len(values)} registry value option(s)."}
        if action == "reset_registry_value":
            tweak_id = data.get("tweak_id")
            name = data.get("name")
            if not isinstance(tweak_id, str) or not isinstance(name, str):
                raise ValueError("Invalid registry value reset")
            return self.service.set_registry_value(tweak_id, name, reset=True)
        if action == "apply_registry":
            ids = data.get("ids")
            if not isinstance(ids, list):
                raise ValueError("Registry selections must be a list")
            preview = self.service.query(ids)
            result = self.service.apply(ids, expected=preview)
            return {"message": "Registry changes completed.", "result": result}
        if action == "app_decision":
            names = data.get("names")
            decision = data.get("decision")
            if not isinstance(names, list) or decision not in (
                "select",
                "deselect",
                "protect",
            ):
                raise ValueError("Invalid application decision")
            self.service.decide_appx(names, decision)
            return {"message": "Application decision saved."}
        raise ValueError(f"Unknown action: {action}")

    def restart(self) -> dict:
        if _ACTIVE_WINDOW is not None:
            _ACTIVE_WINDOW.destroy()
        return {"restarting": True}


def main() -> None:
    global _ACTIVE_WINDOW
    try:
        require_admin()
    except OSError as exc:
        try:
            relaunch_gui_as_admin("windows_tweaks.web_gui")
        except OSError as relaunch_error:
            raise OSError(f"{exc}\n\nThe elevated launch could not be started: {relaunch_error}") from exc
        return

    import webview

    index = files("windows_tweaks").joinpath("web", "index.html")
    with as_file(index) as index_path:
        api = WebApi()
        launch_index = _launch_assets(index_path, api.service.state_dir)
        window = webview.create_window(
            "Windows Tweaks",
            launch_index.as_uri(),
            js_api=api,
            width=1180,
            height=760,
            min_size=(900, 620),
            background_color="#f5f7fa",
        )
        _ACTIVE_WINDOW = window
        webview.start(
            debug=os.environ.get("WT_WEBVIEW_DEBUG") == "1",
        )


if __name__ == "__main__":
    main()
