"""Operations for applying and querying registry tweaks."""

import json
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional

from ..core.registry import (
    HKEY_CURRENT_USER,
    HKEY_LOCAL_MACHINE,
    Registry,
    RegistryValue,
)


@dataclass
class RegistryTweak:
    """Represents a registry-based tweak with typed hive."""

    id: str
    description: str
    category: str
    hive: int
    subkey: str
    values: List[Dict[str, Any]] = field(default_factory=list)
    note: Optional[str] = None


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

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "description": self.description,
            "category": self.category,
            "status": self.status.value,
            "current_value": self.current_value,
            "desired_value": self.desired_value,
            "error": self.error,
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

    def get_desired_value(self, value_name: str) -> Any:
        """Get the desired value for a specific value name."""
        for v in self.values:
            if v["name"] == value_name:
                return v["value"]
        return None


def _get_registry() -> Registry:
    """Get a registry instance with appropriate hive."""
    # Determine hive based on tweak category
    return Registry(HKEY_LOCAL_MACHINE)


def apply_tweak(tweak: RegistryTweak) -> TweakResult:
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

    try:
        registry = _get_registry()

        # Ensure the parent key exists
        if not registry.exists(tweak.subkey):
            if not registry.create_key(tweak.subkey):
                result.status = TweakStatus.FAILED
                result.error = f"Failed to create key: {tweak.subkey}"
                return result

        # Apply each value
        for value_def in tweak.values:
            value_name = value_def["name"]
            desired = value_def["value"]
            vtype = value_def.get("type", 1)  # Default REG_SZ

            current = registry.get_value(tweak.subkey, value_name)

            if current is None:
                # Value doesn't exist, create it
                if not registry.set_value(
                    tweak.subkey, value_name, desired, vtype
                ):
                    result.status = TweakStatus.FAILED
                    result.error = f"Failed to set {value_name}"
                    return result
                result.desired_value = desired
            elif current.data == desired:
                # Already set correctly
                result.status = TweakStatus.ALREADY_SET
                result.current_value = current.data
                result.desired_value = desired
            else:
                # Value exists but has different data, update it
                if not registry.set_value(
                    tweak.subkey, value_name, desired, vtype
                ):
                    result.status = TweakStatus.FAILED
                    result.error = f"Failed to update {value_name}"
                    return result
                result.desired_value = desired

        result.status = TweakStatus.APPLIED

    except Exception as e:
        result.status = TweakStatus.FAILED
        result.error = str(e)

    return result


def apply_tweaks(tweaks: List[RegistryTweak]) -> List[TweakResult]:
    """Apply multiple tweaks and collect results."""
    return [apply_tweak(t) for t in tweaks]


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
        status=TweakStatus.APPLIED,  # Query doesn't change state
    )

    try:
        registry = _get_registry()

        for value_def in tweak.values:
            value_name = value_def["name"]
            desired = value_def["value"]

            current = registry.get_value(tweak.subkey, value_name)

            if current is None:
                result.current_value = None
            else:
                result.current_value = current.data

            result.desired_value = desired

    except Exception as e:
        result.status = TweakStatus.FAILED
        result.error = str(e)

    return result


def query_tweaks(tweaks: List[RegistryTweak]) -> List[TweakResult]:
    """Query multiple tweaks and collect results."""
    return [query_tweak(t) for t in tweaks]


def _results_to_dict(results: List[TweakResult]) -> List[Dict[str, Any]]:
    """Convert a list of TweakResult to dictionaries."""
    return [r.to_dict() for r in results]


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
            json.dump(_results_to_dict(results), f, indent=2, ensure_ascii=False)
        return True
    except Exception as e:
        print(f"Failed to save results: {e}")
        return False


def load_results(input_path: Path) -> List[TweakResult]:
    """Load tweak results from a JSON file.

    Args:
        input_path: Path to the JSON file.

    Returns:
        List of TweakResult objects.
    """
    try:
        with open(input_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return [TweakResult(**item) for item in data]
    except Exception as e:
        print(f"Failed to load results: {e}")
        return []
