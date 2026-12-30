"""Tests for registry operations and tweak logic."""

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from windows_tweaks.core.registry import (
    HKEY_CURRENT_USER,
    HKEY_LOCAL_MACHINE,
    Registry,
    RegistryValue,
    RegistryError,
)
from windows_tweaks.registry.operations import (
    RegistryTweak,
    TweakResult,
    TweakStatus,
    apply_tweak,
    apply_tweaks,
    apply_tweaks_with_backup,
    BackupError,
    restore_registry_snapshot,
    query_tweak,
    save_results,
    load_results,
)
from windows_tweaks.state import StateManager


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
    @pytest.fixture(autouse=True)
    def mock_backup(self):
        with patch("windows_tweaks.registry.operations.backup_tweaks", return_value="/backup"):
            yield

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
        mock_registry.last_error = 2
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
            data=1, name="Value1", vtype=4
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
            data=42, name="Value1", vtype=4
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
        mock_registry.get_value.return_value = MagicMock(data=42, name="Value1", vtype=4)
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
        mock_registry.get_value.return_value = MagicMock(data=1, name="Value1", vtype=4)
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
    @patch("windows_tweaks.registry.operations.backup_tweaks", return_value="/backup")
    @patch("windows_tweaks.registry.operations.Registry")
    def test_apply_multiple(self, mock_registry_class, mock_backup):
        mock_registry = MagicMock(spec=Registry)
        mock_registry.exists.return_value = True
        mock_registry.get_value.return_value = None
        mock_registry.last_error = 2
        mock_registry.set_value.return_value = True
        mock_registry_class.return_value = mock_registry

        tweaks = [
            RegistryTweak(**{
                "id": f"test{i}",
                "description": f"Tweak {i}",
                "category": "privacy",
                "hive": HKEY_LOCAL_MACHINE,
                "subkey": f"Key{i}",
                "values": [{"name": "Value", "value": i}],
            })
            for i in range(3)
        ]
        results = apply_tweaks(tweaks)

        assert len(results) == 3
        assert all(r.status == TweakStatus.APPLIED for r in results)


def test_batch_backup_and_restore_real_values_and_missing_values(tmp_path):
    values = {
        (HKEY_CURRENT_USER, "Example", "Existing"): (b"\x00\xff", 3),
    }

    class FakeRegistry:
        def __init__(self, hive):
            self.hive = hive
            self.last_error = 0

        def get_value(self, subkey, name):
            item = values.get((self.hive, subkey, name))
            self.last_error = 0 if item else 2
            return RegistryValue(name, *item) if item else None

        def exists(self, subkey):
            return True

        def set_value(self, subkey, name, data, vtype):
            values[(self.hive, subkey, name)] = (data, vtype)
            return True

        def delete_value(self, subkey, name):
            del values[(self.hive, subkey, name)]
            return True

    tweaks = [
        RegistryTweak("one", "one", "privacy", HKEY_CURRENT_USER, "Example", [
            {"name": "Existing", "value": 7, "type": 4},
            {"name": "New", "value": 8, "type": 4},
        ]),
        RegistryTweak("two", "two", "privacy", HKEY_LOCAL_MACHINE, "Example", [
            {"name": "Other", "value": 9, "type": 4},
        ]),
    ]
    state = StateManager(str(tmp_path))
    with patch("windows_tweaks.registry.operations.Registry", FakeRegistry), patch(
        "windows_tweaks.registry.operations._state_manager", state
    ):
        results, backup = apply_tweaks_with_backup(tweaks)
        assert all(result.status == TweakStatus.APPLIED for result in results)
        assert values[(HKEY_CURRENT_USER, "Example", "Existing")] == (7, 4)
        assert len(state.list_backups()) == 1
        log_entries = [json.loads(line) for line in Path(state.list_logs()[0]).read_text().splitlines()]
        assert all(entry["backup_path"] == backup for entry in log_entries)
        assert state.restore(backup)
    assert values == {(HKEY_CURRENT_USER, "Example", "Existing"): (b"\x00\xff", 3)}


def test_backup_read_failure_prevents_all_writes(tmp_path):
    registry = MagicMock(spec=Registry)
    registry.get_value.return_value = None
    registry.last_error = 5
    tweak = RegistryTweak("one", "one", "privacy", HKEY_LOCAL_MACHINE, "Example", [
        {"name": "Value", "value": 1}
    ])
    with patch("windows_tweaks.registry.operations.Registry", return_value=registry), patch(
        "windows_tweaks.registry.operations._state_manager", StateManager(str(tmp_path))
    ):
        with pytest.raises(BackupError, match="Win32 error 5"):
            apply_tweaks_with_backup([tweak])
    registry.set_value.assert_not_called()
    registry.create_key.assert_not_called()


def test_backup_names_are_unique_and_legacy_snapshot_is_rejected(tmp_path):
    state = StateManager(str(tmp_path))
    first = state.backup({"tweak_id": "old"})
    second = state.backup({"tweak_id": "old"})
    assert first != second
    with pytest.raises(ValueError, match="not a restorable"):
        state.restore(first)


def test_restore_validates_all_entries_before_writing():
    snapshot = {
        "version": 1,
        "kind": "registry",
        "values": [
            {"hive": HKEY_LOCAL_MACHINE, "subkey": "Key", "name": "Good",
             "exists": True, "type": 4, "data": 1},
            {"hive": HKEY_LOCAL_MACHINE, "subkey": "Key", "name": "Bad",
             "exists": True, "type": 3, "encoding": "base64", "data": "!"},
        ],
    }
    with patch("windows_tweaks.registry.operations.Registry") as registry:
        with pytest.raises(ValueError, match="Invalid binary data"):
            restore_registry_snapshot(snapshot)
    registry.assert_not_called()
