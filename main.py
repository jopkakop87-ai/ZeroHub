"""ZeroHub — Main entry point."""

import faulthandler
import os
import sys
import traceback


def _crash_log_path() -> str:
    """Return path to crash.log next to the exe (frozen) or in project dir (dev)."""
    if getattr(sys, "frozen", False):
        base = os.path.dirname(sys.executable)
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, "crash.log")


_crash_log_file = open(_crash_log_path(), "a", encoding="utf-8")

# Dump Python-level stack traces on hard crashes (segfaults etc.) into crash.log
faulthandler.enable(file=_crash_log_file, all_threads=True)


def _excepthook(exc_type, exc_value, exc_tb):
    """Write full traceback of any unhandled exception to crash.log before exit."""
    try:
        with open(_crash_log_path(), "a", encoding="utf-8") as f:
            f.write("=" * 60 + "\n")
            f.write("".join(traceback.format_exception(exc_type, exc_value, exc_tb)))
            f.flush()
    except Exception:
        pass
    sys.__excepthook__(exc_type, exc_value, exc_tb)


sys.excepthook = _excepthook

if sys.stdout is None:
    sys.stdout = open(os.devnull, "w", encoding="utf-8")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w", encoding="utf-8")

import logging
from pathlib import Path

from PySide6.QtCore import QCoreApplication, Qt, QTimer
from PySide6.QtGui import QIcon
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import QApplication


SINGLE_INSTANCE_NAME = "ZeroHubSingleInstance"


def _notify_existing_instance() -> bool:
    """Return True if another ZeroHub instance is already running."""
    socket = QLocalSocket()
    socket.connectToServer(SINGLE_INSTANCE_NAME)
    if not socket.waitForConnected(200):
        return False
    try:
        socket.write(b"SHOW")
        socket.waitForBytesWritten(200)
        socket.flush()
    except Exception:
        pass
    socket.disconnectFromServer()
    return True


def _setup_single_instance_server(window):
    """Start listening for 'bring window to front' requests from duplicate launches."""
    server = QLocalServer()
    QLocalServer.removeServer(SINGLE_INSTANCE_NAME)  # clean stale pipe from crashed run

    def on_connection():
        conn = server.nextPendingConnection()
        if not conn:
            return

        def handle_data():
            data = bytes(conn.readAll())
            conn.disconnectFromServer()
            if data == b"SHOW":
                window.showNormal()
                window.raise_()
                window.activateWindow()

        conn.readyRead.connect(handle_data)
        QTimer.singleShot(500, conn.disconnectFromServer)

    server.newConnection.connect(on_connection)
    server.listen(SINGLE_INSTANCE_NAME)
    return server


def resource_path(relative: str) -> Path:
    """Resolve a bundled asset path, works both in dev and PyInstaller (_MEIPASS)."""
    base = getattr(sys, "_MEIPASS", None)
    root = Path(base) if base else Path(__file__).resolve().parent
    return root / relative


def setup_logging() -> None:
    """Configure application-wide logging to file and console."""
    log_dir = Path("data") / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[
            logging.FileHandler(log_dir / "zerohub.log", encoding="utf-8"),
            logging.StreamHandler(),  # Also show in console during development
        ],
    )


def main() -> int:
    """Main application function."""
    setup_logging()

    logger = logging.getLogger(__name__)
    logger.info("Starting ZeroHub...")

    app = QApplication(sys.argv)
    app.setApplicationName("ZeroHub")
    app.setOrganizationName("LocalUser")  # Single user profile per plan spec

    if _notify_existing_instance():
        logger.info("Another instance is already running, exiting.")
        return 0

    icon_path = resource_path("assets/icon.ico")
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))

    # Initialize database (creates data/ folder if needed)
    from core.database import init_database, close_database

    db_path = Path("data") / "zerohub.db"
    db_path.parent.mkdir(parents=True, exist_ok=True)
    db = init_database(db_path)
    logger.info(f"Database initialized at {db_path}")

    # Initialize backup manager (use setting or default folder)
    from core.backup import get_backup_manager, init_backup_manager

    backups_dir_setting = db.get_setting("backups_dir", "")
    if not backups_dir_setting:
        backups_dir = Path("data") / "backups"
    else:
        backups_dir = Path(backups_dir_setting)
    backup_manager = init_backup_manager(backups_dir)
    logger.info(f"Backup directory: {backups_dir}")

    # Start process tracker in background thread
    from core.tracker import get_tracker, init_tracker

    afk_threshold_min_str = db.get_setting("afk_threshold_min", "5")
    try:
        afk_threshold_min = float(afk_threshold_min_str)
    except ValueError:
        logger.warning(f"Invalid afk_threshold_min value '{afk_threshold_min_str}', using default 5 minutes")
        afk_threshold_min = 5.0

    tracker = init_tracker()
    tracker.start(afk_threshold_min=afk_threshold_min)
    logger.info("Process tracker started")

    # Create main window
    from ui.main_window import MainWindow

    window = MainWindow()

    server = _setup_single_instance_server(window)
    logger.info("Single-instance listener started")

    window.show()

    # Handle clean shut     down on application exit
    def cleanup():
        logger.info("Shutting down...")
        # Stop the tracker FIRST so it can flush pending_seconds and close open
        # sessions before the database connection is torn down.
        try:
            tracker.stop()
            logger.info("Tracker stopped.")
        except Exception as e:
            logger.error(f"Error stopping tracker: {e}")

        try:
            db.close_database()
            logger.info("Database connection closed.")
        except Exception as e:
            logger.error(f"Error closing database: {e}")

    QCoreApplication.instance().aboutToQuit.connect(cleanup)  # type: ignore[attr-defined]

    exit_code = app.exec()
    logger.info(f"Application exited with code {exit_code}")
    return exit_code


if __name__ == "__main__":
    sys.exit(main())