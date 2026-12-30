"""Registry operations for Windows system hardening."""

import ctypes
import ctypes.wintypes
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Union

try:
    import winreg
except ImportError:
    winreg = None


# Registry constants
HKEY_LOCAL_MACHINE = 0x80000000
HKEY_CURRENT_USER = 0x80000001
HKEY_CLASSES_ROOT = 0x80000000 | 0x80000001
HKEY_USERS = 0x80000002
HKEY_CURRENT_CONFIG = 0x80000003
HKEY_DYN_DATA = 0x80000006

REG_NONE = 0
REG_SZ = 1
REG_EXPAND_SZ = 2
REG_BINARY = 3
REG_DWORD = 4
REG_MULTI_SZ = 7
REG_QWORD = 11


def _registry_value_type(vtype: Union[int, str], data: Any) -> int:
    if isinstance(vtype, str):
        vtype = {
            "REG_NONE": REG_NONE,
            "REG_SZ": REG_SZ,
            "REG_EXPAND_SZ": REG_EXPAND_SZ,
            "REG_BINARY": REG_BINARY,
            "REG_DWORD": REG_DWORD,
            "REG_MULTI_SZ": REG_MULTI_SZ,
            "REG_QWORD": REG_QWORD,
        }.get(vtype.upper(), REG_SZ)
    if isinstance(data, bool) or (isinstance(data, (int, float)) and vtype == REG_SZ):
        return REG_DWORD
    return vtype


class RegistryError(Exception):
    """Base exception for registry operations."""
    pass


class RegistryKeyNotFoundError(RegistryError):
    """Raised when a registry key does not exist."""
    pass


class RegistryPermissionError(RegistryError):
    """Raised when registry access is denied."""
    pass


@dataclass
class RegistryValue:
    """Represents a registry value."""
    name: str
    data: Any
    vtype: int


@dataclass
class RegistrySubkey:
    """Represents a subkey within a registry key."""
    name: str
    path: str


