"""Registry-based tweaks for Windows hardening."""

from .operations import (
    RegistryTweak,
    TweakResult,
    apply_tweak,
    apply_tweaks,
    load_results,
    query_tweak,
    query_tweaks,
    save_results,
)

__all__ = [
    "RegistryTweak",
    "TweakResult",
    "apply_tweak",
    "apply_tweaks",
    "load_results",
    "query_tweak",
    "query_tweaks",
    "save_results",
]
