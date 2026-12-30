"""Central, presentation-independent operations for Windows Tweaks v2."""

import json
import sysconfig
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import yaml

from .appx import AppxManager
from .core.registry import HKEY_CURRENT_USER, HKEY_LOCAL_MACHINE
from .profile import ProfileGenerator, UserPreferences
from .registry.operations import (
    RegistryTweak,
    _json_value,
    apply_tweaks_with_backup,
    query_tweaks,
)
from .state import StateManager


PROFILE_PREFERENCES = (
    "use_copilot",
    "use_teams",
    "use_onedrive",
    "use_windows_search",
    "use_windows_update",
    "disable_all_telemetry",
    "domain_joined",
    "aggressive_mode",
)


def _bundled_config(name: str) -> Path:
    source = Path(__file__).resolve().parents[2] / "config" / name
    installed = Path(sysconfig.get_path("data")) / "share" / "windows-tweaks" / "config" / name
    for path in (source, installed):
        if path.is_file():
            return path
    raise FileNotFoundError(f"Bundled configuration not found: {name}")


def _read_yaml(path: Path) -> dict:
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ValueError(f"Invalid YAML in {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError(f"Expected a YAML mapping in {path}")
    return data


def _read_profile(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("A generated profile must be a JSON object")
    selected = data.get("selected_tweak_ids")
    excluded = data.get("excluded_tweak_ids", [])
    if not isinstance(selected, list) or not all(isinstance(item, str) for item in selected):
        raise ValueError("Profile selected_tweak_ids must be a list of strings")
    if not isinstance(excluded, list) or not all(isinstance(item, str) for item in excluded):
        raise ValueError("Profile excluded_tweak_ids must be a list of strings")
    if set(selected) & set(excluded):
        raise ValueError("Profile includes tweaks in both selected and excluded lists")
    return data


def _validate_value(tweak: RegistryTweak, value: dict) -> None:
    name = value.get("name")
    if not isinstance(name, str) or "value" not in value:
        raise ValueError(f"Tweak {tweak.id} has an invalid value definition")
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
        raise ValueError(f"Tweak {tweak.id}, value {name}: invalid data or registry type {kind!r}")


def _json_data(value: Any) -> Any:
    return json.loads(json.dumps(value, default=_json_value))


class TweaksService:
    """Operations shared by the v2 CLI and future GUI."""

    def __init__(self, config_path: Optional[Path] = None):
        self.config_path = Path(config_path) if config_path is not None else _bundled_config("tweaks.yaml")

    def _tweaks(self, profile_path: Optional[Path] = None) -> Tuple[List[RegistryTweak], List[str]]:
        data = _read_yaml(self.config_path)
        definitions = data.get("tweaks")
        if not isinstance(definitions, list):
            raise ValueError("Configuration tweaks must be a list")
        hives = {"HKEY_LOCAL_MACHINE": HKEY_LOCAL_MACHINE, "HKEY_CURRENT_USER": HKEY_CURRENT_USER}
        tweaks = []
        seen = set()
        for item in definitions:
            if not isinstance(item, dict):
                raise ValueError("Each tweak must be a mapping")
            tweak_id = item.get("id")
            if not isinstance(tweak_id, str) or not tweak_id or tweak_id in seen:
                raise ValueError(f"Missing or duplicate tweak ID: {tweak_id!r}")
            seen.add(tweak_id)
            if not all(isinstance(item.get(key), str) and item[key] for key in ("description", "category", "subkey")):
                raise ValueError(f"Tweak {tweak_id} is missing required fields")
            hive = item.get("hive")
            if hive not in hives:
                raise ValueError(f"Tweak {tweak_id} has unsupported hive {hive!r}")
            values = item.get("values")
            if not isinstance(values, list) or not all(isinstance(value, dict) for value in values):
                raise ValueError(f"Tweak {tweak_id} values must be a list of mappings")
            disabled = item.get("disabled", False)
            if not isinstance(disabled, bool):
                raise ValueError(f"Tweak {tweak_id} disabled must be a boolean")
            tweaks.append(RegistryTweak(
                id=tweak_id,
                description=item["description"],
                category=item["category"],
                hive=hives[hive],
                subkey=item["subkey"],
                values=values,
                note=item.get("note"),
                disabled=disabled,
            ))

        if profile_path is not None:
            profile = _read_profile(Path(profile_path))
            selected = set(profile["selected_tweak_ids"])
            unknown = sorted((selected | set(profile.get("excluded_tweak_ids", []))) - seen)
            if unknown:
                raise ValueError(f"Profile contains unknown tweak IDs: {', '.join(unknown)}")
            tweaks = [tweak for tweak in tweaks if tweak.id in selected]

        disabled = [tweak.id for tweak in tweaks if tweak.disabled]
        enabled = [tweak for tweak in tweaks if not tweak.disabled]
        for tweak in enabled:
            if not tweak.values:
                raise ValueError(f"Tweak {tweak.id} has no registry values")
        return enabled, disabled

    def query(self, profile_path: Optional[Path] = None) -> dict:
        tweaks, disabled = self._tweaks(profile_path)
        results = query_tweaks(tweaks)
        return _json_data({
            "scope": "registry",
            "results": [result.to_dict() for result in results],
            "skipped_disabled": disabled,
        })

    def apply(self, profile_path: Optional[Path] = None, dry_run: bool = False) -> dict:
        tweaks, disabled = self._tweaks(profile_path)
        writes = {}
        for tweak in tweaks:
            for value in tweak.values:
                _validate_value(tweak, value)
                key = (tweak.hive, tweak.subkey.casefold(), value["name"].casefold())
                desired = (value.get("type", "REG_SZ"), value["value"])
                if key in writes and writes[key][1] != desired:
                    raise ValueError(f"Tweaks {writes[key][0]} and {tweak.id} specify conflicting registry values")
                writes[key] = (tweak.id, desired)
        if dry_run:
            results, backup = query_tweaks(tweaks), None
        else:
            results, backup = apply_tweaks_with_backup(tweaks)
        return _json_data({
            "scope": "registry",
            "dry_run": dry_run,
            "backup_path": backup,
            "results": [result.to_dict() for result in results],
            "skipped_disabled": disabled,
        })

    def generate_profile(self, preferences: Optional[Dict[str, bool]] = None) -> dict:
        preferences = preferences or {}
        unknown = set(preferences) - set(PROFILE_PREFERENCES)
        if unknown:
            raise ValueError(f"Unsupported profile preferences: {', '.join(sorted(unknown))}")
        if any(not isinstance(value, bool) for value in preferences.values()):
            raise ValueError("Profile preferences must be boolean")
        generator = ProfileGenerator()
        generator.preferences = UserPreferences(**preferences)
        profile = generator.generate_profile().to_dict()
        profile["preferences"] = {
            key: profile["preferences"][key] for key in PROFILE_PREFERENCES
        }
        return profile

    def _appx_manager(self) -> AppxManager:
        safe_path = _bundled_config("appx-safe-removal.yaml")
        protected_path = _bundled_config("appx-protected.yaml")
        packages = _read_yaml(safe_path).get("packages")
        if not isinstance(packages, list) or not packages or not all(
            isinstance(item, dict) and isinstance(item.get("name"), str) and item["name"]
            and isinstance(item.get("family", ""), str)
            and isinstance(item.get("description", item["name"]), str)
            for item in packages
        ):
            raise ValueError("Invalid AppX removal allowlist")
        paths = [protected_path, Path.home() / ".config" / "windows-tweaks" / "appx-protected.yaml"]
        protection = []
        for path in paths:
            try:
                patterns = _read_yaml(path).get("patterns")
            except FileNotFoundError:
                if path == protected_path:
                    raise
                continue
            if not isinstance(patterns, list) or not all(
                isinstance(pattern, str) and pattern for pattern in patterns
            ) or (path == protected_path and not patterns):
                raise ValueError(f"Invalid AppX protection patterns in {path}")
            protection.extend(patterns)
        manager = AppxManager()
        manager.BLOATWARE_PACKAGES = [
            {"name": item["name"], "family": item.get("family", ""),
             "description": item.get("description", item["name"])}
            for item in packages
        ]
        manager.PROTECTED_PATTERNS = list(dict.fromkeys(protection))
        return manager

    def list_appx(self, category: str = "all", online: bool = False) -> dict:
        if category not in ("all", "bloatware", "protected", "preserved", "other"):
            raise ValueError(f"Unknown AppX category: {category}")
        manager = self._appx_manager()
        packages = []
        for package in manager.list_all_packages():
            classification = manager.classify_package(package)
            if category != "all" and classification != category:
                continue
            packages.append({
                "name": package.name,
                "family": package.family,
                "publisher": package.publisher,
                "version": package.version,
                "architecture": package.architecture,
                "install_location": package.install_location,
                "classification": classification,
                "description": manager.description_for(package, online=online),
            })
        return {"packages": packages}

    def remove_appx(self, package_name: str) -> dict:
        manager = self._appx_manager()
        matches = [
            package for package in manager.list_all_packages()
            if package.name.casefold() == package_name.casefold()
        ]
        if not matches:
            raise ValueError(f"AppX package not found: {package_name}")
        package = matches[0]
        if manager.is_protected(package):
            raise ValueError(f"AppX package is protected: {package.name}")
        result = manager.remove_package(package.name)
        return {
            "name": result.name,
            "status": result.status.value,
            "error": result.error,
            "backup_available": False,
        }

    def remove_bloatware(self) -> dict:
        manager = self._appx_manager()
        results = []
        seen = set()
        for package in manager.list_bloatware_packages():
            if package.name.casefold() in seen:
                continue
            seen.add(package.name.casefold())
            result = manager.remove_package(package.name)
            results.append({
                "name": result.name,
                "status": result.status.value,
                "error": result.error,
            })
        return {"results": results, "backup_available": False}

    def list_backups(self) -> dict:
        return {"backups": StateManager().list_backups()}

    def restore_backup(self, backup_path: Path) -> dict:
        StateManager().restore(str(backup_path))
        return {"scope": "registry", "backup_path": str(backup_path), "restored": True}

    def save_query(self, path: Path, profile_path: Optional[Path] = None) -> dict:
        result = self.query(profile_path)
        path.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
        return {"output_path": str(path), **result}

    def load_query(self, path: Path) -> dict:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, list):
            data = {"results": data}
        if (
            not isinstance(data, dict)
            or not isinstance(data.get("results"), list)
            or not all(isinstance(item, dict) for item in data["results"])
        ):
            raise ValueError("Expected a query result object or list")
        return data
