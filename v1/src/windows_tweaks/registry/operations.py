"""Operations for applying and querying registry tweaks."""

import base64
import binascii
import json
import sys
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional

from ..core.registry import (
    HKEY_CURRENT_USER,
    HKEY_LOCAL_MACHINE,
    Registry,
    _registry_value_type,
)
from ..state import StateManager, TransactionLog


class TweakStatus(Enum):
    """Status of a tweak operation."""

    PENDING = "pending"
    APPLIED = "applied"
    SKIPPED = "skipped"
    FAILED = "failed"
    ALREADY_SET = "already_set"


@dataclass
class TweakResult:
    """Result of applying or querying a single tweak."""

    id: str
    description: str
    category: str
    status: TweakStatus
    current_value: Any = None
    desired_value: Any = None
    error: Optional[str] = None
    values: Optional[List[Dict[str, Any]]] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "description": self.description,
            "category": self.category,
            "status": self.status.value,
            "current_value": self.current_value,
            "desired_value": self.desired_value,
            "error": self.error,
            "values": self.values,
        }


@dataclass
class RegistryTweak:
    """Represents a registry-based tweak."""

    id: str
    description: str
    category: str
    hive: int
    subkey: str
    values: List[Dict[str, Any]] = field(default_factory=list)
    note: Optional[str] = None
    disabled: bool = False

# Module-level state manager for transaction logging
_state_manager = StateManager()


class BackupError(Exception):
    """Registry changes were not started because backup creation failed."""


def _read_registry_value(registry: Registry, subkey: str, name: str):
    value = registry.get_value(subkey, name)
    if value is None and registry.last_error not in (2, 3):
        raise OSError(f"Cannot read {subkey}\\{name} (Win32 error {registry.last_error})")
    return value


def backup_tweaks(tweaks: List[RegistryTweak]) -> str:
    """Capture all affected registry values before any writes."""
    entries = []
    seen = set()
    registries = {}
    for tweak in tweaks:
        if tweak.disabled:
            continue
        if tweak.hive not in (HKEY_CURRENT_USER, HKEY_LOCAL_MACHINE):
            raise ValueError(f"Unsupported registry hive: {tweak.hive}")
        if tweak.hive not in registries:
            registries[tweak.hive] = Registry(tweak.hive)
        registry = registries[tweak.hive]
        for value_def in tweak.values:
            name = value_def["name"]
            key = (tweak.hive, tweak.subkey.casefold(), name.casefold())
            if key in seen:
                continue
            seen.add(key)
            value = _read_registry_value(registry, tweak.subkey, name)
            entry = {
                "hive": tweak.hive,
                "subkey": tweak.subkey,
                "name": name,
                "exists": value is not None,
            }
            if value is not None:
                data = value.data
                if isinstance(data, bytes):
                    entry["encoding"] = "base64"
                    data = base64.b64encode(data).decode("ascii")
                entry["data"] = data
                entry["type"] = value.vtype
            entries.append(entry)
    return _state_manager.backup({"version": 1, "kind": "registry", "values": entries})


