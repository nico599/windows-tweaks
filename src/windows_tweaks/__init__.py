"""Windows Tweaks - Privacy and Security Hardening Tool."""

from .appx import AppxManager, AppxPackage, PackageStatus
from .invoke import InvokeError, InvokeResult, check_connection, run_command, run_interactive, run_with_logging
from .profile import GeneratedProfile, ProfileGenerator, UserPreferences

__version__ = "0.1.0"

__all__ = [
    "AppxManager",
    "AppxPackage",
    "PackageStatus",
    "GeneratedProfile",
    "ProfileGenerator",
    "UserPreferences",
    "InvokeError",
    "InvokeResult",
    "check_connection",
    "run_command",
    "run_interactive",
    "run_with_logging",
]
