"""Tests for Group Policy operations."""

import json
import sys
from dataclasses import asdict
from pathlib import Path
from unittest.mock import MagicMock, patch

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from windows_tweaks.core.gpo import (
    GroupPolicy,
    PolicyError,
    PolicySetting,
    GPOInfo,
    TweakResult,
    RegValueType,
)


def test_gpo_info_creation():
    """Test creating a GPOInfo object."""
    info = GPOInfo(
        name="TestGPO",
        gpo_id=12345,
        display_name="Test Group Policy Object",
        scope="machine",
        modified_time="2024-01-01T00:00:00Z",
        owner="Domain Admins",
        description="Test GPO for hardening",
    )
    assert info.name == "TestGPO"
    assert info.gpo_id == 12345
    assert info.scope == "machine"
    assert info.display_name == "Test Group Policy Object"


def test_policy_setting_creation():
    """Test creating a PolicySetting object."""
    setting = PolicySetting(
        path=r"SOFTWARE\Policies\Microsoft\Windows\DataCollection",
        value=1,
        type="REG_DWORD",
    )
    assert setting.path == r"SOFTWARE\Policies\Microsoft\Windows\DataCollection"
    assert setting.value == 1
    assert setting.type == "REG_DWORD"


def test_tweak_result_creation():
    """Test creating a TweakResult object."""
    result = TweakResult(
        id="telemetry_disable_core",
        description="Disable core telemetry",
        status="APPLIED",
        current_value=0,
        desired_value=0,
        hive="HKEY_LOCAL_MACHINE",
        subkey=r"SOFTWARE\Policies\Microsoft\Windows\DataCollection",
    )
    assert result.id == "telemetry_disable_core"
    assert result.status == "APPLIED"
    assert result.current_value == 0


def test_reg_value_type_enum():
    """Test RegValueType enum values."""
    assert str(RegValueType.DWord) == "DWord"
    assert str(RegValueType.String) == "String"
    assert str(RegValueType.Binary) == "Binary"


def test_run_powershell_uses_capture_output_without_conflicting_pipe_arguments():
    gpo = object.__new__(GroupPolicy)
    completed = MagicMock(returncode=0, stdout='{"ok": true}', stderr="")

    with patch("windows_tweaks.core.gpo.subprocess.run", return_value=completed) as run:
        result = gpo._run_powershell("Write-Output '{}'")

    assert result == {"ok": True}
    kwargs = run.call_args.kwargs
    assert kwargs["capture_output"] is True
    assert "stdout" not in kwargs
    assert "stderr" not in kwargs


def test_group_policy_init():
    """Test GroupPolicy initialization."""
    gpo = GroupPolicy(use_powershell=False)
    assert gpo._use_powershell is False
    assert gpo._advapi32 is not None
    assert gpo._ntdll is not None


def test_group_policy_native_mode():
    """Test GroupPolicy in native (non-PowerShell) mode."""
    gpo = GroupPolicy(use_powershell=False)
    
    # In native mode, modify_setting should return False
    result = gpo.modify_setting(0, r"HKLM\SOFTWARE", 1, "DWord")
    assert result is False
    
    # list_gpos should work in native mode
    gpos = gpo.list_gpos()
    assert isinstance(gpos, list)


def test_group_policy_powershell_mode_with_mock():
    """Test GroupPolicy PowerShell operations with mocked subprocess."""
    gpo = GroupPolicy(use_powershell=True)
    
    with patch.object(gpo, "_powershell_available", return_value=True):
        # Mock _run_powershell to return fake data
        with patch.object(gpo, "_run_powershell") as mock_run:
            mock_run.return_value = json.dumps([
                {
                    "Path": r"SOFTWARE\Policies\Microsoft\Windows\DataCollection",
                    "Name": "AllowTelemetry",
                    "Value": 1,
                }
            ])
            
            settings = gpo.query_registry_policies()
            assert len(settings) == 1
            assert settings[0].value == 1
            
            # Check _run_powershell was called
            mock_run.assert_called_once()


def test_get_current_setting_with_mock():
    """Test get_current_setting with mocked registry."""
    gpo = GroupPolicy(use_powershell=False)
    
    with patch("windows_tweaks.core.gpo.Registry") as MockRegistry:
        mock_reg = MagicMock()
        MockRegistry.return_value = mock_reg
        
        mock_reg.query_subkeys.return_value = [r"SOFTWARE\Policies\Microsoft"]
        mock_reg.query_values.return_value = [
            {"name": "AllowTelemetry", "data": 1, "type": "REG_DWORD"}
        ]
        
        setting = gpo.get_current_setting(r"HKLM\SOFTWARE\Policies\Microsoft")
        assert setting is not None
        assert setting.value == 1


def test_get_effective_policy_telemetry():
    """Test getting effective policy for telemetry tweak."""
    gpo = GroupPolicy(use_powershell=False)
    
    with patch("windows_tweaks.core.gpo.Registry") as MockRegistry:
        mock_reg = MagicMock()
        MockRegistry.return_value = mock_reg
        
        mock_reg.query_subkeys.return_value = [r"SOFTWARE\Policies\Microsoft\Windows\DataCollection"]
        mock_reg.query_values.return_value = [
            {"name": "AllowTelemetry", "data": 1, "type": "REG_DWORD"}
        ]
        
        setting = gpo.get_effective_policy("telemetry_disable_core")
        assert setting is not None
        assert setting.value == 1


def test_get_effective_policy_unknown():
    """Test getting effective policy for unknown tweak returns None."""
    gpo = GroupPolicy(use_powershell=False)
    
    setting = gpo.get_effective_policy("nonexistent_tweak")
    assert setting is None


