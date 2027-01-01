"""Formatting shared by the text and desktop interfaces."""

import json
from typing import Any

from .service import REGISTRY_TYPES


def text(value: Any) -> str:
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)
    return "" if value is None else str(value)


def registry_value_text(detail: dict) -> tuple[str, str]:
    kinds = {number: name for name, number in REGISTRY_TYPES.items()}
    current_type = kinds.get(detail["current_type"], str(detail["current_type"]))
    desired_type = kinds.get(detail["desired_type"], str(detail["desired_type"]))
    current = f"{text(detail['current'])} ({current_type})" if detail["exists"] else "(not set)"
    return current, f"{text(detail['desired'])} ({desired_type})"
