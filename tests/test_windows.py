import sys
import json
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from windows_tweaks import windows
from windows_tweaks.windows import PowerSettings, Registry, Services, VisualEffects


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


def test_maintenance_startup_inventory_is_parsed(monkeypatch):
    data = [{
        "id": "registry:HKCU:Missing", "provider": "registry", "name": "Missing",
        "command": "C:\\Missing.exe", "source": "HKCU Run", "enabled": True,
        "can_toggle": True, "target_exists": False, "hive": "HKEY_CURRENT_USER",
        "subkey": "Software\\Microsoft\\Windows\\CurrentVersion\\Run",
    }]
    monkeypatch.setattr(windows, "_run_powershell", lambda script: SimpleNamespace(
        returncode=0, stdout=json.dumps(data), stderr=""
    ))
    assert windows.Maintenance().list_startup() == data


def test_startup_inventory_excludes_quarantined_shortcuts(monkeypatch):
    scripts = []

    def run(script):
        scripts.append(script)
        return SimpleNamespace(returncode=0, stdout="[]", stderr="")

    monkeypatch.setattr(windows, "_run_powershell", run)

    assert windows.Maintenance().list_startup() == []
    assert "windows-tweaks-disabled" in scripts[0]


def test_maintenance_cleanup_inventory_is_parsed(monkeypatch):
    data = [{
        "id": "old-user-temp", "name": "Old user temporary files",
        "description": "Old files", "item_count": 2, "size_bytes": 4096,
        "reversible": False, "supported": True,
    }]
    scripts = []

    def run(script):
        scripts.append(script)
        return SimpleNamespace(returncode=0, stdout=json.dumps(data), stderr="")

    monkeypatch.setattr(windows, "_run_powershell", run)
    assert windows.Maintenance().list_cleanup(14) == data
    assert "AddDays(-14)" in scripts[0]


def test_app_data_inventory_parses_known_caches(monkeypatch):
    data = [{
        "name": "VS Code cache",
        "path": r"C:\Users\Example\AppData\Roaming\Code\Cache",
        "root": "Roaming",
        "size_bytes": 4096,
        "file_count": 12,
        "kind": "known-cache",
        "safe_to_delete": True,
        "note": "Editor cache",
    }]
    monkeypatch.setattr(windows, "_run_powershell", lambda script: SimpleNamespace(
        returncode=0,
        stdout=json.dumps(data),
        stderr="",
    ))

    items = windows.Maintenance().analyze_app_data(10)

    assert items[0]["safe_to_delete"] is True
    assert items[0]["kind"] == "known-cache"
    assert items[0]["size_bytes"] == 4096


def test_service_inventory_excludes_paths_but_keeps_identity(monkeypatch):
    data = [{
        "name": "WSearch", "display_name": "Windows Search",
        "description": "Provides content indexing and search.",
        "state": "Running", "start_mode": "Auto", "delayed_auto": True,
        "dependencies": ["RPCSS"], "service_type": "Win32ShareProcess",
    }]
    monkeypatch.setattr(windows, "_run_powershell", lambda script: SimpleNamespace(
        returncode=0, stdout=json.dumps(data), stderr=""
    ))
    services = Services().list_services()
    assert services[0] == {
        **data[0],
        "process_id": 0,
        "shared_process": False,
        "memory_bytes": 0,
        "executable": "",
        "executable_bytes": 0,
    }


@pytest.mark.parametrize("dependencies", [None, "RPCSS", ["RPCSS"]])
def test_service_inventory_normalizes_single_or_null_dependencies(monkeypatch, dependencies):
    data = [{
        "name": "WSearch", "display_name": None, "description": None,
        "state": "Running", "start_mode": "Auto", "delayed_auto": 1,
        "dependencies": dependencies, "service_type": None,
    }]
    monkeypatch.setattr(windows, "_run_powershell", lambda script: SimpleNamespace(
        returncode=0, stdout=json.dumps([data[0]]), stderr=""
    ))
    item = Services().list_services()[0]
    assert item["display_name"] == "WSearch"
    assert item["dependencies"] == ([] if dependencies is None else ["RPCSS"])
    assert item["delayed_auto"] is True


