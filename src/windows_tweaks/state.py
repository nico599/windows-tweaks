"""State management for Windows Tweaks.

Provides auto-backup, persistent cache, change logging, and transaction auditing.
All state is stored under ~/.config/windows-tweaks/ with configurable retention.
"""

import json
import os
import shutil
import time
from dataclasses import dataclass, field, asdict
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Optional

# Try to import TweakResult; fall back gracefully if not available yet
try:
    from .core.gpo import TweakResult
except ImportError:
    TweakResult = None


@dataclass
class TransactionLog:
    """Represents a single transaction event."""
    timestamp: str
    operation: str  # apply, query, save, restore
    config_file: str
    backup_path: Optional[str]
    status: str  # success, partial, failed
    changes: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


class StateManager:
    """Manages state snapshots, caching, and audit logging.

    Storage layout under ~/.config/windows-tweaks/:
        backups/YYYY-MM-DD_HH-MM-SS/       - timestamped state snapshots
        cache/                              - persistent TweakResult cache (JSON)
        logs/                               - daily JSONL transaction logs
    """

    def __init__(self, base_dir: Optional[str] = None, retention_days: int = 30):
        self.retention_days = retention_days
        self._ensure_dirs(base_dir)

    def _ensure_dirs(self, base_dir: Optional[str] = None) -> Path:
        """Create the state directory structure."""
        if base_dir is None:
            base_dir = os.environ.get("WT_STATE_DIR", str(Path.home() / ".config/windows-tweaks"))
        self.base_path = Path(base_dir)
        self.base_path.mkdir(parents=True, exist_ok=True)
        (self.base_path / "backups").mkdir(exist_ok=True)
        (self.base_path / "cache").mkdir(exist_ok=True)
        (self.base_path / "logs").mkdir(exist_ok=True)

    def backup(self, snapshot: dict[str, Any]) -> str:
        """Create a timestamped backup of the current state.

        Args:
            snapshot: Dictionary containing current registry/GPO/AppX state.

        Returns:
            Path to the created backup directory.
        """
        ts = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        backup_dir = self.base_path / "backups" / ts
        backup_dir.mkdir(parents=True, exist_ok=True)

        # Write snapshot as JSON
        (backup_dir / "state.json").write_text(json.dumps(snapshot, indent=2, default=str))

        # Also write a compact index of what's in this backup
        index = {"timestamp": ts, "files": ["state.json"]}
        (backup_dir / "index.json").write_text(json.dumps(index))

        return str(backup_dir)

    def cache(self, key: str, value: dict[str, Any], ttl_days: Optional[int] = None) -> None:
        """Store a cached value with optional TTL.

        Args:
            key: Cache key (e.g., config hash).
            value: Value to cache.
            ttl_days: Time-to-live in days; None means no expiration.
        """
        if ttl_days is None:
            ttl_days = self.retention_days

        cache_file = self.base_path / "cache" / f"{key}.json"
        payload = {
            "value": value,
            "cached_at": datetime.now().isoformat(),
            "expires_at": (datetime.now() + timedelta(days=ttl_days)).isoformat() if ttl_days else None,
        }
        cache_file.write_text(json.dumps(payload))

    def get_cache(self, key: str) -> Optional[dict[str, Any]]:
        """Retrieve a cached value if it exists and hasn't expired.

        Args:
            key: Cache key.

        Returns:
            Cached value or None if missing/expired.
        """
        cache_file = self.base_path / "cache" / f"{key}.json"
        if not cache_file.exists():
            return None

        try:
            payload = json.loads(cache_file.read_text())
            if payload.get("expires_at"):
                expires = datetime.fromisoformat(payload["expires_at"])
                if datetime.now() > expires:
                    return None  # Expired
            return payload.get("value")
        except (json.JSONDecodeError, KeyError):
            return None

    def clear_cache(self) -> list[str]:
        """Remove all cached files. Returns list of removed file paths."""
        cache_dir = self.base_path / "cache"
        removed = []
        for f in cache_dir.glob("*.json"):
            f.unlink()
            removed.append(str(f))
        return removed

    def log_transaction(self, log: TransactionLog) -> str:
        """Append a transaction to the daily JSONL log.

        Args:
            log: The transaction event to record.

        Returns:
            Path to the log file written.
        """
        date_str = datetime.now().strftime("%Y-%m-%d")
        log_file = self.base_path / "logs" / f"{date_str}.jsonl"
        log_file.parent.mkdir(parents=True, exist_ok=True)
        if not log_file.exists():
            log_file.write_text("")
        log_file.write_text(log_file.read_text() + json.dumps(asdict(log)) + "\n")
        return str(log_file)

    def cleanup_old_backups(self) -> int:
        """Remove backups older than retention_days. Returns count removed."""
        cutoff = datetime.now() - timedelta(days=self.retention_days)
        backup_dir = self.base_path / "backups"
        removed = 0
        for d in backup_dir.iterdir():
            if d.is_dir():
                created = datetime.fromisoformat(d.name.replace("_", " ")[:19])
                if created < cutoff:
                    shutil.rmtree(d)
                    removed += 1
        return removed

    def cleanup_old_logs(self) -> int:
        """Remove log files older than retention_days. Returns count removed."""
        cutoff = datetime.now() - timedelta(days=self.retention_days)
        log_dir = self.base_path / "logs"
        removed = 0
        for f in log_dir.glob("*.jsonl"):
            mtime = datetime.fromtimestamp(f.stat().st_mtime)
            if mtime < cutoff:
                f.unlink()
                removed += 1
        return removed

    def list_backups(self) -> list[dict[str, Any]]:
        """List all backup directories with metadata."""
        backups = []
        backup_dir = self.base_path / "backups"
        if not backup_dir.exists():
            return backups
        for d in sorted(backup_dir.iterdir(), reverse=True):
            if d.is_dir():
                backups.append({
                    "path": str(d),
                    "timestamp": d.name,
                    "files": [f.name for f in d.iterdir() if f.is_file()],
                })
        return backups

    def list_logs(self) -> list[str]:
        """List all log files."""
        log_dir = self.base_path / "logs"
        return sorted([str(f) for f in log_dir.glob("*.jsonl")])

    def restore(self, backup_path: str) -> bool:
        """Restore state from a backup directory.

        Args:
            backup_path: Path to the backup directory.

        Returns:
            True if restoration succeeded.
        """
        if not Path(backup_path).is_dir():
            return False
        state_file = Path(backup_path) / "state.json"
        if not state_file.exists():
            return False
        try:
            data = json.loads(state_file.read_text())
            # In future: apply this snapshot back to registry/GPO/AppX state
            # For now, we just confirm the restore path is valid
            return True
        except json.JSONDecodeError:
            return False
