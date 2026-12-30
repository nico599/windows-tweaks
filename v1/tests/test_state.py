"""Tests for state management module."""

import json
import os
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest

from windows_tweaks.state import StateManager, TransactionLog


class TestStateManager:
    """Test StateManager class."""

    @pytest.fixture(autouse=True)
    def setup_state(self, tmp_path):
        self.temp_dir = tmp_path
        self.sm = StateManager(base_dir=str(self.temp_dir), retention_days=7)

    def test_ensure_dirs_creates_structure(self):
        """Verify the state directory structure is created."""
        assert self.sm.base_path.exists()
        assert (self.sm.base_path / "backups").exists()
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

    def test_clear_cache_removes_files(self):
        """Verify legacy cache files can still be cleaned up."""
        cache_dir = self.sm.base_path / "cache"
        cache_dir.mkdir()
        (cache_dir / "to-clear.json").write_text("{}")

        removed = self.sm.clear_cache()
        assert len(removed) == 1
        assert not (cache_dir / "to-clear.json").exists()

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
        old_time = (datetime.now() - timedelta(days=30)).timestamp()
        os.utime(old_log, (old_time, old_time))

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

    def test_restore_rejects_legacy_backup(self):
        """Old snapshots were not restorable and must not report success."""
        backup_path = self.sm.backup({"registry": {"key": "value"}})
        with pytest.raises(ValueError, match="not a restorable"):
            self.sm.restore(backup_path)

    def test_restore_invalid_path(self):
        """Verify restore fails for non-existent path."""
        with pytest.raises(FileNotFoundError):
            self.sm.restore(str(self.temp_dir / "nonexistent"))

    def test_restore_invalid_json(self):
        """Verify restore fails for invalid JSON."""
        backup_dir = self.temp_dir / "backups" / "bad-backup"
        backup_dir.mkdir(parents=True)
        (backup_dir / "state.json").write_text("not valid json {{{")

        with pytest.raises(json.JSONDecodeError):
            self.sm.restore(str(backup_dir))

    def test_state_manager_uses_env_var_when_no_base_dir(self, tmp_path):
        """Verify StateManager falls back to WT_STATE_DIR env var."""
        with patch.dict("os.environ", {"WT_STATE_DIR": str(tmp_path)}):
            sm = StateManager()
            assert sm.base_path == tmp_path
