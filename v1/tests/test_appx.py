"""Tests for AppX package management."""

import json
import subprocess
from unittest.mock import patch

import pytest

from windows_tweaks.appx import (
    AppxManager,
    AppxError,
    AppxPackage,
    PackageStatus,
)

from windows_tweaks.appx import _load_protected_appx_patterns


@pytest.fixture
def mock_subprocess():
    """Mock subprocess.run to return controlled output."""
    def _mock_run(*args, **kwargs):
        command = " ".join(args[0]) if args and isinstance(args[0], list) else str(args[0])
        # Simulate PowerShell returning package data
        if "Get-AppxPackage" in command:
            output = json.dumps([
                {
                    "Name": "Microsoft.WindowsStore",
                    "Publisher": "Microsoft Corporation",
                    "FamilyName": "8wekyb3d8bbwe!Microsoft.WindowsStore_8wekyb3d8bbwe!",
                    "Version": "1.17.24069.1000",
                    "InstallLocation": r"C:\Windows\AppX",
                    "IsSystemPackage": True,
                    "IsNonBusiness": False,
                    "Architecture": "x64",
                },
                {
                    "Name": "Microsoft.BingNews",
                    "Publisher": "Microsoft Corporation",
                    "FamilyName": "8wekyb3d8bbwe!Microsoft.BingNews_8wekyb3d8bbwe!",
                    "Version": "1.0.24069.1000",
                    "InstallLocation": r"C:\Windows\AppX",
                    "IsSystemPackage": False,
                    "IsNonBusiness": False,
                    "Architecture": "x64",
                },
            ])
        elif "Remove-AppxPackage" in command:
            output = ""  # Success - empty output
        else:
            output = ""
        return subprocess.CompletedProcess(args, 0, output, "")

    with patch("windows_tweaks.appx.subprocess.run", side_effect=_mock_run):
        yield _mock_run


def test_appx_manager_initialization():
    """Test AppxManager initialization."""
    manager = AppxManager()
    assert manager.use_powershell is True

    no_ps = AppxManager(use_powershell=False)
    assert no_ps.use_powershell is False


def test_package_description_and_classification():
    manager = AppxManager()
    package = AppxPackage(
        name="Microsoft.BingNews",
        publisher="Microsoft",
        family="",
        version="1",
        install_location="",
        is_system=False,
        is_non_business=False,
        architecture="x64",
    )

    assert manager.describe_package(package) == "Bing News"
    assert manager.classify_package(package) == "bloatware"


def test_protected_patterns_override_bloatware_candidates():
    manager = AppxManager()
    package = AppxPackage(
        name="MicrosoftWindows.55182690.Taskbar",
        publisher="Microsoft",
        family="",
        version="1",
        install_location="",
        is_system=False,
        is_non_business=False,
        architecture="x64",
    )

    assert manager.is_protected(package) is True
    assert manager.classify_package(package) == "protected"


def test_common_out_of_box_bloatware_candidates_are_fail_safe():
    manager = AppxManager()
    package = AppxPackage(
        name="Microsoft.Todos",
        publisher="Microsoft",
        family="",
        version="1",
        install_location="",
        is_system=False,
        is_non_business=False,
        architecture="x64",
    )

    assert manager.classify_package(package) == "bloatware"
    assert manager.describe_package(package) == "Microsoft To Do"


def test_protected_appx_cannot_be_removed_directly():
    manager = AppxManager()

    result = manager.remove_package("MicrosoftWindows.55182690.Taskbar")

    assert result.status == PackageStatus.FAILED
    assert "protected" in result.error


def test_protected_names_are_case_insensitive():
    manager = AppxManager()
    assert manager.is_protected_name("microsoftwindows.55182690.taskbar")


def test_bloatware_allowlist_does_not_match_package_prefixes():
    package = AppxPackage(
        name="Microsoft.BingNews.Extra", publisher="", family="", version="",
        install_location="", is_system=False, is_non_business=False, architecture="",
    )
    assert AppxManager().classify_package(package) == "other"


def test_remove_uses_exact_escaped_name_and_surfaces_not_found():
    with patch("windows_tweaks.appx.subprocess.run") as run:
        run.return_value = subprocess.CompletedProcess([], 3, "", "Package not found")
        result = AppxManager().remove_package("Example.O'Brien*")
    command = run.call_args.args[0][-1]
    assert "'Example.O''Brien*'" in command
    assert "$_.Name -ieq $name" in command
    assert "-ErrorAction Stop" in command
    assert result.status == PackageStatus.NOT_FOUND


def test_protected_patterns_merge_bundled_and_local(tmp_path):
    bundled = tmp_path / "bundled.yaml"
    local = tmp_path / "local.yaml"
    bundled.write_text("patterns:\n  - Microsoft.Windows.*\n", encoding="utf-8")
    local.write_text("patterns:\n  - Contoso.Custom.*\n", encoding="utf-8")

    patterns = _load_protected_appx_patterns(bundled, local)

    assert patterns == ["Microsoft.Windows.*", "Contoso.Custom.*"]


