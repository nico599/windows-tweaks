"""Group Policy Operations for Windows system hardening.

This module provides Group Policy management capabilities using two approaches:

1. **ntdll-based queries**: Uses NtQuerySystemInformation to enumerate
   available policies and their IDs.
2. **PowerShell integration**: Uses the GroupPolicy PowerShell module
   (installed via Install-WindowsFeature GPMC) for setting/querying
   registry-based policy values via Set-GPRegistryValue, Get-GPO, etc.
"""

import ctypes
import ctypes.wintypes
import json
import os
import shutil
import subprocess
import sys
from dataclasses import asdict, dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional

# Windows flag to prevent console window creation for subprocesses
CREATE_NO_WINDOW = 0x08000000 if hasattr(subprocess, "CREATE_NO_WINDOW") else 0x08000000


# GPO constants
POLICY_OBJS = 0x1000
POLICY_MACHINE = 0x2000
POLICY_USER = 0x4000
POLICY_DOMAIN = 0x8000
POLICY_BACKUP = 0x10000
POLICY_UNIVERSAL = 0x20000
POLICY_DISALLOW_MODIFY = 0x40000

GPO_READ = POLICY_OBJS | POLICY_MACHINE | POLICY_USER | POLICY_DOMAIN
GPO_WRITE = GPO_READ | POLICY_BACKUP


# Registry value types for PowerShell GroupPolicy module
class RegValueType(Enum):
    """Registry value types recognized by Set-GPRegistryValue."""
    DWord = "DWord"
    String = "String"
    ExpandString = "ExpandString"
    MultiString = "MultiString"
    Binary = "Binary"
    QWord = "QWord"
    NoneType = "None"


@dataclass
class GPOInfo:
    """Information about a Group Policy Object."""
    name: str
    gpo_id: int
    display_name: str
    scope: str  # machine, user, domain
    modified_time: str
    owner: str
    description: str
    site_link: str = ""
    dns_name: str = ""


@dataclass
class PolicySetting:
    """Represents a policy setting within a GPO."""
    path: str
    value: Any
    type: str


@dataclass
class TweakResult:
    """Result of applying a tweak or policy setting."""
    id: str
    description: str
    status: str  # PENDING, APPLIED, SKIPPED, FAILED, ALREADY_SET
    current_value: Any = None
    desired_value: Any = None
    hive: str = ""
    subkey: str = ""
    error: str = ""


class PolicyError(Exception):
    """Base exception for group policy operations."""
    pass


class PolicyNotFoundError(PolicyError):
    """Raised when a GPO is not found."""
    pass


class GroupPolicyNotInstalledError(PolicyError):
    """Raised when the GroupPolicy PowerShell module is not available."""
    pass


