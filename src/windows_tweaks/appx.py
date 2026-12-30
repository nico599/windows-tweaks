"""AppX package management for Windows 11 bloatware removal.

This module provides functionality to list, query, and remove unnecessary
Windows AppX packages (bloatware) while preserving gaming-related packages
like Xbox Game Bar and Game Mode support.
"""

import json
import fnmatch
import re
import subprocess
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import List, Optional

import yaml


def _load_safe_appx_removal() -> List[dict]:
    """Load the conservative AppX removal allowlist."""
    config_path = (
        Path(__file__).resolve().parents[2] / "config" / "appx-safe-removal.yaml"
    )
    try:
        data = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError):
        return []
    packages = data.get("packages", [])
    return [
        {
            "name": item.get("name", ""),
            "family": item.get("family", ""),
            "description": item.get("description", item.get("name", "")),
        }
        for item in packages
        if item.get("name")
    ]


def _load_protected_appx_patterns(
    bundled_path: Optional[Path] = None,
    local_path: Optional[Path] = None,
) -> List[str]:
    """Load bundled and local AppX protection patterns."""
    bundled_path = bundled_path or (
        Path(__file__).resolve().parents[2] / "config" / "appx-protected.yaml"
    )
    local_path = local_path or (
        Path.home() / ".config" / "windows-tweaks" / "appx-protected.yaml"
    )

    patterns: List[str] = []
    for config_path in (bundled_path, local_path):
        try:
            data = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
        except (OSError, yaml.YAMLError):
            continue
        patterns.extend(
            str(pattern)
            for pattern in data.get("patterns", [])
            if isinstance(pattern, str) and pattern
        )

    return list(dict.fromkeys(patterns))


class PackageStatus(Enum):
    """Status of an AppX package operation."""
    INSTALLED = "installed"
    REMOVED = "removed"
    FAILED = "failed"
    NOT_FOUND = "not_found"


@dataclass
class AppxPackage:
    """Represents a Windows AppX package."""
    name: str
    publisher: str
    family: str
    version: str
    install_location: str
    is_system: bool
    is_non_business: bool
    architecture: str
    status: PackageStatus = PackageStatus.INSTALLED
    error: Optional[str] = None

    def __str__(self) -> str:
        return (
            f"{self.name} | {self.publisher} | "
            f"{self.family} | v{self.version}"
        )


