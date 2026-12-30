#!/usr/bin/env python3
"""Diagnose registry access and the windows_tweaks Registry wrapper on Windows.

Run from an elevated Windows PowerShell:
    python scripts/diagnose-registry.py *>&1 | Tee-Object /tmp/registry-diagnostic.log

The script creates and removes a temporary HKLM registry key.
"""

import ctypes
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from windows_tweaks.core.registry import HKEY_LOCAL_MACHINE, Registry


TEST_KEY = r"SOFTWARE\WindowsTweaksRegistryDiagnostic"


def status_name(status: int) -> str:
    try:
        return str(ctypes.WinError(status))
    except Exception:
        return f"Win32 status {status}"


def is_admin() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def run_winreg_control() -> None:
    import winreg

    print("[winreg] creating test key")
    key = winreg.CreateKeyEx(
        winreg.HKEY_LOCAL_MACHINE,
        TEST_KEY,
        0,
        winreg.KEY_SET_VALUE | winreg.KEY_QUERY_VALUE,
    )
    winreg.SetValueEx(key, "DiagnosticDWORD", 0, winreg.REG_DWORD, 1)
    winreg.SetValueEx(key, "DiagnosticString", 0, winreg.REG_SZ, "diagnostic")
    print("[winreg] DWORD:", winreg.QueryValueEx(key, "DiagnosticDWORD")[0])
    print("[winreg] String:", winreg.QueryValueEx(key, "DiagnosticString")[0])
    winreg.CloseKey(key)
    winreg.DeleteKey(winreg.HKEY_LOCAL_MACHINE, TEST_KEY)
    print("[winreg] control passed")


def run_direct_win32() -> None:
    handle = ctypes.c_void_p()
    status = ctypes.windll.advapi32.RegOpenKeyExW(
        HKEY_LOCAL_MACHINE,
        ctypes.c_wchar_p(r"SOFTWARE"),
        0,
        0x20019,
        ctypes.byref(handle),
    )
    print(
        "[direct] open SOFTWARE:",
        f"status={status}",
        f"handle={handle.value}",
        status_name(status),
    )
    if status == 0:
        ctypes.windll.advapi32.RegCloseKey(handle)


def run_wrapper() -> None:
    registry = Registry(HKEY_LOCAL_MACHINE)
    print("[wrapper] hive:", registry.hive)
    print("[wrapper] open SOFTWARE:", registry._open_key(r"SOFTWARE", 0x20019))
    print("[wrapper] create diagnostic:", registry.create_key(TEST_KEY), "last_error:", registry.last_error)
    dword_result = registry.set_value(TEST_KEY, "DiagnosticDWORD", 1, 4)
    print("[wrapper] set DWORD:", dword_result, "subkey:", TEST_KEY, "last_error:", registry.last_error)
    string_result = registry.set_value(TEST_KEY, "DiagnosticString", "diagnostic", 1)
    print("[wrapper] set String:", string_result, "subkey:", TEST_KEY, "last_error:", registry.last_error)
    print("[wrapper] query DWORD:", registry.get_value(TEST_KEY, "DiagnosticDWORD"))
    print("[wrapper] query String:", registry.get_value(TEST_KEY, "DiagnosticString"))
    print("[wrapper] delete diagnostic:", registry.delete_subkey(r"SOFTWARE", "WindowsTweaksRegistryDiagnostic"))


def main() -> int:
    print("=== Windows registry diagnostic ===")
    print("Python:", sys.version)
    print("Platform:", sys.platform)
    print("Admin:", is_admin())
    print("Process elevated:", os.environ.get("ELEVATED"))

    try:
        run_winreg_control()
    except Exception as exc:
        print("[winreg] control failed:", type(exc).__name__, exc)

    try:
        run_direct_win32()
    except Exception as exc:
        print("[direct] failed:", type(exc).__name__, exc)

    try:
        run_wrapper()
    except Exception as exc:
        print("[wrapper] failed:", type(exc).__name__, exc)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
