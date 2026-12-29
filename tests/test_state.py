"""Tests for state management module."""

import json
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest

from windows_tweaks.state import StateManager, TransactionLog


class TestStateManager:
    """Test StateManager class."""

    def setup_method(self):
        """Create a temporary state directory for each test."""
        self.temp_dir = Path("/tmp/wintweaks-state-test")
        self.sm = StateManager(base_dir=str(self.temp_dir), retention_days=7)

    def teardown_method(self):
        """Clean up temp directory after each test."""
        if self.temp_dir.exists():
            import shutil
            shutil.rmtree(self.temp_dir)

    def test_ensure_dirs_creates_structure(self):
        """Verify the state directory structure is created."""
        assert self.sm.base_path.exists()
        assert (self.sm.base_path / "backups").exists()
        assert (self.sm.base_path / "cache").exists()
        assert (self.sm.base_path / "logs").exists()

    def test_backup_creates_timestamped_snapshot(self):
        """Verify backup creates a timestamped directory with state.json."""
        snapshot = {"registry": {"key1": "value1"}, "gpo": []}
        backup_path = self.sm.backup(snapshot)

        assert Path(backup_path).is_dir()
        assert (Path(backup_path) / "state.json").exists()
        assert (Path(backup_path) / "index.json").exists()

        # Verify content
        state_data = json.loads((Path(backup_path) / "state.json").read_text())
        assert state_data == snapshot

    def test_cache_stores_and_retrieves(self):
        """Verify cache stores and retrieves values."""
        key = "test-key-123"
        value = {"id": "tweak1", "status": "applied"}

        self.sm.cache(key, value)
        cached = self.sm.get_cache(key)

        assert cached == value

    def test_cache_expires_after_ttl(self):
        """Verify cache respects TTL expiration."""
        key = "expiring-key"
        # Set a very short TTL
        self.sm.cache(key, {"value": "test"}, ttl_days=0)

        # Immediately after caching, it should be available
        assert self.sm.get_cache(key) is not None

        # Simulate time passing beyond TTL
        with patch("windows_tweaks.state.datetime") as mock_datetime:
            mock_datetime.now.return_value = datetime.now() + timedelta(days=1)
            assert self.sm.get_cache(key) is None

    def test_clear_cache_removes_files(self):
        """Verify clear_cache removes all cached files."""
        key = "to-clear"
        self.sm.cache(key, {"value": "test"})

        removed = self.sm.clear_cache()
        assert len(removed) == 1
        assert self.sm.get_cache(key) is None

    def test_log_transaction_appends_jsonl(self):
        """Verify transaction logging appends to daily JSONL file."""
        log = TransactionLog(
            timestamp=datetime.now().isoformat(),
            operation="apply",
            config_file="tweaks.yaml",
            backup_path="/tmp/backup",
            status="success",
            changes=["key1=value1"],
            errors=[],
        )
        log_path = self.sm.log_transaction(log)

        assert Path(log_path).exists()
        content = (Path(log_path)).read_text()
        entry = json.loads(content.strip())

        assert entry["operation"] == "apply"
        assert entry["status"] == "success"
        assert entry["changes"] == ["key1=value1"]

    def test_cleanup_old_backups(self):
        """Verify old backups are removed after retention period."""
        # Create an old backup
        old_dir = self.temp_dir / "backups" / "2020-01-01_00-00-00"
        old_dir.mkdir(parents=True)
        (old_dir / "state.json").write_text('{"test": true}')

        # Create a recent backup
        new_dir = self.temp_dir / "backups" / "2026-12-28_00-00-00"
        new_dir.mkdir(parents=True)
        (new_dir / "state.json").write_text('{"test": true}')

        removed = self.sm.cleanup_old_backups()

        assert removed == 1
        assert not old_dir.exists()
        assert new_dir.exists()

    def test_cleanup_old_logs(self):
        """Verify old log files are removed after retention period."""
        # Create an old log
        old_log = self.temp_dir / "logs" / "2020-01-01.jsonl"
        old_log.parent.mkdir(parents=True, exist_ok=True)
        old_log.write_text('{"test": true}')

        # Create a recent log
        new_log = self.temp_dir / "logs" / "2026-12-28.jsonl"
        new_log.parent.mkdir(parents=True, exist_ok=True)
        new_log.write_text('{"test": true}')

        removed = self.sm.cleanup_old_logs()

        assert removed == 1
        assert not old_log.exists()
        assert new_log.exists()

    def test_list_backups(self):
        """Verify list_backups returns metadata for backup directories."""
        # Create a backup
        self.sm.backup({"test": True})

        backups = self.sm.list_backups()
        assert len(backups) >= 1
        assert "timestamp" in backups[0]
        assert "path" in backups[0]
        assert "files" in backups[0]

    def test_restore_valid_backup(self):
        """Verify restore succeeds for valid backup."""
        backup_path = self.sm.backup({"registry": {"key": "value"}})
        assert self.sm.restore(backup_path) is True

    def test_restore_invalid_path(self):
        """Verify restore fails for non-existent path."""
        assert self.sm.restore("/nonexistent/path") is False

    def test_restore_invalid_json(self):
        """Verify restore fails for invalid JSON."""
        backup_dir = self.temp_dir / "backups" / "bad-backup"
        backup_dir.mkdir(parents=True)
        (backup_dir / "state.json").write_text("not valid json {{{")

        assert self.sm.restore(str(backup_dir)) is False

    def test_state_manager_uses_env_var_when_no_base_dir(self):
        """Verify StateManager falls back to WT_STATE_DIR env var."""
        with patch.dict("os.environ", {"WT_STATE_DIR": "/tmp/custom-state"}):
            sm = StateManager()
            assert sm.base_path == Path("/tmp/custom-state")
