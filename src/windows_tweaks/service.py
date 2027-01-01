"""Operations shared by the CLI and desktop interfaces."""

from __future__ import annotations

import base64
import binascii
import fnmatch
import hashlib
import json
import os
import re
import shutil
import tempfile
import zipfile
from datetime import datetime
from datetime import timezone
from importlib.resources import files
from pathlib import Path
from typing import Any

import yaml

from .windows import (
    Appx,
    Maintenance,
    PowerSettings,
    Registry,
    Services,
    VisualEffects,
    current_windows_build,
    get_device_profile,
    get_hardware_capabilities,
    get_installed_services,
    get_policy_keys,
    get_windows_components,
    get_windows_edition,
)


REGISTRY_TYPES = {
    "REG_SZ": 1, "REG_EXPAND_SZ": 2, "REG_BINARY": 3,
    "REG_DWORD": 4, "REG_MULTI_SZ": 7, "REG_QWORD": 11,
}
HIVES = {"HKEY_CURRENT_USER", "HKEY_LOCAL_MACHINE"}
TWEAK_RISKS = ("safe", "cosmetic", "moderate", "advanced", "caution")
TWEAK_CONFIDENCE = ("verified", "documented", "review")
COMPATIBILITY_STATES = (
    "supported",
    "warning",
    "unknown",
    "not_applicable",
    "component_absent",
    "service_absent",
    "hardware_absent",
    "policy_absent",
)
PREFERENCES = {
    "use_office_365": True, "use_onedrive": True, "use_teams": True,
    "use_windows_search": True, "use_windows_update": True,
    "use_copilot": True, "use_xbox": True,
}

PREFERENCE_QUESTIONS = {
    "use_office_365": "Do you use Microsoft 365 / Office apps or the Office Hub?",
    "use_onedrive": "Do you use OneDrive or its personal folder backup?",
    "use_teams": "Do you use Microsoft Teams?",
    "use_windows_search": "Do you use Windows Search or document indexing?",
    "use_windows_update": "Should Windows download updates automatically but notify you before installing them?",
    "use_copilot": "Do you use Windows Copilot?",
    "use_xbox": "Do you use Xbox or other Windows gaming features?",
}

INVERTED_PREFERENCE_KEYS = frozenset({"use_windows_update"})

PREFERENCE_TWEAKS = {
    "use_onedrive": {"privacy_onedrive_backup"},
    "use_teams": {"privacy_teams_autostart"},
    "use_windows_search": {"privacy_cortana", "privacy_search_indexing", "perf_search_service"},
    "use_windows_update": {"perf_update_autodownload"},
    "use_copilot": {"privacy_copilot"},
}

WINDOWS_UPDATE_COMPATIBLE_TWEAKS = frozenset({
    "perf_update_auto_reboot",
    "privacy_update_telemetry",
    "security_update_telemetry",
})


def preference_to_answer(key: str, preference: bool) -> bool:
    if key not in PREFERENCES or not isinstance(preference, bool):
        raise ValueError("Invalid preference answer")
    return not preference if key in INVERTED_PREFERENCE_KEYS else preference


def preference_from_answer(key: str, answer: bool) -> bool:
    if key not in PREFERENCES or not isinstance(answer, bool):
        raise ValueError("Invalid preference answer")
    return not answer if key in INVERTED_PREFERENCE_KEYS else answer


def _compatibility(
    *,
    state: str = "supported",
    reason: str = "",
    source: str = "catalogue",
    conflicts: list[str] | None = None,
) -> dict:
    if state not in COMPATIBILITY_STATES:
        raise ValueError(f"Unknown compatibility state: {state}")
    return {
        "state": state,
        "reason": reason,
        "source": source,
        "conflicts": conflicts or [],
    }


def operation_has_failures(data: dict) -> bool:
    sections = [data, *(value for value in data.values() if isinstance(value, dict))]
    return (
        any(
            item.get("status") == "failed"
            for section in sections
            for item in section.get("results", [])
        )
        or any(
            item.get("manifest_error")
            for section in sections
            for item in section.get("packages", [])
        )
    )


def _protected_tweak(tweak: dict, preferences: dict[str, bool]) -> list[str]:
    subkey = tweak["subkey"].casefold()
    value_names = {value["name"].casefold() for value in tweak["values"]}
    protected = [key for key, ids in PREFERENCE_TWEAKS.items()
                 if preferences[key] and tweak["id"] in ids]
    checks = {
        "use_office_365": "\\office\\" in f"\\{subkey}\\" or "microsoftoffice" in subkey,
        "use_onedrive": "onedrive" in subkey,
        "use_teams": "teams" in subkey or any("teams" in name for name in value_names),
        "use_windows_search": any(path in subkey for path in
                                  ("\\windows search", "\\search service", "\\services\\wsearch")),
        "use_windows_update": (
            "\\windowsupdate" in subkey
            and tweak["id"] not in WINDOWS_UPDATE_COMPATIBLE_TWEAKS
        ),
        "use_copilot": "copilot" in subkey or any("copilot" in name for name in value_names),
        "use_xbox": any(term in subkey or any(term in name for name in value_names)
                        for term in ("xbox", "gamedvr", "gamebar")),
    }
    protected.extend(key for key, matches in checks.items()
                     if matches and preferences[key] and key not in protected)
    return protected


def _user_protected_app(name: str, preferences: dict[str, bool]) -> bool:
    name = name.casefold()
    return (
        preferences["use_office_365"]
        and name.startswith(("microsoft.office", "microsoft.microsoftoffice", "microsoft.microsoft365"))
        or preferences["use_onedrive"] and "onedrive" in name
        or preferences["use_teams"] and name.startswith(("msteams", "microsoftteams", "microsoft.teams"))
        or preferences["use_xbox"] and name.startswith(("microsoft.xbox", "microsoft.gamingapp"))
    )


