"""Windows APIs used by the central service."""

from __future__ import annotations

import ctypes
import json
import os
import re
import subprocess
import sys
from typing import Any


def current_windows_build() -> int | None:
    """Return the local Windows build number.

    Returns:
        The numeric OS build, or ``None`` when running on another platform or
        when PowerShell output cannot be read and parsed.

    The probe reports the running kernel build; it does not identify the
    installed feature experience pack or an application compatibility level.
    """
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
    """Return the Windows edition caption reported by CIM.

    Examples include ``"Microsoft Windows 11 Pro"`` and
    ``"Microsoft Windows Server 2022 Datacenter"``.

    Returns:
        The trimmed edition caption, or ``None`` on non-Windows systems or when
        PowerShell/CIM cannot provide a usable value.

    Edition wording is localized and may vary between Windows releases, so
    callers should treat the result as descriptive rather than as a stable
    machine identifier.
    """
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
    """Return names of enabled optional Windows features.

    Returns:
        Feature names such as ``"Hyper-V"`` or ``"VirtualMachinePlatform"``.
        An empty list is returned on non-Windows systems, when no features are
        enabled, or when both optional-feature and server-feature probes fail.

    Client Windows and Server use different PowerShell cmdlets. The function
    tries ``Get-WindowsOptionalFeature`` first and falls back to
    ``Get-WindowsFeature``. Names reflect PowerShell's feature identifiers and
    are not guaranteed to match Control Panel display labels.
    """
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
    """Return service names installed on the local system.

    Returns:
        PowerShell service names such as ``"Spooler"`` and ``"WSearch"``, or an
        empty list on non-Windows systems or when the service inventory fails.

    The result includes installed services regardless of current state. It does
    not indicate whether a service is running, disabled, or accessible to the
    current user; detailed state is provided separately by :class:`Services`.
    """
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
    """Return detected Hyper-V, GPU, and TPM capability flags.

    Returns:
        A mapping containing ``hyper_v``, ``gpu_present``, and ``tpm`` boolean
        values. An empty mapping is returned on non-Windows systems or when the
        combined PowerShell/CIM probe cannot be parsed.

    ``hyper_v`` represents the reported hypervisor-presence flag, not proof
    that the optional Hyper-V Windows feature is enabled. GPU detection only
    reports at least one video controller, and TPM detection reflects the
    machine's TPM service response. These are suitability hints, not exhaustive
    hardware or driver validation.
    """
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


def get_device_profile() -> dict:
    """Return a compact device-management profile for the local computer."""
    if os.name != "nt":
        return {}
    try:
        result = _run_powershell(
            "$computer = Get-CimInstance Win32_ComputerSystem -ErrorAction SilentlyContinue; "
            "$processor = Get-CimInstance Win32_Processor -ErrorAction SilentlyContinue | "
            "Select-Object -First 1; "
            "$operatingSystem = Get-CimInstance Win32_OperatingSystem -ErrorAction SilentlyContinue; "
            "$video = @(Get-CimInstance Win32_VideoController -ErrorAction SilentlyContinue | "
            "Where-Object { $_.Name }); "
            "$disks = @(Get-PhysicalDisk -ErrorAction SilentlyContinue | "
            "Select-Object -Property FriendlyName, MediaType, BusType, Size); "
            "[ordered]@{ "
            "computer_name = [string]$computer.Name; "
            "manufacturer = [string]$computer.Manufacturer; "
            "model = [string]$computer.Model; "
            "processor = [string]$processor.Name; "
            "processor_cores = [int]$processor.NumberOfCores; "
            "logical_processors = [int]$processor.NumberOfLogicalProcessors; "
            "memory_bytes = [int64]$computer.TotalPhysicalMemory; "
            "operating_system = [string]$operatingSystem.Caption; "
            "operating_system_build = [string]$operatingSystem.BuildNumber; "
            "graphics = @($video | ForEach-Object { [string]$_.Name }); "
            "disks = @($disks | ForEach-Object { [ordered]@{ "
            "name = [string]$_.FriendlyName; "
            "media_type = [string]$_.MediaType; "
            "bus_type = [string]$_.BusType; "
            "size_bytes = [int64]$_.Size "
            "} }) "
            "} | ConvertTo-Json -Depth 5 -Compress"
        )
        value = _powershell_json(result, empty="device profile")
        if not isinstance(value, dict):
            raise ValueError("PowerShell returned invalid device profile data")
        value["graphics"] = value.get("graphics") or []
        value["disks"] = value.get("disks") or []
        return value
    except (OSError, ValueError, TypeError):
        return {}