class Registry:
    """Wrapper for Windows Registry operations using ctypes."""

    def __init__(self, hive: int = HKEY_LOCAL_MACHINE):
        self.hive = hive
        try:
            self._advapi32 = ctypes.windll.advapi32
        except AttributeError as exc:
            raise OSError("Windows registry APIs are unavailable") from exc
        self._kernel32 = self._advapi32
        self.last_error = 0

    def _open_key(self, subkey: str, options: int = 0) -> Optional[int]:
        """Open a registry key. Returns key handle or None on failure."""
        key_handle = ctypes.c_void_p()
        status = self._kernel32.RegOpenKeyExW(
            self.hive,
            ctypes.c_wchar_p(subkey),
            0,
            options,
            ctypes.byref(key_handle),
        )
        self.last_error = status
        if status != 0:
            return None
        return key_handle.value

    def _close_key(self, key_handle: int) -> None:
        """Close a registry key handle."""
        if key_handle != 0:
            self._kernel32.RegCloseKey(key_handle)

    def _query_value(
        self,
        key_handle: int,
        value_name: str,
    ) -> Optional[RegistryValue]:
        """Query a registry value. Returns value or None if not found."""
        size = ctypes.wintypes.DWORD(0)
        # First call to get required size
        if self._kernel32.RegQueryValueExW(
            key_handle,
            ctypes.c_wchar_p(value_name),
            None,
            None,
            None,
            ctypes.byref(size),
        ) != 0:
            return None

        buffer = ctypes.create_unicode_buffer(size.value)
        data_type = ctypes.wintypes.DWORD(REG_NONE)
        actual_size = ctypes.wintypes.DWORD(size.value)

        if self._kernel32.RegQueryValueExW(
            key_handle,
            ctypes.c_wchar_p(value_name),
            None,
            ctypes.byref(data_type),
            buffer,
            ctypes.byref(actual_size),
        ) == 0:
            return RegistryValue(value_name, buffer.value, data_type.value)
        return None

    def _query_subkeys(self, key_handle: int) -> List[RegistrySubkey]:
        """Query all subkeys under a registry key."""
        subkeys = []
        index = 0
        while True:
            name_size = ctypes.c_ulong(0)
            if self._kernel32.RegEnumKeyExW(
                key_handle,
                index,
                None,
                None,
                None,
                None,
                None,
                ctypes.byref(name_size),
            ) != 0:
                break

            name_buffer = ctypes.create_unicode_buffer(name_size.value)
            last_write = ctypes.c_filetime()

            if self._kernel32.RegEnumKeyExW(
                key_handle,
                index,
                name_buffer,
                ctypes.byref(name_size),
                None,
                None,
                ctypes.byref(last_write),
                None,
            ) == 0:
                subkeys.append(RegistrySubkey(name_buffer.value, ""))

            index += 1

        return subkeys

    def _set_value(
        self,
        key_handle: int,
        value_name: str,
        data: Any,
        vtype: Union[int, str] = REG_SZ,
    ) -> bool:
        """Set a registry value. Returns True on success."""
        vtype = _registry_value_type(vtype, data)
        if isinstance(data, bool):
            data = int(data)
        elif isinstance(data, (int, float)):
            data = int(data)

        if vtype == REG_DWORD and not 0 <= data <= 0xFFFFFFFF:
            raise ValueError("REG_DWORD value is outside 0..4294967295")

        if vtype == REG_DWORD:
            encoded = ctypes.c_ulong(data)
            value = ctypes.byref(encoded)
            data_size = ctypes.sizeof(encoded)
        elif vtype == REG_QWORD:
            encoded = ctypes.c_ulonglong(data)
            value = ctypes.byref(encoded)
            data_size = ctypes.sizeof(encoded)
        else:
            encoded = data.encode("utf-16-le") if isinstance(data, str) else data
            value = encoded
            data_size = len(encoded)

        status = self._kernel32.RegSetValueExW(
            key_handle,
            ctypes.c_wchar_p(value_name),
            0,
            vtype,
            value,
            data_size,
        )
        self.last_error = status
        return status == 0

    def _create_key(self, subkey: str, options: int = 0) -> bool:
        """Create a registry key. Returns True on success."""
        key_handle = ctypes.c_void_p()
        status = self._kernel32.RegCreateKeyExW(
            self.hive,
            ctypes.c_wchar_p(subkey),
            0,
            None,
            0,
            options,
            None,
            ctypes.byref(key_handle),
            None,
        )
        self.last_error = status
        if status != 0:
            return False
        self._close_key(key_handle.value)
        return True

    def get_value(self, subkey: str, value_name: str) -> Optional[RegistryValue]:
        """Get a registry value. Returns None if key or value not found."""
        if winreg is not None:
            try:
                hive = {
                    HKEY_LOCAL_MACHINE: winreg.HKEY_LOCAL_MACHINE,
                    HKEY_CURRENT_USER: winreg.HKEY_CURRENT_USER,
                    HKEY_CLASSES_ROOT: winreg.HKEY_CLASSES_ROOT,
                    HKEY_USERS: winreg.HKEY_USERS,
                    HKEY_CURRENT_CONFIG: winreg.HKEY_CURRENT_CONFIG,
                }.get(self.hive)
                if hive is None:
                    return None
                key = winreg.OpenKeyEx(hive, subkey, 0, winreg.KEY_QUERY_VALUE)
                try:
                    data, data_type = winreg.QueryValueEx(key, value_name)
                finally:
                    winreg.CloseKey(key)
                self.last_error = 0
                return RegistryValue(value_name, data, data_type)
            except OSError as exc:
                self.last_error = (
                    getattr(exc, "winerror", None)
                    or exc.errno
                    or 0
                )
                return None

        key_handle = self._open_key(subkey)
        if key_handle is None:
            return None
        try:
            return self._query_value(key_handle, value_name)
        finally:
            self._close_key(key_handle)

    def get_all_values(self, subkey: str) -> Dict[str, RegistryValue]:
        """Get all values under a registry key."""
        result = {}
        key_handle = self._open_key(subkey)
        if key_handle is None:
            return result
        try:
            # Get value count
            value_count = ctypes.c_ulong(0)
            if self._kernel32.RegQueryInfoKeyW(
                key_handle,
                None,
                None,
                None,
                None,
                None,
                None,
                None,
                None,
                None,
                None,
                ctypes.byref(value_count),
            ) != 0:
                return result

            for i in range(value_count.value):
                value_name = ctypes.create_unicode_buffer(1024)
                data_type = ctypes.wintypes.DWORD(REG_NONE)
                data_size = ctypes.c_ulong(0)
                reserved = ctypes.c_ulong(0)

                if self._kernel32.RegEnumValueW(
                    key_handle,
                    i,
                    value_name,
                    None,
                    None,
                    ctypes.byref(data_type),
                    ctypes.byref(data_size),
                    None,
                ):
                    # Query actual data
                    buffer = ctypes.create_unicode_buffer(data_size.value)
                    if self._kernel32.RegQueryValueExW(
                        key_handle,
                        ctypes.c_wchar_p(value_name.value),
                        None,
                        ctypes.byref(data_type),
                        buffer,
                        None,
                    ) == 0:
                        result[value_name.value] = RegistryValue(
                            value_name.value, buffer.value, data_type.value
                        )
        finally:
            self._close_key(key_handle)
        return result

    def get_subkeys(self, subkey: str) -> List[RegistrySubkey]:
        """Get all subkeys under a registry key."""
        key_handle = self._open_key(subkey)
        if key_handle is None:
            return []
        try:
            return self._query_subkeys(key_handle)
        finally:
            self._close_key(key_handle)

    def set_value(
        self,
        subkey: str,
        value_name: str,
        data: Any,
        vtype: Union[int, str] = REG_SZ,
    ) -> bool:
        """Set or create a registry value. Returns True on success."""
        if winreg is not None:
            try:
                vtype = _registry_value_type(vtype, data)
                if isinstance(data, bool):
                    data = int(data)
                elif isinstance(data, (int, float)):
                    data = int(data)

                hive = {
                    HKEY_LOCAL_MACHINE: winreg.HKEY_LOCAL_MACHINE,
                    HKEY_CURRENT_USER: winreg.HKEY_CURRENT_USER,
                    HKEY_CLASSES_ROOT: winreg.HKEY_CLASSES_ROOT,
                    HKEY_USERS: winreg.HKEY_USERS,
                    HKEY_CURRENT_CONFIG: winreg.HKEY_CURRENT_CONFIG,
                }.get(self.hive)
                if hive is None:
                    return False
                try:
                    key = winreg.OpenKeyEx(hive, subkey, 0, winreg.KEY_SET_VALUE)
                except OSError as exc:
                    error_code = getattr(exc, "winerror", None) or exc.errno
                    if error_code != 2:
                        self.last_error = error_code or 0
                        return False
                    if not self.create_key(subkey):
                        return False
                    try:
                        key = winreg.OpenKeyEx(hive, subkey, 0, winreg.KEY_SET_VALUE)
                    except OSError as reopen_exc:
                        self.last_error = (
                            getattr(reopen_exc, "winerror", None)
                            or reopen_exc.errno
                            or 0
                        )
                        return False
                try:
                    winreg.SetValueEx(key, value_name, 0, vtype, data)
                finally:
                    winreg.CloseKey(key)
                self.last_error = 0
                return True
            except OSError as exc:
                self.last_error = (
                    getattr(exc, "winerror", None)
                    or exc.errno
                    or 0
                )
                return False

        key_handle = self._open_key(subkey, 0x20019)  # KEY_SET_VALUE | KEY_WOW64_64KEY
        if key_handle is None:
            # Try to create the key first
            if not self._create_key(subkey):
                return False
            key_handle = self._open_key(subkey, 0x20019)
            if key_handle is None:
                return False
        try:
            return self._set_value(key_handle, value_name, data, vtype)
        finally:
            self._close_key(key_handle)

    def create_key(self, subkey: str) -> bool:
        """Create a registry key. Returns True on success."""
        if winreg is not None:
            try:
                hive = {
                    HKEY_LOCAL_MACHINE: winreg.HKEY_LOCAL_MACHINE,
                    HKEY_CURRENT_USER: winreg.HKEY_CURRENT_USER,
                    HKEY_CLASSES_ROOT: winreg.HKEY_CLASSES_ROOT,
                    HKEY_USERS: winreg.HKEY_USERS,
                    HKEY_CURRENT_CONFIG: winreg.HKEY_CURRENT_CONFIG,
                }.get(self.hive)
                if hive is None:
                    return False
                key = winreg.CreateKeyEx(hive, subkey, 0, winreg.KEY_SET_VALUE)
                winreg.CloseKey(key)
                self.last_error = 0
                return True
            except OSError as exc:
                self.last_error = (
                    getattr(exc, "winerror", None)
                    or exc.errno
                    or 0
                )
                return False
        return self._create_key(subkey)

    def delete_value(self, subkey: str, value_name: str) -> bool:
        """Delete a registry value. Returns True on success."""
        key_handle = self._open_key(subkey, 0x0002)
        if key_handle is None:
            return False
        try:
            self.last_error = self._kernel32.RegDeleteValueW(
                key_handle, ctypes.c_wchar_p(value_name)
            )
            return self.last_error == 0
        finally:
            self._close_key(key_handle)

    def delete_subkey(self, subkey: str, subkey_name: str) -> bool:
        """Delete a registry subkey. Returns True on success."""
        key_handle = self._open_key(subkey, 0x20019)
        if key_handle is None:
            return False
        try:
            return self._kernel32.RegDeleteKeyW(
                key_handle, ctypes.c_wchar_p(subkey_name)
            ) == 0
        finally:
            self._close_key(key_handle)

    def exists(self, subkey: str) -> bool:
        """Check if a registry key exists."""
        key_handle = self._open_key(subkey)
        if key_handle is None:
            return False
        self._close_key(key_handle)
        return True

    def value_exists(self, subkey: str, value_name: str) -> bool:
        """Check if a registry value exists."""
        return self.get_value(subkey, value_name) is not None
