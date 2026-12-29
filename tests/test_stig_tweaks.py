"""Tests for STIG-derived registry tweaks loaded from config/tweaks.yaml."""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import yaml

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from windows_tweaks.core.registry import HKEY_LOCAL_MACHINE, HKEY_CURRENT_USER


def _load_tweaks(config_path: Path):
    """Load tweaks from YAML config (mirrors cli._load_tweaks)."""
    with open(config_path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return data.get("tweaks", [])


def test_stig_tweaks_load_count():
    """Verify the expected number of STIG-derived tweaks are loaded."""
    tweaks = _load_tweaks(Path(__file__).parent.parent / "config" / "tweaks.yaml")
    assert len(tweaks) >= 130, f"Expected at least 130 tweaks, got {len(tweaks)}"


def test_stig_tweaks_required_fields():
    """All STIG tweaks must have id, description, category, hive, subkey."""
    tweaks = _load_tweaks(Path(__file__).parent.parent / "config" / "tweaks.yaml")
    required = ["id", "description", "category", "hive", "subkey"]
    for t in tweaks:
        missing = [k for k in required if k not in t]
        assert not missing, f"Tweak {t.get('id')} is missing fields: {missing}"


def test_stig_tweaks_valid_hives():
    """All STIG tweaks must use valid hive names."""
    tweaks = _load_tweaks(Path(__file__).parent.parent / "config" / "tweaks.yaml")
    valid_hives = {"HKEY_LOCAL_MACHINE", "HKEY_CURRENT_USER"}
    for t in tweaks:
        assert t["hive"] in valid_hives, f"Tweak {t['id']} has invalid hive: {t['hive']}"


def test_stig_security_tweaks_count():
    """Verify security category has the expected number of STIG tweaks."""
    tweaks = _load_tweaks(Path(__file__).parent.parent / "config" / "tweaks.yaml")
    security = [t for t in tweaks if t.get("category") == "security"]
    assert len(security) >= 70, f"Expected at least 70 security tweaks, got {len(security)}"


def test_stig_wdigest_disabled():
    """Verify WDigest auth disabled tweak exists with correct value."""
    tweaks = _load_tweaks(Path(__file__).parent.parent / "config" / "tweaks.yaml")
    wdigest = next((t for t in tweaks if t["id"] == "security_wdigest_disabled"), None)
    assert wdigest is not None, "security_wdigest_disabled tweak not found"
    assert wdigest["hive"] == "HKEY_LOCAL_MACHINE"
    # STIG uses DisableWinDg=1 (at Lsa) or UseLogonCredential=0 (at Wdigest)
    values = {v["name"]: v["value"] for v in wdigest.get("values", [])}
    assert values.get("DisableWinDg") == 1 or values.get("UseLogonCredential") == 0


def test_stig_rpc_restriction():
    """Verify RPC restriction tweak exists."""
    tweaks = _load_tweaks(Path(__file__).parent.parent / "config" / "tweaks.yaml")
    rpc = next((t for t in tweaks if t["id"] == "security_rpc_restriction"), None)
    assert rpc is not None, "security_rpc_restriction tweak not found"
    assert rpc["hive"] == "HKEY_LOCAL_MACHINE"
    assert r"\SOFTWARE\Policies\Microsoft\Windows NT\Rpc" in rpc["subkey"]
    values = {v["name"]: v["value"] for v in rpc.get("values", [])}
    assert values.get("RestrictRemoteClients") == 1


def test_stig_ntlm_min_client_sec():
    """Verify NTLM minimum client security tweak exists."""
    tweaks = _load_tweaks(Path(__file__).parent.parent / "config" / "tweaks.yaml")
    nt = next((t for t in tweaks if t["id"] == "security_ntlm_min_client_sec"), None)
    assert nt is not None, "security_ntlm_min_client_sec tweak not found"
    values = {v["name"]: v["value"] for v in nt.get("values", [])}
    # 0x20080000 = 536870912
    assert values.get("NTLMMinClientSec") == 536870912


def test_stig_smbv1_server():
    """Verify SMBv1 server disable tweak exists."""
    tweaks = _load_tweaks(Path(__file__).parent.parent / "config" / "tweaks.yaml")
    smb = next((t for t in tweaks if t["id"] == "security_smbv1_server"), None)
    assert smb is not None, "security_smbv1_server tweak not found"
    values = {v["name"]: v["value"] for v in smb.get("values", [])}
    assert values.get("SMB1") == 0


def test_stig_netlogon_sign_seal():
    """Verify Netlogon sign/seal tweaks exist."""
    tweaks = _load_tweaks(Path(__file__).parent.parent / "config" / "tweaks.yaml")
    netlogon = [t for t in tweaks if t["id"].startswith("security_netlogon")]
    assert len(netlogon) >= 4, f"Expected at least 4 Netlogon tweaks, got {len(netlogon)}"
    ids = {t["id"] for t in netlogon}
    assert "security_netlogon_sign_seal" in ids
    assert "security_netlogon_strong_key" in ids


def test_stig_winrm_no_basic():
    """Verify WinRM basic auth disabled tweaks exist."""
    tweaks = _load_tweaks(Path(__file__).parent.parent / "config" / "tweaks.yaml")
    winrm = [t for t in tweaks if t["id"].startswith("security_winrm")]
    assert len(winrm) >= 6, f"Expected at least 6 WinRM tweaks, got {len(winrm)}"
    ids = {t["id"] for t in winrm}
    assert "security_winrm_client_no_basic" in ids
    assert "security_winrm_service_no_basic" in ids
    assert "security_winrm_client_no_unencrypted" in ids
    assert "security_winrm_service_no_unencrypted" in ids


def test_stig_powershell_logging():
    """Verify PowerShell script block logging tweak exists."""
    tweaks = _load_tweaks(Path(__file__).parent.parent / "config" / "tweaks.yaml")
    ps = next((t for t in tweaks if t["id"] == "security_powershell_scriptblock_logging"), None)
    assert ps is not None, "security_powershell_scriptblock_logging tweak not found"
    values = {v["name"]: v["value"] for v in ps.get("values", [])}
    assert values.get("EnableScriptBlockLogging") == 1


def test_stig_kerberos_pkinit():
    """Verify Kerberos PKINIT tweak exists."""
    tweaks = _load_tweaks(Path(__file__).parent.parent / "config" / "tweaks.yaml")
    pkinit = next((t for t in tweaks if t["id"] == "security_kerberos_pkinit"), None)
    assert pkinit is not None, "security_kerberos_pkinit tweak not found"
    values = {v["name"]: v["value"] for v in pkinit.get("values", [])}
    assert values.get("DevicePKInitEnabled") == 1


def test_stig_installer_always_elevated():
    """Verify installer always-elevated tweak exists."""
    tweaks = _load_tweaks(Path(__file__).parent.parent / "config" / "tweaks.yaml")
    ie = next((t for t in tweaks if t["id"] == "perf_installer_always_elevated"), None)
    assert ie is not None, "perf_installer_always_elevated tweak not found"
    values = {v["name"]: v["value"] for v in ie.get("values", [])}
    assert values.get("AlwaysInstallElevated") == 1


def test_stig_hkcu_tweaks():
    """Verify HKCU-based STIG tweaks exist (cloud content, push notifications)."""
    tweaks = _load_tweaks(Path(__file__).parent.parent / "config" / "tweaks.yaml")
    hkcu = [t for t in tweaks if t["hive"] == "HKEY_CURRENT_USER"]
    assert len(hkcu) >= 3, f"Expected at least 3 HKCU tweaks, got {len(hkcu)}"
    ids = {t["id"] for t in hkcu}
    assert "privacy_cloud_content_suggestions" in ids
    assert "perf_push_notifications_lockscreen" in ids
    assert "perf_save_zone_info" in ids


def test_stig_lanman_workstation():
    """Verify LanmanWorkstation tweaks exist."""
    tweaks = _load_tweaks(Path(__file__).parent.parent / "config" / "tweaks.yaml")
    lanman = [t for t in tweaks if "LanmanWorkstation" in t.get("subkey", "")]
    assert len(lanman) >= 2, f"Expected at least 2 LanmanWorkstation tweaks, got {len(lanman)}"
    ids = {t["id"] for t in lanman}
    assert "security_insecure_guest_auth" in ids
    assert "security_lanman_ws_signature" in ids


def test_stig_hardened_unc_paths():
    """Verify Hardened UNC paths tweaks exist."""
    tweaks = _load_tweaks(Path(__file__).parent.parent / "config" / "tweaks.yaml")
    hardened = [t for t in tweaks if "HardenedPaths" in t.get("subkey", "")]
    assert len(hardened) >= 2, f"Expected at least 2 HardenedPaths tweaks, got {len(hardened)}"
    ids = {t["id"] for t in hardened}
    assert "privacy_hardened_unc_paths_sysvol" in ids
    assert "privacy_hardened_unc_paths_netlogon" in ids


def test_stig_registry_yaml_syntax():
    """Verify the config file is valid YAML."""
    config_path = Path(__file__).parent.parent / "config" / "tweaks.yaml"
    with open(config_path) as f:
        data = yaml.safe_load(f)
    assert "tweaks" in data
    assert isinstance(data["tweaks"], list)


def test_stig_disabled_tweaks_have_notes():
    """Verify disabled domain-only tweaks have explanatory notes."""
    tweaks = _load_tweaks(Path(__file__).parent.parent / "config" / "tweaks.yaml")
    disabled = [t for t in tweaks if t.get("disabled", False)]
    assert len(disabled) >= 8, f"Expected at least 8 disabled tweaks, got {len(disabled)}"
    for t in disabled:
        assert t.get("note"), f"Disabled tweak {t['id']} has no note!"


def test_stig_disabled_tweaks_are_domain_only():
    """Verify the disabled tweaks are domain-related settings."""
    tweaks = _load_tweaks(Path(__file__).parent.parent / "config" / "tweaks.yaml")
    disabled_ids = {t["id"] for t in tweaks if t.get("disabled", False)}
    expected_domain = {
        "security_kerberos_pkinit",
        "security_kerberos_encryption_types",
        "security_netlogon_sign_seal",
        "security_netlogon_disable_pwd_change",
        "security_netlogon_max_pwd_age",
        "security_netlogon_strong_key",
        "security_restrict_anonymous_sam",
        "security_restrict_anonymous",
        "security_everyone_excludes_anonymous",
        "security_lsa_no_null_fallback",
        "security_ldap_client_integrity",
    }
    assert expected_domain.issubset(disabled_ids), f"Missing disabled: {expected_domain - disabled_ids}"


def test_stig_non_disabled_tweaks_default():
    """Verify non-disabled tweaks have disabled=False."""
    tweaks = _load_tweaks(Path(__file__).parent.parent / "config" / "tweaks.yaml")
    for t in tweaks:
        if not t.get("disabled", False):
            assert t.get("disabled") == False, f"Tweak {t['id']} should default to disabled=False"
