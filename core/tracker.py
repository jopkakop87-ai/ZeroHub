"""Process tracker with AFK detection using ctypes (GetLastInputInfo)."""

import ctypes
import logging
import threading
import time
from pathlib import Path
from typing import Optional

import psutil
from PySide6.QtCore import QObject, Signal


class LastInputInfo(ctypes.Structure):
    """Win32 LASTINPUTINFO structure for GetLastInputInfo."""
    _fields_ = [
        ("cbSize", ctypes.c_uint),
        ("dwTime", ctypes.c_ulong),  # milliseconds since system start
    ]


class ProcessTracker(QObject):
    """Background thread that tracks game processes and calculates active time.

    Emits Qt signals when sessions change so UI can update without polling DB.
    """

    session_started = Signal(int)       # game_id
    session_updated = Signal(int, float)  # game_id, total_active_seconds_so_far
    session_ended = Signal(int, float)   # game_id, final_total_seconds

    def __init__(self):
        super().__init__()
        self._thread: Optional[threading.Thread] = None
        self._running = False
        self._last_input_time_ms: int = 0
        self._afk_threshold_sec: float = 5.0 * 60.0  # default 5 minutes

        # Current tracking state per game_id -> {"pid": int, "session_id": int, "session_seconds": float}
        self._active_sessions: dict[int, dict] = {}

        # Game Boost: remember previous power scheme GUID to restore after sessions end
        try:
            from core.database import get_database
            self.game_boost_enabled = get_database().get_setting("game_boost", "1") == "1"
        except Exception:
            self.game_boost_enabled = False
        self._previous_power_plan_guid: Optional[str] = None

        self.logger = logging.getLogger(__name__)

    def _init_windows_api(self) -> None:
        """Initialize Win32 API bindings via ctypes."""
        try:
            user32 = ctypes.windll.user32  # type: ignore[attr-defined]
            self._get_last_input_info_func = user32.GetLastInputInfo
            self._kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
        except Exception as e:
            self.logger.error(f"Failed to load Win32 API (AFK detection disabled): {e}")
            raise

    def _get_system_uptime_ms(self) -> int:
        """Get system uptime in milliseconds."""
        try:
            # kernel32.GetTickCount64 returns ULONGLONG as ctypes.c_ulonglong on 64-bit Python
            return self._kernel32.GetTickCount64()  # type: ignore[attr-defined]
        except AttributeError:
            # Fallback for older Windows or different API
            tick = self._kernel32.GetTickCount()  # type: ignore[attr-defined]
            return int(tick) & 0xFFFFFFFF

    def _is_afk(self) -> bool:
        """Check if user is AFK based on last input time."""
        if not hasattr(self, "_get_last_input_info_func"):
            return False  # If API failed, don't count as AFK

        try:
            lpi = LastInputInfo()
            lpi.cbSize = ctypes.sizeof(LastInputInfo)
            success = self._get_last_input_info_func(ctypes.byref(lpi))

            if not success:
                return False  # Assume not AFK if API call fails

            now_ms = self._get_system_uptime_ms()
            idle_ms = now_ms - lpi.dwTime

            return (idle_ms / 1000.0) > self._afk_threshold_sec

        except Exception as e:
            self.logger.debug(f"AFK check error (assuming not AFK): {e}")
            return False

    def _match_process_to_game(self, proc: psutil.Process) -> Optional[dict]:
        """Match a running process to a game from DB. Returns game dict or None."""
        try:
            exe_path = str(proc.exe()) if proc.is_running() else ""
            cmdline_list = proc.cmdline()

            # We'll import here to avoid circular dependency
            from core.database import get_database

            db = get_database()
            games = db.get_all_games()

            for game in games:
                expected_exe = Path(game["exe_path"]).name.lower()
                actual_name = proc.name().lower() if hasattr(proc, "name") else ""

                # Match by executable name (case-insensitive)
                if actual_name == expected_exe:
                    return game

                # For .bat/.ps1 scripts, cmdline contains script path not exe
                # Check if any command line arg matches the script filename
                for arg in cmdline_list:
                    if Path(arg).name.lower() == expected_exe:
                        return game

            return None

        except (psutil.NoSuchProcess, psutil.AccessDenied):
            return None
        except Exception as e:
            self.logger.debug(f"Error matching process {proc.pid}: {e}")
            return None

    def _track_game_session(self, game_id: int, pid: int) -> None:
        """Start or continue tracking a session for this game."""
        from core.database import get_database

        db = get_database()

        # Check if we already have an active session for this game
        existing = self._active_sessions.get(game_id)
        if existing and existing["pid"] == pid:
            return  # Already tracking

        # Close any previous orphaned session (shouldn't happen normally)
        if existing:
            self.logger.warning(f"Closing stale session for game {game_id}, PID changed")
            old_session = db.get_active_session(game_id)
            if old_session and old_session["id"] != existing.get("session_id"):
                db.update_session_active_time(old_session["id"], existing.get("session_seconds", 0.0))
                db.end_session(old_session["id"], 0.0)

        # Create new session with explicit local start time and end_time = NULL.
        session_id = db.create_session(game_id)

        self._active_sessions[game_id] = {
            "pid": pid,
            "session_id": session_id,
            "session_seconds": 0.0,
        }

        # Game Boost: high priority + High Performance power plan on first game launch
        try:
            from core.database import get_database
            if self._previous_power_plan_guid is None and \
                    get_database().get_setting("game_boost", "1") == "1":
                from core.system_monitor import apply_game_boost
                self._previous_power_plan_guid = apply_game_boost(pid)
        except Exception as e:
            self.logger.debug(f"Game boost failed to apply: {e}")

        self.session_started.emit(game_id)
        self.logger.info(f"Started tracking game {game_id} (PID: {pid})")

    def _update_session_active_time(self, game_id: int, elapsed: float) -> None:
        """Accumulate real elapsed time for the current session if user is NOT AFK.

        Writes the exact accumulated seconds to the DB on every call and emits
        only what is actually stored in SQLite — UI and DB never diverge.
        """
        from core.database import get_database

        db = get_database()
        session_info = self._active_sessions.get(game_id)

        if not session_info or elapsed <= 0:
            return

        # Only count if user is actively using input
        if self._is_afk():
            return  # Don't increment during AFK

        session_info["session_seconds"] += float(elapsed)
        db.update_session_active_time(session_info["session_id"], int(session_info["session_seconds"]))

        total = db.get_total_playtime_for_game(game_id)
        self.session_updated.emit(game_id, total)

    def _end_session(self, game_id: int) -> None:
        """End the current session and record final time."""
        from core.database import get_database

        db = get_database()
        session_info = self._active_sessions.get(game_id)

        if not session_info:
            return

        # Persist the exact accumulated seconds, then close the session.
        db.update_session_active_time(session_info["session_id"], int(session_info["session_seconds"]))
        current_total = db.get_total_playtime_for_game(game_id)
        db.end_session(session_info["session_id"], 0.0)

        del self._active_sessions[game_id]

        # Game Boost: restore the original power plan when no games are running anymore
        if not self._active_sessions and self._previous_power_plan_guid is not None:
            try:
                from core.system_monitor import restore_power_plan
                restore_power_plan(self._previous_power_plan_guid)
            except Exception as e:
                self.logger.debug(f"Game boost power plan restore failed: {e}")
            finally:
                self._previous_power_plan_guid = None

        self.session_ended.emit(game_id, current_total)
        self.logger.info(f"Ended session for game {game_id}, total: {current_total:.1f}s")

    def _recover_stale_sessions(self) -> None:
        """Close sessions left open by a previous run so their time counts in stats."""
        try:
            from core.database import get_database

            db = get_database()
            closed = db.close_stale_sessions()
            if closed > 0:
                self.logger.info(f"Recovered {closed} stale session(s) from previous runs")
        except Exception as e:
            self.logger.error(f"Failed to recover stale sessions: {e}")

    def _monitor_loop(self) -> None:
        """Main monitoring loop — runs in background thread."""
        self._init_windows_api()

        last_check_time = time.monotonic()

        while self._running:
            try:
                current_time = time.monotonic()
                elapsed_seconds = current_time - last_check_time
                last_check_time = current_time
                
                # Get all running processes
                procs = list(psutil.process_iter(["pid", "name"]))

                matched_games: dict[int, int] = {}  # game_id -> pid

                for proc in procs:
                    try:
                        game = self._match_process_to_game(proc)
                        if game:
                            matched_games[game["id"]] = proc.pid
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        continue
                    except Exception as e:
                        self.logger.debug(f"Error checking process {proc.pid}: {e}")

                # Clean up stale sessions for deleted games before processing new ones
                from core.database import get_database
                db = get_database()
                
                current_game_ids = {g["id"] for g in db.get_all_games()} if hasattr(db, "get_all_games") else set()
                game_id_to_pid_map = {g["id"]: g.get("exe_path", "") for g in db.get_all_games()} if hasattr(db, "get_all_games") else {}
                
                # Remove any active sessions whose games no longer exist in DB
                stale_game_ids = [gid for gid in self._active_sessions.keys() 
                                  if gid not in current_game_ids]
                for stale_gid in stale_game_ids:
                    self.logger.info(f"Game {stale_gid} deleted while tracked — closing session")
                    del self._active_sessions[stale_gid]

                # Handle new/changed sessions
                for game_id, pid in matched_games.items():
                    if game_id not in self._active_sessions or \
                       self._active_sessions[game_id]["pid"] != pid:
                        self._track_game_session(game_id, pid)

                # Update active time for all tracked games (only if not AFK)
                if len(matched_games) > 0:
                    # Cap elapsed at 10s to protect against clock jumps / long stalls.
                    clamped = min(elapsed_seconds, 10.0)
                    for game_id in matched_games.keys():
                        self._update_session_active_time(game_id, clamped)

                # Handle ended processes (game closed)
                for game_id in list(self._active_sessions.keys()):
                    if game_id not in matched_games:
                        self._end_session(game_id)

            except Exception as e:
                self.logger.error(f"Error in monitor loop: {e}", exc_info=True)
                time.sleep(5.0)  # Back off on error
                continue

            time.sleep(2.0)  # Check every ~2 seconds

    def start(self, afk_threshold_min: float = 5.0) -> None:
        """Start the background tracker thread."""
        if self._running:
            return

        self._afk_threshold_sec = afk_threshold_min * 60.0
        self._running = True

        # Close sessions left open by a previous run so their time is preserved.
        self._recover_stale_sessions()

        # Use a simple threading.Thread instead of QThread to avoid lifecycle issues
        import threading
        self._thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        """Stop the background tracker thread and persist all session time."""
        if not self._running:
            return

        self._running = False

        # Wait for monitor loop to finish (it checks _running every ~2s)
        timeout = 3.0  # seconds
        start_time = time.monotonic()
        while self._thread.is_alive() and (time.monotonic() - start_time < timeout):
            time.sleep(0.1)

        if self._thread.is_alive():
            self.logger.warning("Tracker thread did not stop gracefully within timeout")

        # Flush pending seconds and close any still-open sessions so no time is lost.
        for game_id in list(self._active_sessions.keys()):
            try:
                self._end_session(game_id)
            except Exception as e:
                self.logger.error(f"Error closing session on stop (game {game_id}): {e}")

        # Recover any other sessions left open (safety net).
        try:
            from core.database import get_database
            get_database().close_stale_sessions()
        except Exception as e:
            self.logger.error(f"Final stale-session recovery failed: {e}")


# Singleton instance
_tracker_instance: Optional[ProcessTracker] = None


def init_tracker() -> ProcessTracker:
    global _tracker_instance
    if _tracker_instance is None:
        _tracker_instance = ProcessTracker()
    return _tracker_instance


def get_tracker() -> ProcessTracker:
    if _tracker_instance is None:
        raise RuntimeError("Tracker not initialized. Call init_tracker() first.")
    return _tracker_instance