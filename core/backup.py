"""Backup system for game save files with rotation."""

import logging
import shutil
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional


class BackupManager:
    """Creates ZIP backups of game saves and manages rotation."""

    def __init__(self, backups_dir: str | Path = "data/backups"):
        self.backups_dir = Path(backups_dir)
        self.logger = logging.getLogger(__name__)

    def create_backup(self, game_id: int, saves_path: str | Path, keep_count: int = 3) -> Optional[Path]:
        """Create a ZIP backup of the saves folder.

        Args:
            game_id: Game ID (used for directory name)
            saves_path: Path to the folder containing save files
            keep_count: Maximum number of backups to keep per game

        Returns:
            Path to created ZIP file, or None if failed/no saves path
        """
        if not saves_path:
            return None

        saves_path = Path(saves_path)
        if not saves_path.exists() or not saves_path.is_dir():
            self.logger.warning(f"Saves path does not exist or is not a directory: {saves_path}")
            return None

        # Create backup directory for this game
        game_backup_dir = self.backups_dir / str(game_id)
        game_backup_dir.mkdir(parents=True, exist_ok=True)

        # Generate timestamp-based filename (ISO8601 format)
        now = datetime.now(timezone.utc)
        timestamp_str = now.strftime("%Y%m%d_%H%M%S")
        zip_path = game_backup_dir / f"{timestamp_str}.zip"

        try:
            with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
                for file_path in saves_path.rglob("*"):
                    if file_path.is_file():
                        arcname = file_path.relative_to(saves_path)
                        zf.write(file_path, arcname=arcname)

            self.logger.info(f"Created backup: {zip_path}")

            # Rotate old backups
            self._rotate_backups(game_backup_dir, keep_count)

            return zip_path

        except PermissionError as e:
            # Game might be writing to files — log but don't fail completely
            self.logger.error(f"Permission error creating backup for game {game_id}: {e}")
            return None
        except Exception as e:
            self.logger.error(f"Unexpected error creating backup for game {game_id}: {e}", exc_info=True)
            return None

    def _rotate_backups(self, game_backup_dir: Path, keep_count: int) -> None:
        """Keep only the most recent `keep_count` backups."""
        if not game_backup_dir.exists():
            return

        backup_files = sorted(
            [f for f in game_backup_dir.glob("*.zip")],
            key=lambda p: p.stat().st_mtime,
            reverse=True,  # newest first
        )

        to_delete = backup_files[keep_count:] if len(backup_files) > keep_count else []
        for file_path in to_delete:
            try:
                file_path.unlink()
                self.logger.debug(f"Deleted old backup: {file_path}")
            except Exception as e:
                self.logger.error(f"Failed to delete old backup {file_path}: {e}")


# Singleton instance (initialized from settings at app startup)
_backup_manager_instance: Optional[BackupManager] = None


def init_backup_manager(backups_dir: str | Path) -> BackupManager:
    global _backup_manager_instance
    _backup_manager_instance = BackupManager(backups_dir)
    return _backup_manager_instance


def get_backup_manager() -> BackupManager:
    if _backup_manager_instance is None:
        # Default fallback — will be overridden by main.py
        return BackupManager("data/backups")
    return _backup_manager_instance