"""Windows APIs used by the central service."""

from __future__ import annotations

import ctypes
import json
import os
import subprocess
import sys
from typing import Any


def current_windows_build() -> int | None:
    if os.name != "nt":
        return None
    try:
        result = _run_powershell(
            "[Environment]::OSVersion.Version.Build | ConvertTo-Json"
        )
        value = _powershell_json(result, empty="Windows build")
        if isinstance(value, int):
            return value
    except (OSError, ValueError, TypeError):
        pass
    return None


def _run_powershell(script: str) -> subprocess.CompletedProcess:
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


def _powershell_json(result: subprocess.CompletedProcess, *, empty: str = "No data") -> Any:
    if result.returncode:
        raise OSError(result.stderr.strip() or f"PowerShell exited with code {result.returncode}")
    if not result.stdout.strip():
        raise ValueError(f"PowerShell returned empty {empty}")
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise ValueError(f"PowerShell returned invalid {empty}") from exc


def _powershell_quote(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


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
        return _run_powershell(script)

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
        quoted = _powershell_quote(name)[1:-1]
        result = self._run(
            f"$name='{quoted}'; "
            "$packages=@(Get-AppxPackage -AllUsers -ErrorAction Stop | Where-Object {$_.Name -ieq $name}); "
            "if ($packages.Count -eq 0) { [Console]::Error.WriteLine('Package not found'); exit 3 }; "
            "$packages | Remove-AppxPackage -AllUsers -ErrorAction Stop"
        )
        if result.returncode:
            raise OSError(result.stderr.strip() or f"PowerShell exited with code {result.returncode}")

    def live_details(self, name: str) -> dict:
        quoted = _powershell_quote(name)[1:-1]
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


class Maintenance:
    def list_services(self) -> list[dict]:
        result = _run_powershell(
            r"""
Get-CimInstance Win32_Service -ErrorAction Stop | ForEach-Object {
  $service=$_
  $delayed=$false
  try {
    $value=Get-ItemPropertyValue -LiteralPath (
      "Registry::HKEY_LOCAL_MACHINE\SYSTEM\CurrentControlSet\Services\$($service.Name)"
    ) -Name DelayedAutoStart -ErrorAction Stop
    $delayed=[bool]$value
  } catch {}
  [pscustomobject][ordered]@{
    name=[string]$service.Name
    display_name=[string]$service.DisplayName
    description=[string]$service.Description
    state=[string]$service.State
    start_mode=[string]$service.StartMode
    delayed_auto=$delayed
    dependencies=@([string[]]$service.ServicesDependedOn)
    service_type=[string]$service.ServiceType
  }
} | Sort-Object display_name | ConvertTo-Json -Depth 4 -Compress
"""
        )
        data = _powershell_json(result, empty="service inventory")
        if isinstance(data, dict):
            data = [data]
        required = ("name", "display_name", "description", "state", "start_mode",
                    "delayed_auto", "dependencies", "service_type")
        if not isinstance(data, list) or not all(
            isinstance(item, dict)
            and all(key in item for key in required)
            and isinstance(item["dependencies"], list)
            for item in data
        ):
            raise ValueError("PowerShell returned malformed service inventory")
        return data

    def list_startup(self) -> list[dict]:
        result = _run_powershell(
            r"""
$items=[System.Collections.Generic.List[object]]::new()
function Add-Command($item,$command) {
  $resolved=$null
  if ($command -match '^\s*"([^"]+)"') { $resolved=$Matches[1] }
  elseif ($command -match '^\s*(\S+)') { $resolved=$Matches[1] }
  if ($resolved) {
    $resolved=[Environment]::ExpandEnvironmentVariables($resolved)
    try { $exists=Test-Path -LiteralPath $resolved -ErrorAction Stop }
    catch { $exists=$false }
  } else { $exists=$null }
  $item['target_exists']=$exists
  $items.Add([pscustomobject]$item)
}
foreach ($location in @(
  @{id='HKCU'; hive='HKEY_CURRENT_USER'; path='Software\Microsoft\Windows\CurrentVersion\Run'},
  @{id='HKLM'; hive='HKEY_LOCAL_MACHINE'; path='Software\Microsoft\Windows\CurrentVersion\Run'}
)) {
  try {
    $key=Get-Item -LiteralPath "Registry::$($location.id):\$($location.path)" -ErrorAction Stop
    foreach ($name in $key.GetValueNames()) {
      $command=[string]$key.GetValue($name)
      Add-Command ([ordered]@{
        id="registry:$($location.id):$name"; provider='registry'; name=$name;
        command=$command; source="$($location.hive)\$($location.path)";
        enabled=$true; can_toggle=$true; hive=$location.hive; subkey=$location.path
      }) $command
    }
  } catch {}
}
foreach ($startup in @(
  @{id='user'; path=[Environment]::GetFolderPath('Startup')},
  @{id='all'; path=[Environment]::GetFolderPath('CommonStartup')}
)) {
  if (-not (Test-Path -LiteralPath $startup.path)) { continue }
  Get-ChildItem -LiteralPath $startup.path -File -Force -ErrorAction SilentlyContinue |
    ForEach-Object {
      $exists=$true; $command=$_.FullName
      if ($_.Extension -ieq '.lnk') {
        try { $command=[string](New-Object -ComObject WScript.Shell).CreateShortcut($_.FullName).TargetPath }
        catch { $exists=$false }
        if ($command) { $exists=Test-Path -LiteralPath $command }
      }
      $items.Add([pscustomobject]([ordered]@{
        id="shortcut:$($startup.id):$($_.Name)"; provider='shortcut'; name=$_.BaseName;
        command=$command; source=$startup.path; enabled=$true; can_toggle=$false;
        target_exists=$exists
      }))
    }
}
Get-ScheduledTask -ErrorAction SilentlyContinue | ForEach-Object {
  $startup=$false
  foreach ($trigger in @($_.Triggers)) {
    $kind=[string]$trigger.CimClass.CimClassName
    if ($kind -in @('MSFT_TaskBootTrigger','MSFT_TaskLogOnTrigger')) { $startup=$true }
  }
  if ($startup) {
    $action=($_.Actions | Select-Object -First 1)
    $command=[string]$action.Execute
    $exists=$true
    if ($command) { $exists=Test-Path -LiteralPath ([Environment]::ExpandEnvironmentVariables($command)) }
    $items.Add([pscustomobject]([ordered]@{
      id="task:$($_.TaskPath)$($_.TaskName)"; provider='task'; name=$_.TaskName;
      command=$command; source='Task Scheduler'; enabled=($_.State -ne 'Disabled');
      can_toggle=$true; task_name=$_.TaskName; task_path=$_.TaskPath;
      target_exists=$exists
    }))
  }
}
$items | ConvertTo-Json -Depth 4 -Compress
"""
        )
        data = _powershell_json(result, empty="startup inventory")
        if isinstance(data, dict):
            data = [data]
        required = ("id", "provider", "name", "command", "source", "enabled", "can_toggle")
        if not isinstance(data, list) or not all(
            isinstance(item, dict) and all(key in item for key in required) for item in data
        ):
            raise ValueError("PowerShell returned malformed startup inventory")
        return data

    def set_startup_task(self, item: dict, enabled: bool) -> None:
        if item.get("provider") != "task":
            raise ValueError("Only scheduled task startup items can be changed here")
        command = "Enable-ScheduledTask" if enabled else "Disable-ScheduledTask"
        result = _run_powershell(
            f"{command} -TaskName {_powershell_quote(item['task_name'])} "
            f"-TaskPath {_powershell_quote(item['task_path'])} | Out-Null; 'ok' | ConvertTo-Json"
        )
        _powershell_json(result, empty="startup update")

    def list_cleanup(self, days: int = 7) -> list[dict]:
        if days < 0:
            raise ValueError("Cleanup age must be non-negative")
        script = r"""
$cutoff=(Get-Date).AddDays(-__DAYS__)
function FileSummary($id,$name,$description,$paths,$recycleBin=$false) {
  $files=@()
  if ($recycleBin) {
    try {
      $bin=(New-Object -ComObject Shell.Application).NameSpace(10)
      $files=@($bin.Items() | ForEach-Object { $_ })
      $size=($files | Measure-Object -Property Size -Sum).Sum
      $count=$files.Count
    } catch { $size=0; $count=0 }
  } else {
    $roots=@($paths | Where-Object { $_ -and (Test-Path -LiteralPath $_) } | Select-Object -Unique)
    foreach ($root in $roots) {
      $files += Get-ChildItem -LiteralPath $root -File -Recurse -Force -ErrorAction SilentlyContinue |
        Where-Object { $_.LastWriteTime -lt $cutoff }
    }
    $size=($files | Measure-Object -Property Length -Sum).Sum
    $count=$files.Count
  }
  [ordered]@{ id=$id; name=$name; description=$description; item_count=[int]$count;
    size_bytes=[int64]($size); reversible=$false; supported=$true }
}
$items=@(
  (FileSummary 'old-user-temp' 'Old user temporary files' 'Files older than __DAYS__ days in the current user temporary directory.' @(
    $env:TEMP, (Join-Path $env:LOCALAPPDATA 'Temp'))),
  (FileSummary 'old-windows-temp' 'Old Windows temporary files' 'Files older than __DAYS__ days in the Windows temporary directory.' @(
    (Join-Path $env:WINDIR 'Temp'))),
  (FileSummary 'old-crash-dumps' 'Old crash dumps' 'Crash dumps older than __DAYS__ days.' @(
    (Join-Path $env:LOCALAPPDATA 'CrashDumps')))
)
$items += FileSummary 'recycle-bin' 'Recycle Bin' 'Items currently in this administrator account Recycle Bin. They remain recoverable until cleared.' @() $true
$delivery=Get-Command Delete-DeliveryOptimizationCache -ErrorAction SilentlyContinue
$items += [ordered]@{
  id='delivery-optimization'; name='Delivery Optimization cache';
  description='Windows download cache used to share Windows and Store updates.';
  item_count=$null; size_bytes=$null; reversible=$false; supported=[bool]$delivery
}
$items | ConvertTo-Json -Depth 4 -Compress
"""
        result = _run_powershell(script.replace("__DAYS__", str(days)))
        data = _powershell_json(result, empty="cleanup inventory")
        if isinstance(data, dict):
            data = [data]
        required = ("id", "name", "description", "item_count", "size_bytes", "reversible", "supported")
        if not isinstance(data, list) or not all(
            isinstance(item, dict) and all(key in item for key in required) for item in data
        ):
            raise ValueError("PowerShell returned malformed cleanup inventory")
        return data

    def clean(self, category_ids: list[str], days: int = 7) -> list[dict]:
        supported = {"old-user-temp", "old-windows-temp", "old-crash-dumps",
                     "recycle-bin", "delivery-optimization"}
        unknown = set(category_ids) - supported
        if unknown:
            raise ValueError(f"Unknown cleanup categories: {', '.join(sorted(unknown))}")
        if days < 0:
            raise ValueError("Cleanup age must be non-negative")
        results = []
        for category_id in category_ids:
            if category_id == "recycle-bin":
                result = _run_powershell(
                    "Clear-RecycleBin -Force -ErrorAction Stop; 'ok' | ConvertTo-Json"
                )
                _powershell_json(result, empty="recycle bin cleanup")
            elif category_id == "delivery-optimization":
                result = _run_powershell(
                    "Delete-DeliveryOptimizationCache -Force -ErrorAction Stop; "
                    "'ok' | ConvertTo-Json"
                )
                _powershell_json(result, empty="Delivery Optimization cleanup")
            else:
                paths = {
                    "old-user-temp": ("$env:TEMP", "(Join-Path $env:LOCALAPPDATA 'Temp')"),
                    "old-windows-temp": ("(Join-Path $env:WINDIR 'Temp')",),
                    "old-crash-dumps": ("(Join-Path $env:LOCALAPPDATA 'CrashDumps')",),
                }[category_id]
                roots = ",".join(paths)
                script = (
                    f"$cutoff=(Get-Date).AddDays(-{days}); $deleted=0; $failed=0; "
                    f"foreach ($root in @({roots}) | Select-Object -Unique) {{ "
                    "if ($root -and (Test-Path -LiteralPath $root)) { "
                    "Get-ChildItem -LiteralPath $root -File -Recurse -Force -ErrorAction SilentlyContinue | "
                    "Where-Object {$_.LastWriteTime -lt $cutoff} | ForEach-Object { "
                    "try { Remove-Item -LiteralPath $_.FullName -Force -ErrorAction Stop; $deleted++ } "
                    "catch { $failed++ } } } } "
                    "[ordered]@{deleted=$deleted; failed=$failed} | ConvertTo-Json -Compress"
                )
                result = _powershell_json(_run_powershell(script), empty="cleanup result")
                results.append({"id": category_id, **result})
                continue
            results.append({"id": category_id, "deleted": None, "failed": 0})
        return results