def restore_registry_snapshot(snapshot: dict) -> None:
    """Restore a validated snapshot; old and malformed backups are rejected."""
    if not isinstance(snapshot, dict) or snapshot.get("version") != 1 or snapshot.get("kind") != "registry":
        raise ValueError("Unsupported backup format; this is not a restorable registry snapshot")
    entries = snapshot.get("values")
    if not isinstance(entries, list):
        raise ValueError("Invalid registry backup values")
    decoded = []
    for entry in entries:
        if (
            not isinstance(entry, dict)
            or entry.get("hive") not in (HKEY_CURRENT_USER, HKEY_LOCAL_MACHINE)
            or not isinstance(entry.get("subkey"), str)
            or not isinstance(entry.get("name"), str)
            or not isinstance(entry.get("exists"), bool)
        ):
            raise ValueError("Invalid registry backup entry")
        data = entry.get("data")
        if entry["exists"]:
            if "data" not in entry or not isinstance(entry.get("type"), int):
                raise ValueError("Registry backup is missing value data or type")
            encoding = entry.get("encoding")
            if encoding == "base64":
                try:
                    data = base64.b64decode(data, validate=True)
                except (ValueError, TypeError, binascii.Error) as exc:
                    raise ValueError("Invalid binary data in registry backup") from exc
            elif encoding is not None:
                raise ValueError("Unknown registry backup encoding")
        decoded.append((entry, data))

    registries = {}
    for entry, data in decoded:
        hive = entry["hive"]
        if hive not in registries:
            registries[hive] = Registry(hive)
        registry = registries[hive]
        subkey, name = entry["subkey"], entry["name"]
        if entry["exists"]:
            if not registry.set_value(subkey, name, data, entry["type"]):
                raise OSError(f"Cannot restore {subkey}\\{name} (Win32 error {registry.last_error})")
        elif _read_registry_value(registry, subkey, name) is not None:
            if not registry.delete_value(subkey, name):
                raise OSError(f"Cannot delete {subkey}\\{name} (Win32 error {registry.last_error})")


def _log_transaction(
    operation: str,
    config_file: str,
    status: str,
    changes: List[str],
    errors: List[str],
    backup_path: Optional[str] = None,
) -> None:
    """Log a transaction event to the audit log."""
    log = TransactionLog(
        timestamp=datetime.now().isoformat(),
        operation=operation,
        config_file=config_file,
        backup_path=backup_path,
        status=status,
        changes=changes,
        errors=errors,
    )
    _state_manager.log_transaction(log)


def _apply_tweak(tweak: RegistryTweak, backup_path: Optional[str] = None) -> TweakResult:
    """Apply a single registry tweak.

    Args:
        tweak: The tweak to apply.

    Returns:
        TweakResult indicating success or failure.
    """
    result = TweakResult(
        id=tweak.id,
        description=tweak.description,
        category=tweak.category,
        status=TweakStatus.PENDING,
    )

    if tweak.disabled:
        result.status = TweakStatus.SKIPPED
        result.error = "Tweak is disabled"
        return result

    changes: List[str] = []
    errors: List[str] = []

    try:
        registry = Registry(tweak.hive)

        # Ensure the parent key exists
        if not registry.exists(tweak.subkey):
            if not registry.create_key(tweak.subkey):
                raise OSError(
                    f"Failed to create key: {tweak.subkey}"
                    f" (Win32 error {registry.last_error})"
                )

        changed = False
        # Apply each value
        for value_def in tweak.values:
            value_name = value_def["name"]
            desired = value_def["value"]
            vtype = value_def.get("type", 1)  # Default REG_SZ

            current = _read_registry_value(registry, tweak.subkey, value_name)

            if current is None:
                # Value doesn't exist, create it
                if not registry.set_value(
                    tweak.subkey, value_name, desired, vtype
                ):
                    raise OSError(
                        f"Failed to set {value_name}"
                        f" (Win32 error {registry.last_error})"
                    )
                result.desired_value = desired
                changes.append(f"Created {value_name}={desired}")
                changed = True
            elif current.data == desired and current.vtype == _registry_value_type(vtype, desired):
                # Already set correctly
                result.status = TweakStatus.ALREADY_SET
                result.current_value = current.data
                result.desired_value = desired
                changes.append(f"{value_name} already at {desired}")
            else:
                # Value exists but has different data, update it
                if not registry.set_value(
                    tweak.subkey, value_name, desired, vtype
                ):
                    raise OSError(
                        f"Failed to update {value_name}"
                        f" (Win32 error {registry.last_error})"
                    )
                result.desired_value = desired
                changes.append(f"Updated {value_name}={desired}")
                changed = True

        result.status = TweakStatus.APPLIED if changed else TweakStatus.ALREADY_SET

    except Exception as e:
        result.status = TweakStatus.FAILED
        result.error = str(e)
        errors.append(str(e))

    # Log the transaction
    _log_transaction("apply", tweak.id, result.status.value, changes, errors, backup_path)

    return result


