"""The operations shared by the CLI and future GUI."""

from __future__ import annotations

import base64
import binascii
import fnmatch
import json
import os
import re
import tempfile
from datetime import datetime
from importlib.resources import files
from pathlib import Path
from typing import Any

import yaml

from .windows import Appx, Registry


REGISTRY_TYPES = {
    "REG_SZ": 1, "REG_EXPAND_SZ": 2, "REG_BINARY": 3,
    "REG_DWORD": 4, "REG_MULTI_SZ": 7, "REG_QWORD": 11,
}
HIVES = {"HKEY_CURRENT_USER", "HKEY_LOCAL_MACHINE"}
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

PREFERENCE_TWEAKS = {
    "use_onedrive": {"privacy_onedrive_backup"},
    "use_teams": {"privacy_teams_autostart"},
    "use_windows_search": {"privacy_cortana", "privacy_search_indexing", "perf_search_service"},
    "use_windows_update": {"perf_update_autodownload"},
    "use_copilot": {"privacy_copilot"},
}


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
        "use_windows_update": "\\windowsupdate" in subkey,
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
    ) -> None:
        self.config_path = Path(config_path) if config_path is not None else _data_file("tweaks.yaml")
        self.state_dir = Path(state_dir) if state_dir is not None else Path(
            os.environ.get("WT_STATE_DIR", str(Path.home() / ".config" / "windows-tweaks" / "refactor"))
        )
        self._registry = registry
        self._appx = appx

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
        if validate_selections:
            tweaks, disabled = self._selected(tweak_ids)
            if disabled:
                raise ValueError(f"Disabled tweaks cannot be selected: {', '.join(disabled)}")
            self._check_tweak_preferences(tweaks, prefs)
        if apps and validate_selections:
            patterns = self._appx_protection()
            for name in apps:
                if (_user_protected_app(name, prefs)
                    or any(fnmatch.fnmatchcase(name.casefold(), pattern.casefold()) for pattern in patterns)):
                    raise ValueError(f"AppX package is protected by your preferences or system policy: {name}")
        return {"version": 1, "preferences": prefs,
                "selected_tweak_ids": list(tweak_ids), "selected_appx_names": list(apps)}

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
        tweaks, disabled = self._selected(None)
        return {"tweaks": [
            {"id": tweak["id"], "description": tweak["description"], "category": tweak["category"],
             "hive": tweak["hive"], "subkey": tweak["subkey"],
             "values": [{**value, "value": _encode(value["value"])} for value in tweak["values"]],
             "note": tweak.get("note"), "protected_by": _protected_tweak(tweak, prefs)}
            for tweak in tweaks
        ], "skipped_disabled": disabled}

    def _selected(self, selected_ids: list[str] | None) -> tuple[list[dict], list[str]]:
        definitions = _yaml(self.config_path).get("tweaks")
        if not isinstance(definitions, list):
            raise ValueError("Configuration tweaks must be a list")
        if selected_ids is not None and (
            not isinstance(selected_ids, list) or not all(isinstance(item, str) for item in selected_ids)
        ):
            raise ValueError("Selected tweak IDs must be a list of strings")
        known, active, disabled, writes = set(), [], [], {}
        selected = set(selected_ids) if selected_ids is not None else None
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
            if item.get("hive") not in HIVES:
                raise ValueError(f"Tweak {tweak_id} has an unsupported hive")
            values = item.get("values")
            if not isinstance(values, list) or not values:
                raise ValueError(f"Tweak {tweak_id} has no registry values")
            for value in values:
                _validate_value(tweak_id, value)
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
              include_appx_manifest: bool = True) -> dict:
        choices = self._require_preferences()
        if all_registry and selected_ids is not None:
            raise ValueError("A registry profile cannot be combined with all-registry inspection")
        if selected_ids is None:
            selected_ids = choices["selected_tweak_ids"]
        inspect_registry = all_registry or not all_appx
        inspect_appx = all_appx or not all_registry
        tweaks, disabled = self._selected(None if all_registry else selected_ids) if inspect_registry else ([], [])
        if not all_registry:
            self._check_tweak_preferences(tweaks, choices["preferences"])
        results = []
        differing_status = "differs" if all_registry else "pending"
        for tweak in tweaks:
            values = []
            result = {"id": tweak["id"], "hive": tweak["hive"], "subkey": tweak["subkey"]}
            if all_registry:
                result.update(selected_for_apply=tweak["id"] in selected_ids,
                              protected_by=_protected_tweak(tweak, choices["preferences"]))
            try:
                for value in tweak["values"]:
                    exists, current, kind = self.registry.read(
                        tweak["hive"], tweak["subkey"], value["name"]
                    )
                    desired_type = REGISTRY_TYPES[value.get("type", "REG_SZ")]
                    current_encoded, desired_encoded = _encode(current), _encode(value["value"])
                    values.append({
                        "name": value["name"], "exists": exists,
                        "current": current_encoded, "current_type": kind,
                        "desired": desired_encoded, "desired_type": desired_type,
                        "status": "already_set" if exists and current_encoded == desired_encoded
                        and kind == desired_type else differing_status,
                    })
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
            packages = self.list_appx(include_manifest=all_appx and include_appx_manifest)["packages"]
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
            output["registry"] = {"summary": _registry_summary(results, disabled, inspection=all_registry),
                                  "results": results,
                                  "skipped_disabled": disabled, "backup_path": None}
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
        snapshot = {"format": "windows-tweaks-registry-1", "values": entries}
        _snapshot_entries(snapshot)
        payload = json.dumps(snapshot, indent=2)
        backup_dir = self.state_dir / "backups"
        backup_dir.mkdir(parents=True, exist_ok=True)
        directory = Path(tempfile.mkdtemp(prefix=datetime.now().strftime("%Y-%m-%d_%H-%M-%S_"), dir=backup_dir))
        temporary = directory / "state.json.tmp"
        with temporary.open("x", encoding="utf-8") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, directory / "state.json")
        return str(directory)

    def apply(self, selected_ids: list[str] | None = None, dry_run: bool = False,
              expected: dict | None = None) -> dict:
        plan = self.query(selected_ids)
        if dry_run:
            return {**plan, "dry_run": True}
        if expected is not None and plan != expected:
            raise ValueError("Selected changes or their current state changed; review and rerun apply")
        if any(item["status"] == "failed" for section in plan.values() for item in section["results"]):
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
            return {**plan, "dry_run": False}
        tweaks, _ = self._selected([item["id"] for item in plan["registry"]["results"]])
        backup = self._backup(tweaks) if tweaks else None
        results = []
        for tweak in tweaks:
            changed = False
            values = []
            result = {"id": tweak["id"], "hive": tweak["hive"], "subkey": tweak["subkey"]}
            for value in tweak["values"]:
                try:
                    exists, current, kind = self.registry.read(tweak["hive"], tweak["subkey"], value["name"])
                    desired_type = REGISTRY_TYPES[value.get("type", "REG_SZ")]
                    if not exists or current != value["value"] or kind != desired_type:
                        self.registry.write(tweak["hive"], tweak["subkey"], value["name"],
                                            value["value"], desired_type)
                        changed = True
                        values.append({"name": value["name"], "status": "applied"})
                    else:
                        values.append({"name": value["name"], "status": "already_set"})
                except (OSError, ValueError, TypeError) as exc:
                    values.append({"name": value["name"], "status": "failed", "error": str(exc)})
                    values.extend({"name": remaining["name"], "status": "skipped"}
                                  for remaining in tweak["values"][len(values):])
                    result.update(status="failed", error=str(exc), values=values)
                    break
            else:
                result.update(status="applied" if changed else "already_set", values=values)
            results.append(result)
        plan["registry"]["backup_path"] = backup
        plan["registry"]["results"] = results
        plan["registry"]["summary"] = _registry_summary(results, plan["registry"]["skipped_disabled"])
        pending_apps = [item for item in plan["appx"]["results"] if item["status"] == "pending"]
        if any(item["status"] == "failed" for item in results):
            for item in pending_apps:
                item.update(status="skipped", error="Registry changes failed")
        elif pending_apps:
            try:
                packages = self.list_appx()["packages"]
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
                            item["status"] = "removed"
                        except OSError as exc:
                            item.update(status="failed", error=str(exc))
        plan["appx"]["summary"] = _appx_summary(plan["appx"]["results"])
        return {**plan, "dry_run": False}

    def list_backups(self) -> dict:
        directory = self.state_dir / "backups"
        if not directory.exists():
            return {"backups": []}
        return {"backups": [
            {"path": str(path), "complete": (path / "state.json").is_file()}
            for path in sorted(directory.iterdir(), reverse=True) if path.is_dir()
        ]}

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
        return {"scope": "registry", "backup_path": str(path), "restored": True}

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
                  *, include_manifest: bool = False) -> dict:
        if category not in ("all", "recommended", "candidate", "protected", "other", "selected"):
            raise ValueError(f"Unknown AppX category: {category}")
        patterns = self._appx_protection()
        recommendations, review = self._appx_patterns()
        choices = self.preferences() if preferences is None else None
        prefs = self._preferences(preferences if preferences is not None else
                                  choices["preferences"] if choices else None)
        selected = {name.casefold() for name in choices["selected_appx_names"]} if choices else set()
        results = []
        packages = self.appx.list(include_manifest=True) if include_manifest else self.appx.list()
        for package in packages:
            name = package["name"]
            system = any(fnmatch.fnmatchcase(name.casefold(), pattern.casefold()) for pattern in patterns)
            user = _user_protected_app(name, prefs)
            recommendation = next((item for item in recommendations
                                   if fnmatch.fnmatchcase(name.casefold(), item["pattern"].casefold())), None)
            candidate = next((item for item in review
                              if fnmatch.fnmatchcase(name.casefold(), item["pattern"].casefold())), None)
            classification = ("protected" if system or user else "recommended" if recommendation
                              else "candidate" if candidate else "other")
            if category == "all" or classification == category or (
                category == "selected" and name.casefold() in selected
            ):
                results.append({**package, "classification": classification,
                                "description": (recommendation["description"] if recommendation and not system
                                                and not user else candidate["description"] if candidate else name),
                                "protected_by": "system" if system else "preference" if user else None,
                                "selected_for_removal": name.casefold() in selected})
        return {"packages_found": len(results), "packages": results}
