"""Mod profile manager for ZeroHub.

Profiles live in ``data/mod_profiles/<game_id>/<profile_id>/``. Vanilla file
backups are stored under ``data/mod_profiles/<game_id>/_vanilla_backup/`` and
the list of deployed files is tracked in
``data/mod_profiles/<game_id>/deployed.json``.
"""

import json
import shutil
import zipfile
from pathlib import Path

from .database import Database


class ModManager:
    """Manages mod profile folders, deployment into the game directory, and rollback."""

    def __init__(self, db: Database, base_dir: str | Path):
        self.db = db
        self.base_dir = Path(base_dir)

    # --- Paths helpers ---

    def _game_profiles_dir(self, game_id: int) -> Path:
        return self.base_dir / "mod_profiles" / str(game_id)

    def _profile_dir(self, game_id: int, profile_id: int) -> Path:
        return self._game_profiles_dir(game_id) / str(profile_id)

    def profile_dir(self, game_id: int, profile_id: int) -> Path:
        """Public accessor for a profile folder path."""
        return self._profile_dir(game_id, profile_id)

    def _backup_dir(self, game_id: int) -> Path:
        return self._game_profiles_dir(game_id) / "_vanilla_backup"

    def _deployed_json_path(self, game_id: int) -> Path:
        return self._game_profiles_dir(game_id) / "deployed.json"

    @staticmethod
    def _read_deployed(game_id: int, path: Path) -> list[str]:
        if not path.exists():
            return []
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, list):
                return [str(item) for item in data]
        except (json.JSONDecodeError, OSError):
            pass
        return []

    @staticmethod
    def _write_deployed(game_id: int, path: Path, rel_paths: list[str]) -> None:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(rel_paths, f, ensure_ascii=False, indent=2)

    # --- Profile CRUD ---

    def install_zip_to_profile(self, game_id: int, profile_id: int, zip_path: str) -> int:
        """Extract a mod archive into the profile folder. Returns number of files extracted.

        If the archive contains exactly one root directory, its contents are
        flattened one level (installed directly into the profile).
        """
        profile_dir = self._profile_dir(game_id, profile_id)
        profile_dir.mkdir(parents=True, exist_ok=True)

        with zipfile.ZipFile(zip_path, "r") as zf:
            names = [n for n in zf.namelist() if not n.endswith("/")]
            if not names:
                return 0

            top_levels = {n.split("/", 1)[0] for n in names}
            flatten_prefix: str | None = (
                next(iter(top_levels)) + "/" if len(top_levels) == 1 and "/" in names[0] else None
            )

            count = 0
            for name in names:
                rel = name[len(flatten_prefix):] if flatten_prefix and name.startswith(flatten_prefix) else name
                if not rel or rel.endswith("/"):
                    continue
                target = profile_dir / rel
                # Guard against path traversal (e.g. "../evil.dll")
                try:
                    target.resolve().relative_to(profile_dir.resolve())
                except ValueError:
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(name) as src, open(target, "wb") as dst:
                    shutil.copyfileobj(src, dst)
                count += 1

        return count

    def create_profile(self, game_id: int, name: str) -> tuple[int, str]:
        """Create a DB record and profile folder on disk. Returns (profile_id, folder_path)."""
        profile_id = self.db.add_mod_profile(game_id, name)
        folder = self._profile_dir(game_id, profile_id)
        folder.mkdir(parents=True, exist_ok=True)
        return profile_id, str(folder)

    def delete_profile(self, game_id: int, profile_id: int, game_dir: str | None = None) -> None:
        """Delete a profile. If it was active, roll back its deployment first."""
        profiles = self.db.get_mod_profiles(game_id)
        active = next((p for p in profiles if p["id"] == profile_id and p["is_active"]), None)

        if active is not None:
            if game_dir is None:
                raise ValueError("game_dir is required to roll back the active profile")
            self.deploy_profile(game_id, game_dir, None)

        folder = self._profile_dir(game_id, profile_id)
        if folder.exists():
            shutil.rmtree(folder, ignore_errors=True)

        self.db.delete_mod_profile(profile_id)

    # --- Deployment ---

    def deploy_profile(self, game_id: int, game_dir: str, profile_id: int | None) -> None:
        """Roll back the current deployment and apply ``profile_id`` (None = Vanilla)."""
        game_path = Path(game_dir)
        deployed_path = self._deployed_json_path(game_id)
        backup_dir = self._backup_dir(game_id)

        # 1) Remove deployed files and restore originals from backup.
        for rel in self._read_deployed(game_id, deployed_path):
            target = game_path / rel
            backup_source = backup_dir / rel
            if backup_source.exists():
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(backup_source, target)
            elif target.exists():
                try:
                    target.unlink()
                except OSError:
                    pass
        self._write_deployed(game_id, deployed_path, [])

        # 2) Copy profile files into the game directory.
        copied: list[str] = []
        if profile_id is not None:
            source_dir = self._profile_dir(game_id, profile_id)
            for src_file in sorted(source_dir.rglob("*")):
                if not src_file.is_file():
                    continue
                rel = src_file.relative_to(source_dir)
                target = game_path / rel

                existed_before = target.exists()
                backup_target = backup_dir / rel
                if existed_before and not backup_target.exists():
                    backup_target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(target, backup_target)

                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src_file, target)
                copied.append(rel.as_posix())

            self._write_deployed(game_id, deployed_path, copied)

        # 3) Update the active profile in the DB.
        self.db.set_active_mod_profile(game_id, profile_id)