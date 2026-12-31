"""Windows APIs used by the central service."""

from __future__ import annotations

import ctypes
import json
import os
import subprocess
from typing import Any


def require_admin() -> None:
    if os.name == "nt":
        try:
            is_admin = ctypes.windll.shell32.IsUserAnAdmin()
        except (AttributeError, OSError) as exc:
            raise OSError(f"Cannot check administrator privileges: {exc}") from exc
        if not is_admin:
            raise OSError("Run as administrator; HKCU refers to that administrator's account.")


class Registry:
    def __init__(self) -> None:
        try:
            import winreg
        except ImportError as exc:
            raise OSError("Windows registry APIs are unavailable") from exc
        self.api = winreg
        self.hives = {
            "HKEY_CURRENT_USER": winreg.HKEY_CURRENT_USER,
            "HKEY_LOCAL_MACHINE": winreg.HKEY_LOCAL_MACHINE,
        }

    def read(self, hive: str, subkey: str, name: str) -> tuple[bool, Any, int | None]:
        try:
            with self.api.OpenKey(self.hives[hive], subkey, 0, self.api.KEY_QUERY_VALUE) as key:
                data, kind = self.api.QueryValueEx(key, name)
            return True, data, kind
        except FileNotFoundError:
            return False, None, None

    def write(self, hive: str, subkey: str, name: str, data: Any, kind: int) -> None:
        with self.api.CreateKeyEx(self.hives[hive], subkey, 0, self.api.KEY_SET_VALUE) as key:
            self.api.SetValueEx(key, name, 0, kind, data)

    def delete(self, hive: str, subkey: str, name: str) -> None:
        try:
            with self.api.OpenKey(self.hives[hive], subkey, 0, self.api.KEY_SET_VALUE) as key:
                self.api.DeleteValue(key, name)
        except FileNotFoundError:
            pass


class Appx:
    def _run(self, script: str) -> subprocess.CompletedProcess:
        try:
            return subprocess.run(
                ["powershell", "-NoProfile", "-NonInteractive", "-Command",
                 "$ErrorActionPreference='Stop'; "
                 "[Console]::OutputEncoding=[System.Text.UTF8Encoding]::new(); " + script],
                capture_output=True, text=True, encoding="utf-8", timeout=120, check=False,
            )
        except FileNotFoundError as exc:
            raise OSError("PowerShell was not found") from exc
        except subprocess.TimeoutExpired as exc:
            raise OSError("PowerShell timed out") from exc

    def list(self, *, include_manifest: bool = False) -> list[dict]:
        manifest = ""
        if include_manifest:
            manifest = (
                "try { $m=Get-AppxPackageManifest -Package $p.PackageFullName -ErrorAction Stop; "
                "$record['ManifestDisplayName']=[string]$m.Package.Properties.DisplayName; "
                "$record['ManifestDescription']=[string]$m.Package.Properties.Description; "
                "$record['ManifestLogo']=[string]$m.Package.Properties.Logo; "
                "$record['Applications']=@($m.Package.Applications.Application | "
                "Where-Object { $null -ne $_ } | ForEach-Object { "
                "[ordered]@{ id=[string]$_.Id; executable=[string]$_.Executable; "
                "entry_point=[string]$_.EntryPoint; start_page=[string]$_.StartPage } }); "
                "$record['Dependencies']=@($m.Package.Dependencies.PackageDependency | "
                "Where-Object { $null -ne $_ } | ForEach-Object { "
                "[ordered]@{ name=[string]$_.Name; publisher=[string]$_.Publisher; "
                "min_version=[string]$_.MinVersion } }) "
                "} catch { $record['ManifestError']=[string]$_.Exception.Message }; "
            )
        result = self._run(
            "$records=@(Get-AppxPackage -AllUsers -ErrorAction Stop | ForEach-Object { "
            "$p=$_; $record=[ordered]@{ Name=[string]$p.Name; "
            "PackageFamilyName=[string]$p.PackageFamilyName; PackageFullName=[string]$p.PackageFullName; "
            "Publisher=[string]$p.Publisher; PublisherId=[string]$p.PublisherId; "
            "Version=[string]$p.Version; Architecture=[string]$p.Architecture; "
            "InstallLocation=[string]$p.InstallLocation; Status=[string]$p.Status; "
            "IsFramework=$p.IsFramework; IsResourcePackage=$p.IsResourcePackage; IsBundle=$p.IsBundle; "
            "IsDevelopmentMode=$p.IsDevelopmentMode; IsPartiallyStaged=$p.IsPartiallyStaged }; "
            + manifest + "[pscustomobject]$record }); ConvertTo-Json -InputObject $records -Depth 8 -Compress"
        )
        if result.returncode:
            raise OSError(result.stderr.strip() or f"PowerShell exited with code {result.returncode}")
        if not result.stdout.strip():
            raise ValueError("PowerShell returned empty AppX data")
        try:
            items = json.loads(result.stdout)
        except json.JSONDecodeError as exc:
            raise ValueError("PowerShell returned invalid AppX data") from exc
        if isinstance(items, dict):
            items = [items]
        if not isinstance(items, list) or not all(
            isinstance(item, dict) and isinstance(item.get("Name"), str) and item["Name"].strip()
            for item in items
        ):
            raise ValueError("PowerShell returned malformed AppX data")
        packages = []
        fields = {
            "family": "PackageFamilyName", "package_full_name": "PackageFullName",
            "publisher": "Publisher", "publisher_id": "PublisherId", "version": "Version",
            "architecture": "Architecture", "install_location": "InstallLocation", "package_status": "Status",
        }
        flags = {"is_framework": "IsFramework", "is_resource_package": "IsResourcePackage",
                 "is_bundle": "IsBundle", "is_development_mode": "IsDevelopmentMode",
                 "is_partially_staged": "IsPartiallyStaged"}
        for item in items:
            package = {"name": item["Name"],
                       **{key: str(item.get(field) or "") for key, field in fields.items()},
                       **{key: item.get(field) for key, field in flags.items()}}
            if include_manifest:
                if "ManifestError" in item:
                    package["manifest_error"] = str(item["ManifestError"] or "Manifest query failed")
                else:
                    applications, dependencies = item.get("Applications"), item.get("Dependencies")
                    if (not isinstance(applications, list) or not isinstance(dependencies, list)
                        or not all(isinstance(entry, dict) for entry in applications + dependencies)):
                        raise ValueError(f"PowerShell returned malformed manifest data for {item['Name']}")
                    package.update({
                        "manifest_display_name": str(item.get("ManifestDisplayName") or ""),
                        "manifest_description": str(item.get("ManifestDescription") or ""),
                        "manifest_logo": str(item.get("ManifestLogo") or ""),
                        "applications": applications, "dependencies": dependencies,
                    })
            packages.append(package)
        return packages

    def remove(self, name: str) -> None:
        quoted = name.replace("'", "''")
        result = self._run(
            f"$name='{quoted}'; "
            "$packages=@(Get-AppxPackage -AllUsers -ErrorAction Stop | Where-Object {$_.Name -ieq $name}); "
            "if ($packages.Count -eq 0) { [Console]::Error.WriteLine('Package not found'); exit 3 }; "
            "$packages | Remove-AppxPackage -AllUsers -ErrorAction Stop"
        )
        if result.returncode:
            raise OSError(result.stderr.strip() or f"PowerShell exited with code {result.returncode}")
