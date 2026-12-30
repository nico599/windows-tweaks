"""Tests for the Windows Registry wrapper."""

import ctypes
from unittest.mock import MagicMock, patch

import pytest

from windows_tweaks.core.registry import (
    HKEY_LOCAL_MACHINE,
    HKEY_CURRENT_USER,
    Registry,
    RegistryError,
    RegistryValue,
)


class TestRegistryInit:
    def test_default_hive(self):
        reg = Registry()
        assert reg.hive == HKEY_LOCAL_MACHINE

    def test_custom_hive(self):
        reg = Registry(HKEY_CURRENT_USER)
        assert reg.hive == HKEY_CURRENT_USER


class TestRegistryOpenKey:
    def test_open_key_success(self):
        reg = object.__new__(Registry)
        reg.hive = HKEY_LOCAL_MACHINE
        reg._kernel32 = MagicMock()
        reg._kernel32.RegOpenKeyExW.side_effect = lambda *args: (
            setattr(args[4]._obj, "value", 0x1234) or 0
        )
        result = reg._open_key("Test\\Subkey")
        assert result == 0x1234

    def test_open_key_failure(self):
        reg = object.__new__(Registry)
        reg.hive = HKEY_LOCAL_MACHINE
        reg._kernel32 = MagicMock()
        reg._kernel32.RegOpenKeyExW.return_value = 2
        result = reg._open_key("NonExistent")
        assert result is None


class TestRegistryCloseKey:
    @patch("ctypes.windll.kernel32.RegCloseKey")
    def test_close_key(self, mock_func):
        reg = Registry()
        reg._close_key(0x1234)
        mock_func.assert_called_once_with(0x1234)

    @patch("ctypes.windll.kernel32.RegCloseKey")
    def test_close_null_key(self, mock_func):
        reg = Registry()
        reg._close_key(0)
        mock_func.assert_not_called()


class TestRegistryGetSubkeys:
    @patch("ctypes.windll.kernel32.RegOpenKeyExW")
    @patch("ctypes.windll.kernel32.RegEnumKeyA")
    @patch("ctypes.windll.kernel32.RegQueryInfoKeyA")
    def test_get_subkeys_success(self, mock_info, mock_enum, mock_open):
        mock_open.return_value = 0x1234
        mock_info.return_value = (5, 0)  # num_subkeys, max_length
        mock_enum.side_effect = [b"Subkey1", b"Subkey2", b"", b""]

        reg = Registry()
        result = reg._query_subkeys(0x1234)

        assert len(result) == 2
        assert result[0].name == "Subkey1"


class TestRegistryGetValues:
    @patch("ctypes.windll.kernel32.RegOpenKeyExW")
    @patch("ctypes.windll.kernel32.RegEnumValueA")
    @patch("ctypes.windll.kernel32.RegQueryValueExA")
    def test_get_values_success(self, mock_query, mock_enum, mock_open):
        mock_open.return_value = 0x1234
        mock_enum.return_value = (0, b"Value1", 1, REG_DWORD)  # first call
        mock_query.return_value = True
        mock_query.side_effect = [
            (0, b"Value1", 1, REG_DWORD, b"\x00\x00\x00\x00"),
            (0, b"Value2", 1, REG_SZ, b"Hello"),
        ]

        reg = Registry()
        result = reg._query_values(0x1234)

        assert "Value1" in result
        assert "Value2" in result


class TestRegistryQueryValue:
    def test_query_value_uses_ctypes_output_values(self):
        reg = object.__new__(Registry)
        reg._kernel32 = MagicMock()
        reg._kernel32.RegQueryValueExW.side_effect = [
            0,
            0,
        ]

        def set_size(key_handle, value_name, reserved, value_type, data, size):
            if size is not None:
                size._obj.value = 12
            return 0

        reg._kernel32.RegQueryValueExW.side_effect = set_size
        result = reg._query_value(0x1234, "TestValue")

        assert result is not None
        assert result.name == "TestValue"
        assert reg._kernel32.RegQueryValueExW.call_count == 2
        first_call = reg._kernel32.RegQueryValueExW.call_args_list[0]
        second_call = reg._kernel32.RegQueryValueExW.call_args_list[1]
        assert first_call.args[5]._obj is not None
        assert second_call.args[3]._obj is not None
        assert second_call.args[5]._obj is not None


# Import constants for type hints
from windows_tweaks.core.registry import REG_DWORD, REG_SZ