def test_service_actions_use_validated_powershell_commands(monkeypatch):
    scripts = []

    def run(script):
        scripts.append(script)
        return SimpleNamespace(
            returncode=0,
            stdout='"ok"',
            stderr="",
        )

    monkeypatch.setattr(windows, "_run_powershell", run)
    backend = Services()

    backend.set_service("WSearch", "stop")
    backend.set_service("WSearch", "disable")
    backend.set_service("WSearch", "enable")

    assert "Stop-Service -Name 'WSearch'" in scripts[0]
    assert "Set-Service -Name 'WSearch' -StartupType Disabled" in scripts[1]
    assert "Set-Service -Name 'WSearch' -StartupType Manual" in scripts[2]


def test_service_live_details_parse_process_metrics(monkeypatch):
    payload = {
        "running": True,
        "process_count": 1,
        "process_id": 4120,
        "shared_process": True,
        "memory_bytes": 524288,
        "cpu_percent": 0.75,
        "executable_bytes": 1048576,
        "executable": r"C:\Windows\System32\svchost.exe",
        "sampled_at": "2027-01-01T00:00:00Z",
    }
    scripts = []

    def run(script):
        scripts.append(script)
        return SimpleNamespace(returncode=0, stdout=json.dumps(payload), stderr="")

    monkeypatch.setattr(windows, "_run_powershell", run)

    result = Services().live_details("WSearch")

    assert result["shared_process"] is True
    assert result["memory_bytes"] == 524288
    assert result["cpu_percent"] == 0.75
    assert "$processId=" in scripts[0]
    assert "$pid=" not in scripts[0]


def test_visual_effects_read_and_write_through_system_parameters(monkeypatch):
    import ctypes

    calls = []

    class Function:
        def __init__(self):
            self.argtypes = []
            self.restype = None

        def __call__(self, action, ui_param, parameter, flags):
            calls.append((action, ui_param, parameter, flags))
            if action == 0x0048:
                info = ctypes.cast(
                    parameter,
                    ctypes.POINTER(VisualEffects._AnimationInfo),
                ).contents
                info.iMinAnimate = 1
            elif action in VisualEffects.BOOL_SETTINGS:
                raise AssertionError("setting action passed without an ID")
            elif action in (0x0026, 0x1024, 0x004A):
                ctypes.cast(parameter, ctypes.POINTER(ctypes.c_int)).contents.value = 1
            return 1

    function = Function()
    monkeypatch.setattr(windows.os, "name", "nt")
    monkeypatch.setattr(
        windows.ctypes,
        "windll",
        SimpleNamespace(user32=SimpleNamespace(SystemParametersInfoW=function)),
        raising=False,
    )
    backend = VisualEffects()

    assert all(item["enabled"] for item in backend.list())
    backend.set("drag_full_windows", False)
    backend.set("window_animations", True)
    backend.set("window_shadows", True)
    backend.set("font_smoothing", False)

    assert calls[-4][0:2] == (0x0025, 0)
    assert calls[-3][0] == 0x0049
    assert calls[-2][0] == 0x1025
    assert calls[-1][0] == 0x004B


def test_power_settings_parse_and_update_native_powercfg(monkeypatch):
    monkeypatch.setattr(windows.os, "name", "nt")
    calls = []
    guid = "381b4222-f694-41f0-9685-ff5bb260df2e"

    def run(arguments, **kwargs):
        calls.append(arguments)
        if arguments[1] == "/list":
            stdout = f"  * Power Scheme GUID: {guid}  (Balanced)\n"
        elif arguments[1] == "/getactivescheme":
            stdout = f"Power Scheme GUID: {guid}  (Balanced)\n"
        elif arguments[1] == "/query":
            stdout = (
                "Current AC Power Setting Index: 0x00000708\n"
                "Current DC Power Setting Index: 0x00000384\n"
            )
        else:
            stdout = ""
        return SimpleNamespace(returncode=0, stdout=stdout, stderr="")

    backend = PowerSettings()
    backend._runner = run

    inventory = backend.list()
    assert inventory["active_plan"] == guid
    assert inventory["plans"][0]["name"] == "Balanced"
    assert inventory["settings"][0]["ac_minutes"] == 30
    backend.set_plan(guid)
    backend.set_timeout("sleep_timeout", 15, 10)

    assert calls[-3][1] == "/setacvalueindex"
    assert calls[-2][1] == "/setdcvalueindex"


