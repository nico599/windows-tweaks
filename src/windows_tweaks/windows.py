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


def get_windows_edition() -> str | None:
    """Return the Windows edition caption, or None when it cannot be determined."""
    if os.name != "nt":
        return None
    try:
        result = _run_powershell(
            "Get-CimInstance Win32_OperatingSystem -ErrorAction Stop | "
            "Select-Object -ExpandProperty Caption | ConvertTo-Json -Compress"
        )
        value = _powershell_json(result, empty="Windows edition")
        return value.strip() if isinstance(value, str) and value.strip() else None
    except (OSError, ValueError, TypeError):
        return None


def get_windows_components() -> list[str]:
    """Return the names of enabled optional Windows features."""
    if os.name != "nt":
        return []
    try:
        result = _run_powershell(
            "try { Get-WindowsOptionalFeature -Online -ErrorAction Stop | "
            "Where-Object { $_.State -eq 'Enabled' } | "
            "Select-Object -ExpandProperty FeatureName } catch { "
            "Get-WindowsFeature -ErrorAction Stop | "
            "Where-Object { $_.Installed } | Select-Object -ExpandProperty Name }"
        )
        return _powershell_lines(result, empty="Windows component data")
    except (OSError, ValueError, TypeError):
        return []


def get_installed_services() -> list[str]:
    """Return the names of services installed on the local system."""
    if os.name != "nt":
        return []
    try:
        result = _run_powershell(
            "Get-Service -ErrorAction Stop | Select-Object -ExpandProperty Name"
        )
        return _powershell_lines(result, empty="Windows service data")
    except (OSError, ValueError, TypeError):
        return []


def get_hardware_capabilities() -> dict[str, bool]:
    """Return detected Hyper-V, GPU, and TPM capabilities."""
    if os.name != "nt":
        return {}
    try:
        result = _run_powershell(
            "$computer = Get-CimInstance Win32_ComputerSystem -ErrorAction SilentlyContinue; "
            "$video = @(Get-CimInstance Win32_VideoController -ErrorAction SilentlyContinue); "
            "$tpm = $false; "
            "try { $tpm = [bool](Get-Tpm -ErrorAction Stop).TpmPresent } catch {}; "
            "[ordered]@{ "
            "hyper_v = [bool]$computer.HypervisorPresent; "
            "gpu_present = $video.Count -gt 0; "
            "tpm = $tpm "
            "} | ConvertTo-Json -Compress"
        )
        value = _powershell_json(result, empty="hardware capability data")
        if not isinstance(value, dict):
            raise ValueError("PowerShell returned invalid hardware capability data")
        return {name: bool(value.get(name, False)) for name in ("hyper_v", "gpu_present", "tpm")}
    except (OSError, ValueError, TypeError):
        return {}


def get_policy_keys() -> list[str]:
    """Return relative policy key paths found below HKLM and HKCU policy roots."""
    if os.name != "nt":
        return []
    try:
        result = _run_powershell(
            "$roots = @("
            "'Registry::HKEY_LOCAL_MACHINE\\SOFTWARE\\Policies',"
            "'Registry::HKEY_CURRENT_USER\\SOFTWARE\\Policies'"
            "); "
            "foreach ($root in $roots) { "
            "if (Test-Path $root) { Get-ChildItem $root -Recurse -ErrorAction SilentlyContinue | "
            "ForEach-Object { $relative = $_.PSPath -replace "
            "'^Microsoft\\.PowerShell\\.Core\\\\Registry::HKEY_(LOCAL_MACHINE|CURRENT_USER)"
            "\\\\SOFTWARE\\\\Policies\\\\', ''; "
            "$relative; $relative.Split('\\')[-1] } } } | Sort-Object -Unique"
        )
        return _powershell_lines(result, empty="Windows policy data")
    except (OSError, ValueError, TypeError):
        return []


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


def _powershell_lines(result: subprocess.CompletedProcess, *, empty: str = "No data") -> list[str]:
    if result.returncode:
        raise OSError(result.stderr.strip() or f"PowerShell exited with code {result.returncode}")
    lines = [line.strip() for line in result.stdout.splitlines() if line.strip()]
    if not lines:
        raise ValueError(f"PowerShell returned empty {empty}")
    return lines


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