def test_malformed_local_protection_does_not_break_bundled(tmp_path):
    bundled = tmp_path / "bundled.yaml"
    local = tmp_path / "local.yaml"
    bundled.write_text("patterns:\n  - Microsoft.Windows.*\n", encoding="utf-8")
    local.write_text("patterns: [\n", encoding="utf-8")

    patterns = _load_protected_appx_patterns(bundled, local)

    assert patterns == ["Microsoft.Windows.*"]


def test_unprotected_inventory_entries_are_explicitly_protected():
    manager = AppxManager()
    package = AppxPackage(
        name="Microsoft.Windows.CloudExperienceHost",
        publisher="Microsoft",
        family="",
        version="1",
        install_location="",
        is_system=False,
        is_non_business=False,
        architecture="x64",
    )

    assert manager.is_protected(package) is True


def test_online_description_uses_winget_cache():
    manager = AppxManager()
    package = AppxPackage(
        name="Microsoft.BingNews",
        publisher="Microsoft",
        family="",
        version="1",
        install_location="",
        is_system=False,
        is_non_business=False,
        architecture="x64",
    )

    with patch("windows_tweaks.appx.subprocess.run") as run:
        run.return_value = subprocess.CompletedProcess(
            [], 0, "Name: Microsoft.BingNews\nDescription: Bing News app\n", ""
        )
        assert manager.description_for(package, online=True) == "Bing News app"
        assert manager.description_for(package, online=True) == "Bing News app"

    assert run.call_count == 1


def test_list_all_packages(mock_subprocess):
    """Test listing all AppX packages."""
    manager = AppxManager()
    packages = manager.list_all_packages()

    assert len(packages) == 2
    assert packages[0].name == "Microsoft.WindowsStore"
    assert packages[0].is_system is True
    assert packages[1].name == "Microsoft.BingNews"


def test_list_all_packages_reports_query_failure():
    with patch("windows_tweaks.appx.subprocess.run") as run:
        run.return_value = subprocess.CompletedProcess([], 1, "", "access denied")
        with pytest.raises(AppxError, match="access denied"):
            AppxManager().list_all_packages()


def test_list_all_packages_reports_invalid_output():
    with patch("windows_tweaks.appx.subprocess.run") as run:
        run.return_value = subprocess.CompletedProcess([], 0, "not json", "")
        with pytest.raises(AppxError, match="invalid AppX package data"):
            AppxManager().list_all_packages()


@pytest.mark.parametrize("output", ['[{"Name": "Good"}, 1]', '[{"Name": ""}]'])
def test_list_all_packages_rejects_malformed_package_data(output):
    with patch("windows_tweaks.appx.subprocess.run") as run:
        run.return_value = subprocess.CompletedProcess([], 0, output, "")
        with pytest.raises(AppxError):
            AppxManager().list_all_packages()


def test_list_bloatware_packages(mock_subprocess):
    """Test listing bloatware packages."""
    manager = AppxManager()
    bloatware = manager.list_bloatware_packages()

    # Should find BingNews as bloatware but not Store (system-critical)
    names = [pkg.name for pkg in bloatware]
    assert "Microsoft.BingNews" in names
    assert "Microsoft.WindowsStore" not in names


def test_remove_package_success(mock_subprocess):
    """Test successful package removal."""
    manager = AppxManager()
    result = manager.remove_package("Microsoft.BingNews")

    assert result.status == PackageStatus.REMOVED


def test_remove_package_failure(mock_subprocess):
    """Test failed package removal."""
    def _mock_run(*args, **kwargs):
        return subprocess.CompletedProcess(args, 1, "", "Package not found")

    with patch("windows_tweaks.appx.subprocess.run", side_effect=_mock_run):
        manager = AppxManager()
        result = manager.remove_package("NonExistent.Package")

        assert result.status == PackageStatus.FAILED
        assert result.error is not None


def test_remove_all_bloatware(mock_subprocess):
    """Test removing all bloatware packages."""
    manager = AppxManager()
    results = manager.remove_all_bloatware()

    removed = sum(1 for r in results if r.status == PackageStatus.REMOVED)
    assert removed == 1  # Only BingNews in mock data


def test_get_package_info(mock_subprocess):
    """Test getting package info."""
    manager = AppxManager()
    pkg = manager.get_package_info("Microsoft.WindowsStore")

    assert pkg is not None
    assert pkg.name == "Microsoft.WindowsStore"
    assert pkg.is_system is True


def test_get_nonexistent_package(mock_subprocess):
    """Test getting info for nonexistent package."""
    def _mock_run(*args, **kwargs):
        return subprocess.CompletedProcess(args, 1, "", "")

    with patch("windows_tweaks.appx.subprocess.run", side_effect=_mock_run):
        manager = AppxManager()
        pkg = manager.get_package_info("NonExistent.Package")

        assert pkg is None


def test_preserve_gaming_packages(mock_subprocess):
    """Test that gaming packages are preserved from bloatware list."""
    manager = AppxManager()
    bloatware = manager.list_bloatware_packages()

    # Gaming packages should not appear in bloatware list
    for preserve in manager.PRESERVE_PACKAGES:
        assert preserve not in [pkg.name for pkg in bloatware]


def test_remove_by_family(mock_subprocess):
    """Test removing package by family name."""
    manager = AppxManager()
    result = manager.remove_by_family("8wekyb3d8bbwe!Microsoft.BingNews_8wekyb3d8bbwe!")

    assert result.status == PackageStatus.REMOVED