class TestRegistrySetValue:
    def test_set_value_success(self):
        reg = object.__new__(Registry)
        reg._kernel32 = MagicMock()
        reg._kernel32.RegSetValueExW.return_value = 0

        result = reg._set_value(0x1234, "Value1", 1, REG_DWORD)

        assert result is True
        data_pointer = reg._kernel32.RegSetValueExW.call_args.args[4]
        data_size = reg._kernel32.RegSetValueExW.call_args.args[5]
        assert data_pointer._obj is not None
        assert data_size == ctypes.sizeof(ctypes.c_ulong())

    def test_set_value_uses_winreg_on_windows(self):
        reg = object.__new__(Registry)
        reg.hive = HKEY_LOCAL_MACHINE
        reg.last_error = 0
        reg._open_key = MagicMock()
        mock_winreg = MagicMock()
        mock_winreg.HKEY_LOCAL_MACHINE = HKEY_LOCAL_MACHINE
        mock_winreg.KEY_SET_VALUE = 2
        mock_winreg.REG_DWORD = 4
        key = MagicMock()
        mock_winreg.OpenKeyEx.return_value = key

        with patch("windows_tweaks.core.registry.winreg", mock_winreg):
            result = reg.set_value("Test\\Key", "Value", 1, "REG_DWORD")

        assert result is True
        mock_winreg.SetValueEx.assert_called_once_with(key, "Value", 0, 4, 1)
        mock_winreg.CloseKey.assert_called_once_with(key)
        reg._open_key.assert_not_called()

    def test_set_value_preserves_explicit_registry_type(self):
        reg = object.__new__(Registry)
        reg.hive = HKEY_LOCAL_MACHINE
        reg.last_error = 0
        mock_winreg = MagicMock()
        mock_winreg.HKEY_LOCAL_MACHINE = HKEY_LOCAL_MACHINE
        mock_winreg.KEY_SET_VALUE = 2
        key = mock_winreg.OpenKeyEx.return_value
        with patch("windows_tweaks.core.registry.winreg", mock_winreg):
            assert reg.set_value("Test\\Key", "Value", 1, 5)
        mock_winreg.SetValueEx.assert_called_once_with(key, "Value", 0, 5, 1)

    def test_set_value_creates_missing_winreg_key(self):
        reg = object.__new__(Registry)
        reg.hive = HKEY_LOCAL_MACHINE
        reg.last_error = 0
        mock_winreg = MagicMock()
        mock_winreg.HKEY_LOCAL_MACHINE = HKEY_LOCAL_MACHINE
        mock_winreg.KEY_SET_VALUE = 2
        mock_winreg.REG_DWORD = 4
        mock_winreg.OpenKeyEx.side_effect = [
            OSError(2, "not found"),
            MagicMock(),
        ]

        with patch("windows_tweaks.core.registry.winreg", mock_winreg):
            result = reg.set_value("Test\\Missing", "Value", 1, "REG_DWORD")

        assert result is True
        assert mock_winreg.CreateKeyEx.call_count == 1

    def test_set_value_rejects_out_of_range_dword(self):
        reg = object.__new__(Registry)
        reg.hive = HKEY_LOCAL_MACHINE
        reg.last_error = 0

        with pytest.raises(ValueError, match="REG_DWORD"):
            reg._set_value(0x1234, "Value", 0x1_0000_0000, REG_DWORD)

    def test_set_value_reports_reopen_failure(self):
        reg = object.__new__(Registry)
        reg.hive = HKEY_LOCAL_MACHINE
        reg.last_error = 0
        mock_winreg = MagicMock()
        mock_winreg.HKEY_LOCAL_MACHINE = HKEY_LOCAL_MACHINE
        mock_winreg.KEY_SET_VALUE = 2
        mock_winreg.CreateKeyEx.return_value = MagicMock()
        mock_winreg.OpenKeyEx.side_effect = [
            OSError(2, "not found"),
            OSError(2, "not found"),
        ]

        with patch("windows_tweaks.core.registry.winreg", mock_winreg):
            result = reg.set_value("Test\\Missing", "Value", 1, "REG_DWORD")

        assert result is False
        assert reg.last_error == 2


class TestRegistryExists:
    @patch("ctypes.windll.kernel32.RegOpenKeyExW")
    def test_exists_true(self, mock_func):
        mock_func.return_value = 0x1234
        reg = Registry()
        assert reg.exists("Test\\Key") is True

    @patch("ctypes.windll.kernel32.RegOpenKeyExW")
    def test_exists_false(self, mock_func):
        mock_func.return_value = None
        reg = Registry()
        assert reg.exists("NonExistent") is False


class TestRegistryCreateKey:
    def test_create_key_success(self):
        reg = object.__new__(Registry)
        reg.hive = HKEY_LOCAL_MACHINE
        reg._kernel32 = MagicMock()
        reg._kernel32.RegCreateKeyExW.side_effect = lambda *args: (
            setattr(args[7]._obj, "value", 0x1234) or 0
        )
        assert reg._create_key("Test\\NewKey") is True

    def test_create_key_failure(self):
        reg = object.__new__(Registry)
        reg.hive = HKEY_LOCAL_MACHINE
        reg._kernel32 = MagicMock()
        reg._kernel32.RegCreateKeyExW.return_value = 5
        assert reg._create_key("Test\\NewKey") is False


class TestRegistryDeleteValue:
    @patch("ctypes.windll.kernel32.RegOpenKeyExW")
    @patch("ctypes.windll.kernel32.RegDeleteValueW")
    def test_delete_value_success(self, mock_del, mock_open):
        mock_open.return_value = 0x1234
        mock_del.return_value = True

        reg = Registry()
        assert reg._delete_value(0x1234, "Value1") is True


class TestRegistryDeleteSubkey:
    @patch("ctypes.windll.kernel32.RegOpenKeyExW")
    @patch("ctypes.windll.kernel32.RegDeleteKeyW")
    def test_delete_subkey_success(self, mock_del, mock_open):
        mock_open.return_value = 0x1234
        mock_del.return_value = True

        reg = Registry()
        assert reg._delete_subkey(0x1234, "Subkey1") is True