def relaunch_gui_as_admin(module: str = "windows_tweaks.gui") -> None:
    if os.name != "nt":
        raise OSError("Automatic elevation is available only on Windows.")
    try:
        result = ctypes.windll.shell32.ShellExecuteW(
            None,
            "runas",
            sys.executable,
            subprocess.list2cmdline(["-m", module]),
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

class Services:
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
        if not isinstance(data, list):
            raise ValueError("PowerShell returned malformed service inventory")
        services = []
        for index, item in enumerate(data):
            if not isinstance(item, dict) or not isinstance(item.get("name"), str) or not item["name"]:
                raise ValueError(
                    f"PowerShell returned malformed service inventory item {index + 1}"
                )
            dependencies = item.get("dependencies")
            if dependencies is None:
                dependencies = []
            elif isinstance(dependencies, str):
                dependencies = [dependencies]
            elif not isinstance(dependencies, list):
                raise ValueError(
                    f"PowerShell returned malformed service dependencies for {item['name']}"
                )
            services.append({
                **item,
                "display_name": str(item.get("display_name") or item["name"]),
                "description": str(item.get("description") or ""),
                "state": str(item.get("state") or "Unknown"),
                "start_mode": str(item.get("start_mode") or "Unknown"),
                "delayed_auto": bool(item.get("delayed_auto", False)),
                "dependencies": [str(value) for value in dependencies],
                "service_type": str(item.get("service_type") or ""),
            })
        return services

    def set_service(self, name: str, action: str) -> None:
        if action not in ("start", "stop", "disable", "enable"):
            raise ValueError("Unsupported service action")
        quoted = _powershell_quote(name)
        if action == "start":
            script = f"Start-Service -Name {quoted} -ErrorAction Stop"
        elif action == "stop":
            script = f"Stop-Service -Name {quoted} -Force -ErrorAction Stop"
        elif action == "disable":
            script = (
                f"Set-Service -Name {quoted} -StartupType Disabled -ErrorAction Stop; "
                f"Stop-Service -Name {quoted} -Force -ErrorAction SilentlyContinue"
            )
        else:
            script = f"Set-Service -Name {quoted} -StartupType Manual -ErrorAction Stop"
        result = _run_powershell(script + "; 'ok' | ConvertTo-Json")
        _powershell_json(result, empty="service update")


class Maintenance:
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
    Where-Object { $_.Name -ine 'desktop.ini' } |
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
if (Get-Command Get-ScheduledTask -ErrorAction SilentlyContinue) {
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
}
$items | ConvertTo-Json -Depth 4 -Compress
"""
        )
        data = _powershell_json(result, empty="startup inventory")
        if isinstance(data, dict):
            data = [data]
        if not isinstance(data, list):
            raise ValueError("PowerShell returned malformed startup inventory")
        items = []
        for index, item in enumerate(data):
            if not isinstance(item, dict):
                raise ValueError(
                    f"PowerShell returned malformed startup inventory item {index + 1}"
                )
            identifier = item.get("id")
            name = item.get("name")
            if not isinstance(identifier, str) or not identifier or not isinstance(name, str) or not name:
                raise ValueError(
                    f"PowerShell returned incomplete startup inventory item {index + 1}"
                )
            provider = str(item.get("provider") or "unknown")
            items.append({
                **item,
                "provider": provider,
                "command": str(item.get("command") or ""),
                "source": str(item.get("source") or provider),
                "enabled": bool(item.get("enabled", False)),
                "can_toggle": bool(item.get("can_toggle", False)),
            })
        return items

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
$recycleBin=Get-Command Clear-RecycleBin -ErrorAction SilentlyContinue
$items += FileSummary 'recycle-bin' 'Recycle Bin' 'Items currently in this administrator account Recycle Bin. They remain recoverable until cleared.' @() $true
$items[-1]['supported']=[bool]$recycleBin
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
        if not isinstance(data, list):
            raise ValueError("PowerShell returned malformed cleanup inventory")
        items = []
        for index, item in enumerate(data):
            if not isinstance(item, dict) or not isinstance(item.get("id"), str) or not item["id"]:
                raise ValueError(
                    f"PowerShell returned malformed cleanup inventory item {index + 1}"
                )
            item_count = item.get("item_count")
            size_bytes = item.get("size_bytes")
            if item_count is not None and not isinstance(item_count, (int, float)):
                raise ValueError(
                    f"PowerShell returned malformed cleanup count for {item['id']}"
                )
            if size_bytes is not None and not isinstance(size_bytes, (int, float)):
                raise ValueError(
                    f"PowerShell returned malformed cleanup size for {item['id']}"
                )
            items.append({
                **item,
                "name": str(item.get("name") or item["id"]),
                "description": str(item.get("description") or ""),
                "item_count": int(item_count) if item_count is not None else None,
                "size_bytes": int(size_bytes) if size_bytes is not None else None,
                "reversible": bool(item.get("reversible", False)),
                "supported": bool(item.get("supported", True)),
            })
        return items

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
