"""Windows APIs used by the central service."""

from __future__ import annotations

import ctypes
import json
import os
import subprocess
import sys
from typing import Any


def require_admin() -> None:
    if os.name == "nt":
        try:
            is_admin = bool(ctypes.windll.shell32.IsUserAnAdmin())
        except (AttributeError, OSError) as exc:
            raise OSError(f"Cannot check administrator privileges: {exc}") from exc
        if not is_admin:
            raise OSError(
                "Administrator privileges are required. Reopen PowerShell or Windows Terminal "
                "as Administrator, then relaunch the application. HKCU changes apply to that "
                "administrator account."
            )


def relaunch_gui_as_admin() -> None:
    if os.name != "nt":
        raise OSError("Automatic elevation is available only on Windows.")
    try:
        result = ctypes.windll.shell32.ShellExecuteW(
            None,
            "runas",
            sys.executable,
            subprocess.list2cmdline(["-m", "windows_tweaks.gui"]),
            os.getcwd(),
            1,
        )
    except (AttributeError, OSError) as exc:
        raise OSError(f"Cannot start an elevated application: {exc}") from exc
    if result <= 32:
        raise OSError(
            "Windows could not start the elevated application; the UAC prompt may have been cancelled."
        )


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

    def live_details(self, name: str) -> dict:
        quoted = name.replace("'", "''")
        result = self._run(
            f"$name='{quoted}'; "
            "$packages=@(Get-AppxPackage -AllUsers -ErrorAction Stop | Where-Object {$_.Name -ieq $name}); "
            "if ($packages.Count -eq 0) { [Console]::Error.WriteLine('Package not found'); exit 3 }; "
            "$p=$packages[0]; $root=[string]$p.InstallLocation; "
            "$size=0; if ($root -and (Test-Path -LiteralPath $root)) { "
            "$measured=Get-ChildItem -LiteralPath $root -File -Recurse -Force -ErrorAction SilentlyContinue | "
            "Measure-Object -Property Length -Sum; $size=[int64]($measured.Sum) }; "
            "$paths=@(); try { $m=Get-AppxPackageManifest -Package $p.PackageFullName -ErrorAction Stop; "
            "$paths=@($m.Package.Applications.Application | Where-Object {$null -ne $_.Executable} | "
            "ForEach-Object {[System.IO.Path]::Combine($root,[string]$_.Executable)}) } catch {}; "
            "function MatchingProcesses { Get-Process -ErrorAction SilentlyContinue | Where-Object { "
            "try { $processPath=$_.Path; if ($processPath -and $paths -contains $processPath) { $true } "
            "elseif ($root -and $processPath -and $processPath.StartsWith($root, "
            "[System.StringComparison]::OrdinalIgnoreCase)) { $true } else { $false } } catch { $false } } }; "
            "$before=@(MatchingProcesses); $beforeCpu=@{}; foreach ($item in $before) { "
            "try { $beforeCpu[[string]$item.Id]=$item.TotalProcessorTime.TotalSeconds } catch {} }; "
            "Start-Sleep -Milliseconds 1000; $after=@(MatchingProcesses); "
            "$cpu=0.0; foreach ($item in $after) { "
            "if ($beforeCpu.ContainsKey([string]$item.Id)) { try { "
            "$cpu += $item.TotalProcessorTime.TotalSeconds - $beforeCpu[[string]$item.Id] "
            "} catch {} } }; "
            "$memory=@($after | ForEach-Object {[int64]$_.WorkingSet64} | Measure-Object -Sum).Sum; "
            "[ordered]@{ running=([bool]($after.Count)); process_count=[int]$after.Count; "
            "memory_bytes=[int64]($memory); cpu_percent=[double](($cpu / 1.0) / "
            "[Environment]::ProcessorCount * 100); package_bytes=[int64]$size; "
            "sampled_at=[DateTime]::UtcNow.ToString('o') } | ConvertTo-Json -Compress"
        )
        if result.returncode:
            raise OSError(result.stderr.strip() or f"PowerShell exited with code {result.returncode}")
        try:
            data = json.loads(result.stdout)
        except json.JSONDecodeError as exc:
            raise ValueError("PowerShell returned invalid live AppX data") from exc
        required = {
            "running": bool, "process_count": int, "memory_bytes": int,
            "cpu_percent": (int, float), "package_bytes": int,
        }
        if not isinstance(data, dict) or any(
            not isinstance(data.get(key), kinds) for key, kinds in required.items()
        ) or not isinstance(data.get("sampled_at"), str):
            raise ValueError("PowerShell returned malformed live AppX data")
        return data