class AppxManager:
    """Manages Windows AppX packages via PowerShell."""

    # Packages to preserve - gaming-related features
    PRESERVE_PACKAGES = [
        "Microsoft.XboxApp",
        "Microsoft.XboxGameCallableUI",
        "Microsoft.XboxGameOverlay",
        "Microsoft.XboxGamingOverlay",
        "Microsoft.XboxIdentityProvider",
        "Microsoft.XboxSpeechToTextOverlay",
        "Microsoft.GamingApp",
        "Microsoft.GamingApp.StorePurchaseApp",
        "Microsoft.Kinect.UWP",
        "Microsoft.Windows.GPUPerfOverlay",
        "Microsoft.Windows.GPUPerfOverlayTelemetry",
        "Microsoft.Windows.XGpuPerfOverlay",
    ]

    # Conservative removal allowlist; loaded from config/appx-safe-removal.yaml.
    BLOATWARE_PACKAGES = _load_safe_appx_removal() or [
        {
            "name": "Clipchamp.Clipchamp",
            "family": "",
            "description": "Clipchamp video editor",
        },
        {
            "name": "Microsoft.Windows.WebExperiencePack",
            "family": "8wekyb3d8bbwe!Windows.WebExperiencePack_8wekyb3d8bbwe!",
            "description": "Windows Web Experience Pack (Settings app)",
        },
        {
            "name": "Microsoft.MicrosoftSolitaireCollection",
            "family": "8wekyb3d8bbwe!1ngwekym3d8w!Microsoft.SolitaireCollection_8wekyb3d8bbwe!",
            "description": "Microsoft Solitaire Collection",
        },
        {
            "name": "Microsoft.BingNews",
            "family": "8wekyb3d8bbwe!Microsoft.BingNews_8wekyb3d8bbwe!",
            "description": "Bing News",
        },
        {
            "name": "Microsoft.BingSports",
            "family": "8wekyb3d8bbwe!Microsoft.BingSports_8wekyb3d8bbwe!",
            "description": "Bing Sports",
        },
        {
            "name": "Microsoft.BingWeather",
            "family": "",
            "description": "Bing Weather",
        },
        {
            "name": "Microsoft.MicrosoftOfficeHub",
            "family": "8wekyb3d8bbwe!Microsoft.MicrosoftOfficeHub_8wekyb3d8bbwe!",
            "description": "Microsoft Office Hub",
        },
        {
            "name": "Microsoft.WindowsAlarms",
            "family": "8wekyb3d8bbwe!Microsoft.Windows.AlarmsClock_8wekyb3d8bbwe!",
            "description": "Windows Alarms & Clock",
        },
        {
            "name": "Microsoft.WindowsCalendar",
            "family": "8wekyb3d8bbwe!Microsoft.Windows.Calendar_8wekyb3d8bbwe!",
            "description": "Windows Calendar",
        },
        {
            "name": "Microsoft.WindowsCamera",
            "family": "8wekyb3d8bbwe!Microsoft.Windows.CameraCaptureManager_8wekyb3d8bbwe!",
            "description": "Windows Camera",
        },
        {
            "name": "Microsoft.WindowsFeedbackHub",
            "family": "8wekyb3d8bbwe!Microsoft.WindowsFeedbackHub_8wekyb3d8bbwe!",
            "description": "Windows Feedback Hub",
        },
        {
            "name": "Microsoft.GetHelp",
            "family": "8wekyb3d8bbwe!Microsoft.GetHelp_8wekyb3d8bbwe!",
            "description": "Get Help app",
        },
        {
            "name": "Microsoft.WindowsMaps",
            "family": "8wekyb3d8bbwe!Microsoft.WindowsMaps_8wekyb3d8bbwe!",
            "description": "Windows Maps",
        },
        {
            "name": "Microsoft.MicrosoftStickyNotes",
            "family": "",
            "description": "Microsoft Sticky Notes",
        },
        {
            "name": "Microsoft.PowerAutomateDesktop",
            "family": "",
            "description": "Power Automate Desktop",
        },
        {
            "name": "Microsoft.Todos",
            "family": "",
            "description": "Microsoft To Do",
        },
        {
            "name": "Microsoft.WindowsStore",
            "family": "8wekyb3d8bbwe!Microsoft.WindowsStore_8wekyb3d8bbwe!",
            "description": "Microsoft Store (system - do not remove)",
        },
        {
            "name": "Microsoft.XboxGameCallableUI",
            "family": "8wekyb3d8bbwe!Microsoft.XboxGameCallableUI_8wekyb3d8bbwe!",
            "description": "Xbox Game Callable UI (preserve for Game Mode)",
        },
    ]

    PROTECTED_PATTERNS = _load_protected_appx_patterns()

    PACKAGE_DESCRIPTIONS = {
        "Microsoft.WindowsStore": "Microsoft Store",
        "Microsoft.Windows.Photos": "Photos",
        "Microsoft.WindowsCalculator": "Calculator",
        "Microsoft.WindowsAlarms": "Alarms & Clock",
        "Microsoft.WindowsCamera": "Camera",
        "Microsoft.WindowsMaps": "Maps",
        "Microsoft.GetHelp": "Get Help",
        "Microsoft.MicrosoftOfficeHub": "Office Hub",
        "Microsoft.BingNews": "Bing News",
        "Microsoft.BingWeather": "Bing Weather",
        "Microsoft.XboxGameBar": "Xbox Game Bar",
        "Microsoft.XboxGamingOverlay": "Xbox Gaming Overlay",
    }

    @classmethod
    def describe_package(cls, package: AppxPackage) -> str:
        """Return a concise description for an AppX package."""
        known = cls.PACKAGE_DESCRIPTIONS.get(package.name)
        if known:
            return known
        for item in cls.BLOATWARE_PACKAGES:
            if item["name"] in package.name or (
                item["family"] and item["family"] in package.family
            ):
                return item.get("description", item["name"])
        if package.name.startswith("Microsoft."):
            return package.name.removeprefix("Microsoft.").replace(".", " ")
        return package.name

    def classify_package(self, package: AppxPackage) -> str:
        """Classify a package for concise list output."""
        if self.is_protected(package):
            return "protected"
        if any(preserve in package.name for preserve in self.PRESERVE_PACKAGES):
            return "preserved"
        if any(
            item["name"] in package.name
            or (
                item["family"]
                and item["family"] in package.family
            )
            for item in self.BLOATWARE_PACKAGES
        ):
            return "bloatware"
        return "other"

    def is_protected(self, package: AppxPackage) -> bool:
        """Return whether an AppX package name matches a protection pattern."""
        return self.is_protected_name(package.name)

    def is_protected_name(self, package_name: str) -> bool:
        """Return whether an AppX package name matches a protection pattern."""
        return any(
            fnmatch.fnmatchcase(package_name, pattern)
            for pattern in self.PROTECTED_PATTERNS
        )

    def __init__(self, use_powershell: bool = True):
        """Initialize the AppX manager.

        Args:
            use_powershell: Whether to use PowerShell for operations.
                Defaults to True. Set to False to use winget instead.
        """
        self.use_powershell = use_powershell
        self._description_cache: dict[str, str] = {}

    def get_online_description(self, package_name: str) -> Optional[str]:
        """Look up a package description through the Microsoft Store winget source."""
        if package_name in self._description_cache:
            return self._description_cache[package_name]

        try:
            result = subprocess.run(
                [
                    "winget",
                    "show",
                    "--id",
                    package_name,
                    "--exact",
                    "--source",
                    "msstore",
                    "--disable-interactivity",
                    "--accept-source-agreements",
                ],
                capture_output=True,
                text=True,
                timeout=20,
                check=False,
            )
        except (FileNotFoundError, subprocess.TimeoutExpired):
            return None

        match = re.search(r"^Description\s*:\s*(.+)$", result.stdout, re.MULTILINE)
        description = match.group(1).strip() if match else None
        if description:
            self._description_cache[package_name] = description
        return description

    def description_for(self, package: AppxPackage, online: bool = False) -> str:
        """Return a known description, optionally enriched through winget."""
        if online:
            online_description = self.get_online_description(package.name)
            if online_description:
                return online_description
        return self.describe_package(package)

    def _run_command(self, command: str) -> subprocess.CompletedProcess:
        """Run a PowerShell command and return the result."""
        try:
            result = subprocess.run(
                ["powershell", "-Command", command],
                capture_output=True,
                text=True,
                timeout=60,
                check=False,
            )
            return result
        except subprocess.TimeoutExpired:
            return subprocess.CompletedProcess(
                ["powershell"],
                returncode=-1,
                stdout="",
                stderr="Command timed out after 60 seconds",
            )

    @staticmethod
    def _parse_package_json(output: str) -> List[dict]:
        """Parse Get-AppxPackage JSON output, including single-object output."""
        if not output.strip():
            return []
        try:
            parsed = json.loads(output)
        except json.JSONDecodeError:
            return []
        if isinstance(parsed, dict):
            return [parsed]
        if isinstance(parsed, list):
            return [item for item in parsed if isinstance(item, dict)]
        return []

    def list_all_packages(self) -> List[AppxPackage]:
        """List all installed AppX packages.

        Returns:
            List of AppxPackage objects for all installed packages.
        """
        packages = []
        if not self.use_powershell:
            return packages

        result = self._run_command(
            "Get-AppxPackage -AllUsers | Select-Object "
            "Name, Publisher, FamilyName, Version, InstallLocation, "
            "Architecture | ConvertTo-Json -Compress"
        )

        if result.returncode != 0:
            return packages

        for item in self._parse_package_json(result.stdout):
            packages.append(
                AppxPackage(
                    name=str(item.get("Name", "")).strip(),
                    publisher=str(item.get("Publisher", "")).strip(),
                    family=str(item.get("FamilyName", "")).strip(),
                    version=str(item.get("Version", "")).strip(),
                    install_location=str(item.get("InstallLocation", "")).strip(),
                    is_system=bool(item.get("IsSystemPackage", False)),
                    is_non_business=bool(item.get("IsNonBusiness", False)),
                    architecture=str(item.get("Architecture", "")).strip(),
                )
            )

        return packages

    def list_bloatware_packages(self) -> List[AppxPackage]:
        """List bloatware packages that can be safely removed.

        Returns:
            List of AppxPackage objects for removable bloatware packages.
        """
        all_packages = self.list_all_packages()
        bloatware = []

        for pkg in all_packages:
            # Protected packages always win over bloatware candidates.
            if self.is_protected(pkg):
                continue

            # Check if package name matches known bloatware
            is_bloatware = False
            for bloat in self.BLOATWARE_PACKAGES:
                if (
                    bloat["name"] in pkg.name
                    or (
                        bloat["family"]
                        and bloat["family"] in pkg.family
                    )
                ):
                    is_bloatware = True
                    break

            # Skip gaming-related packages
            if any(preserve in pkg.name for preserve in self.PRESERVE_PACKAGES):
                continue

            if is_bloatware:
                bloatware.append(pkg)

        return bloatware

    def remove_package(self, package_name: str) -> AppxPackage:
        """Remove a specific AppX package.

        Args:
            package_name: The name of the package to remove.

        Returns:
            AppxPackage object with updated status.
        """
        if self.is_protected_name(package_name):
            return AppxPackage(
                name=package_name,
                publisher="",
                family="",
                version="",
                install_location="",
                is_system=True,
                is_non_business=False,
                architecture="",
                status=PackageStatus.FAILED,
                error="Package is protected from removal",
            )

        result = self._run_command(
            f"Get-AppxPackage -Name '{package_name}' -AllUsers | "
            "Remove-AppxPackage -AllUsers"
        )

        if result.returncode == 0:
            return AppxPackage(
                name=package_name,
                publisher="",
                family="",
                version="",
                install_location="",
                is_system=False,
                is_non_business=False,
                architecture="",
                status=PackageStatus.REMOVED,
            )
        else:
            return AppxPackage(
                name=package_name,
                publisher="",
                family="",
                version="",
                install_location="",
                is_system=False,
                is_non_business=False,
                architecture="",
                status=PackageStatus.FAILED,
                error=result.stderr.strip() or f"Return code {result.returncode}",
            )

    def remove_bloatware(self) -> List[AppxPackage]:
        """Remove all identified bloatware packages.

        Returns:
            List of AppxPackage objects showing removal results.
        """
        results = []
        bloatware = self.list_bloatware_packages()

        for pkg in bloatware:
            result = self.remove_package(pkg.name)
            results.append(result)

        return results

    def remove_by_family(self, family_name: str) -> AppxPackage:
        """Remove a package by its family name.

        Args:
            family_name: The family name of the package to remove.

        Returns:
            AppxPackage object with updated status.
        """
        result = self._run_command(
            f"Get-AppxPackage -Name '{family_name}' -AllUsers | "
            "Remove-AppxPackage -AllUsers"
        )

        if result.returncode == 0:
            return AppxPackage(
                name=family_name,
                publisher="",
                family=family_name,
                version="",
                install_location="",
                is_system=False,
                is_non_business=False,
                architecture="",
                status=PackageStatus.REMOVED,
            )
        else:
            return AppxPackage(
                name=family_name,
                publisher="",
                family=family_name,
                version="",
                install_location="",
                is_system=False,
                is_non_business=False,
                architecture="",
                status=PackageStatus.FAILED,
                error=result.stderr.strip() or f"Return code {result.returncode}",
            )

    def remove_all_bloatware(self) -> List[AppxPackage]:
        """Remove all bloatware packages in one operation.

        Returns:
            List of AppxPackage objects showing removal results.
        """
        results = []
        bloatware = self.list_bloatware_packages()

        for pkg in bloatware:
            result = self.remove_package(pkg.name)
            results.append(result)

        return results

    def get_package_info(self, package_name: str) -> Optional[AppxPackage]:
        """Get detailed information about a specific package.

        Args:
            package_name: The name of the package to query.

        Returns:
            AppxPackage object or None if not found.
        """
        result = self._run_command(
            f"Get-AppxPackage -Name '{package_name}' -AllUsers | "
            "Select-Object Name, Publisher, FamilyName, Version, "
            "InstallLocation, Architecture | ConvertTo-Json -Compress"
        )

        if result.returncode != 0 or not result.stdout.strip():
            return None

        items = self._parse_package_json(result.stdout)
        if items:
            item = items[0]
            return AppxPackage(
                name=str(item.get("Name", "")).strip(),
                publisher=str(item.get("Publisher", "")).strip(),
                family=str(item.get("FamilyName", "")).strip(),
                version=str(item.get("Version", "")).strip(),
                install_location=str(item.get("InstallLocation", "")).strip(),
                is_system=bool(item.get("IsSystemPackage", False)),
                is_non_business=bool(item.get("IsNonBusiness", False)),
                architecture=str(item.get("Architecture", "")).strip(),
            )

        return None