class GroupPolicy:
    """Wrapper for Windows Group Policy operations.

    Supports two modes of operation:
    - **Native mode** (ntdll-based): Query system policy objects and IDs.
      Does not modify policies directly.
    - **PowerShell mode**: Uses the GroupPolicy module to set/query registry
      values in GPOs. Requires admin privileges and the GPMC feature installed.
    """

    def __init__(self, use_powershell: bool = True):
        """Initialize the GroupPolicy wrapper.

        Args:
            use_powershell: If True, prefer PowerShell GroupPolicy module for
                operations. If False, use only native ntdll calls.
        """
        self._use_powershell = use_powershell
        # On non-Windows platforms (Linux/macOS), ctypes.windll is not available.
        # We set these to None and handle gracefully in methods that need them.
        if sys.platform.startswith("win"):
            self._advapi32 = ctypes.windll.advapi32
            self._ntdll = ctypes.windll.ntdll
            self._shell32 = ctypes.windll.shell32
        else:
            self._advapi32 = None
            self._ntdll = None
            self._shell32 = None

    def _check_admin(self) -> bool:
        """Check if the process is running with administrative privileges."""
        try:
            return self._shell32.IsUserAnAdmin()
        except Exception:
            return False

    def is_domain_joined(self) -> bool:
        """Return whether the computer is joined to an Active Directory domain."""
        if not sys.platform.startswith("win"):
            return False
        try:
            result = subprocess.run(
                [
                    "powershell",
                    "-NoProfile",
                    "-Command",
                    "(Get-CimInstance Win32_ComputerSystem).PartOfDomain",
                ],
                capture_output=True,
                text=True,
                timeout=10,
                creationflags=CREATE_NO_WINDOW,
            )
            return result.returncode == 0 and result.stdout.strip().lower() == "true"
        except (OSError, subprocess.TimeoutExpired):
            return False

    def _powershell_available(self) -> bool:
        """Check if PowerShell and GroupPolicy module are available."""
        try:
            kwargs = {
                "capture_output": True,
                "text": True,
                "timeout": 10,
            }
            if os.name == "nt":
                kwargs["creationflags"] = CREATE_NO_WINDOW
            result = subprocess.run(
                ["powershell", "-Command", "Get-Module -ListAvailable GroupPolicy"],
                **kwargs,
            )
            return result.returncode == 0 and bool(result.stdout.strip())
        except (subprocess.TimeoutExpired, FileNotFoundError):
            return False

    def _ensure_gpmc_installed(self) -> bool:
        """Ensure the GPMC Windows Feature is installed.

        Returns True if GPMC is available or successfully installed.
        """
        # Check if PowerShell module is available first
        if self._powershell_available():
            return True

        # Try to install the feature (requires admin)
        if self._check_admin():
            try:
                subprocess.run(
                    [
                        "powershell",
                        "-Command",
                        "Install-WindowsFeature GPMC -ErrorAction Stop",
                    ],
                    capture_output=True,
                    timeout=120,
                    creationflags=CREATE_NO_WINDOW,
                )
                return True
            except (subprocess.TimeoutExpired, subprocess.CalledProcessError):
                pass

        return False

    def _run_powershell(self, script: str, timeout: int = 60) -> Any:
        """Run a PowerShell script and return the result.

        Args:
            script: PowerShell script to execute.
            timeout: Execution timeout in seconds.

        Returns:
            Parsed JSON output or raw text if parsing fails.

        Raises:
            PolicyError: If PowerShell execution fails.
        """
        try:
            # Redirect stdout/stderr to DEVNULL to prevent window flashing on Windows
            result = subprocess.run(
                ["powershell", "-Command", script],
                capture_output=True,
                text=True,
                timeout=timeout,
            )
            if result.returncode != 0:
                raise PolicyError(
                    f"PowerShell failed: {result.stderr.strip()}"
                )
            # Try to parse as JSON (PowerShell outputs JSON by default)
            try:
                return json.loads(result.stdout)
            except json.JSONDecodeError:
                return result.stdout
        except subprocess.TimeoutExpired:
            raise PolicyError("PowerShell execution timed out")
        except FileNotFoundError:
            raise PolicyError("PowerShell not found on system")

    def _install_grouppolicy_module(self) -> bool:
        """Install the GroupPolicy PowerShell module if needed."""
        if self._powershell_available():
            return True
        if not self._check_admin():
            raise GroupPolicyNotInstalledError(
                "Admin privileges required to install GroupPolicy module"
            )
        try:
            subprocess.run(
                [
                    "powershell",
                    "-Command",
                    "Import-Module PolicyFileEditor -ErrorAction Stop",
                ],
                capture_output=True,
                timeout=30,
                creationflags=CREATE_NO_WINDOW,
            )
            return True
        except (subprocess.TimeoutExpired, subprocess.CalledProcessError):
            return False

    # =========================================================================
    # Native ntdll-based operations
    # =========================================================================

    def list_gpos(self) -> List[GPOInfo]:
        """List all available GPOs on the system using ntdll.

        Uses NtQuerySystemInformation to enumerate policy objects.
        This returns policy object IDs but not full metadata.

        Returns:
            List of GPOInfo objects with basic ID information.
        """
        gpos = []
        if not self._use_powershell or not self._powershell_available():
            # Fallback to ntdll-based query
            try:
                gpo_list = self._query_gpos_ntdll()
                for item in gpo_list:
                    gpos.append(
                        GPOInfo(
                            name=f"GPO_{item['id']}",
                            gpo_id=item["id"],
                            display_name=f"Policy Object {item['id']}",
                            scope="machine",
                            modified_time="",
                            owner="",
                            description="",
                        )
                    )
            except PolicyError:
                pass
        return gpos

    def _query_gpos_ntdll(self) -> List[Dict[str, Any]]:
        """Query system policy objects via NtQuerySystemInformation."""
        # InformationClass 15 = SystemPolicyInformation
        info_class = 15
        try:
            status = self._ntdll.NtQuerySystemInformation(
                ctypes.c_uint(info_class),
                None,
                0,
                ctypes.byref(ctypes.wintypes.DWORD()),
            )
            if status != 0:
                raise PolicyError(f"NtQuerySystemInformation failed: {status}")

            size = ctypes.value_at_address(
                ctypes.cast(ctypes.addressof(ctypes.wintypes.DWORD()), ctypes.POINTER(ctypes.wintypes.DWORD))
            )
        except Exception as e:
            raise PolicyError(f"Failed to query system policy info: {e}")

        buffer = ctypes.create_string_buffer(size)
        try:
            status = self._ntdll.NtQuerySystemInformation(
                ctypes.c_uint(info_class),
                buffer,
                size,
                ctypes.byref(ctypes.wintypes.DWORD()),
            )
            if status != 0:
                raise PolicyError(f"NtQuerySystemInformation failed: {status}")

            # Parse the returned structure
            return self._parse_policy_info(buffer.raw)
        except Exception as e:
            raise PolicyError(f"Failed to parse policy info: {e}")

    def _parse_policy_info(self, data: bytes) -> List[Dict[str, Any]]:
        """Parse raw ntdll policy information."""
        # This is a simplified parser - real implementation would handle
        # the full SYSTEM_POLICY_INFORMATION structure
        result = []
        # Placeholder for future parsing logic
        return result

    def get_gpo_info(self, gpo_id: int) -> Optional[GPOInfo]:
        """Get detailed info about a specific GPO.

        Args:
            gpo_id: The GPO ID (from list_gpos).

        Returns:
            GPOInfo object or None if not found.
        """
        if self._use_powershell and self._powershell_available():
            try:
                data = self._run_powershell(
                    f'Get-GPO -Id {gpo_id} | ConvertTo-Json -Depth 10'
                )
                if isinstance(data, dict) and data.get("DisplayName"):
                    return GPOInfo(
                        name=data.get("Name", ""),
                        gpo_id=gpo_id,
                        display_name=data.get("DisplayName", ""),
                        scope=data.get("Scope", "machine"),
                        modified_time=data.get("ModifiedTime", ""),
                        owner=data.get("Owner", ""),
                        description=data.get("Description", ""),
                        site_link=data.get("SiteLink", ""),
                        dns_name=data.get("DnsName", ""),
                    )
            except PolicyError:
                pass

        # Fallback to ntdll (limited info)
        return GPOInfo(
            name=f"GPO_{gpo_id}",
            gpo_id=gpo_id,
            display_name=f"Policy Object {gpo_id}",
            scope="machine",
            modified_time="",
            owner="",
            description="",
        )

    def get_current_setting(
        self,
        setting_path: str,
    ) -> Optional[PolicySetting]:
        """Get the current effective value of a policy setting.

        For registry-based policies, this reads from the registry directly.
        For GPO-managed policies, uses Get-GPRegistryValue if available.

        Args:
            setting_path: Registry path like "HKLM\\SOFTWARE\\Policies\\Microsoft".

        Returns:
            PolicySetting with path, value, and type, or None if not found.
        """
        # Try PowerShell GroupPolicy module first
        if self._use_powershell and self._powershell_available():
            try:
                result = self._run_powershell(
                    f'Get-GPRegistryValue -Key "{setting_path}" | '
                    f'ConvertTo-Json -Depth 5'
                )
                if isinstance(result, list) and result:
                    item = result[0]
                    return PolicySetting(
                        path=item.get("Path", setting_path),
                        value=item.get("Value"),
                        type=str(item.get("Type", "")),
                    )
            except PolicyError:
                pass

        # Fallback: read from registry directly
        try:
            from windows_tweaks.core.registry import Registry
            reg = Registry()
            keys = reg.query_subkeys(setting_path)
            for key in keys:
                values = reg.query_values(key)
                if values:
                    first_value = values[0]
                    return PolicySetting(
                        path=f"{setting_path}\\{key}",
                        value=first_value.get("data"),
                        type=str(first_value.get("type", "")),
                    )
        except Exception:
            pass

        return None

    def modify_setting(
        self,
        gpo_id: int,
        setting_path: str,
        value: Any,
        value_type: str = "DWord",
        value_name: str = "PolicySetting",
    ) -> bool:
        """Modify a policy setting within a GPO.

        Uses Set-GPRegistryValue from the GroupPolicy PowerShell module.
        Requires admin privileges and GPMC feature installed.

        Args:
            gpo_id: The GPO ID to modify (or 0 for new GPO).
            setting_path: Registry path like "HKLM\\SOFTWARE\\Policies\\Microsoft".
            value: The value to set.
            value_type: Registry type ("DWord", "String", etc.).

        Returns:
            True on success, False on failure.
        """
        if not self._use_powershell:
            return False

        print("[GPO] Checking GroupPolicy PowerShell module...")

        # Ensure GroupPolicy module is available
        if not self._powershell_available():
            try:
                self._ensure_gpmc_installed()
            except PolicyError:
                return False
        print("[GPO] Checking elevated privileges...")

        if not self._check_admin():
            raise PolicyError("Admin privileges required for GPO modification")
        print("[GPO] Applying setting through local GPO...")

        # Convert Python value to PowerShell-friendly format
        ps_value = str(value)
        if isinstance(value, bool):
            ps_value = "1" if value else "0"
        elif isinstance(value, int):
            ps_value = hex(value) if value != 0 else "0"

        ps_value = ps_value.replace("'", "''")
        setting_path = setting_path.replace("'", "''")
        value_name = value_name.replace("'", "''")
        value_type = value_type.replace("'", "''")

        script = f"""
$gpoId = {gpo_id}
$key = '{setting_path}'
$valueName = '{value_name}'
$value = '{ps_value}'
$type = '{value_type}'

$gpo = Get-GPO -Name 'Win11Hardening-Local' -ErrorAction SilentlyContinue
if ($null -eq $gpo) {{
    $gpo = New-GPO -Name 'Win11Hardening-Local'
}}

Set-GPRegistryValue -Name 'Win11Hardening-Local' `
    -Key $key `
    -ValueName $valueName `
    -Type $type `
    -Value $value
"""
        try:
            self._run_powershell(script, timeout=60)
            print("[GPO] Setting applied.")
            return True
        except PolicyError as e:
            return False

    def apply_settings(self, settings: List[Dict[str, Any]]) -> bool:
        """Apply multiple registry-backed settings in one PowerShell invocation."""
        if not self._use_powershell:
            return False
        if not self._powershell_available():
            return False
        if not self._check_admin():
            raise PolicyError("Admin privileges required for GPO modification")

        payload = json.dumps(settings)
        script = f"""
$settings = ConvertFrom-Json -InputObject @'
{payload}
'@
$gpo = Get-GPO -Name 'Win11Hardening-Local' -ErrorAction SilentlyContinue
if ($null -eq $gpo) {{
    $gpo = New-GPO -Name 'Win11Hardening-Local'
}}
foreach ($setting in $settings) {{
    try {{
Set-GPRegistryValue -Name 'Win11Hardening-Local' `
    -Key $setting.Path `
    -ValueName $setting.Name `
    -Type $setting.Type `
    -Value $setting.Value `
    -ErrorAction Stop
    }} catch {{
Write-Error ("GPO setting failed: " + $setting.Name + " at " + $setting.Path + ": " + $_.Exception.Message)
exit 1
    }}
}}
"""
        try:
            self._run_powershell(script, timeout=120)
            return True
        except PolicyError as exc:
            print(f"[GPO] {exc}")
            return False

    def apply_policy(self, gpo_id: int) -> bool:
        """Apply a GPO immediately (requires admin).

        Uses gpupdate /force to refresh policies.

        Args:
            gpo_id: The GPO ID to apply.

        Returns:
            True on success, False on failure.
        """
        if not self._check_admin():
            raise PolicyError("Admin privileges required to apply GPO")

        try:
            subprocess.run(
                ["gpupdate", "/force"],
                capture_output=True,
                timeout=120,
            )
            return True
        except (subprocess.TimeoutExpired, FileNotFoundError) as e:
            raise PolicyError(f"Failed to apply GPO: {e}")

    # =========================================================================
    # Query and enumeration operations
    # =========================================================================

    def query_registry_policies(self) -> List[PolicySetting]:
        """Query all registry-based policies under SOFTWARE\\Policies.

        Enumerates HKLM and HKCU policy subkeys and exports their values.

        Returns:
            List of PolicySetting objects for all found policies.
        """
        settings = []
        roots = [
            "HKLM:\\SOFTWARE\\Policies",
            "HKCU:\\SOFTWARE\\Policies",
        ]

        if self._use_powershell and self._powershell_available():
            try:
                result = self._run_powershell(
                    '''
$roots = @("HKLM:\\SOFTWARE\\Policies", "HKCU:\\SOFTWARE\\Policies")
$rows = foreach ($root in $roots) {
    if (Test-Path $root) {
        Get-ChildItem -Path $root -Recurse -ErrorAction SilentlyContinue |
            ForEach-Object {
                $key = $_
                $props = Get-ItemProperty -LiteralPath $key.PSPath
                foreach ($prop in $props.PSObject.Properties) {
                    if ($prop.Name -notmatch '^PS') {
                        [pscustomobject]@{
                            Path  = $key.Name
                            Name  = $prop.Name
                            Value = ($prop.Value | ConvertTo-Json -Compress -Depth 5)
                        }
                    }
                }
            }
    }
}
$rows | ConvertTo-Json -Depth 5
'''
                )
                if isinstance(result, list):
                    for item in result:
                        settings.append(
                            PolicySetting(
                                path=f"{item.get('Path', '')}\\{item.get('Name', '')}",
                                value=item.get("Value"),
                                type="REG_SZ",
                            )
                        )
            except PolicyError:
                pass

        return settings

    def get_effective_policy(self, tweak_id: str) -> Optional[PolicySetting]:
        """Get the effective value of a specific policy setting.

        Args:
            tweak_id: The tweak identifier (e.g., "telemetry_disable_core").

        Returns:
            PolicySetting with current effective value, or None.
        """
        # Map tweak IDs to their registry paths
        path_map = {
            "telemetry_disable_core": r"SOFTWARE\Policies\Microsoft\Windows\DataCollection",
            "privacy_cortana": r"SOFTWARE\Policies\Microsoft\Windows\Windows Search",
            "privacy_activity_history": r"SOFTWARE\Policies\Microsoft\Windows\System",
            "privacy_widgets": r"SOFTWARE\Policies\Microsoft\Windows\Explorer",
            "privacy_copilot": r"SOFTWARE\Policies\Microsoft\Windows\WindowsCopilot",
            "privacy_search_suggestions": r"SOFTWARE\Policies\Microsoft\Windows\Explorer",
            "privacy_telemetry": r"SOFTWARE\Policies\Microsoft\Windows\DataCollection",
            "security_smbv1": r"SYSTEM\CurrentControlSet\Services\LanmanServer\Parameters",
            "security_powershell_execution": r"SOFTWARE\Microsoft\PowerShellCore\PowerShell\Sessions",
        }

        if tweak_id not in path_map:
            return None

        setting_path = f"HKLM:\\{path_map[tweak_id]}"
        current = self.get_current_setting(setting_path)
        if current:
            return current

        return None

    def get_policy_report(self, output_path: str = None) -> str:
        """Generate a policy report using gpresult.

        Args:
            output_path: Path to write the HTML report. If None, returns text.

        Returns:
            The report content (HTML or text).
        """
        try:
            result = subprocess.run(
                ["gpresult", "/h"],
                capture_output=True,
                timeout=60,
            )
            if output_path:
                Path(output_path).write_bytes(result.stdout)
                return f"Report written to {output_path}"
            return result.stdout.decode("utf-8", errors="replace")
        except (subprocess.TimeoutExpired, FileNotFoundError) as e:
            raise PolicyError(f"Failed to generate policy report: {e}")

    def get_gpo_report(self, gpo_name: str = None, all_gpos: bool = False) -> Dict[str, Any]:
        """Get GPO configuration report using Get-GPOReport.

        Args:
            gpo_name: Specific GPO name to report on. If None, reports all.
            all_gpos: If True, report all GPOs regardless of name.

        Returns:
            Dictionary containing the report data.
        """
        if not self._powershell_available():
            return {}

        try:
            if gpo_name and not all_gpos:
                script = f'Get-GPOReport -Name "{gpo_name}" -ReportType Html | ConvertTo-Json -Depth 10'
            elif all_gpos:
                script = 'Get-GPOReport -All -ReportType Xml | ConvertTo-Json -Depth 10'
            else:
                script = 'Get-GPOReport -All -ReportType Html | ConvertTo-Json -Depth 10'

            result = self._run_powershell(script, timeout=120)
            if isinstance(result, dict):
                return result
            return {"raw": result}
        except PolicyError as e:
            return {"error": str(e)}

    def parse_policy_file(self, policy_file: str) -> List[Dict[str, Any]]:
        """Parse a registry.pol file using PolicyFileEditor.

        Args:
            policy_file: Path to the .pol file (e.g., registry.pol).

        Returns:
            List of parsed policy entries.
        """
        if not self._powershell_available():
            return []

        try:
            result = self._run_powershell(
                f'Get-PolicyFileEntry -Path "{policy_file}" -All | '
                f'ConvertTo-Json -Depth 5'
            )
            if isinstance(result, list):
                return result
            return [{"raw": result}]
        except PolicyError as e:
            return [{"error": str(e)}]

    def is_available(self) -> bool:
        """Check if GroupPolicy operations are available on this system."""
        return self._powershell_available() or (not self._use_powershell and True)