def _yaml(path: Any) -> dict:
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ValueError(f"Invalid YAML in {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError(f"Expected a YAML mapping in {path}")
    return data


def _data_file(name: str) -> Any:
    return files("windows_tweaks").joinpath("data", name)


def _encode(data: Any) -> Any:
    if isinstance(data, bytes):
        return {"encoding": "base64", "data": base64.b64encode(data).decode("ascii")}
    return data


def _registry_summary(results: list[dict], disabled: list[str], *, inspection: bool = False) -> dict:
    values = [value for result in results for value in result["values"]]
    statuses = (("already_set", "differs", "failed", "skipped") if inspection else
                ("already_set", "pending", "applied", "failed", "skipped"))
    return {
        "tweaks_checked": len(results),
        "values_attempted": sum(value["status"] != "skipped" or "exists" in value for value in values),
        **{status: sum(value["status"] == status for value in values) for status in statuses},
        "disabled_tweaks_skipped": len(disabled),
    }


def _appx_summary(results: list[dict]) -> dict:
    return {"selected_packages": len(results),
            **{status: sum(item["status"] == status for item in results)
               for status in ("pending", "absent", "removed", "failed", "skipped")}}


def _compatibility_summary(compatibilities: list[dict]) -> dict:
    states = {state: 0 for state in COMPATIBILITY_STATES}
    reasons = []
    for compatibility in compatibilities:
        state = compatibility["state"]
        if state not in states:
            raise ValueError(f"Unknown compatibility state: {state}")
        states[state] += 1
        if compatibility.get("reason"):
            reasons.append(compatibility["reason"])
    return {
        "total_tweaks_checked": len(compatibilities),
        "states": states,
        "reasons": reasons[:10],
    }


def _decode(data: Any) -> Any:
    if isinstance(data, dict):
        if set(data) != {"encoding", "data"} or data["encoding"] != "base64":
            raise ValueError("Invalid binary data in backup")
        try:
            return base64.b64decode(data["data"], validate=True)
        except (ValueError, TypeError, binascii.Error) as exc:
            raise ValueError("Invalid binary data in backup") from exc
    return data


def _validate_value(tweak_id: str, value: Any) -> None:
    if not isinstance(value, dict) or not isinstance(value.get("name"), str) or "value" not in value:
        raise ValueError(f"Tweak {tweak_id} has an invalid value definition")
    kind, data = value.get("type", "REG_SZ"), value["value"]
    valid = False
    if kind in ("REG_DWORD", "REG_QWORD"):
        limit = 2 ** (32 if kind == "REG_DWORD" else 64)
        valid = isinstance(data, int) and not isinstance(data, bool) and 0 <= data < limit
    elif kind in ("REG_SZ", "REG_EXPAND_SZ"):
        valid = isinstance(data, str)
    elif kind == "REG_MULTI_SZ":
        valid = isinstance(data, list) and all(isinstance(item, str) for item in data)
    elif kind == "REG_BINARY":
        valid = isinstance(data, bytes)
    if not valid:
        raise ValueError(f"Tweak {tweak_id}, value {value['name']}: invalid data or type {kind!r}")


def _snapshot_entries(snapshot: Any) -> list[tuple[dict, Any]]:
    if not isinstance(snapshot, dict) or snapshot.get("format") != "windows-tweaks-registry-1":
        raise ValueError("Unsupported registry backup format")
    values = snapshot.get("values")
    if not isinstance(values, list):
        raise ValueError("Invalid registry backup values")
    entries, seen = [], set()
    kinds = {number: name for name, number in REGISTRY_TYPES.items()}
    for item in values:
        if (not isinstance(item, dict) or item.get("hive") not in HIVES
            or not isinstance(item.get("subkey"), str) or not item["subkey"]
            or not isinstance(item.get("name"), str) or not isinstance(item.get("exists"), bool)):
            raise ValueError("Invalid registry backup entry")
        key = (item["hive"], item["subkey"].casefold(), item["name"].casefold())
        if key in seen:
            raise ValueError("Duplicate registry backup entry")
        seen.add(key)
        if item["exists"]:
            if ("data" not in item or not isinstance(item.get("type"), int)
                or isinstance(item["type"], bool) or item["type"] < 0):
                raise ValueError("Registry backup is missing value data or type")
            data = _decode(item["data"])
            if not (data is None or isinstance(data, (str, bytes, int))
                    or isinstance(data, list) and all(isinstance(value, str) for value in data)):
                raise ValueError("Invalid registry backup value")
            if item["type"] in kinds:
                try:
                    _validate_value("backup", {"name": item["name"], "type": kinds[item["type"]],
                                               "value": data})
                except ValueError as exc:
                    raise ValueError("Invalid registry backup value") from exc
        else:
            data = None
        entries.append((item, data))
    return entries


class TweaksService:
    def __init__(
        self, config_path: Path | None = None, state_dir: Path | None = None,
        registry: Registry | None = None, appx: Appx | None = None,
        maintenance: Maintenance | None = None, services: Services | None = None,
        visual_effects: VisualEffects | None = None,
        power_settings: PowerSettings | None = None,
    ) -> None:
        self.config_path = Path(config_path) if config_path is not None else _data_file("tweaks.yaml")
        self.state_dir = Path(state_dir) if state_dir is not None else Path(
            os.environ.get("WT_STATE_DIR", str(Path.home() / ".config" / "windows-tweaks" / "refactor"))
        )
        self._registry = registry
        self._appx = appx
        self._maintenance = maintenance
        self._services = services
        self._visual_effects = visual_effects
        self._power_settings = power_settings
        try:
            self.backup_limit = int(os.environ.get("WT_BACKUP_LIMIT", "20"))
        except ValueError as exc:
            raise ValueError("WT_BACKUP_LIMIT must be an integer") from exc
        if self.backup_limit < 1:
            raise ValueError("WT_BACKUP_LIMIT must be at least 1")
        try:
            self.appx_cache_ttl = int(os.environ.get("WT_APPX_CACHE_TTL", "300"))
        except ValueError as exc:
            raise ValueError("WT_APPX_CACHE_TTL must be an integer") from exc
        if self.appx_cache_ttl < 0:
            raise ValueError("WT_APPX_CACHE_TTL must be non-negative")
        try:
            self.registry_cache_ttl = int(os.environ.get("WT_REGISTRY_CACHE_TTL", "120"))
        except ValueError as exc:
            raise ValueError("WT_REGISTRY_CACHE_TTL must be an integer") from exc
        if self.registry_cache_ttl < 0:
            raise ValueError("WT_REGISTRY_CACHE_TTL must be non-negative")
        try:
            self.services_cache_ttl = int(os.environ.get("WT_SERVICES_CACHE_TTL", "30"))
        except ValueError as exc:
            raise ValueError("WT_SERVICES_CACHE_TTL must be an integer") from exc
        if self.services_cache_ttl < 0:
            raise ValueError("WT_SERVICES_CACHE_TTL must be non-negative")
        cache_settings = {
            "startup_cache_ttl": ("WT_STARTUP_CACHE_TTL", 30),
            "cleanup_cache_ttl": ("WT_CLEANUP_CACHE_TTL", 300),
            "appdata_cache_ttl": ("WT_APPDATA_CACHE_TTL", 600),
            "power_cache_ttl": ("WT_POWER_CACHE_TTL", 15),
            "device_cache_ttl": ("WT_DEVICE_CACHE_TTL", 300),
        }
        for attribute, (environment, default) in cache_settings.items():
            try:
                value = int(os.environ.get(environment, str(default)))
            except ValueError as exc:
                raise ValueError(f"{environment} must be an integer") from exc
            if value < 0:
                raise ValueError(f"{environment} must be non-negative")
            setattr(self, attribute, value)

    @property
    def registry(self) -> Registry:
        if self._registry is None:
            self._registry = Registry()
        return self._registry

    @property
    def appx(self) -> Appx:
        if self._appx is None:
            self._appx = Appx()
        return self._appx

    @property
    def maintenance(self) -> Maintenance:
        if self._maintenance is None:
            self._maintenance = Maintenance()
        return self._maintenance

    @property
    def services(self) -> Services:
        if self._services is None:
            self._services = Services()
        return self._services

    @property
    def visual_effects(self) -> VisualEffects:
        if self._visual_effects is None:
            self._visual_effects = VisualEffects()
        return self._visual_effects

    @property
    def power_settings(self) -> PowerSettings:
        if self._power_settings is None:
            self._power_settings = PowerSettings()
        return self._power_settings

    def _audit(self, operation: str, result: str, *, changes: dict | None = None) -> None:
        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "operation": operation,
            "result": result,
            "changes": changes or {},
        }
        self.state_dir.mkdir(parents=True, exist_ok=True)
        with (self.state_dir / "audit.jsonl").open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(entry, ensure_ascii=False, sort_keys=True) + "\n")

    def _backup_directory(self) -> Path:
        configured = os.environ.get("WT_BACKUP_DIR")
        if configured:
            return Path(configured)
        if os.name == "nt":
            program_data = os.environ.get("ProgramData")
            if program_data:
                return Path(program_data) / "Windows Tweaks" / "backups"
            return Path(os.environ.get("SystemDrive", "C:") + r"\ProgramData") / "Windows Tweaks" / "backups"
        return self.state_dir / "backups"

    def list_audit(self, limit: int = 250) -> dict:
        if limit < 1:
            raise ValueError("Audit limit must be positive")
        path = self.state_dir / "audit.jsonl"
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except FileNotFoundError:
            return {"entries": []}
        entries = []
        for line in lines[-limit:]:
            try:
                entry = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid audit log in {path}: {exc}") from exc
            if not (
                isinstance(entry, dict)
                and isinstance(entry.get("timestamp"), str)
                and isinstance(entry.get("operation"), str)
                and isinstance(entry.get("result"), str)
                and isinstance(entry.get("changes"), dict)
            ):
                raise ValueError(f"Invalid audit log entry in {path}")
            entries.append(entry)
        return {"entries": list(reversed(entries))}

    def list_app_removals(self, limit: int = 100) -> dict:
        removals = []
        for entry in self.list_audit(max(limit * 5, 100))["entries"]:
            if entry["operation"] not in (
                "system_changes_applied",
                "system_changes_preflight_failed",
            ):
                continue
            for name in entry["changes"].get("apps", []):
                removals.append({
                    "timestamp": entry["timestamp"],
                    "name": name,
                    "result": entry["result"],
                    "operation": entry["operation"],
                    "scope": "all users",
                    "backup_available": False,
                    "rollback_available": False,
                    "recovery": (
                        "Reinstall only from Microsoft Store or another trusted package source; "
                        "app data and availability are not guaranteed."
                    ),
                })
            if len(removals) >= limit:
                break
        return {"removals": removals[:limit]}

    def _preferences(self, supplied: dict[str, bool] | None) -> dict[str, bool]:
        if supplied is None:
            return dict(PREFERENCES)
        if not isinstance(supplied, dict) or set(supplied) - set(PREFERENCES):
            raise ValueError("Unsupported preferences")
        if any(not isinstance(value, bool) for value in supplied.values()):
            raise ValueError("Preferences must be boolean")
        return {**PREFERENCES, **supplied}

    def _choices(self, choices: Any, validate_selections: bool = True) -> dict:
        if not isinstance(choices, dict) or type(choices.get("version")) is not int or choices["version"] != 1:
            raise ValueError("Invalid preferences format; run setup again")
        prefs = choices.get("preferences")
        if not isinstance(prefs, dict) or set(prefs) != set(PREFERENCES):
            raise ValueError("Preferences are incomplete; run setup again")
        prefs = self._preferences(prefs)
        tweak_ids = choices.get("selected_tweak_ids")
        apps = choices.get("selected_appx_names")
        if not isinstance(tweak_ids, list) or not all(isinstance(item, str) and item for item in tweak_ids):
            raise ValueError("Selected tweak IDs must be a list of strings")
        if len(set(tweak_ids)) != len(tweak_ids):
            raise ValueError("Selected tweak IDs contain duplicates")
        if not isinstance(apps, list) or not all(
            isinstance(item, str) and item.strip() == item and item
            and not any(character in item for character in "*?[]") for item in apps
        ):
            raise ValueError("Selected AppX names must be a list of exact names")
        if len({item.casefold() for item in apps}) != len(apps):
            raise ValueError("Selected AppX names contain duplicates")
        extra_lists = {}
        for key in ("appx_protected_names", "appx_safe_to_remove_names"):
            names = choices.get(key, [])
            if (not isinstance(names, list) or not all(
                isinstance(name, str) and name and name.strip() == name
                and not any(character in name for character in "*?[]") for name in names
            ) or len({name.casefold() for name in names}) != len(names)):
                raise ValueError(f"{key} must contain unique exact AppX names")
            extra_lists[key] = list(names)
        protected_names = {name.casefold() for name in extra_lists["appx_protected_names"]}
        safe_names = {name.casefold() for name in extra_lists["appx_safe_to_remove_names"]}
        if protected_names & safe_names:
            raise ValueError("An AppX package cannot be both protected and safe to remove")
        overrides = choices.get("registry_overrides", [])
        if not isinstance(overrides, list) or not all(
            isinstance(item, dict) and set(item) == {"tweak_id", "name", "value"}
            and isinstance(item["tweak_id"], str) and item["tweak_id"]
            and isinstance(item["name"], str) for item in overrides
        ):
            raise ValueError("Invalid registry overrides")
        override_keys = [(item["tweak_id"], item["name"].casefold()) for item in overrides]
        if len(set(override_keys)) != len(override_keys):
            raise ValueError("Duplicate registry overrides")
        if validate_selections:
            if overrides:
                available, _ = self._selected(None, overrides)
                known = {(item["id"], value["name"].casefold())
                         for item in available for value in item["values"]}
                if set(override_keys) - known:
                    raise ValueError("Registry override refers to an unknown or disabled value")
            tweaks, disabled = self._selected(tweak_ids, overrides)
            if disabled:
                raise ValueError(f"Disabled tweaks cannot be selected: {', '.join(disabled)}")
            choice_groups = {}
            for tweak in tweaks:
                group = tweak.get("choice_group")
                if group:
                    choice_groups.setdefault(group, []).append(tweak["id"])
            conflicting = {
                group: ids for group, ids in choice_groups.items() if len(ids) > 1
            }
            if conflicting:
                details = "; ".join(
                    f"{group}: {', '.join(ids)}"
                    for group, ids in conflicting.items()
                )
                raise ValueError(f"Conflicting choices in one group: {details}")
            self._check_tweak_preferences(tweaks, prefs)
        if apps and validate_selections:
            patterns = self._appx_protection()
            for name in apps:
                if (name.casefold() in protected_names or _user_protected_app(name, prefs)
                    or any(fnmatch.fnmatchcase(name.casefold(), pattern.casefold()) for pattern in patterns)):
                    raise ValueError(f"AppX package is protected by your preferences or system policy: {name}")
        result = {"version": 1, "preferences": prefs,
                  "selected_tweak_ids": list(tweak_ids), "selected_appx_names": list(apps)}
        for key, value in {**extra_lists, "registry_overrides": overrides}.items():
            if key in choices:
                result[key] = value
        return result

    def _read_inventory_cache(self, name: str, ttl: int) -> dict | None:
        if ttl <= 0:
            return None
        path = self.state_dir / name
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            checked_at = datetime.fromisoformat(payload["checked_at"])
            if (
                datetime.now(timezone.utc).timestamp() - checked_at.timestamp()
                <= ttl
                and isinstance(payload.get("inventory"), dict)
            ):
                return {
                    "inventory": payload["inventory"],
                    "metadata": {
                        "cached": True,
                        "checked_at": payload["checked_at"],
                        "ttl_seconds": ttl,
                    },
                }
        except FileNotFoundError:
            pass
        except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError):
            path.unlink(missing_ok=True)
        return None

    def _write_inventory_cache(
        self,
        name: str,
        inventory: dict,
        ttl: int,
    ) -> dict:
        checked_at = datetime.now(timezone.utc).isoformat()
        metadata = {
            "cached": False,
            "checked_at": checked_at,
            "ttl_seconds": ttl,
        }
        if ttl <= 0:
            return metadata
        path = self.state_dir / name
        self.state_dir.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(".json.tmp")
        try:
            with temporary.open("x", encoding="utf-8") as stream:
                json.dump(
                    {"checked_at": checked_at, "inventory": inventory},
                    stream,
                    indent=2,
                    ensure_ascii=False,
                )
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)
        return metadata

    def invalidate_inventory_cache(self, *names: str) -> None:
        for name in names:
            (self.state_dir / name).unlink(missing_ok=True)

    def list_device_profile(self, *, refresh: bool = False) -> dict:
        """Return a cached Windows device-management profile."""
        cache_name = "device-inventory.json"
        if not refresh:
            cache = self._read_inventory_cache(cache_name, self.device_cache_ttl)
            if cache is not None:
                return {
                    **cache["inventory"],
                    "inventory_cache": cache["metadata"],
                }
        inventory = get_device_profile()
        metadata = self._write_inventory_cache(
            cache_name,
            inventory,
            self.device_cache_ttl,
        )
        return {**inventory, "inventory_cache": metadata}

    def _check_tweak_preferences(self, tweaks: list[dict], preferences: dict[str, bool]) -> None:
        for tweak in tweaks:
            protected = _protected_tweak(tweak, preferences)
            if protected:
                raise ValueError(f"Tweak {tweak['id']} conflicts with preferences: {', '.join(protected)}")

    def preferences(self) -> dict | None:
        path = self.state_dir / "preferences.json"
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return None
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid preferences in {path}: {exc}") from exc
        return self._choices(data, validate_selections=False)

    def save_preferences(self, choices: dict) -> dict:
        data = self._choices(choices)
        self.state_dir.mkdir(parents=True, exist_ok=True)
        temp_path = None
        try:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=self.state_dir,
                                             prefix=".preferences-", delete=False) as stream:
                temp_path = Path(stream.name)
                json.dump(data, stream, indent=2, ensure_ascii=False)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temp_path, self.state_dir / "preferences.json")
        finally:
            if temp_path is not None:
                temp_path.unlink(missing_ok=True)
        self._audit(
            "preferences_saved",
            "complete",
            changes={
                "selected_tweaks": len(data["selected_tweak_ids"]),
                "selected_apps": len(data["selected_appx_names"]),
                "registry_overrides": len(data.get("registry_overrides", [])),
            },
        )
        self.invalidate_registry_cache()
        return data

    def _require_preferences(self) -> dict:
        choices = self.preferences()
        if choices is None:
            raise ValueError("First-run setup is required; run 'wintweaks setup'")
        return choices

    def list_tweaks(self, preferences: dict[str, bool] | None = None) -> dict:
        choices = self.preferences() if preferences is None else None
        prefs = self._preferences(preferences if preferences is not None else
                                  choices["preferences"] if choices else None)
        tweaks, disabled = self._selected(None, choices.get("registry_overrides") if choices else None)
        build = current_windows_build()
        return {"tweaks": [
            {"id": tweak["id"], "description": tweak["description"], "category": tweak["category"],
             "hive": tweak["hive"], "subkey": tweak["subkey"],
             "risk": tweak.get("risk", "advanced"),
             "confidence": tweak.get("confidence", "review"),
             "requires_reboot": tweak.get("requires_reboot", False),
             "min_build": tweak.get("min_build"), "max_build": tweak.get("max_build"),
             "choice_group": tweak.get("choice_group"),
             "default_selected": tweak.get("default_selected", True),
             "build_applicable": (
                 build is None
                 or (tweak.get("min_build") is None or build >= tweak["min_build"])
                 and (tweak.get("max_build") is None or build <= tweak["max_build"])
             ),
             "compatibility": self._tweak_compatibility(tweak, prefs, build),
             "values": [{**value, "value": _encode(value["value"])} for value in tweak["values"]],
             "note": tweak.get("note"), "protected_by": _protected_tweak(tweak, prefs)}
            for tweak in tweaks
        ], "skipped_disabled": disabled}

    def _selected(self, selected_ids: list[str] | None, overrides: list[dict] | None = None) -> tuple[list[dict], list[str]]:
        definitions = _yaml(self.config_path).get("tweaks")
        if not isinstance(definitions, list):
            raise ValueError("Configuration tweaks must be a list")
        if selected_ids is not None and (
            not isinstance(selected_ids, list) or not all(isinstance(item, str) for item in selected_ids)
        ):
            raise ValueError("Selected tweak IDs must be a list of strings")
        known, active, disabled, writes = set(), [], [], {}
        selected = set(selected_ids) if selected_ids is not None else None
        override_values = {(item["tweak_id"], item["name"].casefold()): _decode(item["value"])
                           for item in overrides or []}
        for item in definitions:
            if not isinstance(item, dict):
                raise ValueError("Each tweak must be a mapping")
            tweak_id = item.get("id")
            if not isinstance(tweak_id, str) or not tweak_id or tweak_id in known:
                raise ValueError(f"Missing or duplicate tweak ID: {tweak_id!r}")
            known.add(tweak_id)
            if selected is not None and tweak_id not in selected:
                continue
            disabled_flag = item.get("disabled", False)
            if not isinstance(disabled_flag, bool):
                raise ValueError(f"Tweak {tweak_id} disabled must be a boolean")
            if disabled_flag:
                disabled.append(tweak_id)
                continue
            if not all(isinstance(item.get(key), str) and item[key]
                       for key in ("description", "category", "subkey")):
                raise ValueError(f"Tweak {tweak_id} is missing required fields")
            risk = item.get("risk", "advanced")
            confidence = item.get("confidence", "review")
            if risk not in TWEAK_RISKS:
                raise ValueError(f"Tweak {tweak_id} has invalid risk {risk!r}")
            if confidence not in TWEAK_CONFIDENCE:
                raise ValueError(f"Tweak {tweak_id} has invalid confidence {confidence!r}")
            for field in ("min_build", "max_build"):
                build = item.get(field)
                if build is not None and (
                    not isinstance(build, int) or isinstance(build, bool) or build < 1
                ):
                    raise ValueError(f"Tweak {tweak_id} has invalid {field}")
            if not isinstance(item.get("requires_reboot", False), bool):
                raise ValueError(f"Tweak {tweak_id} requires_reboot must be boolean")
            if not isinstance(item.get("default_selected", True), bool):
                raise ValueError(f"Tweak {tweak_id} default_selected must be boolean")
            for field in (
                "requires_components",
                "requires_services",
                "requires_hardware",
                "requires_policy_keys",
            ):
                requirements = item.get(field, [])
                if (
                    not isinstance(requirements, list)
                    or not all(isinstance(value, str) and value for value in requirements)
                ):
                    raise ValueError(f"Tweak {tweak_id} has invalid {field}")
            requires_edition = item.get("requires_edition")
            if requires_edition is not None and (
                not isinstance(requires_edition, str) or not requires_edition
            ):
                raise ValueError(f"Tweak {tweak_id} has invalid requires_edition")
            choice_group = item.get("choice_group")
            if choice_group is not None and (
                not isinstance(choice_group, str) or not choice_group
            ):
                raise ValueError(f"Tweak {tweak_id} has invalid choice_group")
            if item.get("hive") not in HIVES:
                raise ValueError(f"Tweak {tweak_id} has an unsupported hive")
            values = item.get("values")
            if not isinstance(values, list) or not values:
                raise ValueError(f"Tweak {tweak_id} has no registry values")
            values = [{**value, "value": override_values.get((tweak_id, value["name"].casefold()), value["value"])}
                      if isinstance(value, dict) and isinstance(value.get("name"), str) and "value" in value
                      else value for value in values]
            item = {
                **item,
                "values": values,
                "risk": risk,
                "confidence": confidence,
                "requires_reboot": item.get("requires_reboot", False),
                "min_build": item.get("min_build"),
                "max_build": item.get("max_build"),
                "choice_group": choice_group,
                "default_selected": item.get("default_selected", True),
            }
            for value in values:
                _validate_value(tweak_id, value)
                options = value.get("options", [])
                if (not isinstance(options, list) or not all(
                    isinstance(option, dict) and set(option) == {"value", "label"}
                    and isinstance(option["label"], str) and option["label"] for option in options
                )):
                    raise ValueError(f"Tweak {tweak_id}, value {value['name']}: invalid documented options")
                for option in options:
                    _validate_value(tweak_id, {**value, "value": option["value"]})
                if "source" in value and (not isinstance(value["source"], str) or not value["source"]):
                    raise ValueError(f"Tweak {tweak_id}, value {value['name']}: invalid source")
                key = (item["hive"], item["subkey"].casefold(), value["name"].casefold())
                desired = (value.get("type", "REG_SZ"), value["value"])
                if key in writes and writes[key][1] != desired:
                    raise ValueError(f"Tweaks {writes[key][0]} and {tweak_id} have conflicting values")
                writes[key] = (tweak_id, desired)
            active.append(item)
        if selected is not None and selected - known:
            raise ValueError(f"Unknown tweak IDs: {', '.join(sorted(selected - known))}")
        return active, disabled

    def query(self, selected_ids: list[str] | None = None, *,
              all_registry: bool = False, all_appx: bool = False,
              include_appx_manifest: bool = True, appx_names: list[str] | None = None,
              refresh_appx: bool = False, refresh_registry: bool = False) -> dict:
        cache_path = self.state_dir / "registry-inventory.json"
        if (
            all_registry
            and not all_appx
            and self.registry_cache_ttl > 0
            and not refresh_registry
        ):
            try:
                cached = json.loads(cache_path.read_text(encoding="utf-8"))
                checked_at = datetime.fromisoformat(cached["checked_at"])
                if (
                    datetime.now(timezone.utc).timestamp() - checked_at.timestamp()
                    <= self.registry_cache_ttl
                    and isinstance(cached.get("registry"), dict)
                ):
                    return {"registry": cached["registry"]}
            except FileNotFoundError:
                pass
            except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError):
                cache_path.unlink(missing_ok=True)
        choices = self._require_preferences()
        if appx_names is not None:
            choices = self._choices({**choices, "selected_appx_names": appx_names})
        if all_registry and selected_ids is not None:
            raise ValueError("A registry profile cannot be combined with all-registry inspection")
        if selected_ids is None:
            selected_ids = choices["selected_tweak_ids"]
        inspect_registry = all_registry or not all_appx
        inspect_appx = all_appx or not all_registry
        tweaks, disabled = self._selected(None if all_registry else selected_ids, choices.get("registry_overrides")) if inspect_registry else ([], [])
        build = current_windows_build()
        unsupported = [
            tweak["id"] for tweak in tweaks
            if build is not None and (
                tweak.get("min_build") is not None and build < tweak["min_build"]
                or tweak.get("max_build") is not None and build > tweak["max_build"]
            )
        ]
        if unsupported and not all_registry:
            raise ValueError(
                "Selected tweaks are not supported on this Windows build: "
                + ", ".join(unsupported)
            )
        if not all_registry:
            self._check_tweak_preferences(tweaks, choices["preferences"])
        results = []
        differing_status = "differs" if all_registry else "pending"
        for tweak in tweaks:
            values = []
            result = {"id": tweak["id"], "hive": tweak["hive"], "subkey": tweak["subkey"]}
            compatibility = self._tweak_compatibility(
                tweak, choices["preferences"], build
            )
            result["compatibility"] = compatibility
            if all_registry:
                result.update(selected_for_apply=tweak["id"] in selected_ids,
                              protected_by=_protected_tweak(tweak, choices["preferences"]),
                              description=tweak["description"], note=tweak.get("note"),
                              risk=tweak.get("risk", "review"),
                              confidence=tweak.get("confidence", "review"),
                              requires_reboot=tweak.get("requires_reboot", False),
                              choice_group=tweak.get("choice_group"),
                              build_applicable=tweak["id"] not in unsupported,
                              )
            if (
                not all_registry
                and compatibility["state"] not in ("supported", "warning")
            ):
                reason = compatibility["reason"] or "The tweak is not compatible."
                result.update(
                    status="skipped",
                    error=reason,
                    values=[
                        {
                            "name": value["name"],
                            "status": "skipped",
                            "error": reason,
                        }
                        for value in tweak["values"]
                    ],
                )
                results.append(result)
                continue
            try:
                for value in tweak["values"]:
                    exists, current, kind = self.registry.read(
                        tweak["hive"], tweak["subkey"], value["name"]
                    )
                    desired_type = REGISTRY_TYPES[value.get("type", "REG_SZ")]
                    current_encoded, desired_encoded = _encode(current), _encode(value["value"])
                    detail = {
                        "name": value["name"], "exists": exists,
                        "current": current_encoded, "current_type": kind,
                        "desired": desired_encoded, "desired_type": desired_type,
                        "status": "already_set" if exists and current_encoded == desired_encoded
                        and kind == desired_type else differing_status,
                    }
                    if all_registry:
                        detail.update(note=value.get("note"), source=value.get("source"),
                                      options=value.get("options", []))
                    values.append(detail)
                status = "already_set" if all(item["status"] == "already_set" for item in values) else differing_status
                result.update(status=status, values=values)
            except OSError as exc:
                values.append({"name": value["name"], "status": "failed", "error": str(exc)})
                values.extend({"name": remaining["name"], "status": "skipped"}
                              for remaining in tweak["values"][len(values):])
                result.update(status="failed", error=str(exc), values=values)
            results.append(result)
        apps = []
        packages = []
        if inspect_appx and (choices["selected_appx_names"] or all_appx):
            packages = self.list_appx(
                include_manifest=all_appx and include_appx_manifest,
                refresh=refresh_appx,
            )["packages"]
            for name in choices["selected_appx_names"]:
                matches = [item for item in packages if item["name"].casefold() == name.casefold()]
                if not matches:
                    apps.append({"name": name, "status": "absent"})
                elif any(item["classification"] == "protected" for item in matches):
                    apps.append({"name": name, "status": "failed", "error": "Package is protected"})
                else:
                    apps.append({"name": matches[0]["name"], "status": "pending"})
        output = {}
        if inspect_registry:
            output["registry"] = {
                "summary": _registry_summary(
                    results, disabled, inspection=all_registry
                ),
                "results": results,
                "compatibility_summary": _compatibility_summary([
                    item["compatibility"]
                    for item in results
                    if "compatibility" in item
                ]),
                "skipped_disabled": disabled,
                "backup_path": None,
            }
            if all_registry and self.registry_cache_ttl > 0:
                self.state_dir.mkdir(parents=True, exist_ok=True)
                temporary = cache_path.with_suffix(".json.tmp")
                try:
                    with temporary.open("x", encoding="utf-8") as stream:
                        json.dump(
                            {
                                "checked_at": datetime.now(timezone.utc).isoformat(),
                                "registry": output["registry"],
                            },
                            stream,
                            indent=2,
                            ensure_ascii=False,
                        )
                        stream.flush()
                        os.fsync(stream.fileno())
                    os.replace(temporary, cache_path)
                finally:
                    temporary.unlink(missing_ok=True)
        if all_appx:
            summary = {**_appx_summary(apps), "packages_found": len(packages),
                       **{category: sum(item["classification"] == category for item in packages)
                          for category in ("recommended", "candidate", "protected", "other")}}
            if include_appx_manifest:
                summary["manifest_errors"] = sum(bool(item.get("manifest_error")) for item in packages)
            output["appx"] = {"summary": summary,
                              "results": apps, "backup_available": False, "packages": packages}
        elif inspect_appx:
            output["appx"] = {"summary": _appx_summary(apps), "results": apps, "backup_available": False}
        return output

    def invalidate_registry_cache(self) -> None:
        (self.state_dir / "registry-inventory.json").unlink(missing_ok=True)

    def _backup(self, tweaks: list[dict]) -> str:
        entries, seen = [], set()
        for tweak in tweaks:
            for value in tweak["values"]:
                key = (tweak["hive"], tweak["subkey"].casefold(), value["name"].casefold())
                if key in seen:
                    continue
                seen.add(key)
                exists, data, kind = self.registry.read(tweak["hive"], tweak["subkey"], value["name"])
                entry = {"hive": tweak["hive"], "subkey": tweak["subkey"],
                         "name": value["name"], "exists": exists}
                if exists:
                    entry.update({"data": _encode(data), "type": kind})
                entries.append(entry)
        snapshot = {
            "format": "windows-tweaks-registry-1",
            "metadata": {
                "created_at": datetime.now(timezone.utc).isoformat(),
                "source": "native",
                "value_count": len(entries),
            },
            "values": entries,
        }
        _snapshot_entries(snapshot)
        payload = json.dumps(snapshot, indent=2)
        backup_dir = self._backup_directory()
        backup_dir.mkdir(parents=True, exist_ok=True)
        directory = Path(tempfile.mkdtemp(prefix=datetime.now().strftime("%Y-%m-%d_%H-%M-%S_"), dir=backup_dir))
        temporary = directory / "state.json.tmp"
        with temporary.open("x", encoding="utf-8") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, directory / "state.json")
        self._prune_backups()
        return str(directory)

    @staticmethod
    def _backup_metadata(path: Path) -> dict:
        state = path / "state.json"
        complete = state.is_file()
        metadata = {}
        if complete:
            try:
                snapshot = json.loads(state.read_text(encoding="utf-8"))
                candidate = snapshot.get("metadata", {}) if isinstance(snapshot, dict) else {}
                if isinstance(candidate, dict):
                    metadata = candidate
            except (OSError, json.JSONDecodeError):
                pass
        stat = state.stat() if complete else path.stat()
        created_at = metadata.get("created_at") or datetime.fromtimestamp(
            stat.st_mtime, timezone.utc
        ).isoformat()
        return {
            "created_at": created_at if isinstance(created_at, str) else str(created_at),
            "source": metadata.get("source") if metadata.get("source") in ("native", "imported") else "legacy",
            "value_count": metadata.get("value_count") if isinstance(metadata.get("value_count"), int) else None,
            "original_created_at": metadata.get("original_created_at"),
        }

    def _prune_backups(self) -> list[str]:
        directory = self._backup_directory()
        if not directory.exists():
            return []
        backups = [
            {"path": path, **self._backup_metadata(path)}
            for path in directory.iterdir()
            if path.is_dir() and (path / "state.json").is_file()
        ]
        backups.sort(key=lambda item: item["created_at"], reverse=True)
        removed = []
        for item in backups[self.backup_limit:]:
            shutil.rmtree(item["path"])
            removed.append(str(item["path"]))
        if removed:
            self._audit(
                "registry_backups_expired",
                "complete",
                changes={"removed_count": len(removed), "retained_limit": self.backup_limit},
            )
        return removed

    def apply(self, selected_ids: list[str] | None = None, dry_run: bool = False,
              expected: dict | None = None, *, appx_names: list[str] | None = None) -> dict:
        plan = self.query(
            selected_ids,
            appx_names=appx_names,
            refresh_appx=True,
        )
        if dry_run:
            return {**plan, "dry_run": True}
        if expected is not None and plan != expected:
            raise ValueError("Selected changes or their current state changed; review and rerun apply")
        if operation_has_failures(plan):
            for section in plan.values():
                for item in section["results"]:
                    if item["status"] == "pending":
                        item.update(status="skipped", error="Preflight failed")
                        for value in item.get("values", []):
                            if value["status"] == "pending":
                                value["status"] = "skipped"
            plan["registry"]["summary"] = _registry_summary(
                plan["registry"]["results"], plan["registry"]["skipped_disabled"])
            plan["appx"]["summary"] = _appx_summary(plan["appx"]["results"])
            result = {**plan, "dry_run": False}
            self._audit(
                "system_changes_preflight_failed",
                "failed",
                changes={
                    "registry_tweaks": len(result["registry"]["results"]),
                    "apps": len(result["appx"]["results"]),
                },
            )
            return result
        planned_results = plan["registry"]["results"]
        applicable_results = [
            item for item in planned_results if item.get("status") != "skipped"
        ]
        preview_values = [{"tweak_id": item["id"], "name": value["name"], "value": value["desired"]}
                          for item in applicable_results for value in item["values"]]
        tweaks, _ = self._selected([item["id"] for item in applicable_results], preview_values)
        backup = self._backup(tweaks) if tweaks else None
        planned_by_id = {item["id"]: item for item in applicable_results}
        results = []
        for tweak in tweaks:
            changed = False
            values = []
            result = {
                "id": tweak["id"],
                "hive": tweak["hive"],
                "subkey": tweak["subkey"],
                "compatibility": planned_by_id[tweak["id"]]["compatibility"],
            }
            for value in tweak["values"]:
                try:
                    exists, current, kind = self.registry.read(tweak["hive"], tweak["subkey"], value["name"])
                    desired_type = REGISTRY_TYPES[value.get("type", "REG_SZ")]
                    if not exists or current != value["value"] or kind != desired_type:
                        self.registry.write(tweak["hive"], tweak["subkey"], value["name"],
                                            value["value"], desired_type)
                        changed = True
                        verified, actual, actual_type = self.registry.read(
                            tweak["hive"], tweak["subkey"], value["name"]
                        )
                        if not verified or actual != value["value"] or actual_type != desired_type:
                            values.append({
                                "name": value["name"],
                                "status": "failed",
                                "error": "Verification did not match the configured value",
                                "verification": "failed",
                            })
                            result.update(
                                status="failed",
                                error="Registry verification failed",
                                values=values,
                            )
                            break
                        values.append({
                            "name": value["name"],
                            "status": "applied",
                            "verification": "verified",
                        })
                    else:
                        values.append({
                            "name": value["name"],
                            "status": "already_set",
                            "verification": "already_set",
                        })
                except (OSError, ValueError, TypeError) as exc:
                    values.append({"name": value["name"], "status": "failed", "error": str(exc)})
                    values.extend({"name": remaining["name"], "status": "skipped"}
                                  for remaining in tweak["values"][len(values):])
                    result.update(status="failed", error=str(exc), values=values)
                    break
            else:
                result.update(status="applied" if changed else "already_set", values=values)
            if backup:
                result["rollback_available"] = True
            results.append(result)
        plan["registry"]["backup_path"] = backup
        applied_by_id = {item["id"]: item for item in results}
        combined_results = [
            item if item.get("status") == "skipped" else applied_by_id[item["id"]]
            for item in planned_results
        ]
        plan["registry"]["results"] = combined_results
        plan["registry"]["summary"] = _registry_summary(
            combined_results, plan["registry"]["skipped_disabled"]
        )
        plan["registry"]["compatibility_summary"] = _compatibility_summary([
            item["compatibility"]
            for item in combined_results
            if "compatibility" in item
        ])
        self.invalidate_registry_cache()
        pending_apps = [item for item in plan["appx"]["results"] if item["status"] == "pending"]
        if any(item["status"] == "failed" for item in results):
            for item in pending_apps:
                item.update(status="skipped", error="Registry changes failed")
        elif pending_apps:
            try:
                packages = self.list_appx(refresh=True)["packages"]
            except (OSError, ValueError) as exc:
                for item in pending_apps:
                    item.update(status="failed", error=str(exc))
            else:
                for item in pending_apps:
                    matches = [package for package in packages
                               if package["name"].casefold() == item["name"].casefold()]
                    if not matches:
                        item["status"] = "absent"
                    elif any(package["classification"] == "protected" for package in matches):
                        item.update(status="failed", error="Package is protected")
                    else:
                        try:
                            self.appx.remove(matches[0]["name"])
                            self._invalidate_appx_inventory()
                            item["status"] = "removed"
                        except OSError as exc:
                            item.update(status="failed", error=str(exc))
        plan["appx"]["summary"] = _appx_summary(plan["appx"]["results"])
        result = {**plan, "dry_run": False}
        self._audit(
            "system_changes_applied",
            "failed" if operation_has_failures(result) else "complete",
            changes={
                "registry_tweaks": [item["id"] for item in result["registry"]["results"]],
                "registry_values": sum(
                    len(item.get("values", [])) for item in result["registry"]["results"]
                ),
                "apps": [
                    item["name"] for item in result["appx"]["results"]
                    if item["status"] == "removed"
                ],
                "registry_backup_created": bool(result["registry"]["backup_path"]),
            },
        )
        return result

    def list_backups(self) -> dict:
        directory = self._backup_directory()
        if not directory.exists():
            return {
                "backups": [],
                "location": str(directory),
                "retention_limit": self.backup_limit,
            }
        backups = [{
            "path": str(path),
            "complete": (path / "state.json").is_file(),
            **self._backup_metadata(path),
        } for path in directory.iterdir() if path.is_dir()]
        backups.sort(key=lambda item: item["created_at"], reverse=True)
        return {
            "backups": backups,
            "location": str(directory),
            "retention_limit": self.backup_limit,
        }

    def restore(self, backup_path: Path) -> dict:
        path = Path(backup_path)
        snapshot = json.loads((path / "state.json").read_text(encoding="utf-8"))
        entries = _snapshot_entries(snapshot)
        for index, (item, data) in enumerate(entries):
            try:
                if item["exists"]:
                    self.registry.write(item["hive"], item["subkey"], item["name"], data, item["type"])
                else:
                    self.registry.delete(item["hive"], item["subkey"], item["name"])
            except (OSError, ValueError, TypeError) as exc:
                raise OSError(f"Restore stopped after {index} values; restore may be partial: {exc}") from exc
        result = {"scope": "registry", "backup_path": str(path), "restored": True}
        self._audit(
            "registry_backup_restored",
            "complete",
            changes={"registry_values": len(entries)},
        )
        return result

    def export_backup(self, backup_path: Path, output_path: Path) -> dict:
        source = Path(backup_path) / "state.json"
        output = Path(output_path)
        if output.resolve() == source.resolve():
            raise ValueError("Export path cannot overwrite the registry backup")
        snapshot = json.loads(source.read_text(encoding="utf-8"))
        entries = _snapshot_entries(snapshot)
        metadata = snapshot.setdefault("metadata", {})
        if not isinstance(metadata, dict):
            metadata = {}
            snapshot["metadata"] = metadata
        metadata.setdefault("created_at", self._backup_metadata(Path(backup_path))["created_at"])
        metadata.setdefault("source", "native")
        metadata.setdefault("value_count", len(entries))
        payload = json.dumps(snapshot, indent=2).encode("utf-8")
        output.parent.mkdir(parents=True, exist_ok=True)
        temporary = output.with_name(f".{output.name}.tmp")
        try:
            with zipfile.ZipFile(temporary, "w", compression=zipfile.ZIP_DEFLATED) as archive:
                archive.writestr("state.json", payload)
            os.replace(temporary, output)
        finally:
            temporary.unlink(missing_ok=True)
        result = {
            "backup_path": str(Path(backup_path)),
            "output_path": str(output),
            "registry_values": len(entries),
        }
        self._audit(
            "registry_backup_exported",
            "complete",
            changes={"registry_values": len(entries)},
        )
        return result

    def import_backup(self, archive_path: Path) -> dict:
        archive_path = Path(archive_path)
        with zipfile.ZipFile(archive_path) as archive:
            names = [item for item in archive.namelist() if not item.endswith("/")]
            if names != ["state.json"]:
                raise ValueError("Backup archive must contain exactly one state.json file")
            info = archive.getinfo("state.json")
            if info.file_size > 10 * 1024 * 1024:
                raise ValueError("Backup archive is too large")
            data = archive.read("state.json")
        try:
            snapshot = json.loads(data.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError("Backup archive contains invalid JSON") from exc
        entries = _snapshot_entries(snapshot)
        original = snapshot.get("metadata", {}) if isinstance(snapshot.get("metadata"), dict) else {}
        snapshot["metadata"] = {
            "created_at": datetime.now(timezone.utc).isoformat(),
            "source": "imported",
            "original_created_at": original.get("created_at"),
            "value_count": len(entries),
        }
        data = json.dumps(snapshot, indent=2).encode("utf-8")
        backup_dir = self._backup_directory()
        backup_dir.mkdir(parents=True, exist_ok=True)
        directory = Path(tempfile.mkdtemp(
            prefix=datetime.now().strftime("%Y-%m-%d_%H-%M-%S_imported_"),
            dir=backup_dir,
        ))
        temporary = directory / "state.json.tmp"
        try:
            with temporary.open("xb") as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, directory / "state.json")
        finally:
            temporary.unlink(missing_ok=True)
        result = {
            "backup_path": str(directory),
            "source_path": str(archive_path),
            "registry_values": len(entries),
        }
        self._audit(
            "registry_backup_imported",
            "complete",
            changes={"registry_values": len(entries)},
        )
        self._prune_backups()
        return result

    def profile(
        self, preferences: dict[str, bool] | None = None,
        selected_tweak_ids: list[str] | None = None,
        selected_appx_names: list[str] | None = None,
    ) -> dict:
        return self._choices({
            "version": 1, "preferences": self._preferences(preferences),
            "selected_tweak_ids": selected_tweak_ids if selected_tweak_ids is not None else [],
            "selected_appx_names": selected_appx_names if selected_appx_names is not None else [],
        })

    def select_registry(self, tweak_ids: list[str], selected: bool) -> dict:
        """Save selection decisions without changing the registry."""
        if not isinstance(selected, bool) or not isinstance(tweak_ids, list) or not tweak_ids:
            raise ValueError("Provide tweak IDs and a selection decision")
        self._selected(tweak_ids)
        choices = self._require_preferences()
        names = set(tweak_ids)
        current = [item for item in choices["selected_tweak_ids"] if item not in names]
        choices["selected_tweak_ids"] = current + (list(dict.fromkeys(tweak_ids)) if selected else [])
        result = self.save_preferences(choices)
        self._audit(
            "registry_selection_changed",
            "complete",
            changes={"tweak_ids": list(dict.fromkeys(tweak_ids)), "selected": selected},
        )
        return result

    def set_registry_value(self, tweak_id: str, name: str, value: Any = None, *, reset: bool = False) -> dict:
        """Save a registry value override, or return it to its configured value."""
        if not isinstance(name, str) or not isinstance(reset, bool):
            raise ValueError("Invalid registry value decision")
        tweaks, disabled = self._selected([tweak_id])
        if disabled or not tweaks:
            raise ValueError(f"Tweak {tweak_id} is disabled")
        matches = [item for item in tweaks[0]["values"] if item["name"].casefold() == name.casefold()]
        if len(matches) != 1:
            raise ValueError(f"Unknown or ambiguous value {name!r} in tweak {tweak_id}")
        definition = matches[0]
        if not reset:
            _validate_value(tweak_id, {**definition, "value": _decode(value)})
        choices = self._require_preferences()
        overrides = [item for item in choices.get("registry_overrides", [])
                     if (item["tweak_id"], item["name"].casefold()) != (tweak_id, name.casefold())]
        if not reset:
            overrides.append({"tweak_id": tweak_id, "name": definition["name"], "value": value})
        choices["registry_overrides"] = overrides
        result = self.save_preferences(choices)
        self._audit(
            "registry_value_override_changed",
            "complete",
            changes={"tweak_id": tweak_id, "value_name": definition["name"], "reset": reset},
        )
        return result

    def decide_appx(self, names: list[str], action: str) -> dict:
        """Save exact-name AppX decisions without removing packages."""
        if action not in ("select", "deselect", "protect", "unprotect", "recommend", "unrecommend"):
            raise ValueError(f"Unknown AppX decision: {action}")
        if not isinstance(names, list) or not names or not all(
            isinstance(name, str) and name and name.strip() == name
            and not any(character in name for character in "*?[]") for name in names
        ):
            raise ValueError("Provide exact AppX names")
        choices = self._require_preferences()
        keys = {name.casefold() for name in names}
        selected = [name for name in choices["selected_appx_names"] if name.casefold() not in keys]
        protected = [name for name in choices.get("appx_protected_names", []) if name.casefold() not in keys]
        safe = [name for name in choices.get("appx_safe_to_remove_names", []) if name.casefold() not in keys]
        unique = list({name.casefold(): name for name in names}.values())
        if action not in ("select", "deselect", "protect"):
            selected = choices["selected_appx_names"]
        if action not in ("protect", "unprotect"):
            protected = choices.get("appx_protected_names", [])
        if action not in ("recommend", "unrecommend", "protect"):
            safe = choices.get("appx_safe_to_remove_names", [])
        if action in ("select", "recommend"):
            patterns = self._appx_protection()
            protected_keys = {name.casefold() for name in protected}
            for name in unique:
                if (name.casefold() in protected_keys or _user_protected_app(name, choices["preferences"])
                    or any(fnmatch.fnmatchcase(name.casefold(), pattern.casefold()) for pattern in patterns)):
                    raise ValueError(f"AppX package is protected: {name}")
        if action == "select":
            selected += unique
        elif action == "protect":
            protected += unique
        elif action == "recommend":
            safe += unique
        choices.update(selected_appx_names=selected, appx_protected_names=protected,
                       appx_safe_to_remove_names=safe)
        result = self.save_preferences(choices)
        self._audit(
            "appx_decision_changed",
            "complete",
            changes={"apps": unique, "action": action},
        )
        return result

    def _appx_protection(self) -> list[str]:
        patterns = []
        paths = (_data_file("appx-protected.yaml"),
                 Path.home() / ".config" / "windows-tweaks" / "appx-protected.yaml")
        for index, path in enumerate(paths):
            try:
                data = _yaml(path)
            except FileNotFoundError:
                if index:
                    continue
                raise
            items = data.get("patterns")
            if (not isinstance(items, list) or not all(isinstance(item, str) and item for item in items)
                or not index and not items):
                raise ValueError(f"Invalid AppX protection patterns in {path}")
            patterns.extend(items)
        if not patterns:
            raise ValueError("AppX protection patterns are unavailable")
        return patterns

    def _appx_patterns(self) -> tuple[list[dict], list[dict]]:
        data = _yaml(_data_file("appx-safe-removal.yaml"))
        recommendations, review = data.get("recommendations"), data.get("review")
        for entries, is_recommendation in ((recommendations, True), (review, False)):
            if not isinstance(entries, list):
                raise ValueError("Invalid AppX safe-removal patterns")
            for item in entries:
                if (not isinstance(item, dict) or not isinstance(item.get("pattern"), str)
                    or not isinstance(item.get("description"), str) or not item["description"]):
                    raise ValueError("Invalid AppX safe-removal patterns")
                pattern = item["pattern"]
                prefix = re.split(r"[*?\[]", pattern, maxsplit=1)[0]
                publisher, separator, _ = prefix.partition(".")
                microsoft_name = re.sub(r"[*?\[\]]", "", pattern.partition(".")[2])
                if (len(prefix) < 8 or not separator or len(publisher) < 3
                    or is_recommendation and publisher.casefold() == "microsoft" and len(microsoft_name) < 3):
                    raise ValueError(f"AppX safe-removal pattern is too broad: {item['pattern']!r}")
        return recommendations, review

    def list_appx(self, category: str = "all", preferences: dict[str, bool] | None = None,
                  *, include_manifest: bool = False, refresh: bool = False) -> dict:
        if category not in ("all", "recommended", "candidate", "protected", "other", "selected"):
            raise ValueError(f"Unknown AppX category: {category}")
        patterns = self._appx_protection()
        recommendations, review = self._appx_patterns()
        choices = self.preferences()
        prefs = self._preferences(preferences if preferences is not None else
                                  choices["preferences"] if choices else None)
        selected = {name.casefold() for name in choices["selected_appx_names"]} if choices else set()
        user_protected = {name.casefold() for name in choices.get("appx_protected_names", [])} if choices else set()
        user_safe = {name.casefold() for name in choices.get("appx_safe_to_remove_names", [])} if choices else set()
        results = []
        packages = self._appx_inventory(include_manifest, refresh=refresh)
        inventory_cache = getattr(self, "_last_appx_cache_status", {
            "cached": False,
            "checked_at": datetime.now(timezone.utc).isoformat(),
            "ttl_seconds": self.appx_cache_ttl,
        })
        observations = self._app_observations()
        now = datetime.now(timezone.utc).isoformat()
        for package in packages:
            name = package["name"]
            previous = observations.get(name.casefold())
            package = {
                **package,
                "is_new": previous is None or (
                    datetime.now(timezone.utc).timestamp()
                    - datetime.fromisoformat(previous["first_seen_at"]).timestamp()
                    <= 24 * 60 * 60
                ),
                "first_seen_at": previous.get("first_seen_at") if previous else now,
            }
            observations[name.casefold()] = {
                "name": name,
                "first_seen_at": package["first_seen_at"],
                "last_seen_at": now,
            }
            system = any(fnmatch.fnmatchcase(name.casefold(), pattern.casefold()) for pattern in patterns)
            user = _user_protected_app(name, prefs)
            protected = name.casefold() in user_protected
            recommendation = next((item for item in recommendations
                                   if fnmatch.fnmatchcase(name.casefold(), item["pattern"].casefold())), None)
            candidate = next((item for item in review
                              if fnmatch.fnmatchcase(name.casefold(), item["pattern"].casefold())), None)
            classification = ("protected" if system or user or protected else
                              "recommended" if recommendation or name.casefold() in user_safe
                              else "candidate" if candidate else "other")
            if category == "all" or classification == category or (
                category == "selected" and name.casefold() in selected
            ):
                results.append({**package, "classification": classification,
                                "description": (recommendation["description"] if recommendation and not system
                                                and not user and not protected else candidate["description"] if candidate else name),
                                "protected_by": "system" if system else "preference" if user else
                                                "user" if protected else None,
                                "protection_sources": [
                                    *(["system"] if system else []),
                                    *(["preference"] if user else []),
                                    *(["user"] if protected else []),
                                ],
                                "recommendation_sources": ([
                                    *(["catalogue"] if recommendation else []),
                                    *(["user"] if name.casefold() in user_safe else []),
                                ] if classification == "recommended" else []),
                                "selected_for_removal": name.casefold() in selected})
        self._save_app_observations(observations)
        return {
            "packages_found": len(results),
            "packages": results,
            "inventory_cache": inventory_cache,
        }

    def _app_observations_path(self) -> Path:
        return self.state_dir / "app-observations.json"

    def _app_observations(self) -> dict:
        try:
            data = json.loads(
                self._app_observations_path().read_text(encoding="utf-8")
            )
        except FileNotFoundError:
            return {}
        except (OSError, json.JSONDecodeError, TypeError) as exc:
            raise ValueError(f"Invalid AppX observation cache: {exc}") from exc
        return data if isinstance(data, dict) else {}

    def _save_app_observations(self, observations: dict) -> None:
        self.state_dir.mkdir(parents=True, exist_ok=True)
        path = self._app_observations_path()
        temporary = path.with_suffix(".json.tmp")
        try:
            with temporary.open("x", encoding="utf-8") as stream:
                json.dump(observations, stream, indent=2, ensure_ascii=False)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)

    def list_appx_details(self, names: list[str]) -> dict:
        if not isinstance(names, list) or not all(
            isinstance(name, str) and name for name in names
        ):
            raise ValueError("AppX detail names must be a list of strings")
        by_name = {item["name"].casefold(): item for item in
                   self.appx.list(include_manifest=True, names=names)}
        return {
            "packages": [
                by_name[name.casefold()]
                for name in names
                if name.casefold() in by_name
            ]
        }

    def inspect_appx_live(self, name: str) -> dict:
        if not isinstance(name, str) or not name:
            raise ValueError("Provide an exact AppX package name")
        sample = self.appx.live_details(name)
        self._save_app_live_sample(name, sample)
        return sample

    def list_app_firewall(self, name: str) -> dict:
        return self.appx.firewall(name)

    def set_app_firewall(self, name: str, blocked: bool) -> dict:
        result = self.appx.firewall(name, blocked=blocked)
        self._audit(
            "appx_firewall_changed",
            "complete",
            changes=result,
        )
        return result

    def _app_live_history_path(self) -> Path:
        return self.state_dir / "app-live-history.json"

    def _save_app_live_sample(self, name: str, sample: dict) -> None:
        history = {}
        path = self._app_live_history_path()
        try:
            history = json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            pass
        except (OSError, json.JSONDecodeError, TypeError):
            history = {}
        samples = history.get(name, []) if isinstance(history, dict) else []
        samples = [
            item for item in samples
            if isinstance(item, dict) and isinstance(item.get("sampled_at"), str)
        ]
        samples.append(sample)
        cutoff = datetime.now(timezone.utc).timestamp() - 90 * 24 * 60 * 60
        samples = [
            item for item in samples
            if datetime.fromisoformat(item["sampled_at"]).timestamp() >= cutoff
        ][-1000:]
        history[name] = samples
        self.state_dir.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(".json.tmp")
        try:
            with temporary.open("x", encoding="utf-8") as stream:
                json.dump(history, stream, indent=2, ensure_ascii=False)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)

    def list_app_live_history(
        self,
        names: list[str],
        days: int = 7,
    ) -> dict:
        if (
            not isinstance(names, list)
            or not all(isinstance(name, str) and name for name in names)
            or days not in (7, 30, 90)
        ):
            raise ValueError("Invalid AppX live history request")
        try:
            history = json.loads(self._app_live_history_path().read_text(encoding="utf-8"))
        except FileNotFoundError:
            history = {}
        except (OSError, json.JSONDecodeError, TypeError) as exc:
            raise ValueError(f"Invalid AppX live history: {exc}") from exc
        cutoff = datetime.now(timezone.utc).timestamp() - days * 24 * 60 * 60
        result = {}
        for name in names:
            result[name] = [
                item
                for item in history.get(name, [])
                if isinstance(item, dict)
                and isinstance(item.get("sampled_at"), str)
                and datetime.fromisoformat(item["sampled_at"]).timestamp() >= cutoff
            ]
        return {"days": days, "samples": result}

    def _appx_inventory_cache_path(self) -> Path:
        return self.state_dir / "appx-inventory.json"

    def _invalidate_appx_inventory(self) -> None:
        self._appx_inventory_cache_path().unlink(missing_ok=True)

    def _appx_inventory(
        self,
        include_manifest: bool,
        *,
        refresh: bool = False,
    ) -> list[dict]:
        path = self._appx_inventory_cache_path()
        if self.appx_cache_ttl > 0 and not refresh:
            try:
                cached = json.loads(path.read_text(encoding="utf-8"))
                checked_at = datetime.fromisoformat(cached["checked_at"])
                packages = cached["packages"]
                cache_has_manifest = cached["include_manifest"]
                if (
                    datetime.now(timezone.utc).timestamp() - checked_at.timestamp()
                    <= self.appx_cache_ttl
                    and cache_has_manifest == include_manifest
                    and isinstance(packages, list)
                    and all(isinstance(item, dict) for item in packages)
                ):
                    self._last_appx_cache_status = {
                        "cached": True,
                        "checked_at": cached["checked_at"],
                        "ttl_seconds": self.appx_cache_ttl,
                    }
                    return packages
            except FileNotFoundError:
                pass
            except (json.JSONDecodeError, KeyError, TypeError, ValueError, AttributeError):
                path.unlink(missing_ok=True)

        packages = (
            self.appx.list(include_manifest=True)
            if include_manifest
            else self.appx.list()
        )
        checked_at = datetime.now(timezone.utc).isoformat()
        self._last_appx_cache_status = {
            "cached": False,
            "checked_at": checked_at,
            "ttl_seconds": self.appx_cache_ttl,
        }
        if self.appx_cache_ttl > 0:
            self.state_dir.mkdir(parents=True, exist_ok=True)
            payload = {
                "checked_at": datetime.now(timezone.utc).isoformat(),
                "include_manifest": include_manifest,
                "packages": packages,
            }
            temporary = path.with_suffix(".json.tmp")
            try:
                with temporary.open("x", encoding="utf-8") as stream:
                    json.dump(payload, stream, indent=2, ensure_ascii=False)
                    stream.flush()
                    os.fsync(stream.fileno())
                os.replace(temporary, path)
            finally:
                temporary.unlink(missing_ok=True)
        return packages

    def _disabled_startup_path(self) -> Path:
        return self.state_dir / "disabled-startup.json"

    def _disabled_startup(self) -> list[dict]:
        path = self._disabled_startup_path()
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return []
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid disabled startup state in {path}: {exc}") from exc
        def valid(item: Any) -> bool:
            if not isinstance(item, dict) or not all(key in item for key in ("id", "name")):
                return False
            provider = item.get("provider", "registry")
            if provider == "registry":
                return all(key in item for key in ("hive", "subkey", "value", "type"))
            if provider == "shortcut":
                return (
                    all(
                        isinstance(item.get(key), str)
                        for key in ("path", "disabled_path", "sha256")
                    )
                    and isinstance(item.get("size"), int)
                )
            return False

        if not isinstance(data, list) or not all(valid(item) for item in data):
            raise ValueError("Invalid disabled startup state")
        return data

    def _save_disabled_startup(self, items: list[dict]) -> None:
        self.state_dir.mkdir(parents=True, exist_ok=True)
        path = self._disabled_startup_path()
        temporary = path.with_suffix(".json.tmp")
        try:
            with temporary.open("x", encoding="utf-8") as stream:
                json.dump(items, stream, indent=2, ensure_ascii=False)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)

    def list_startup(self) -> dict:
        cache = self._read_inventory_cache(
            "startup-inventory.json",
            self.startup_cache_ttl,
        )
        if cache is not None:
            return {**cache["inventory"], "inventory_cache": cache["metadata"]}
        active = self.maintenance.list_startup()
        disabled = self._disabled_startup()
        active_ids = {item["id"] for item in active}
        items = list(active)
        for item in disabled:
            if item["id"] in active_ids:
                continue
            provider = item.get("provider", "registry")
            if provider == "registry":
                items.append({
                    "id": item["id"],
                    "provider": "registry",
                    "name": item["name"],
                    "command": item.get("command", ""),
                    "source": f"{item['hive']}\\{item['subkey']}",
                    "enabled": False,
                    "can_toggle": True,
                    "target_exists": item.get("target_exists"),
                    "hive": item["hive"],
                    "subkey": item["subkey"],
                })
            else:
                disabled_path = Path(item["disabled_path"])
                original_path = Path(item["path"])
                items.append({
                    "id": item["id"],
                    "provider": "shortcut",
                    "name": item["name"],
                    "command": item.get("command", ""),
                    "source": str(original_path.parent),
                    "enabled": False,
                    "can_toggle": disabled_path.is_file(),
                    "target_exists": item.get("target_exists"),
                    "path": str(original_path),
                    "disabled_path": str(disabled_path),
                    "sha256": item["sha256"],
                    "size": item["size"],
                })
        items.sort(key=lambda item: (not item["enabled"], item["name"].casefold(), item["source"]))
        inventory = {
            "items": items,
            "summary": {
                "startup_items": len(items),
                "enabled": sum(bool(item["enabled"]) for item in items),
                "disabled": sum(not item["enabled"] for item in items),
                "broken_references": sum(item.get("target_exists") is False for item in items),
            },
        }
        metadata = self._write_inventory_cache(
            "startup-inventory.json",
            inventory,
            self.startup_cache_ttl,
        )
        return {**inventory, "inventory_cache": metadata}

    def list_services(self, *, refresh: bool = False) -> dict:
        path = self.state_dir / "services-inventory.json"
        previous = None
        if path.is_file():
            try:
                previous = json.loads(path.read_text(encoding="utf-8"))
                checked_at = datetime.fromisoformat(previous["checked_at"])
                if (
                    not refresh
                    and
                    self.services_cache_ttl > 0
                    and datetime.now(timezone.utc).timestamp() - checked_at.timestamp()
                    <= self.services_cache_ttl
                ):
                    return previous["inventory"]
            except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError):
                previous = None
        choices = self.preferences()
        preferences = choices["preferences"] if choices else dict(PREFERENCES)
        items = []
        try:
            discovered = self.services.list_services()
        except (OSError, ValueError, TypeError):
            if previous and isinstance(previous.get("inventory"), dict):
                inventory = previous["inventory"]
                return {
                    **inventory,
                    "cached": True,
                    "cache_warning": "Using the last successful service inventory.",
                }
            raise
        for item in discovered:
            protected = []
            name = item["name"].casefold()
            if name == "wsearch" and preferences["use_windows_search"]:
                protected.append("use_windows_search")
            xbox_services = {
                "xblgamesave", "xblauthmanager", "xboxnetapisvc", "xboxgipsvc"
            }
            if name in xbox_services and preferences["use_xbox"]:
                protected.append("use_xbox")
            compatibility = (
                _compatibility(
                    state="not_applicable",
                    reason="Protected because the related feature is selected as in use.",
                    source="user_preference",
                    conflicts=protected,
                )
                if protected
                else _compatibility(
                    reason="The service exists locally and can be inspected."
                )
            )
            items.append({**item, "compatibility": compatibility})
        if previous and isinstance(previous.get("inventory"), dict):
            discovered_names = {item["name"].casefold() for item in discovered}
            for item in previous["inventory"].get("items", []):
                if item.get("name", "").casefold() not in discovered_names:
                    items.append({
                        **item,
                        "observed": False,
                        "state": item.get("state") or "Not observed",
                    })
        inventory = {
            "items": items,
            "summary": {
                "services": len(items),
                "running": sum(item["state"].casefold() == "running" for item in items),
                "stopped": sum(item["state"].casefold() == "stopped" for item in items),
                "automatic": sum(
                    item["start_mode"].casefold() in ("auto", "automatic") for item in items
                ),
            },
        }
        metadata = self._write_inventory_cache(
            "services-inventory.json",
            inventory,
            self.services_cache_ttl,
        )
        return {**inventory, "inventory_cache": metadata}

    def inspect_service_live(self, name: str) -> dict:
        if not isinstance(name, str) or not name:
            raise ValueError("Provide an exact service name")
        return self.services.live_details(name)

    def set_service(self, name: str, action: str) -> dict:
        inventory = {item["name"].casefold(): item for item in self.list_services()["items"]}
        item = inventory.get(name.casefold()) if isinstance(name, str) else None
        if item is None:
            raise ValueError(f"Unknown Windows service: {name!r}")
        if action not in ("start", "stop", "disable", "enable"):
            raise ValueError("Unsupported service action")
        if (
            action in ("stop", "disable")
            and item["compatibility"]["state"] == "not_applicable"
        ):
            raise ValueError(
                f"{item['display_name']} is protected by your preferences."
            )
        self.services.set_service(item["name"], action)
        result = {"name": item["name"], "action": action}
        self._audit(
            "windows_service_changed",
            "complete",
            changes=result,
        )
        return result

    def list_visual_effects(self) -> dict:
        items = self.visual_effects.list()
        return {
            "items": items,
            "summary": {
                "effects": len(items),
                "enabled": sum(bool(item["enabled"]) for item in items),
                "disabled": sum(not item["enabled"] for item in items),
            },
        }

    def set_visual_effect(self, setting_id: str, enabled: bool) -> dict:
        if not isinstance(setting_id, str) or not isinstance(enabled, bool):
            raise ValueError("Invalid visual effect decision")
        self.visual_effects.set(setting_id, enabled)
        result = {"id": setting_id, "enabled": enabled}
        self._audit(
            "visual_effect_changed",
            "complete",
            changes=result,
        )
        return result

    def list_power_settings(self) -> dict:
        cache = self._read_inventory_cache(
            "power-inventory.json",
            self.power_cache_ttl,
        )
        if cache is not None:
            return {**cache["inventory"], "inventory_cache": cache["metadata"]}
        inventory = self.power_settings.list()
        metadata = self._write_inventory_cache(
            "power-inventory.json",
            inventory,
            self.power_cache_ttl,
        )
        return {**inventory, "inventory_cache": metadata}

    def set_power_plan(self, plan_id: str) -> dict:
        self.power_settings.set_plan(plan_id)
        self.invalidate_inventory_cache("power-inventory.json")
        result = {"plan": plan_id}
        self._audit("power_plan_changed", "complete", changes=result)
        return result

    def set_power_timeout(
        self,
        setting_id: str,
        ac_minutes: int,
        dc_minutes: int,
    ) -> dict:
        self.power_settings.set_timeout(setting_id, ac_minutes, dc_minutes)
        self.invalidate_inventory_cache("power-inventory.json")
        result = {
            "id": setting_id,
            "ac_minutes": ac_minutes,
            "dc_minutes": dc_minutes,
        }
        self._audit("power_timeout_changed", "complete", changes=result)
        return result

    def _tweak_compatibility(
        self,
        tweak: dict,
        preferences: dict[str, bool],
        build: int | None,
    ) -> dict:
        protected = _protected_tweak(tweak, preferences)
        if protected:
            return _compatibility(
                state="not_applicable",
                reason="Protected because the feature is selected as in use.",
                source="user_preference",
                conflicts=protected,
            )
        if build is not None:
            if tweak.get("min_build") is not None and build < tweak["min_build"]:
                return _compatibility(
                    state="not_applicable",
                    reason=f"Requires Windows build {tweak['min_build']} or newer; detected {build}.",
                    source="windows_build",
                )
            if tweak.get("max_build") is not None and build > tweak["max_build"]:
                return _compatibility(
                    state="not_applicable",
                    reason=f"Applies only through Windows build {tweak['max_build']}; detected {build}.",
                    source="windows_build",
                )
        if build is None and (
            tweak.get("min_build") is not None or tweak.get("max_build") is not None
        ):
            return _compatibility(
                state="unknown",
                reason="The Windows build could not be determined.",
                source="windows_build",
            )
        requires_components = tweak.get("requires_components", [])
        if requires_components:
            components = {name.casefold() for name in get_windows_components()}
            for required in requires_components:
                if required.casefold() not in components:
                    return _compatibility(
                        state="component_absent",
                        reason=f"Requires Windows component {required!r}, which is not enabled.",
                        source="component-compatibility",
                    )
        requires_services = tweak.get("requires_services", [])
        if requires_services:
            services = {name.casefold() for name in get_installed_services()}
            for required in requires_services:
                if required.casefold() not in services:
                    return _compatibility(
                        state="service_absent",
                        reason=f"Requires Windows service {required!r}, which is not installed.",
                        source="component-compatibility",
                    )
        requires_hardware = tweak.get("requires_hardware", [])
        if requires_hardware:
            capabilities = get_hardware_capabilities()
            for required in requires_hardware:
                if not capabilities.get(required.casefold(), False):
                    return _compatibility(
                        state="hardware_absent",
                        reason=f"Requires hardware capability {required!r}, which is not present.",
                        source="component-compatibility",
                    )
        requires_edition = tweak.get("requires_edition")
        if requires_edition:
            edition = get_windows_edition()
            if edition is None or requires_edition.casefold() not in edition.casefold():
                return _compatibility(
                    state="not_applicable",
                    reason=(
                        f"Requires Windows edition {requires_edition!r}; "
                        f"detected {edition!r}."
                    ),
                    source="windows_edition",
                )
        requires_policy_keys = tweak.get("requires_policy_keys", [])
        if requires_policy_keys:
            policy_keys = {name.casefold() for name in get_policy_keys()}
            for required in requires_policy_keys:
                if required.casefold() not in policy_keys:
                    return _compatibility(
                        state="policy_absent",
                        reason=f"Requires Windows policy key {required!r}, which is not present.",
                        source="component-compatibility",
                    )
        if tweak.get("confidence") == "review":
            return _compatibility(
                state="warning",
                reason="The configured behavior needs explicit review for this Windows build.",
                source="confidence",
            )
        return _compatibility(
            reason=(
                "Verified against this catalogue."
                if tweak.get("confidence") == "verified"
                else "Documented catalogue behavior."
            )
        )

    def set_startup(self, item_id: str, enabled: bool) -> dict:
        if not isinstance(enabled, bool):
            raise ValueError("Startup enabled state must be boolean")
        inventory = self.list_startup()["items"]
        item = next((entry for entry in inventory if entry["id"] == item_id), None)
        if item is None:
            raise ValueError(f"Unknown startup item: {item_id}")
        if not item["can_toggle"]:
            raise ValueError("This startup item is read-only in Windows Tweaks")
        if item["provider"] == "task":
            self.maintenance.set_startup_task(item, enabled)
        elif item["provider"] == "registry":
            disabled = self._disabled_startup()
            if enabled:
                record = next((entry for entry in disabled if entry["id"] == item_id), None)
                if record is None:
                    raise ValueError("Disabled startup data is unavailable")
                exists, _, _ = self.registry.read(record["hive"], record["subkey"], record["name"])
                if exists:
                    raise ValueError("The startup value already exists; reload before restoring it")
                self.registry.write(
                    record["hive"], record["subkey"], record["name"],
                    _decode(record["value"]), record["type"],
                )
                self._save_disabled_startup([entry for entry in disabled if entry["id"] != item_id])
            else:
                exists, value, kind = self.registry.read(item["hive"], item["subkey"], item["name"])
                if not exists or kind is None:
                    raise ValueError("The startup value changed; reload and try again")
                disabled = [entry for entry in disabled if entry["id"] != item_id]
                disabled.append({
                    "id": item_id, "name": item["name"], "command": item["command"],
                    "hive": item["hive"], "subkey": item["subkey"],
                    "value": _encode(value), "type": kind,
                    "target_exists": item.get("target_exists"),
                })
                self.registry.delete(item["hive"], item["subkey"], item["name"])
                self._save_disabled_startup(disabled)
        elif item["provider"] == "shortcut":
            disabled = self._disabled_startup()
            if enabled:
                record = next((entry for entry in disabled if entry["id"] == item_id), None)
                if record is None:
                    raise ValueError("Disabled startup data is unavailable")
                original_path = Path(record["path"])
                disabled_path = Path(record["disabled_path"])
                if original_path.exists():
                    raise ValueError("The original startup path already exists; reload and review it")
                if not disabled_path.is_file():
                    raise ValueError("The disabled startup shortcut is missing")
                digest = self._startup_file_digest(disabled_path)
                if digest != record["sha256"] or disabled_path.stat().st_size != record["size"]:
                    raise ValueError("The disabled startup shortcut changed; restore was blocked")
                disabled_path.rename(original_path)
                try:
                    self._save_disabled_startup([
                        entry for entry in disabled if entry["id"] != item_id
                    ])
                except Exception:
                    original_path.rename(disabled_path)
                    raise
            else:
                original_path = Path(item["path"])
                if not original_path.is_file():
                    raise ValueError("The startup shortcut changed; reload and try again")
                disabled_path = original_path.with_name(
                    f"{original_path.name}.windows-tweaks-disabled"
                )
                if disabled_path.exists():
                    raise ValueError("A disabled shortcut already exists for this item")
                record = {
                    "id": item_id,
                    "provider": "shortcut",
                    "name": item["name"],
                    "command": item["command"],
                    "path": str(original_path),
                    "disabled_path": str(disabled_path),
                    "sha256": self._startup_file_digest(original_path),
                    "size": original_path.stat().st_size,
                    "target_exists": item.get("target_exists"),
                }
                original_path.rename(disabled_path)
                try:
                    self._save_disabled_startup([
                        *[entry for entry in disabled if entry["id"] != item_id],
                        record,
                    ])
                except Exception:
                    disabled_path.rename(original_path)
                    raise
        else:
            raise ValueError("This startup provider cannot be changed")
        result = {"id": item_id, "enabled": enabled}
        self.invalidate_inventory_cache("startup-inventory.json")
        self._audit("startup_item_changed", "complete", changes=result)
        return result

    @staticmethod
    def _startup_file_digest(path: Path) -> str:
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            while chunk := stream.read(128 * 1024):
                digest.update(chunk)
        return digest.hexdigest()

    def list_cleanup(self, days: int = 7) -> dict:
        cache_key = f"cleanup-inventory-{days}.json"
        cache = self._read_inventory_cache(cache_key, self.cleanup_cache_ttl)
        if cache is not None:
            return {**cache["inventory"], "inventory_cache": cache["metadata"]}
        items = self.maintenance.list_cleanup(days)
        inventory = {
            "items": items,
            "summary": {
                "categories": len(items),
                "known_size_bytes": sum(item["size_bytes"] or 0 for item in items),
                "known_item_count": sum(item["item_count"] or 0 for item in items),
            },
        }
        metadata = self._write_inventory_cache(
            cache_key,
            inventory,
            self.cleanup_cache_ttl,
        )
        return {**inventory, "inventory_cache": metadata}

    def analyze_app_data(self, limit: int = 30) -> dict:
        cache_key = f"appdata-inventory-{limit}.json"
        cache = self._read_inventory_cache(cache_key, self.appdata_cache_ttl)
        if cache is not None:
            return {**cache["inventory"], "inventory_cache": cache["metadata"]}
        items = self.maintenance.analyze_app_data(limit)
        inventory = {
            "items": items,
            "summary": {
                "items": len(items),
                "total_bytes": sum(item["size_bytes"] for item in items),
                "known_cache_bytes": sum(
                    item["size_bytes"] for item in items if item["kind"] == "known-cache"
                ),
            },
        }
        metadata = self._write_inventory_cache(
            cache_key,
            inventory,
            self.appdata_cache_ttl,
        )
        return {**inventory, "inventory_cache": metadata}

    def clean(self, category_ids: list[str], days: int = 7) -> dict:
        if not isinstance(category_ids, list) or not category_ids:
            raise ValueError("Select one or more cleanup categories")
        inventory = {item["id"]: item for item in self.list_cleanup(days)["items"]}
        unknown = set(category_ids) - set(inventory)
        if unknown:
            raise ValueError(f"Unknown cleanup categories: {', '.join(sorted(unknown))}")
        unavailable = [item_id for item_id in category_ids if not inventory[item_id]["supported"]]
        if unavailable:
            raise ValueError(f"Cleanup is unavailable: {', '.join(unavailable)}")
        result = {"results": self.maintenance.clean(category_ids, days)}
        self.invalidate_inventory_cache(
            f"cleanup-inventory-{days}.json",
            "appdata-inventory-30.json",
        )
        self._audit(
            "temporary_data_cleaned",
            "complete",
            changes={"categories": category_ids, "older_than_days": days},
        )
        return result

    def apply_maintenance(self, actions: list[dict], days: int = 7) -> dict:
        if not isinstance(actions, list) or not actions:
            raise ValueError("Select one or more maintenance actions")
        results = []
        cleanup_ids = []
        for action in actions:
            kind = action.get("kind") if isinstance(action, dict) else None
            if kind == "startup":
                item_id = action.get("id")
                enabled = action.get("enabled")
                if not isinstance(item_id, str) or not isinstance(enabled, bool):
                    raise ValueError("Invalid startup maintenance action")
                try:
                    results.append({"kind": "startup", **self.set_startup(item_id, enabled)})
                except (OSError, ValueError, TypeError) as exc:
                    results.append({
                        "kind": "startup", "id": item_id, "enabled": enabled,
                        "status": "failed", "error": str(exc),
                    })
            elif kind == "cleanup":
                item_id = action.get("id")
                if not isinstance(item_id, str):
                    raise ValueError("Invalid cleanup maintenance action")
                cleanup_ids.append(item_id)
            else:
                raise ValueError("Unknown maintenance action")
        if cleanup_ids:
            try:
                for result in self.clean(cleanup_ids, days)["results"]:
                    results.append({"kind": "cleanup", **result, "status": "complete"})
            except (OSError, ValueError, TypeError) as exc:
                for item_id in cleanup_ids:
                    results.append({
                        "kind": "cleanup", "id": item_id,
                        "status": "failed", "error": str(exc),
                    })
        return {"results": results}