def main():
    """CLI entry point for AppX management."""
    import click

    @click.group()
    def cli():
        """Windows AppX package manager for bloatware removal."""
        pass

    @cli.command()
    def list_all():
        """List all installed AppX packages."""
        manager = AppxManager()
        packages = manager.list_all_packages()

        if not packages:
            click.echo("No AppX packages found.")
            return

        click.echo(f"Found {len(packages)} AppX packages:\n")
        for pkg in packages:
            click.echo(f"[{'SYS' if pkg.is_system else 'USR'}] {pkg}")

    @cli.command()
    def list_bloatware():
        """List bloatware packages that can be removed."""
        manager = AppxManager()
        bloatware = manager.list_bloatware_packages()

        if not bloatware:
            click.echo("No removable bloatware packages found.")
            return

        click.echo(f"Found {len(bloatware)} bloatware packages:\n")
        for pkg in bloatware:
            click.echo(f"[REMOVABLE] {pkg}")

    @cli.command()
    def remove_all():
        """Remove all identified bloatware packages."""
        manager = AppxManager()
        results = manager.remove_all_bloatware()

        removed = sum(1 for r in results if r.status == PackageStatus.REMOVED)
        failed = sum(1 for r in results if r.status == PackageStatus.FAILED)

        click.echo(f"\nRemoval complete:")
        click.echo(f"  Removed: {removed}")
        click.echo(f"  Failed: {failed}")

        for r in results:
            if r.status == PackageStatus.FAILED:
                click.echo(f"  [!] {r.name}: {r.error}")

    @cli.command()
    @click.argument("package_name")
    def remove(package_name: str):
        """Remove a specific AppX package."""
        manager = AppxManager()
        result = manager.remove_package(package_name)

        if result.status == PackageStatus.REMOVED:
            click.echo(f"Successfully removed: {result.name}")
        else:
            click.echo(f"Failed to remove {result.name}: {result.error}", err=True)


if __name__ == "__main__":
    main()
