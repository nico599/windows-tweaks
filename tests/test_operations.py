"""Tests for registry operations and tweak logic."""

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from windows_tweaks.core.registry import (
    HKEY_LOCAL_MACHINE,
    Registry,
    RegistryError,
)
from windows_tweaks.registry.operations import (
    RegistryTweak,
    TweakResult,
    TweakStatus,
    apply_tweak,
    query_tweak,
    save_results,
    load_results,
)


class TestTweakStatus:
    def test_enum_values(self):
        assert TweakStatus.PENDING.value == "pending"
        assert TweakStatus.APPLIED.value == "applied"
        assert TweakStatus.SKIPPED.value == "skipped"
        assert TweakStatus.FAILED.value == "failed"
        assert TweakStatus.ALREADY_SET.value == "already_set"


class TestTweakResult:
    def test_to_dict_roundtrip(self):
        result = TweakResult(
            id="test",
            description="Test tweak",
            category="privacy",
            status=TweakStatus.APPLIED,
            current_value=0,
            desired_value=1,
        )
        d = result.to_dict()
        assert d["id"] == "test"
        assert d["status"] == "applied"
        assert d["current_value"] == 0
        assert d["desired_value"] == 1


class TestApplyTweak:
    def test_apply_skips_disabled_tweak(self):
        tweak = RegistryTweak(
            id="test",
            description="Test",
            category="security",
            hive=HKEY_LOCAL_MACHINE,
            subkey="TestKey",
            values=[{"name": "Value", "value": 1}],
            disabled=True,
        )

        result = apply_tweak(tweak)

        assert result.status == TweakStatus.SKIPPED

    @patch("windows_tweaks.registry.operations.Registry")
    def test_apply_success(self, mock_registry_class):
        mock_registry = MagicMock(spec=Registry)
        mock_registry.exists.return_value = True
        mock_registry.get_value.return_value = None
        mock_registry.set_value.return_value = True

        mock_registry_class.return_value = mock_registry

        tweak = RegistryTweak(
            id="test",
            description="Test",
            category="privacy",
            hive=HKEY_LOCAL_MACHINE,
            subkey="TestKey",
            values=[{"name": "Value1", "value": 1}],
        )
        result = apply_tweak(tweak)

        assert result.status == TweakStatus.APPLIED
        assert result.error is None

    @patch("windows_tweaks.registry.operations.Registry")
    def test_apply_already_set(self, mock_registry_class):
        mock_registry = MagicMock(spec=Registry)
        mock_registry.exists.return_value = True
        mock_registry.get_value.return_value = MagicMock(
            data=1, name="Value1"
        )
        mock_registry.set_value.return_value = True

        mock_registry_class.return_value = mock_registry

        tweak = RegistryTweak(
            id="test",
            description="Test",
            category="privacy",
            hive=HKEY_LOCAL_MACHINE,
            subkey="TestKey",
            values=[{"name": "Value1", "value": 1}],
        )
        result = apply_tweak(tweak)

        assert result.status == TweakStatus.ALREADY_SET

    @patch("windows_tweaks.registry.operations.Registry")
    def test_apply_failed(self, mock_registry_class):
        mock_registry = MagicMock(spec=Registry)
        mock_registry.exists.return_value = False
        mock_registry.create_key.return_value = False
        mock_registry.last_error = 5

        mock_registry_class.return_value = mock_registry

        tweak = RegistryTweak(
            id="test",
            description="Test",
            category="privacy",
            hive=HKEY_LOCAL_MACHINE,
            subkey="TestKey",
            values=[{"name": "Value1", "value": 1}],
        )
        result = apply_tweak(tweak)

        assert result.status == TweakStatus.FAILED
        assert result.error is not None
        assert "Win32 error 5" in result.error


class TestQueryTweak:
    @patch("windows_tweaks.registry.operations.Registry")
    def test_query_returns_current_value(self, mock_registry_class):
        mock_registry = MagicMock(spec=Registry)
        mock_registry.get_value.return_value = MagicMock(
            data=42, name="Value1"
        )

        mock_registry_class.return_value = mock_registry

        tweak = RegistryTweak(
            id="test",
            description="Test",
            category="privacy",
            hive=HKEY_LOCAL_MACHINE,
            subkey="TestKey",
            values=[{"name": "Value1", "value": 1}],
        )
        result = query_tweak(tweak)

        assert result.status == TweakStatus.PENDING
        assert result.current_value == 42

    @patch("windows_tweaks.registry.operations.Registry")
    def test_query_marks_different_value_as_pending(self, mock_registry_class):
        mock_registry = MagicMock(spec=Registry)
        mock_registry.get_value.return_value = MagicMock(data=42, name="Value1")
        mock_registry_class.return_value = mock_registry

        tweak = RegistryTweak(
            id="test",
            description="Test",
            category="privacy",
            hive=HKEY_LOCAL_MACHINE,
            subkey="TestKey",
            values=[{"name": "Value1", "value": 1}],
        )

        result = query_tweak(tweak)

        assert result.status == TweakStatus.PENDING

    @patch("windows_tweaks.registry.operations.Registry")
    def test_query_marks_matching_value_as_already_set(self, mock_registry_class):
        mock_registry = MagicMock(spec=Registry)
        mock_registry.get_value.return_value = MagicMock(data=1, name="Value1")
        mock_registry_class.return_value = mock_registry

        tweak = RegistryTweak(
            id="test",
            description="Test",
            category="privacy",
            hive=HKEY_LOCAL_MACHINE,
            subkey="TestKey",
            values=[{"name": "Value1", "value": 1}],
        )

        result = query_tweak(tweak)

        assert result.status == TweakStatus.ALREADY_SET


class TestSaveLoadResults:
    def test_save_and_load_roundtrip(self, tmp_path):
        results = [
            TweakResult(
                id="test1",
                description="Tweak 1",
                category="privacy",
                status=TweakStatus.APPLIED,
                current_value=0,
                desired_value=1,
            ),
            TweakResult(
                id="test2",
                description="Tweak 2",
                category="security",
                status=TweakStatus.FAILED,
                error="Permission denied",
            ),
        ]

        output_path = tmp_path / "results.json"
        assert save_results(results, output_path) is True
        assert output_path.exists()

        loaded = load_results(output_path)
        assert len(loaded) == 2
        assert loaded[0].id == "test1"
        assert loaded[0].status == TweakStatus.APPLIED
        assert loaded[1].error == "Permission denied"


class TestApplyTweaksBatch:
    @patch("windows_tweaks.registry.operations.Registry")
    def test_apply_multiple(self, mock_registry_class):
        mock_registry = MagicMock(spec=Registry)
        mock_registry.exists.return_value = True
        mock_registry.get_value.return_value = None
        mock_registry.set_value.return_value = True
        mock_registry_class.return_value = mock_registry

        tweaks = [
            {
                "id": f"test{i}",
                "description": f"Tweak {i}",
                "category": "privacy",
                "hive": HKEY_LOCAL_MACHINE,
                "subkey": f"Key{i}",
                "values": [{"name": "Value", "value": i}],
            }
            for i in range(3)
        ]
        results = apply_tweaks(tweaks)

        assert len(results) == 3
        assert all(r.status == TweakStatus.APPLIED for r in results)