def test_cleanup_inventory_accepts_windows_null_size_values(monkeypatch):
    data = [{
        "id": "delivery-optimization", "name": None, "description": None,
        "item_count": None, "size_bytes": None, "reversible": 0, "supported": 1,
    }]
    monkeypatch.setattr(windows, "_run_powershell", lambda script: SimpleNamespace(
        returncode=0, stdout=json.dumps(data), stderr=""
    ))
    item = windows.Maintenance().list_cleanup()[0]
    assert item["item_count"] is None
    assert item["name"] == "delivery-optimization"
    assert item["supported"] is True


def test_windows_requirement_probes_parse_powershell_output(monkeypatch):
    monkeypatch.setattr(windows.os, "name", "nt")
    outputs = iter([
        SimpleNamespace(returncode=0, stdout='"Windows 11 Pro"', stderr=""),
        SimpleNamespace(returncode=0, stdout="Hyper-V\nContainers\n", stderr=""),
        SimpleNamespace(returncode=0, stdout="Spooler\nWSearch\n", stderr=""),
        SimpleNamespace(
            returncode=0,
            stdout='{"hyper_v":true,"gpu_present":false,"tpm":true}',
            stderr="",
        ),
        SimpleNamespace(returncode=0, stdout="Microsoft\nMicrosoft\\Edge\n", stderr=""),
    ])
    monkeypatch.setattr(windows, "_run_powershell", lambda script: next(outputs))

    assert windows.get_windows_edition() == "Windows 11 Pro"
    assert windows.get_windows_components() == ["Hyper-V", "Containers"]
    assert windows.get_installed_services() == ["Spooler", "WSearch"]
    assert windows.get_hardware_capabilities() == {
        "hyper_v": True,
        "gpu_present": False,
        "tpm": True,
    }
    assert windows.get_policy_keys() == ["Microsoft", "Microsoft\\Edge"]


def test_windows_requirement_probes_do_not_run_off_windows(monkeypatch):
    monkeypatch.setattr(windows.os, "name", "posix")
    run = MagicMock()
    monkeypatch.setattr(windows, "_run_powershell", run)

    assert windows.get_windows_edition() is None
    assert windows.get_windows_components() == []
    assert windows.get_installed_services() == []
    assert windows.get_hardware_capabilities() == {}
    assert windows.get_policy_keys() == []
    assert windows.get_device_profile() == {}
    run.assert_not_called()


def test_device_profile_parses_windows_device_management_poll(monkeypatch):
    monkeypatch.setattr(windows.os, "name", "nt")
    monkeypatch.setattr(
        windows,
        "_run_powershell",
        lambda script: SimpleNamespace(
            returncode=0,
            stdout=(
                '{"computer_name":"WORKSTATION","manufacturer":"Contoso",'
                '"model":"Studio","processor":"Example CPU","processor_cores":8,'
                '"logical_processors":16,"memory_bytes":34359738368,'
                '"operating_system":"Windows 11 Pro","operating_system_build":"26100",'
                '"graphics":["Example GPU"],'
                '"disks":[{"name":"NVMe disk","media_type":"SSD","bus_type":"NVMe",'
                '"size_bytes":1000000000000}]}'
            ),
            stderr="",
        ),
    )

    profile = windows.get_device_profile()

    assert profile["computer_name"] == "WORKSTATION"
    assert profile["processor_cores"] == 8
    assert profile["graphics"] == ["Example GPU"]
    assert profile["disks"][0]["media_type"] == "SSD"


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