def test_apply_policy_with_mock():
    """Test apply_policy with mocked subprocess."""
    gpo = GroupPolicy(use_powershell=True)
    
    with patch("windows_tweaks.core.gpo.subprocess.run") as mock_run:
        mock_run.return_value = MagicMock(returncode=0)
        
        result = gpo.apply_policy(12345)
        assert result is True
        
        # Verify gpupdate was called
        mock_run.assert_called_once_with(
            ["gpupdate", "/force"],
            capture_output=True,
            timeout=120,
        )


def test_apply_policy_requires_admin():
    """Test apply_policy raises error without admin privileges."""
    gpo = GroupPolicy(use_powershell=True)
    
    with patch.object(gpo, "_check_admin", return_value=False):
        try:
            gpo.apply_policy(12345)
            assert False, "Should have raised PolicyError"
        except PolicyError as e:
            assert "Admin privileges" in str(e)


def test_modify_setting_with_mock():
    """Test modify_setting with mocked PowerShell."""
    gpo = GroupPolicy(use_powershell=True)
    
    with patch.object(gpo, "_powershell_available", return_value=True):
        with patch.object(gpo, "_check_admin", return_value=True):
            with patch.object(gpo, "_run_powershell") as mock_run:
                mock_run.return_value = True
                
                result = gpo.modify_setting(
                    0,
                    r"HKLM\SOFTWARE\Policies\Microsoft",
                    1,
                    "DWord",
                )
                assert result is True
                mock_run.assert_called_once()
                script = mock_run.call_args.args[0]
                assert "-ValueName $valueName" in script
                assert "$valueName = 'PolicySetting'" in script


def test_apply_settings_uses_one_powershell_call():
    gpo = GroupPolicy(use_powershell=True)
    settings = [{"Path": r"HKLM\SOFTWARE\Test", "Name": "Enabled", "Type": "DWord", "Value": 1}]

    with patch.object(gpo, "_powershell_available", return_value=True), patch.object(
        gpo, "_check_admin", return_value=True
    ), patch.object(gpo, "_run_powershell") as run:
        result = gpo.apply_settings(settings)

    assert result is True
    run.assert_called_once()
    script = run.call_args.args[0]
    assert "ConvertFrom-Json" in script
    assert "foreach ($setting" in script


def test_is_domain_joined_reads_cim_result():
    gpo = GroupPolicy(use_powershell=True)

    with patch("windows_tweaks.core.gpo.sys.platform", "win32"), patch(
        "windows_tweaks.core.gpo.subprocess.run"
    ) as run:
        run.return_value = MagicMock(returncode=0, stdout="True\n")
        assert gpo.is_domain_joined() is True


def test_powershell_available_does_not_require_windows_only_flags():
    gpo = GroupPolicy(use_powershell=True)

    with patch("windows_tweaks.core.gpo.subprocess.run") as run:
        run.return_value = MagicMock(returncode=0, stdout="GroupPolicy")
        assert gpo._powershell_available() is True

    assert "creationflags" not in run.call_args.kwargs


def test_modify_setting_no_admin():
    """Test modify_setting raises error without admin."""
    gpo = GroupPolicy(use_powershell=True)
    
    with patch.object(gpo, "_powershell_available", return_value=True), patch.object(
        gpo, "_check_admin", return_value=False
    ):
        try:
            gpo.modify_setting(0, r"HKLM\SOFTWARE", 1, "DWord")
            assert False, "Should have raised PolicyError"
        except PolicyError as e:
            assert "Admin privileges" in str(e)


def test_query_registry_policies_empty():
    """Test query_registry_policies returns empty list when no policies."""
    gpo = GroupPolicy(use_powershell=False)
    
    with patch("windows_tweaks.core.gpo.Registry") as MockRegistry:
        mock_reg = MagicMock()
        MockRegistry.return_value = mock_reg
        
        mock_reg.query_subkeys.return_value = []
        
        settings = gpo.query_registry_policies()
        assert settings == []


def test_parse_policy_file_with_mock():
    """Test parse_policy_file with mocked PowerShell."""
    gpo = GroupPolicy(use_powershell=True)
    
    with patch.object(gpo, "_powershell_available", return_value=True):
        with patch.object(gpo, "_run_powershell") as mock_run:
            mock_run.return_value = json.dumps([
                {"Path": "test.pol", "Name": "Setting1", "Value": 1}
            ])
            
            policies = gpo.parse_policy_file(r"C:\temp\registry.pol")
            assert len(policies) == 1
            assert policies[0]["Name"] == "Setting1"


def test_is_available_native_mode():
    """Test is_available in native mode."""
    gpo = GroupPolicy(use_powershell=False)
    # In native mode, availability doesn't depend on PowerShell
    assert gpo.is_available() is True


def test_is_available_powershell_mode():
    """Test is_available in PowerShell mode checks availability."""
    gpo = GroupPolicy(use_powershell=True)
    
    with patch.object(gpo, "_powershell_available", return_value=True):
        assert gpo.is_available() is True
    
    with patch.object(gpo, "_powershell_available", return_value=False):
        assert gpo.is_available() is False


def test_gpo_info_asdict():
    """Test GPOInfo can be serialized to dict."""
    info = GPOInfo(
        name="TestGPO",
        gpo_id=12345,
        display_name="Test",
        scope="machine",
        modified_time="2024-01-01",
        owner="Admins",
        description="Test",
    )
    d = asdict(info)
    assert d["name"] == "TestGPO"
    assert d["gpo_id"] == 12345