def get_policy_keys() -> list[str]:
    """Return discoverable policy key names below HKLM and HKCU.

    Returns:
        Relative policy paths and their leaf names from
        ``SOFTWARE\\Policies``. The list is empty on non-Windows systems, when
        neither policy root is accessible, or when PowerShell cannot inspect it.

    Results are deduplicated but do not include key values. Access may be
    limited by registry permissions, and a missing key does not establish that
    a corresponding Group Policy is supported by every Windows build.
    """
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

    def list(
        self,
        *,
        include_manifest: bool = False,
        names: list[str] | None = None,
    ) -> list[dict]:
        if names is not None and (
            not isinstance(names, list)
            or not all(isinstance(name, str) and name for name in names)
        ):
            raise ValueError("AppX names must be a list of strings")
        filter_names = ""
        if names is not None:
            if not names:
                return []
            quoted_names = ",".join(
                _powershell_quote(name) for name in dict.fromkeys(names)
            )
            filter_names = (
                f"$names=@({quoted_names}); "
            )
        manifest = ""
        if include_manifest:
            manifest = (
                "try { $m=Get-AppxPackageManifest -Package $p.PackageFullName -ErrorAction Stop; "
                "$record['ManifestDisplayName']=[string]$m.Package.Properties.DisplayName; "
                "$record['ManifestPublisherDisplayName']=[string]$m.Package.Properties.PublisherDisplayName; "
                "$record['ManifestDescription']=[string]$m.Package.Properties.Description; "
                "$record['ManifestLogo']=[string]$m.Package.Properties.Logo; "
                "try { $logoPath=Join-Path $p.InstallLocation $record['ManifestLogo']; "
                "if (Test-Path -LiteralPath $logoPath -PathType Leaf) { "
                "$record['ManifestLogoMime']=switch -Regex ([IO.Path]::GetExtension($logoPath).ToLowerInvariant()) "
                "{ '\\.png$' {'image/png'} '\\.jpe?g$' {'image/jpeg'} default {'image/png'} }; "
                "$record['ManifestLogoBase64']=[Convert]::ToBase64String("
                "[IO.File]::ReadAllBytes($logoPath)) } } catch {}; "
                "$record['ManifestBackgroundColor']=[string]$m.Package.Properties.BackgroundColor; "
                "$record['OSMinVersion']=[string]$m.Package.Prerequisites.OSMinVersion; "
                "$record['OSMaxVersionTested']=[string]$m.Package.Prerequisites.OSMaxVersionTested; "
                "$record['Applications']=@($m.Package.Applications.Application | "
                "Where-Object { $null -ne $_ } | ForEach-Object { "
                "[ordered]@{ id=[string]$_.Id; executable=[string]$_.Executable; "
                "entry_point=[string]$_.EntryPoint; start_page=[string]$_.StartPage } }); "
                "$record['Capabilities']=@($m.Package.SelectNodes("
                "\"//*[local-name()='Capability' or local-name()='DeviceCapability' or local-name()='CustomCapability']\""
                ") | Where-Object { $_.Name } | ForEach-Object { [string]$_.Name } | "
                "Sort-Object -Unique); "
                "$record['Extensions']=@($m.Package.SelectNodes(\"//*[local-name()='Extension']\") | "
                "Where-Object { $_.Category } | ForEach-Object { [string]$_.Category } | "
                "Sort-Object -Unique); "
                "$record['Dependencies']=@($m.Package.Dependencies.PackageDependency | "
                "Where-Object { $null -ne $_ } | ForEach-Object { "
                "[ordered]@{ name=[string]$_.Name; publisher=[string]$_.Publisher; "
                "min_version=[string]$_.MinVersion } }) "
                "} catch { $record['ManifestError']=[string]$_.Exception.Message }; "
            )
        package_details = ""
        if include_manifest:
            package_details = (
                "$files=@(); try { if ($p.InstallLocation -and "
                "(Test-Path -LiteralPath $p.InstallLocation)) { "
                "$files=@(Get-ChildItem -LiteralPath $p.InstallLocation -File -Recurse -Force "
                "-ErrorAction SilentlyContinue) } } catch {}; "
                "$record['InstallSizeBytes']=[int64](($files | Measure-Object -Property Length -Sum).Sum); "
                "$record['InstallFileCount']=[int]$files.Count; "
                "try { $record['InstalledAt']=([datetime](Get-Item -LiteralPath "
                "$p.InstallLocation -ErrorAction Stop).CreationTimeUtc).ToString('o') } catch { "
                "$record['InstalledAt']=$null }; "
                "$record['PackageUsers']=@($p.PackageUserInformation | ForEach-Object { "
                "[ordered]@{ user=[string]$_.UserSecurityId; state=[string]$_.InstallState } }); "
                "$dataRoot=Join-Path $env:LOCALAPPDATA (Join-Path 'Packages' $p.PackageFamilyName); "
                "$record['DataSizeBytes']=0; $record['DataLocations']=@(); "
                "foreach ($state in @('LocalState','LocalCache','RoamingState','TempState')) { "
                "$statePath=Join-Path $dataRoot $state; if (-not (Test-Path -LiteralPath $statePath)) { continue }; "
                "$stateFiles=@(Get-ChildItem -LiteralPath $statePath -File -Recurse -Force "
                "-ErrorAction SilentlyContinue); $stateSize=[int64](($stateFiles | "
                "Measure-Object -Property Length -Sum).Sum); $record['DataSizeBytes'] += $stateSize; "
                "$record['DataLocations'] += [ordered]@{ name=$state; path=$statePath; "
                "size_bytes=$stateSize; file_count=[int]$stateFiles.Count } }; "
            )
        result = self._run(
            filter_names
            + "$records=@(Get-AppxPackage -AllUsers -ErrorAction Stop | "
            + ("Where-Object { $names -contains $_.Name } | " if names is not None else "")
            + "ForEach-Object { "
            "$p=$_; $record=[ordered]@{ Name=[string]$p.Name; "
            "PackageFamilyName=[string]$p.PackageFamilyName; PackageFullName=[string]$p.PackageFullName; "
            "Publisher=[string]$p.Publisher; PublisherId=[string]$p.PublisherId; "
            "Version=[string]$p.Version; Architecture=[string]$p.Architecture; "
            "InstallLocation=[string]$p.InstallLocation; Status=[string]$p.Status; "
            "IsFramework=$p.IsFramework; IsResourcePackage=$p.IsResourcePackage; IsBundle=$p.IsBundle; "
            "IsDevelopmentMode=$p.IsDevelopmentMode; IsPartiallyStaged=$p.IsPartiallyStaged }; "
            + manifest + package_details
            + "[pscustomobject]$record }); ConvertTo-Json -InputObject $records -Depth 8 -Compress"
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
                package.update({
                    "install_size_bytes": int(item.get("InstallSizeBytes") or 0),
                    "install_file_count": int(item.get("InstallFileCount") or 0),
                    "installed_at": item.get("InstalledAt"),
                    "package_users": item.get("PackageUsers") or [],
                    "data_size_bytes": int(item.get("DataSizeBytes") or 0),
                    "data_locations": item.get("DataLocations") or [],
                })
                if "ManifestError" in item:
                    package["manifest_error"] = str(item["ManifestError"] or "Manifest query failed")
                else:
                    applications, dependencies = item.get("Applications"), item.get("Dependencies")
                    if (not isinstance(applications, list) or not isinstance(dependencies, list)
                        or not all(isinstance(entry, dict) for entry in applications + dependencies)):
                        raise ValueError(f"PowerShell returned malformed manifest data for {item['Name']}")
                    package.update({
                        "manifest_display_name": str(item.get("ManifestDisplayName") or ""),
                        "manifest_publisher_display_name": str(
                            item.get("ManifestPublisherDisplayName") or ""
                        ),
                        "manifest_description": str(item.get("ManifestDescription") or ""),
                        "manifest_logo": str(item.get("ManifestLogo") or ""),
                        "manifest_logo_base64": str(
                            item.get("ManifestLogoBase64") or ""
                        ),
                        "manifest_logo_mime": str(
                            item.get("ManifestLogoMime") or "image/png"
                        ),
                        "manifest_background_color": str(
                            item.get("ManifestBackgroundColor") or ""
                        ),
                        "os_min_version": str(item.get("OSMinVersion") or ""),
                        "os_max_version_tested": str(item.get("OSMaxVersionTested") or ""),
                        "applications": applications, "dependencies": dependencies,
                        "capabilities": [
                            str(capability)
                            for capability in (item.get("Capabilities") or [])
                        ],
                        "extensions": [
                            str(extension)
                            for extension in (item.get("Extensions") or [])
                        ],
                    })
            packages.append(package)
        return packages

    def live_details(self, name: str) -> dict:
        if not isinstance(name, str) or not name:
            raise ValueError("Provide an exact AppX package name")
        quoted = _powershell_quote(name)
        result = self._run(
            f"$name={quoted}; "
            "$packages=@(Get-AppxPackage -AllUsers -ErrorAction Stop | Where-Object {$_.Name -ieq $name}); "
            "if ($packages.Count -eq 0) { [Console]::Error.WriteLine('Package not found'); exit 3 }; "
            "$p=$packages[0]; $root=[string]$p.InstallLocation; "
            "$paths=@(); try { $m=Get-AppxPackageManifest -Package $p.PackageFullName -ErrorAction Stop; "
            "$paths=@($m.Package.Applications.Application | Where-Object {$null -ne $_.Executable} | "
            "ForEach-Object {[IO.Path]::GetFullPath([IO.Path]::Combine($root,[string]$_.Executable))}) } catch {}; "
            "function MatchingProcesses { Get-Process -ErrorAction SilentlyContinue | Where-Object { "
            "try { $processPath=[string]$_.Path; if (-not $processPath) { $false } "
            "elseif ($paths -contains $processPath) { $true } "
            "elseif ($root -and $processPath.StartsWith($root, [StringComparison]::OrdinalIgnoreCase)) "
            "{ $true } else { $false } } catch { $false } } }; "
            "$before=@(MatchingProcesses); $beforeCpu=@{}; foreach ($item in $before) { "
            "try { $beforeCpu[[string]$item.Id]=$item.TotalProcessorTime.TotalSeconds } catch {} }; "
            "Start-Sleep -Milliseconds 1000; $after=@(MatchingProcesses); "
            "$cpu=0.0; foreach ($item in $after) { "
            "if ($beforeCpu.ContainsKey([string]$item.Id)) { "
            "try { $cpu += $item.TotalProcessorTime.TotalSeconds - $beforeCpu[[string]$item.Id] } "
            "catch {} } }; "
            "$packageBytes=0; if ($root -and (Test-Path -LiteralPath $root)) { "
            "$packageBytes=[int64]((Get-ChildItem -LiteralPath $root -File -Recurse -Force "
            "-ErrorAction SilentlyContinue | Measure-Object -Property Length -Sum).Sum) }; "
            "$dataRoot=Join-Path $env:LOCALAPPDATA (Join-Path 'Packages' $p.PackageFamilyName); "
            "$dataBytes=0; foreach ($state in @('LocalState','LocalCache','RoamingState','TempState')) { "
            "$statePath=Join-Path $dataRoot $state; if (Test-Path -LiteralPath $statePath) { "
            "$dataBytes += [int64]((Get-ChildItem -LiteralPath $statePath -File -Recurse -Force "
            "-ErrorAction SilentlyContinue | Measure-Object -Property Length -Sum).Sum) } }; "
            "$memory=[int64](($after | ForEach-Object {[int64]$_.WorkingSet64} | "
            "Measure-Object -Sum).Sum); "
            "[ordered]@{ running=[bool]$after.Count; process_count=[int]$after.Count; "
            "memory_bytes=$memory; cpu_percent=[double](($cpu / [Environment]::ProcessorCount) * 100); "
            "package_bytes=$packageBytes; data_bytes=$dataBytes; "
            "sampled_at=[DateTime]::UtcNow.ToString('o') } | ConvertTo-Json -Compress"
        )
        if result.returncode:
            raise OSError(result.stderr.strip() or f"PowerShell exited with code {result.returncode}")
        try:
            data = json.loads(result.stdout)
        except json.JSONDecodeError as exc:
            raise ValueError("PowerShell returned invalid live AppX data") from exc
        required = {
            "running": bool,
            "process_count": int,
            "memory_bytes": int,
            "cpu_percent": (int, float),
            "package_bytes": int,
            "data_bytes": int,
            "sampled_at": str,
        }
        if not isinstance(data, dict) or any(
            not isinstance(data.get(key), kinds)
            for key, kinds in required.items()
        ):
            raise ValueError("PowerShell returned malformed live AppX data")
        return data

    def firewall(self, name: str, *, blocked: bool | None = None) -> dict:
        if not isinstance(name, str) or not name:
            raise ValueError("Provide an exact AppX package name")
        quoted = _powershell_quote(name)
        rule_prefix = f"Windows Tweaks - Block {name} - "
        if blocked is None:
            script = (
                f"$name={quoted}; "
                "$packages=@(Get-AppxPackage -AllUsers -ErrorAction Stop | "
                "Where-Object {$_.Name -ieq $name}); "
                "if ($packages.Count -eq 0) { exit 3 }; "
                "$p=$packages[0]; $root=[string]$p.InstallLocation; "
                "$m=Get-AppxPackageManifest -Package $p.PackageFullName -ErrorAction Stop; "
                "$paths=@($m.Package.Applications.Application | "
                "Where-Object {$null -ne $_.Executable} | "
                "ForEach-Object {[IO.Path]::Combine($root,[string]$_.Executable)}); "
                "$rules=@(Get-NetFirewallRule -PolicyStore ActiveStore "
                "-ErrorAction SilentlyContinue | Where-Object { "
                "$_.Direction -eq 'Outbound' -and $_.DisplayName -like "
                f"'{rule_prefix.replace(chr(39), chr(39)*2)}*' }} | ForEach-Object {{ "
                "$rule=$_; $filter=$rule | Get-NetFirewallApplicationFilter -ErrorAction SilentlyContinue; "
                "[ordered]@{ name=[string]$rule.DisplayName; enabled=[bool]$rule.Enabled; "
                "action=[string]$rule.Action; program=[string]$filter.Program } }); "
                "[ordered]@{ executables=$paths; rules=$rules } | ConvertTo-Json -Depth 5 -Compress"
            )
        elif blocked:
            script = (
                f"$name={quoted}; "
                "$packages=@(Get-AppxPackage -AllUsers -ErrorAction Stop | "
                "Where-Object {$_.Name -ieq $name}); "
                "if ($packages.Count -eq 0) { exit 3 }; "
                "$p=$packages[0]; $root=[string]$p.InstallLocation; "
                "$m=Get-AppxPackageManifest -Package $p.PackageFullName -ErrorAction Stop; "
                "$paths=@($m.Package.Applications.Application | "
                "Where-Object {$null -ne $_.Executable} | "
                "ForEach-Object {[IO.Path]::Combine($root,[string]$_.Executable)} | "
                "Where-Object {$_.Trim()}); "
                "if ($paths.Count -eq 0) { [Console]::Error.WriteLine('No executable found'); exit 4 }; "
                f"$index=0; foreach ($path in $paths) {{ $index++; "
                f"New-NetFirewallRule -PolicyStore ActiveStore -DisplayName '{rule_prefix.replace(chr(39), chr(39)*2)}' + $index "
                "-Direction Outbound -Action Block -Program $path -Profile Any -Enabled True "
                "-ErrorAction Stop | Out-Null }; 'ok' | ConvertTo-Json"
            )
        else:
            script = (
                f"$prefix='{rule_prefix.replace(chr(39), chr(39)*2)}'; "
                "Get-NetFirewallRule -PolicyStore ActiveStore -Direction Outbound "
                "-ErrorAction SilentlyContinue | Where-Object { $_.DisplayName.StartsWith($prefix) } | "
                "Remove-NetFirewallRule -ErrorAction Stop; 'ok' | ConvertTo-Json"
            )
        result = self._run(script)
        if result.returncode:
            raise OSError(result.stderr.strip() or f"PowerShell exited with code {result.returncode}")
        if blocked is not None:
            return {"name": name, "blocked": blocked}
        try:
            data = json.loads(result.stdout)
        except json.JSONDecodeError as exc:
            raise ValueError("PowerShell returned invalid firewall data") from exc
        if not isinstance(data, dict):
            raise ValueError("PowerShell returned malformed firewall data")
        rules = data.get("rules") or []
        executables = data.get("executables") or []
        if not isinstance(rules, list) or not isinstance(executables, list):
            raise ValueError("PowerShell returned malformed firewall rule data")
        return {
            "name": name,
            "blocked": any(bool(rule.get("enabled")) for rule in rules),
            "executables": [str(path) for path in executables],
            "rules": rules,
        }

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
    def live_details(self, name: str) -> dict:
        if not isinstance(name, str) or not name:
            raise ValueError("Provide an exact service name")
        quoted = _powershell_quote(name)
        result = _run_powershell(
            f"$name={quoted}; "
            "$service=Get-CimInstance Win32_Service -ErrorAction Stop | "
            "Where-Object {$_.Name -ieq $name} | Select-Object -First 1; "
            "if (-not $service) { [Console]::Error.WriteLine('Service not found'); exit 3 }; "
            "$processId=[int]$service.ProcessId; $running=$processId -gt 0; "
            "$path=[string]$service.PathName; $shared=$service.ServiceType -like '*ShareProcess*'; "
            "$executable=$null; if ($path -match '^\\s*\"([^\"]+)\"') { $executable=$Matches[1] } "
            "elseif ($path -match '^\\s*(\\S+)') { $executable=$Matches[1] }; "
            "$before=$null; $beforeCpu=0.0; if ($running) { "
            "try { $before=Get-Process -Id $processId -ErrorAction Stop; "
            "$beforeCpu=$before.TotalProcessorTime.TotalSeconds } catch { $running=$false } }; "
            "Start-Sleep -Milliseconds 1000; $after=$null; $cpu=0.0; $memory=0; "
            "if ($running) { try { $after=Get-Process -Id $processId -ErrorAction Stop; "
            "$cpu=($after.TotalProcessorTime.TotalSeconds-$beforeCpu) / "
            "[Environment]::ProcessorCount * 100; $memory=[int64]$after.WorkingSet64 } catch {} }; "
            "$size=0; $expanded=[Environment]::ExpandEnvironmentVariables($executable); "
            "if ($expanded -and (Test-Path -LiteralPath $expanded -PathType Leaf)) { "
            "try { $size=[int64](Get-Item -LiteralPath $expanded).Length } catch {} }; "
            "[ordered]@{ running=[bool]$running; process_count=[int]([bool]$running); "
            "process_id=[int]$processId; shared_process=[bool]$shared; "
            "memory_bytes=[int64]$memory; cpu_percent=[double]$cpu; "
            "executable_bytes=[int64]$size; executable=[string]$expanded; "
            "sampled_at=[DateTime]::UtcNow.ToString('o') } | ConvertTo-Json -Compress"
        )
        if result.returncode:
            raise OSError(
                result.stderr.strip()
                or f"PowerShell exited with code {result.returncode}"
            )
        try:
            data = json.loads(result.stdout)
        except json.JSONDecodeError as exc:
            raise ValueError("PowerShell returned invalid live service data") from exc
        required = {
            "running": bool,
            "process_count": int,
            "process_id": int,
            "shared_process": bool,
            "memory_bytes": int,
            "cpu_percent": (int, float),
            "executable_bytes": int,
            "executable": str,
            "sampled_at": str,
        }
        if not isinstance(data, dict) or any(
            not isinstance(data.get(key), kinds)
            for key, kinds in required.items()
        ):
            raise ValueError("PowerShell returned malformed live service data")
        return data

    def list_services(self) -> list[dict]:
        result = _run_powershell(
            r"""
Get-CimInstance Win32_Service -ErrorAction Stop | ForEach-Object {
  $service=$_
  $delayed=$false
  $processId=[int]$service.ProcessId
  $memoryBytes=0
  try { if ($processId -gt 0) { $memoryBytes=[int64](Get-Process -Id $processId -ErrorAction Stop).WorkingSet64 } } catch {}
  $executable=[string]$service.PathName
  if ($executable -match '^\\s*\"([^\"]+)\"') { $executable=$Matches[1] }
  elseif ($executable -match '^\\s*(\\S+)') { $executable=$Matches[1] }
  $executable=[Environment]::ExpandEnvironmentVariables($executable)
  $executableBytes=0
  try { if ($executable -and (Test-Path -LiteralPath $executable -PathType Leaf)) {
    $executableBytes=[int64](Get-Item -LiteralPath $executable).Length
  } } catch {}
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
    process_id=$processId
    shared_process=[bool]($service.ServiceType -like '*ShareProcess*')
    memory_bytes=$memoryBytes
    executable=[string]$executable
    executable_bytes=$executableBytes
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
                "process_id": int(item.get("process_id") or 0),
                "shared_process": bool(item.get("shared_process", False)),
                "memory_bytes": int(item.get("memory_bytes") or 0),
                "executable": str(item.get("executable") or ""),
                "executable_bytes": int(item.get("executable_bytes") or 0),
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


class VisualEffects:
    SPIF_UPDATEINIFILE = 0x01
    SPIF_SENDCHANGE = 0x02
    BOOL_SETTINGS = {
        "drag_full_windows": (0x0026, 0x0025),
        "window_shadows": (0x1024, 0x1025),
        "font_smoothing": (0x004A, 0x004B),
    }

    class _AnimationInfo(ctypes.Structure):
        _fields_ = [
            ("cbSize", ctypes.c_uint),
            ("iMinAnimate", ctypes.c_int),
        ]

    DEFINITIONS = (
        {
            "id": "drag_full_windows",
            "name": "Show window contents while dragging",
            "description": "Keep the full window visible while it is moved instead of showing only an outline.",
        },
        {
            "id": "window_animations",
            "name": "Animate windows when minimizing and maximizing",
            "description": "Animate window transitions when applications are minimized, maximized, or restored.",
        },
        {
            "id": "window_shadows",
            "name": "Show shadows under windows",
            "description": "Draw the desktop window drop shadow exposed by the Windows user interface settings.",
        },
        {
            "id": "font_smoothing",
            "name": "Smooth edges of screen fonts",
            "description": "Enable Windows font smoothing for on-screen text.",
        },
    )

    def _system_parameters_info(self) -> Any:
        if os.name != "nt":
            raise OSError("Visual effects are available only on Windows.")
        try:
            function = ctypes.windll.user32.SystemParametersInfoW
        except (AttributeError, OSError) as exc:
            raise OSError("Windows visual effects API is unavailable") from exc
        function.argtypes = [
            ctypes.c_uint,
            ctypes.c_uint,
            ctypes.c_void_p,
            ctypes.c_uint,
        ]
        function.restype = ctypes.c_int
        return function

    def list(self) -> list[dict]:
        function = self._system_parameters_info()
        items = []
        for definition in self.DEFINITIONS:
            setting_id = definition["id"]
            if setting_id == "window_animations":
                info = self._AnimationInfo()
                info.cbSize = ctypes.sizeof(info)
                if not function(0x0048, info.cbSize, ctypes.byref(info), 0):
                    raise OSError("Could not read Windows animation settings")
                enabled = bool(info.iMinAnimate)
            else:
                value = ctypes.c_int()
                getter, _ = self.BOOL_SETTINGS[setting_id]
                if not function(getter, 0, ctypes.byref(value), 0):
                    raise OSError(f"Could not read Windows visual effect {setting_id!r}")
                enabled = bool(value.value)
            items.append({**definition, "enabled": enabled})
        return items

    def set(self, setting_id: str, enabled: bool) -> None:
        function = self._system_parameters_info()
        flags = self.SPIF_UPDATEINIFILE | self.SPIF_SENDCHANGE
        if setting_id == "window_animations":
            info = self._AnimationInfo()
            info.cbSize = ctypes.sizeof(info)
            info.iMinAnimate = int(enabled)
            if not function(0x0049, info.cbSize, ctypes.byref(info), flags):
                raise OSError("Could not update Windows animation settings")
            return
        try:
            _, setter = self.BOOL_SETTINGS[setting_id]
        except KeyError as exc:
            raise ValueError(f"Unknown visual effect: {setting_id!r}") from exc
        if not isinstance(enabled, bool):
            raise ValueError("Visual effect state must be boolean")
        if not function(setter, int(enabled), None, flags):
            raise OSError(f"Could not update Windows visual effect {setting_id!r}")


class PowerSettings:
    TIMEOUTS = {
        "display_timeout": (
            "7516B95F-F776-4464-8C53-06167F40CC99",
            "3C0BC021-C8A8-4E07-A973-6B14CBCB2B7E",
        ),
        "sleep_timeout": (
            "238C9FA8-0AAD-41ED-83F4-97BE242C8F20",
            "29F6C1DB-86DA-48C5-9FDB-F2B67B1F44DA",
        ),
        "hibernate_timeout": (
            "238C9FA8-0AAD-41ED-83F4-97BE242C8F20",
            "9D7815A6-7EE4-497E-8888-515A05F02364",
        ),
    }

    def __init__(self) -> None:
        self._runner = subprocess.run

    def _run(self, *arguments: str) -> str:
        if os.name != "nt":
            raise OSError("Power settings are available only on Windows.")
        try:
            result = self._runner(
                ["powercfg", *arguments],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=30,
                check=False,
            )
        except FileNotFoundError as exc:
            raise OSError("powercfg was not found") from exc
        except subprocess.TimeoutExpired as exc:
            raise OSError("powercfg timed out") from exc
        if result.returncode:
            raise OSError(result.stderr.strip() or f"powercfg exited with code {result.returncode}")
        return result.stdout

    def list(self) -> dict:
        plan_output = self._run("/list")
        active_output = self._run("/getactivescheme")
        active_match = re.search(
            r"([0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})",
            active_output,
            re.IGNORECASE,
        )
        active_guid = active_match.group(1) if active_match else ""
        plans = []
        for line in plan_output.splitlines():
            match = re.search(
                r"([0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})\s+\((.*?)\)",
                line,
                re.IGNORECASE,
            )
            if match:
                plans.append({
                    "id": match.group(1),
                    "name": match.group(2).strip(),
                })
        if not active_guid or not plans:
            raise OSError("Power plan inventory could not be parsed")
        settings = []
        definitions = {
            "display_timeout": ("Display timeout", "Turn off the display after inactivity."),
            "sleep_timeout": ("Sleep timeout", "Put the computer to sleep after inactivity."),
            "hibernate_timeout": ("Hibernate timeout", "Hibernate after the configured idle period."),
        }
        for setting_id, (subgroup, setting) in self.TIMEOUTS.items():
            values = re.findall(
                r"0x([0-9a-f]+)",
                self._run("/query", "SCHEME_CURRENT", subgroup, setting),
                re.IGNORECASE,
            )
            if len(values) < 2:
                raise OSError(f"Could not parse power setting {setting_id!r}")
            ac_seconds, dc_seconds = [int(value, 16) for value in values[-2:]]
            settings.append({
                "id": setting_id,
                "name": definitions[setting_id][0],
                "description": definitions[setting_id][1],
                "ac_minutes": ac_seconds // 60,
                "dc_minutes": dc_seconds // 60,
            })
        return {
            "active_plan": active_guid,
            "plans": plans,
            "settings": settings,
        }

    def set_plan(self, plan_id: str) -> None:
        if not re.fullmatch(
            r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}",
            plan_id,
            re.IGNORECASE,
        ):
            raise ValueError("Invalid power plan identifier")
        self._run("/setactive", plan_id)

    def set_timeout(
        self,
        setting_id: str,
        ac_minutes: int,
        dc_minutes: int,
    ) -> None:
        try:
            subgroup, setting = self.TIMEOUTS[setting_id]
        except KeyError as exc:
            raise ValueError(f"Unknown power timeout: {setting_id!r}") from exc
        if (
            not isinstance(ac_minutes, int)
            or isinstance(ac_minutes, bool)
            or not isinstance(dc_minutes, int)
            or isinstance(dc_minutes, bool)
            or ac_minutes < 0
            or dc_minutes < 0
        ):
            raise ValueError("Power timeouts must be non-negative whole minutes")
        self._run(
            "/setacvalueindex",
            "SCHEME_CURRENT",
            subgroup,
            setting,
            str(ac_minutes * 60),
        )
        self._run(
            "/setdcvalueindex",
            "SCHEME_CURRENT",
            subgroup,
            setting,
            str(dc_minutes * 60),
        )
        self._run("/setactive", "SCHEME_CURRENT")


class Maintenance:
    def analyze_app_data(self, limit: int = 30) -> list[dict]:
        if limit < 1 or limit > 200:
            raise ValueError("AppData result limit must be between 1 and 200")
        script = r"""
$ErrorActionPreference='Continue'
$items=[System.Collections.Generic.List[object]]::new()
$roots=@(
  @{name='Local'; path=$env:LOCALAPPDATA},
  @{name='LocalLow'; path=Join-Path $env:USERPROFILE 'AppData\LocalLow'},
  @{name='Roaming'; path=$env:APPDATA}
) | Where-Object { $_.path -and (Test-Path -LiteralPath $_.path) }
foreach ($root in $roots) {
  Get-ChildItem -LiteralPath $root.path -Directory -Force -ErrorAction SilentlyContinue |
    ForEach-Object {
      $folder=$_
      $files=@(Get-ChildItem -LiteralPath $folder.FullName -File -Recurse -Force -ErrorAction SilentlyContinue)
      $size=[int64](($files | Measure-Object -Property Length -Sum).Sum)
      $items.Add([pscustomobject][ordered]@{
        name=$folder.Name
        path=$folder.FullName
        root=$root.name
        size_bytes=$size
        file_count=[int]$files.Count
        kind='application-data'
        safe_to_delete=$false
        note='Application-owned data; inspect before any cleanup.'
      })
    }
}
$cachePaths=@(
  @{name='Microsoft Edge cache'; path=Join-Path $env:LOCALAPPDATA 'Microsoft\Edge\User Data\Default\Cache'; note='Browser cache; regenerated after reopening Edge.'},
  @{name='Google Chrome cache'; path=Join-Path $env:LOCALAPPDATA 'Google\Chrome\User Data\Default\Cache'; note='Browser cache; regenerated after reopening Chrome.'},
  @{name='Microsoft Edge GPU cache'; path=Join-Path $env:LOCALAPPDATA 'Microsoft\Edge\User Data\Default\GPUCache'; note='Browser GPU cache; close Edge before cleanup.'},
  @{name='DirectX shader cache'; path=Join-Path $env:LOCALAPPDATA 'D3DSCache'; note='GPU shader cache; Windows and games can regenerate it.'},
  @{name='Discord cache'; path=Join-Path $env:APPDATA 'discord\Cache'; note='Discord cache; close Discord before cleanup.'},
  @{name='VS Code cache'; path=Join-Path $env:APPDATA 'Code\Cache'; note='Editor cache; close Visual Studio Code before cleanup.'},
  @{name='VS Code GPU cache'; path=Join-Path $env:APPDATA 'Code\GPUCache'; note='Editor GPU cache; close Visual Studio Code before cleanup.'},
  @{name='Windows Error Reports'; path=Join-Path $env:LOCALAPPDATA 'Microsoft\Windows\WER'; note='Problem reports and diagnostic archives.'}
)
foreach ($cache in $cachePaths) {
  if (-not (Test-Path -LiteralPath $cache.path)) { continue }
  $files=@(Get-ChildItem -LiteralPath $cache.path -File -Recurse -Force -ErrorAction SilentlyContinue)
  $items.Add([pscustomobject][ordered]@{
    name=$cache.name
    path=$cache.path
    root='Local'
    size_bytes=[int64](($files | Measure-Object -Property Length -Sum).Sum)
    file_count=[int]$files.Count
    kind='known-cache'
    safe_to_delete=$true
    note=$cache.note
  })
}
$items | Sort-Object size_bytes -Descending | Select-Object -First __LIMIT__ |
  ConvertTo-Json -Depth 4 -Compress
"""
        result = _run_powershell(script.replace("__LIMIT__", str(limit)))
        data = _powershell_json(result, empty="AppData inventory")
        if isinstance(data, dict):
            data = [data]
        if not isinstance(data, list):
            raise ValueError("PowerShell returned malformed AppData inventory")
        items = []
        for index, item in enumerate(data):
            if (
                not isinstance(item, dict)
                or not isinstance(item.get("name"), str)
                or not isinstance(item.get("path"), str)
                or not isinstance(item.get("size_bytes"), (int, float))
            ):
                raise ValueError(
                    f"PowerShell returned malformed AppData item {index + 1}"
                )
            items.append({
                **item,
                "size_bytes": int(item["size_bytes"]),
                "file_count": int(item.get("file_count") or 0),
                "kind": str(item.get("kind") or "application-data"),
                "safe_to_delete": bool(item.get("safe_to_delete", False)),
                "note": str(item.get("note") or ""),
            })
        return items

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
    Where-Object {
      $_.Name -ine 'desktop.ini' -and
      -not $_.Name.EndsWith('.windows-tweaks-disabled', [System.StringComparison]::OrdinalIgnoreCase)
    } |
    ForEach-Object {
      $exists=$true; $command=$_.FullName
      if ($_.Extension -ieq '.lnk') {
        try { $command=[string](New-Object -ComObject WScript.Shell).CreateShortcut($_.FullName).TargetPath }
        catch { $exists=$false }
        if ($command) { $exists=Test-Path -LiteralPath $command }
      }
      $items.Add([pscustomobject]([ordered]@{
        id="shortcut:$($startup.id):$($_.Name)"; provider='shortcut'; name=$_.BaseName;
        command=$command; source=$startup.path; path=$_.FullName; enabled=$true;
        can_toggle=($_.Extension -ieq '.lnk'); target_exists=$exists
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
