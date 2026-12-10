"""SQLite database layer for ZeroHub."""

import sqlite3
import threading
from datetime import datetime
from pathlib import Path
from typing import Optional


class Database:
    """Thread-safe SQLite wrapper with Lock and foreign keys enabled."""

    def __init__(self, db_path: str | Path):
        self.db_path = Path(db_path)
        self._conn: Optional[sqlite3.Connection] = None
        self._lock = threading.Lock()
        self._initialize_schema()

    def _get_connection(self) -> sqlite3.Connection:
        if self._conn is None:
            self._conn = sqlite3.connect(
                str(self.db_path), check_same_thread=False, timeout=10.0
            )
            self._conn.execute("PRAGMA foreign_keys = ON;")
            self._conn.row_factory = sqlite3.Row
        return self._conn

    def _initialize_schema(self) -> None:
        with self._lock:
            conn = self._get_connection()
            cursor = conn.cursor()

            # Check schema version
            try:
                cursor.execute(
                    "SELECT value FROM settings WHERE key = 'schema_version'"
                )
                row = cursor.fetchone()
                current_version = int(row["value"]) if row else 0
            except sqlite3.OperationalError:
                # Table doesn't exist yet — create it
                current_version = -1

            if current_version < 1:
                self._create_tables_v1(cursor)
                conn.commit()
                cursor.execute(
                    "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
                    ("schema_version", "1"),
                )
                conn.commit()

            if current_version < 2:
                self._create_tables_v2(cursor)
                conn.commit()
                cursor.execute(
                    "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
                    ("schema_version", "2"),
                )
                conn.commit()

            if current_version < 3:
                try:
                    cursor.execute("ALTER TABLE games ADD COLUMN is_favorite INTEGER DEFAULT 0;")
                    conn.commit()
                except sqlite3.OperationalError:
                    pass  # Column already exists
                cursor.execute(
                    "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
                    ("schema_version", "3"),
                )
                conn.commit()

            if current_version < 4:
                try:
                    cursor.execute("ALTER TABLE games ADD COLUMN notes TEXT DEFAULT '';")
                    conn.commit()
                except sqlite3.OperationalError:
                    pass  # Column already exists
                cursor.execute(
                    "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
                    ("schema_version", "4"),
                )
                conn.commit()

            # Force-close any sessions left open by a previous run so their time is preserved.
            now_iso = datetime.now().isoformat()
            cursor.execute("UPDATE sessions SET end_time = ? WHERE end_time IS NULL;", (now_iso,))
            conn.commit()

    def _create_tables_v1(self, cursor: sqlite3.Cursor) -> None:
        """Create initial schema (version 1)."""
        # Games table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS games (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                exe_path TEXT NOT NULL UNIQUE,
                args TEXT DEFAULT '',
                workdir TEXT DEFAULT '',
                saves_path TEXT DEFAULT '',
                cover BLOB,
                icon_cache_path TEXT DEFAULT '',
                created_at TEXT NOT NULL
            );
        """)

        # Sessions table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                game_id INTEGER NOT NULL REFERENCES games(id) ON DELETE CASCADE,
                start_time TEXT NOT NULL,
                end_time TEXT,
                active_seconds REAL DEFAULT 0
            );
        """)

        # Settings table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
        """)

        # Default settings
        default_settings = [
            ("afk_threshold_min", "5"),
            ("backup_keep_count", "3"),
            ("backups_dir", ""),  # empty means data/backups/
            ("autostart", "0"),
            ("minimize_to_tray", "1"),
        ]
        cursor.executemany(
            "INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)",
            default_settings,
        )

    def _create_tables_v2(self, cursor: sqlite3.Cursor) -> None:
        """Create mod profiles schema (version 2)."""
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS mod_profiles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                game_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                is_active INTEGER DEFAULT 0,
                FOREIGN KEY(game_id) REFERENCES games(id) ON DELETE CASCADE
            );
        """)

    # --- Mod profiles ---

    def get_mod_profiles(self, game_id: int) -> list[dict]:
        with self._lock:
            conn = self._get_connection()
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM mod_profiles WHERE game_id = ? ORDER BY name COLLATE NOCASE;",
                (game_id,),
            )
            return [dict(row) for row in cursor.fetchall()]

    def add_mod_profile(self, game_id: int, name: str) -> int:
        with self._lock:
            conn = self._get_connection()
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO mod_profiles (game_id, name) VALUES (?, ?);",
                (game_id, name),
            )
            conn.commit()
            return cursor.lastrowid or 0

    def delete_mod_profile(self, profile_id: int) -> None:
        with self._lock:
            conn = self._get_connection()
            cursor = conn.cursor()
            cursor.execute("DELETE FROM mod_profiles WHERE id = ?;", (profile_id,))
            conn.commit()

    def set_active_mod_profile(self, game_id: int, profile_id: int | None) -> None:
        with self._lock:
            conn = self._get_connection()
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE mod_profiles SET is_active = 0 WHERE game_id = ?;",
                (game_id,),
            )
            if profile_id is not None:
                cursor.execute(
                    "UPDATE mod_profiles SET is_active = 1 WHERE id = ? AND game_id = ?;",
                    (profile_id, game_id),
                )
            conn.commit()

    def get_active_mod_profile(self, game_id: int) -> Optional[dict]:
        with self._lock:
            conn = self._get_connection()
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM mod_profiles WHERE game_id = ? AND is_active = 1;",
                (game_id,),
            )
            row = cursor.fetchone()
            return dict(row) if row else None

    def close(self) -> None:
        with self._lock:
            if self._conn is not None:
                try:
                    # Flush everything (including WAL) to zerohub.db before closing,
                    # so no playtime is ever lost from the .db-wal sidecar file.
                    self._conn.commit()
                    self._conn.execute("PRAGMA wal_checkpoint(TRUNCATE);")
                except Exception:
                    pass
                finally:
                    self._conn.close()
                    self._conn = None

    # --- Game CRUD ---

    def add_game(
        self,
        name: str,
        exe_path: str,
        args: str = "",
        workdir: str = "",
        saves_path: str = "",
        cover: bytes | None = None,
        icon_cache_path: str = "",
    ) -> int:
        with self._lock:
            conn = self._get_connection()
            cursor = conn.cursor()
            now_iso = datetime.now().isoformat()

            try:
                cursor.execute(
                    """
                    INSERT INTO games (name, exe_path, args, workdir, saves_path, cover, icon_cache_path, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?);
                    """,
                    (name, exe_path, args, workdir, saves_path, cover, icon_cache_path, now_iso),
                )
                conn.commit()
                return cursor.lastrowid or 0
            except sqlite3.IntegrityError:
                # Duplicate exe_path — raise or handle as needed
                raise ValueError(f"Game with exe path '{exe_path}' already exists")

    def get_all_games(self) -> list[dict]:
        with self._lock:
            conn = self._get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM games ORDER BY name COLLATE NOCASE;")
            rows = cursor.fetchall()
            return [dict(row) for row in rows]

    def get_game_by_id(self, game_id: int) -> Optional[dict]:
        with self._lock:
            conn = self._get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM games WHERE id = ?;", (game_id,))
            row = cursor.fetchone()
            return dict(row) if row else None

    def get_game_by_exe_path(self, exe_path: str) -> Optional[dict]:
        with self._lock:
            conn = self._get_connection()
            cursor = conn.cursor()
            # Case-insensitive match on Windows paths
            cursor.execute(
                "SELECT * FROM games WHERE LOWER(exe_path) = LOWER(?);", (exe_path,)
            )
            row = cursor.fetchone()
            return dict(row) if row else None

    def update_game(self, game_id: int, **kwargs) -> bool:
        """Update fields in a game. Valid keys: name, exe_path, args, workdir, saves_path, cover, icon_cache_path."""
        allowed_fields = {
            "name",
            "exe_path",
            "args",
            "workdir",
            "saves_path",
            "cover",
            "icon_cache_path",
        }
        updates = {k: v for k, v in kwargs.items() if k in allowed_fields and v is not None}

        if not updates:
            return False

        set_clause = ", ".join([f"{k} = ?" for k in updates.keys()])
        values = list(updates.values()) + [game_id]

        with self._lock:
            conn = self._get_connection()
            cursor = conn.cursor()
            try:
                cursor.execute(
                    f"UPDATE games SET {set_clause} WHERE id = ?;",
                    tuple(values),
                )
                conn.commit()
                return cursor.rowcount > 0
            except sqlite3.IntegrityError:
                raise ValueError(f"Cannot update game {game_id}: duplicate exe_path")

    def delete_game(self, game_id: int) -> bool:
        with self._lock:
            conn = self._get_connection()
            
            # Verify connection is alive and db file exists
            if not conn:
                raise RuntimeError("Database connection is closed")
                
            cursor = conn.cursor()
            
            try:
                # Delete from games table (CASCADE will automatically clean up sessions)
                cursor.execute("DELETE FROM games WHERE id = ?;", (game_id,))
                conn.commit()  # Explicit commit to ensure data persists
                
                success = cursor.rowcount > 0
                
                if not success:
                    print(f"Database warning: no rows affected when deleting game ID {game_id}")
                    
            except Exception as e:
                print(f"Database error during delete_game({game_id}): {e}")
                raise
                
            return success

    # --- Session CRUD ---

    def create_session(self, game_id: int) -> int:
        with self._lock:
            conn = self._get_connection()
            cursor = conn.cursor()
            now_iso = datetime.now().isoformat()  # local time — not SQLite CURRENT_TIMESTAMP (UTC)
            cursor.execute(
                "INSERT INTO sessions (game_id, start_time, end_time) VALUES (?, ?, NULL);",
                (game_id, now_iso),
            )
            conn.commit()
            return cursor.lastrowid or 0

    def end_session(self, session_id: int, active_seconds: float) -> bool:
        with self._lock:
            conn = self._get_connection()
            cursor = conn.cursor()
            now_iso = datetime.now().isoformat()
            # Add delta instead of overwriting so periodically-flushed time is never reset to 0.
            cursor.execute(
                "UPDATE sessions SET end_time = ?, active_seconds = COALESCE(active_seconds, 0) + ? WHERE id = ?;",
                (now_iso, float(active_seconds), session_id),
            )
            conn.commit()
            conn.execute("PRAGMA wal_checkpoint(TRUNCATE);")
            return cursor.rowcount > 0

    def update_session_active_time(self, session_id: int, total_seconds: float) -> bool:
        with self._lock:
            conn = self._get_connection()
            cursor = conn.cursor()
            # Direct overwrite of the exact accumulated seconds — no increment, no drift.
            cursor.execute(
                "UPDATE sessions SET active_seconds = ? WHERE id = ?;",
                (float(total_seconds), session_id),
            )
            conn.commit()
            conn.execute("PRAGMA wal_checkpoint(TRUNCATE);")
            return cursor.rowcount > 0

    def get_active_session(self, game_id: int) -> Optional[dict]:
        with self._lock:
            conn = self._get_connection()
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM sessions WHERE game_id = ? AND end_time IS NULL;",
                (game_id,),
            )
            row = cursor.fetchone()
            return dict(row) if row else None

    def get_total_playtime_for_game(self, game_id: int) -> float:
        with self._lock:
            conn = self._get_connection()
            cursor = conn.cursor()
            # Sum over ALL sessions (ended and still active), never losing seconds.
            cursor.execute(
                "SELECT COALESCE(SUM(active_seconds), 0) FROM sessions WHERE game_id = ?;",
                (game_id,),
            )
            row = cursor.fetchone()
            return float(row[0]) if row else 0.0

    def close_stale_sessions(self) -> int:
        """Close orphaned sessions from previous runs (end_time IS NULL).

        Keeps their already-flushed active_seconds intact — only sets end_time,
        so accumulated time stays in the game statistics. Returns count closed.
        """
        with self._lock:
            conn = self._get_connection()
            cursor = conn.cursor()
            now_iso = datetime.now().isoformat()
            cursor.execute(
                "UPDATE sessions SET end_time = ? WHERE end_time IS NULL;",
                (now_iso,),
            )
            closed = cursor.rowcount
            conn.commit()
            return closed

    def get_last_session_end_time(self, game_id: int) -> Optional[str]:
        with self._lock:
            conn = self._get_connection()
            cursor = conn.cursor()
            cursor.execute(
                "SELECT MAX(end_time) FROM sessions WHERE game_id = ?;", (game_id,)
            )
            row = cursor.fetchone()
            return row[0] if row and row[0] else None

    # --- Favorites ---

    def toggle_favorite(self, game_id: int) -> bool:
        """Toggle is_favorite for a game. Returns the new favorite state."""
        with self._lock:
            conn = self._get_connection()
            cursor = conn.cursor()
            cursor.execute(
                "SELECT COALESCE(is_favorite, 0) FROM games WHERE id = ?;", (game_id,)
            )
            row = cursor.fetchone()
            if not row:
                return False
            new_state = 1 if row[0] == 0 else 0
            cursor.execute(
                "UPDATE games SET is_favorite = ? WHERE id = ?;", (new_state, game_id)
            )
            conn.commit()
            return bool(new_state)

    def get_recent_sessions(self, limit: int = 50) -> list[dict]:
        with self._lock:
            conn = self._get_connection()
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT s.*, g.name as game_name 
                FROM sessions s
                JOIN games g ON s.game_id = g.id
                ORDER BY s.start_time DESC
                LIMIT ?;
                """,
                (limit,),
            )
            rows = cursor.fetchall()
            return [dict(row) for row in rows]

    # --- Settings ---

    def get_setting(self, key: str, default: str | None = None) -> Optional[str]:
        with self._lock:
            conn = self._get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT value FROM settings WHERE key = ?;", (key,))
            row = cursor.fetchone()
            return row["value"] if row else default

    def set_setting(self, key: str, value: str) -> bool:
        with self._lock:
            conn = self._get_connection()
            cursor = conn.cursor()
            try:
                cursor.execute(
                    "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?);",
                    (key, value),
                )
                conn.commit()
                return True
            except Exception:
                return False

    def get_all_settings(self) -> dict[str, str]:
        with self._lock:
            conn = self._get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM settings;")
            rows = cursor.fetchall()
            return {row["key"]: row["value"] for row in rows}

    # --- Stats helpers ---

    def get_top_games_by_time(self, limit: int = 10) -> list[dict]:
        with self._lock:
            conn = self._get_connection()
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT g.id, g.name, COALESCE(SUM(s.active_seconds), 0) as total_time
                FROM games g
                LEFT JOIN sessions s ON g.id = s.game_id AND s.end_time IS NOT NULL
                GROUP BY g.id
                ORDER BY total_time DESC
                LIMIT ?;
                """,
                (limit,),
            )
            rows = cursor.fetchall()
            return [dict(row) for row in rows]

    def get_activity_by_weekday(self) -> dict[int, float]:
        """Returns {weekday(0=Mon): total_seconds}."""
        with self._lock:
            conn = self._get_connection()
            cursor = conn.cursor()
            # SQLite doesn't have direct weekday extraction — we'll do this in Python later
            cursor.execute(
                "SELECT start_time, active_seconds FROM sessions WHERE end_time IS NOT NULL;"
            )
            rows = cursor.fetchall()

        result: dict[int, float] = {i: 0.0 for i in range(7)}
        for row in rows:
            try:
                dt = datetime.fromisoformat(row["start_time"].replace("Z", "+00:00"))
                weekday = dt.weekday()  # Monday=0, Sunday=6
                result[weekday] += row["active_seconds"] or 0.0
            except Exception:
                continue

        return result

    def get_game_notes(self, game_id: int) -> str:
        """Get notes for a specific game."""
        with self._lock:
            conn = self._get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT notes FROM games WHERE id = ?;", (game_id,))
            row = cursor.fetchone()
            return row["notes"] if row and row["notes"] else ""

    def save_game_notes(self, game_id: int, notes: str) -> bool:
        """Save notes for a specific game."""
        with self._lock:
            conn = self._get_connection()
            cursor = conn.cursor()
            try:
                cursor.execute("UPDATE games SET notes = ? WHERE id = ?;", (notes, game_id))
                conn.commit()
                return cursor.rowcount > 0
            except sqlite3.Error:
                return False


def get_database() -> Database:
    """Get the global database instance."""
    if _db_instance is None:
        raise RuntimeError("Database not initialized. Call init_database() first.")
    return _db_instance


def init_database(db_path: str | Path) -> Database:
    """Initialize and return the global database instance."""
    global _db_instance
    _db_instance = Database(db_path)
    return _db_instance


def close_database() -> None:
    """Close the global database connection."""
    global _db_instance
    if _db_instance is not None:
        _db_instance.close()
        _db_instance = None