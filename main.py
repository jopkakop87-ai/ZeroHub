"""ZeroHub — Main entry point."""

import logging
import sys
from pathlib import Path

from PySide6.QtCore import QCoreApplication, Qt, QTimer
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication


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
    window.show()

    # Handle clean shutdown on application exit
    def cleanup():
        logger.info("Shutting down...")
        try:
            db.close_database()
            logger.info("Database connection closed.")
        except Exception as e:
            logger.error(f"Error closing database: {e}")

        try:
            tracker.stop()
            logger.info("Tracker stopped.")
        except Exception as e:
            logger.error(f"Error stopping tracker: {e}")

    QCoreApplication.instance().aboutToQuit.connect(cleanup)  # type: ignore[attr-defined]

    exit_code = app.exec()
    logger.info(f"Application exited with code {exit_code}")
    return exit_code


if __name__ == "__main__":
    sys.exit(main())