def apply_tweaks_with_backup(tweaks: List[RegistryTweak]) -> tuple[List[TweakResult], Optional[str]]:
    """Back up all enabled tweaks before applying any of them."""
    if not any(not tweak.disabled for tweak in tweaks):
        return [_apply_tweak(tweak) for tweak in tweaks], None
    try:
        backup_path = backup_tweaks(tweaks)
    except (OSError, ValueError, TypeError) as exc:
        raise BackupError(str(exc)) from exc
    return [_apply_tweak(tweak, backup_path) for tweak in tweaks], backup_path


def apply_tweak(tweak: RegistryTweak) -> TweakResult:
    """Back up and apply a single tweak."""
    results, _ = apply_tweaks_with_backup([tweak])
    return results[0]


def apply_tweaks(tweaks: List[RegistryTweak]) -> List[TweakResult]:
    """Back up and apply multiple tweaks."""
    results, _ = apply_tweaks_with_backup(tweaks)
    return results


def query_tweak(tweak: RegistryTweak) -> TweakResult:
    """Query the current value of a tweak.

    Args:
        tweak: The tweak to query.

    Returns:
        TweakResult with current values.
    """
    result = TweakResult(
        id=tweak.id,
        description=tweak.description,
        category=tweak.category,
        status=TweakStatus.PENDING,
    )

    changes: List[str] = []
    errors: List[str] = []

    try:
        registry = Registry(tweak.hive)

        all_match = True
        value_results = []
        for value_def in tweak.values:
            value_name = value_def["name"]
            desired = value_def["value"]
            desired_type = _registry_value_type(value_def.get("type", 1), desired)

            current = _read_registry_value(registry, tweak.subkey, value_name)

            if current is None:
                all_match = False
                changes.append(f"{value_name} not set")
            else:
                changes.append(f"{value_name}={current.data}")
                if current.data != desired or current.vtype != desired_type:
                    all_match = False
            value_results.append({
                "name": value_name,
                "current_value": current.data if current is not None else None,
                "desired_value": desired,
                "exists": current is not None,
                "current_type": current.vtype if current is not None else None,
                "desired_type": desired_type,
            })

        result.values = value_results
        if len(value_results) == 1:
            result.current_value = value_results[0]["current_value"]
        else:
            result.current_value = {value["name"]: value["current_value"] for value in value_results}
        result.desired_value = [v["value"] for v in tweak.values]
        result.status = TweakStatus.ALREADY_SET if all_match else TweakStatus.PENDING

    except Exception as e:
        result.status = TweakStatus.FAILED
        result.error = str(e)
        errors.append(str(e))

    # Log the transaction
    _log_transaction("query", tweak.id, result.status.value, changes, errors)

    return result


def query_tweaks(tweaks: List[RegistryTweak]) -> List[TweakResult]:
    """Query multiple tweaks and collect results."""
    return [query_tweak(t) for t in tweaks]


def _results_to_dict(results: List[TweakResult]) -> List[Dict[str, Any]]:
    """Convert a list of TweakResult to dictionaries."""
    return [r.to_dict() for r in results]


def _json_value(value: Any) -> Any:
    if isinstance(value, bytes):
        return {"encoding": "base64", "data": base64.b64encode(value).decode("ascii")}
    raise TypeError(f"Cannot serialize {type(value).__name__} as JSON")


def save_results(
    results: List[TweakResult], output_path: Path
) -> bool:
    """Save tweak results to a JSON file.

    Args:
        results: The results to save.
        output_path: Where to write the JSON file.

    Returns:
        True on success.
    """
    try:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(_results_to_dict(results), f, indent=2, ensure_ascii=False, default=_json_value)
        return True
    except Exception as e:
        print(f"Failed to save results: {e}", file=sys.stderr)
        return False


def load_results(input_path: Path) -> List[TweakResult]:
    """Load tweak results from a JSON file.

    Args:
        input_path: Path to the JSON file.

    Returns:
        List of TweakResult objects.
    """
    with open(input_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise ValueError("Expected a list of tweak results")
    return [TweakResult(**{**item, "status": TweakStatus(item["status"])}) for item in data]
