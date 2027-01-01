"""Lit desktop interface hosted by a native pywebview window."""

from __future__ import annotations

import os
from importlib.resources import as_file, files
from typing import Any

from . import update as updater
from .service import PREFERENCES, TweaksService
from .windows import relaunch_gui_as_admin, require_admin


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
                include_appx_manifest=True,
            )["appx"]
        if page == "Services":
            return self.service.list_services()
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

    def update_notice(self) -> dict | None:
        return updater.update_notice()

    def perform(self, action: str, payload: dict[str, Any] | None = None) -> dict:
        data = payload or {}
        if action == "save_setup":
            preferences = data.get("preferences")
            selected_tweaks = data.get("selected_tweaks")
            selected_apps = data.get("selected_apps")
            if not isinstance(selected_tweaks, list) or not isinstance(selected_apps, list):
                raise ValueError("Setup selections must be lists")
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


def main() -> None:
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
        webview.create_window(
            "Windows Tweaks",
            index_path.as_uri(),
            js_api=WebApi(),
            width=1180,
            height=760,
            min_size=(900, 620),
            background_color="#f5f7fa",
        )
        webview.start(
            debug=os.environ.get("WT_WEBVIEW_DEBUG") == "1",
        )


if __name__ == "__main__":
    main()
