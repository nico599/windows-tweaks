import sys
import json
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from windows_tweaks import windows
from windows_tweaks.windows import Registry


def test_gui_elevation_relaunches_module_with_runas(monkeypatch):
    shell32 = MagicMock()
    shell32.ShellExecuteW.return_value = 33
    monkeypatch.setattr(windows.os, "name", "nt")
    monkeypatch.setattr(windows.ctypes, "windll", SimpleNamespace(shell32=shell32), raising=False)
    windows.relaunch_gui_as_admin()
    shell32.ShellExecuteW.assert_called_once()
    args = shell32.ShellExecuteW.call_args.args
    assert args[1] == "runas"
    assert args[2] == sys.executable
    assert args[3] == "-m windows_tweaks.gui"


def test_gui_elevation_reports_cancelled_uac(monkeypatch):
    shell32 = MagicMock()
    shell32.ShellExecuteW.return_value = 5
    monkeypatch.setattr(windows.os, "name", "nt")
    monkeypatch.setattr(windows.ctypes, "windll", SimpleNamespace(shell32=shell32), raising=False)
    with pytest.raises(OSError, match="cancelled"):
        windows.relaunch_gui_as_admin()


def test_appx_live_details_are_parsed_as_local_measurements(monkeypatch):
    appx = windows.Appx()
    data = {
        "running": True,
        "process_count": 2,
        "memory_bytes": 84 * 1024 ** 2,
        "cpu_percent": 1.25,
        "package_bytes": 128 * 1024 ** 2,
        "sampled_at": "2026-12-31T00:00:00Z",
    }
    monkeypatch.setattr(appx, "_run", lambda script: SimpleNamespace(
        returncode=0, stdout=json.dumps(data), stderr=""
    ))
    assert appx.live_details("Contoso.App") == data


def test_registry_read_write_and_missing_value(monkeypatch):
    api = MagicMock()
    api.HKEY_CURRENT_USER = 1
    api.HKEY_LOCAL_MACHINE = 2
    api.KEY_QUERY_VALUE = 3
    api.KEY_SET_VALUE = 4
    api.QueryValueEx.return_value = (b"\x00\xff", 3)
    monkeypatch.setitem(sys.modules, "winreg", api)
    registry = Registry()
    assert registry.read("HKEY_CURRENT_USER", "Key", "Value") == (True, b"\x00\xff", 3)
    api.OpenKey.assert_called_once_with(1, "Key", 0, 3)
    registry.write("HKEY_LOCAL_MACHINE", "Key", "Value", ["one", "two"], 7)
    api.SetValueEx.assert_called_once_with(api.CreateKeyEx.return_value.__enter__.return_value,
                                           "Value", 0, 7, ["one", "two"])

    api.OpenKey.side_effect = FileNotFoundError()
    assert registry.read("HKEY_CURRENT_USER", "Missing", "Value") == (False, None, None)
    registry.delete("HKEY_CURRENT_USER", "Missing", "Value")
    api.OpenKey.side_effect = PermissionError("access denied")
    with pytest.raises(PermissionError, match="access denied"):
        registry.read("HKEY_CURRENT_USER", "Key", "Value")
