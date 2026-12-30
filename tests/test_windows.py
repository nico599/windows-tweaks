import sys
from unittest.mock import MagicMock

import pytest

from windows_tweaks.windows import Registry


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
