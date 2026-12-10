"""Main application window — grid of game cards with tabs for stats and settings."""

import logging
import sys
from pathlib import Path
from typing import Optional

from PySide6.QtCore import Qt, Signal, Slot, QMimeData, QByteArray, QCoreApplication, QTimer, QUrl
from PySide6.QtGui import QAction, QIcon, QFontMetrics, QPixmap, QFont
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QFileDialog, QFrame, QGridLayout, QHBoxLayout, QLabel, QMainWindow, QApplication,
    QPushButton, QVBoxLayout, QWidget, QScrollArea, QDialog, QLineEdit, QComboBox, 
    QButtonGroup, QMessageBox, QSystemTrayIcon, QMenu, QStyle, QSpinBox, QDoubleSpinBox,
    QCheckBox, QGroupBox, QFormLayout, QTableWidget, QTableWidgetItem, QHeaderView,
    QTabWidget, QProgressBar
)


def resource_path(relative: str) -> Path:
    """Resolve a bundled asset path, works both in dev and PyInstaller (_MEIPASS)."""
    base = getattr(sys, "_MEIPASS", None)
    root = Path(base) if base else Path(__file__).resolve().parent.parent
    return root / relative


# Translation dictionary
TRANSLATIONS = {
    "ru": {
        "stats_button": "📊 Статистика",
        "settings_button": "⚙️ Настройки",
        "add_game_button": "➕ Добавить игру",
        "scan_games_button": "🔍 Поиск игр",
        "stats_dialog_title": "Статистика игр",
        "settings_dialog_title": "Настройки",
        "games_tab": "Игры",
        "summary_tab": "Сводка",
        "game_name": "Игра",
        "total_time": "Общее время",
        "last_played": "Последний запуск",
        "sessions_count": "Сессий",
        "total_time_label": "Общее время в играх",
        "most_played_label": "Самая играемая",
        "close_button": "Закрыть",
        "language_group": "Язык / Language",
        "language_label": "Язык интерфейса:",
        "afk_group": "AFK Detection",
        "afk_threshold": "Порог AFK:",
        "backup_group": "Резервные копии",
        "backup_count": "Хранить копий:",
        "auto_backup": "Автоматически создавать бэкап перед запуском",
        "tracking_group": "Отслеживание",
        "track_processes": "Отслеживать запущенные процессы",
        "discord_rpc_label": "Discord Rich Presence",
        "game_boost_label": "⚡ Игровой режим (Высокий приоритет)",
        "save_button": "Сохранить",
        "cancel_button": "Отмена",
        "never_played": "Никогда",
        "hours_minutes": "{hours}ч {minutes}м",
        "search_placeholder": "Поиск по названию...",
        "sort_recent": "По последнему запуску",
        "sort_playtime": "По времени в игре",
        "sort_name": "По названию",
        "window_title": "ZeroHub — Game Hub",
        "no_games_placeholder": "Нет добавленных игр.\nНажмите '+ Добавить игру' чтобы начать.",
        "minutes": "мин",
        "hours": "ч",
        "last_played_prefix": "Последний запуск: ",
        "missing_prefix": "Отсутствует: ",
        "exe_missing": "Исполняемый файл: ",
        "saves_missing": "Сохранения: ",
        "play_button": "▶ Играть",
        "no_access": "❌ Нет доступа",
        "delete_title": "Удалить игру?",
        "delete_confirm": "Вы уверены, что хотите удалить '{name}'?\nЭто действие нельзя отменить.",
        "delete_error_title": "Ошибка удаления",
        "delete_error": "Не удалось удалить '{name}'. Попробуйте снова.",
        "critical_error_title": "Критическая ошибка",
        "critical_error": "Произошла ошибка при удалении игры:\n{error}\n\nПопробуйте перезапустить ZeroHub.",
        "edit_action": "✏️ Редактировать",
        "delete_action": "🗑 Удалить",
        "mod_profiles_action": "🧩 Профили модов",
        "notes_action": "📸 Скриншоты и заметки",
        "minutes_suffix": " минут",
        "favorites_filter": "★ Избранное",
        "favorite_tooltip_add": "Добавить в избранное",
        "favorite_tooltip_remove": "Убрать из избранного",
        "theme_group": "Оформление",
        "theme_label": "Тема оформления:",
        "update_badge": "⬆ Обновление v{ver}",
        "update_tooltip": "Доступна новая версия ZeroHub — нажмите, чтобы открыть страницу релизов",
    },
    "en": {
        "stats_button": "📊 Statistics",
        "settings_button": "⚙️ Settings",
        "add_game_button": "➕ Add Game",
        "scan_games_button": "🔍 Scan Games",
        "stats_dialog_title": "Game Statistics",
        "settings_dialog_title": "Settings",
        "games_tab": "Games",
        "summary_tab": "Summary",
        "game_name": "Game",
        "total_time": "Total Time",
        "last_played": "Last Played",
        "sessions_count": "Sessions",
        "total_time_label": "Total time in games",
        "most_played_label": "Most played",
        "close_button": "Close",
        "language_group": "Язык / Language",
        "language_label": "Interface language:",
        "afk_group": "AFK Detection",
        "afk_threshold": "AFK threshold:",
        "backup_group": "Backups",
        "backup_count": "Keep copies:",
        "auto_backup": "Automatically create backup before launch",
        "tracking_group": "Tracking",
        "track_processes": "Track running processes",
        "discord_rpc_label": "Discord Rich Presence",
        "game_boost_label": "⚡ Game Boost (High Priority & Power Plan)",
        "save_button": "Save",
        "cancel_button": "Cancel",
        "never_played": "Never",
        "hours_minutes": "{hours}h {minutes}m",
        "search_placeholder": "Search by name...",
        "sort_recent": "By last played",
        "sort_playtime": "By playtime",
        "sort_name": "By name",
        "window_title": "ZeroHub — Game Hub",
        "no_games_placeholder": "No games added yet.\nClick '+ Add Game' to get started.",
        "minutes": "min",
        "hours": "h",
        "last_played_prefix": "Last played: ",
        "missing_prefix": "Missing: ",
        "exe_missing": "Executable: ",
        "saves_missing": "Saves: ",
        "play_button": "▶ Play",
        "no_access": "❌ No access",
        "delete_title": "Delete game?",
        "delete_confirm": "Are you sure you want to delete '{name}'?\nThis action cannot be undone.",
        "delete_error_title": "Delete error",
        "delete_error": "Failed to delete '{name}'. Please try again.",
        "critical_error_title": "Critical error",
        "critical_error": "An error occurred while deleting the game:\n{error}\n\nTry restarting ZeroHub.",
        "edit_action": "✏️ Edit",
        "delete_action": "🗑 Delete",
        "mod_profiles_action": "🧩 Mod Profiles",
        "notes_action": "📸 Screenshots & Notes",
        "minutes_suffix": " minutes",
        "favorites_filter": "★ Favorites",
        "favorite_tooltip_add": "Add to favorites",
        "favorite_tooltip_remove": "Remove from favorites",
        "theme_group": "Appearance",
        "theme_label": "Theme:",
        "update_badge": "⬆ Update v{ver}",
        "update_tooltip": "A new ZeroHub version is available — click to open the releases page",
    }
}


class GameGridWidget(QWidget):
    """Custom widget for displaying games in a responsive grid layout with drag & drop support."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        
        self.games_data: list[dict] = []  # Store game data to rebuild on resize/search change
        
        self.grid_layout = QGridLayout(self)
        self.grid_layout.setSpacing(16)  # Space between cards per spec (16px margins)
        
        # Set alignment to top-left corner as required by spec
        self.grid_layout.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)

    def update_grid_columns(self, viewport_width: int) -> None:
        """Calculate and apply dynamic number of columns based on available width."""
        from ui.game_card import GameCard
        
        # Per spec formula: max(1, width // 236) where 236 = card_width (220) + spacing (16)
        num_columns = max(1, viewport_width // 236)
        
        # Cap at reasonable maximum (e.g., 5 columns for very wide screens)
        max_allowed_cols = min(num_columns, 5)

        # Clear existing widgets from grid before repositioning
        while self.grid_layout.count():
            item = self.grid_layout.takeAt(0)
            if widget := item.widget():
                pass  # We'll rebuild below using games_data

    def set_games(self, games: list[dict], current_search_term: str = "") -> None:
        """Populate grid with filtered/sorted game cards."""
        from ui.game_card import GameCard
        
        self.games_data = games.copy()  # Store for future resizes/search updates
        
        # Clear all existing items first
        while self.grid_layout.count():
            item = self.grid_layout.takeAt(0)
            if widget := item.widget():
                self.grid_layout.removeWidget(widget)
                widget.deleteLater()

        if not games:
            return  # Empty state handled separately in main window

    def resizeEvent(self, event):
        """Recalculate grid columns when viewport resized."""
        super().resizeEvent(event)
        
        viewport_width = self.width() - 32  # minus margins around content area
        
        if hasattr(self.parent(), 'update_grid_layout'):
            self.parent().update_grid_layout(viewport_width)


class MainWindow(QMainWindow):
    """Main ZeroHub window with game grid and navigation tabs."""

    # Signals to coordinate between UI components
    games_refresh_requested = Signal()

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)

        self.logger = logging.getLogger(__name__)
        self._game_cards: dict[int, "GameCard"] = {}  # game_id -> widget

        from core.database import get_database
        from core.mod_manager import ModManager
        self.db = get_database()
        self.mod_manager = ModManager(self.db, "data")
        
        # Language support — load from DB on startup
        try:
            from core.database import get_database
            db = get_database()
            self.current_language = db.get_setting("language", "en")
            self.afk_threshold_min = float(db.get_setting("afk_threshold", "5"))
            self.current_theme = db.get_setting("theme", "midnight")
        except Exception as e:
            self.logger.warning(f"Could not load settings from DB, using defaults: {e}")
            self.current_language = "en"  # Default to English
            self.afk_threshold_min = 5.0
            self.current_theme = "midnight"
        
        # Drag & drop tracking state
        self.is_dragging_over = False

        self.setWindowTitle(TRANSLATIONS[self.current_language].get("window_title", "ZeroHub — Game Hub"))
        self.setMinimumSize(900, 600)

        try:
            self.setWindowIcon(QIcon(str(resource_path("assets/icon.ico"))))
        except Exception as e:
            self.logger.warning(f"Could not set window icon: {e}")

        # Apply theme stylesheet (live-switchable via themes.get_stylesheet)
        from ui.themes import get_stylesheet
        self.setStyleSheet(get_stylesheet(self.current_theme))

        self._setup_ui()

        # Tracker handle for live AFK threshold updates (may not be initialized in tests)
        try:
            from core.tracker import get_tracker
            self.tracker = get_tracker()
        except RuntimeError:
            self.tracker = None

        # Discord Rich Presence manager (enabled by default via "discord_rpc" setting)
        from core.discord_rpc import DiscordRPCManager
        try:
            discord_client_id = self.db.get_setting("discord_client_id", "")
        except Exception:
            discord_client_id = ""
        self.discord_enabled = self.db.get_setting("discord_rpc", "1") == "1"
        self.discord_rpc = DiscordRPCManager(client_id=discord_client_id or None)

        self.setup_system_tray()
        self._connect_signals()

        # Live hardware monitor (GPU / CPU / RAM) — plaque in bottom bar
        from core.system_monitor import SystemMonitor
        self.system_monitor = SystemMonitor(self)
        self.system_monitor.stats_updated.connect(self._on_stats_updated)
        self.system_monitor.start()

        # Module 2: HUD overlay + global Alt+H hotkey
        from ui.overlay_window import GameOverlayWindow
        from core.hotkey_listener import HotkeyListener
        self.overlay = GameOverlayWindow()
        self.hotkey_listener = HotkeyListener(self)
        self.hotkey_listener.hotkey_triggered.connect(self.overlay.toggle_overlay)
        self.system_monitor.stats_updated.connect(self.overlay.update_stats)
        if not self.hotkey_listener.start():
            self.logger.warning("Global hotkey (Alt+H) unavailable")

        # Load games from database on startup
        self.refresh_games_list()

        # Module 4: background GitHub update check — shows badge in bottom bar if newer release exists
        self._start_update_check()

    def _start_update_check(self) -> None:
        """Start a silent background UpdateChecker; show clickable badge when an update exists."""
        try:
            from core.update_checker import UpdateChecker
            self.update_checker = UpdateChecker(parent=self)
            self.update_checker.update_available.connect(self._on_update_available)
            self.update_checker.start()
        except Exception as e:
            self.logger.warning(f"Update checker failed to start: {e}")

    def apply_theme(self, theme_key: str) -> None:
        """Switch the app color theme live and remember it for later retranslation."""
        from ui.themes import get_stylesheet
        self.current_theme = theme_key
        self.setStyleSheet(get_stylesheet(theme_key))

    def _on_update_available(self, latest_version: str, release_url: str) -> None:
        """Show a clickable update badge in the bottom bar opening the releases page."""
        t = TRANSLATIONS[self.current_language]
        self.update_badge_button = QPushButton(
            t.get("update_badge", "⬆ Update v{ver}").format(ver=latest_version)
        )
        self.update_badge_button.setToolTip(t.get("update_tooltip", ""))
        self.update_badge_button.setStyleSheet("""
            QPushButton {
                background-color: #f59e0b; color: #1a1a1a; font-weight: bold;
                border: none; padding: 8px 16px; border-radius: 4px;
            }
            QPushButton:hover { background-color: #d97706; }
        """)
        self.update_badge_button.clicked.connect(
            lambda: QDesktopServices.openUrl(QUrl(release_url))
        )
        self.tab_bar_layout.insertWidget(1, self.update_badge_button)

    def _setup_ui(self) -> None:
        """Initialize the main layout."""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(20, 20, 20, 16)
        main_layout.setSpacing(12)

        # Header bar: title + search field + sort dropdown + add button
        header = QHBoxLayout()
        
        self.title_label = QLabel("🎮 ZeroHub")
        self.title_label.setStyleSheet("font-size: 24px; font-weight: bold; color: white; margin-bottom: 8px;")
        header.addWidget(self.title_label)
        
        # Live search field per spec requirement (in top panel next to logo)
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(TRANSLATIONS[self.current_language].get("search_placeholder", "Поиск по названию..."))
        self.search_input.setMinimumWidth(200)
        self.search_input.setMaximumHeight(36)
        self.search_input.setStyleSheet("""
            QLineEdit {
                background-color: #2a2b35;
                color: white;
                border: 1px solid #4a5178;
                padding: 6px 10px;
                border-radius: 4px;
                font-size: 13px;
            }
            QLineEdit:focus {
                border-color: #7aa2f7;
            }
        """)
        
        self.sort_combo = QComboBox()
        self.sort_combo.addItems([
            TRANSLATIONS[self.current_language].get("sort_recent", "По последнему запуску"),
            TRANSLATIONS[self.current_language].get("sort_playtime", "По времени в игре"),
            TRANSLATIONS[self.current_language].get("sort_name", "По названию")
        ])
        self.sort_combo.setCurrentIndex(0)
        self.sort_combo.setMaximumHeight(36)
        self.sort_combo.setMinimumWidth(180)
        self.sort_combo.currentIndexChanged.connect(lambda _: self.refresh_games_list())
        
        header.addWidget(self.search_input, 1)  # stretch to take available space
        header.addSpacing(12)

        self.favorites_checkbox = QCheckBox(TRANSLATIONS[self.current_language].get("favorites_filter", "★ Избранное"))
        self.favorites_checkbox.setMaximumHeight(36)
        self.favorites_checkbox.setStyleSheet("""
            QCheckBox { color: #FFD700; font-size: 14px; }
            QCheckBox:hover { color: #ffea70; }
        """)
        self.favorites_checkbox.toggled.connect(lambda _: self.refresh_games_list())
        header.addWidget(self.favorites_checkbox)

        header.addSpacing(6)
        header.addWidget(self.sort_combo)

        self.scan_games_button = QPushButton(TRANSLATIONS[self.current_language].get("scan_games_button", "🔍 Scan Games"))
        self.scan_games_button.clicked.connect(lambda: self._on_scan_games_clicked())
        header.addWidget(self.scan_games_button)

        self.add_game_button = QPushButton(TRANSLATIONS[self.current_language].get("add_game_button", "➕ Добавить игру"))
        self.add_game_button.clicked.connect(lambda: self._on_add_game_clicked())
        header.addWidget(self.add_game_button)

        main_layout.addLayout(header)

        # Content area with scrollable game grid — FIXED SIZE CARDS, TOP-LEFT ALIGNMENT per spec
        content_container = QWidget(objectName="contentContainer")
        
        # Use custom GameGridWidget instead of direct QGridLayout for better control over dynamic resizing
        self.content_grid = QGridLayout(content_container)
        self.content_grid.setSpacing(16)
        self.content_grid.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)

        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)  # Critical per spec — enables proper scrolling behavior
        self.scroll_area.setFrameShape(QFrame.NoFrame)
        self.scroll_area.setViewportMargins(0, 0, 12, 0)  # Right margin for scrollbar
        self.scroll_area.setWidget(content_container)

        main_layout.addWidget(self.scroll_area, 1)  # Stretch factor to fill available space

        # Tab bar at bottom (for future: Stats / Settings tabs)
        tab_bar = QHBoxLayout()
        self.tab_bar_layout = tab_bar  # kept for update-badge insertion

        # Hardware sensors plaque (GPU / CPU / RAM), updated by SystemMonitor
        self.sensors_label = QLabel("")
        self.sensors_label.setStyleSheet("""
            QLabel {
                background-color: rgba(42, 43, 53, 180);
                color: #c0caf5;
                padding: 6px 14px;
                border-radius: 6px;
                font-size: 13px;
            }
        """)

        tab_bar.addWidget(self.sensors_label)
        tab_bar.addStretch()
        self.stats_button = QPushButton(TRANSLATIONS[self.current_language]["stats_button"])
        self.settings_button = QPushButton(TRANSLATIONS[self.current_language]["settings_button"])
        
        self.stats_button.clicked.connect(self._on_stats_clicked)
        self.settings_button.clicked.connect(self._on_settings_clicked)
        
        tab_bar.addWidget(self.stats_button)
        tab_bar.addWidget(self.settings_button)

        main_layout.addLayout(tab_bar)

    def setup_system_tray(self) -> None:
        """Initialize system tray icon with menu for Windows (minimize to tray on close)."""
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return  # Skip if no tray support (Linux headless, etc.)

        self.tray_icon = QSystemTrayIcon(self)
        
        # Create icon from app logo or default Qt icon
        try:
            pixmap = QPixmap(str(resource_path("assets/icon.png")))  # Brand asset, _MEIPASS-aware
            if pixmap.isNull():
                pixmap = QPixmap(str(resource_path("data/icons/logo.png")))  # Legacy custom logo path
            if not pixmap.isNull():
                self.tray_icon.setIcon(QIcon(pixmap))
            else:
                self.tray_icon.setIcon(self.style().standardIcon(QStyle.SP_ComputerIcon))
        except Exception as e:
            print(f"Could not load tray icon: {e}")

        # Context menu for system tray
        from PySide6.QtWidgets import QMenu
        from PySide6.QtGui import QAction

        
        context_menu = QMenu()
        
        t = TRANSLATIONS[self.current_language]
        open_action = QAction(t.get("tray_open", "🖥️ Open ZeroHub"))
        open_action.triggered.connect(lambda: self.show())
        context_menu.addAction(open_action)
        
        status_label_widget = QLabel(f"Запущено игр: {len(self._game_cards)}")
        # Add a non-interactive widget to show game count in context menu (optional)
        exit_action = QAction(t.get("tray_exit", "🚪 Exit"))

        def _quit_app():
            # Persist playtime before quitting: flush + close the active session.
            if getattr(self, "tracker", None):
                try:
                    self.tracker.stop()
                except Exception as e:
                    print(f"Error stopping tracker on exit: {e}")
            QApplication.quit()

        exit_action.triggered.connect(_quit_app)
        context_menu.addAction(exit_action)

        self._tray_open_action = open_action
        self._tray_exit_action = exit_action

        self.tray_icon.setContextMenu(context_menu)
        
        # Handle double-click on tray icon to restore window
        self.tray_icon.activated.connect(
            lambda reason: (self.show(), self.raise_()) 
            if reason == QSystemTrayIcon.Trigger else None
        )

        self.tray_icon.show()  # Show system tray entry immediately after creation

    def closeEvent(self, event) -> None:
        """Override window closing to minimize to tray instead of quitting."""
        from PySide6.QtWidgets import QApplication
        
        # Close Discord RPC connection when the app closes (safe if never connected)
        if hasattr(self, "discord_rpc"):
            self.discord_rpc.close()

        if self.minimumSize().height() > 0 and hasattr(self, 'tray_icon'):
            # Minimize to system tray instead of exit (per spec requirement)
            event.ignore()
            self.hide()

    def resizeEvent(self, event):
        """Recalculate grid columns when window resized."""
        super().resizeEvent(event)
        
        # Only refresh if we have games loaded (avoid placeholder flicker)
        if len(self._game_cards) > 0:
            self.refresh_games_list()

    def _connect_signals(self) -> None:
        """Connect internal signals and tracker events."""
        from core.tracker import get_tracker

        tracker = get_tracker()

        @Slot(int)
        def on_session_started(game_id: int):
            self.refresh_games_list()
            if self.discord_enabled and hasattr(self, "discord_rpc"):
                game = self.db.get_game_by_id(game_id)
                if game:
                    self.discord_rpc.update_presence(game["name"])
            if getattr(self, "overlay", None):
                game = self.db.get_game_by_id(game_id)
                name = game["name"] if game else ""
                QTimer.singleShot(0, lambda: self.overlay.set_active_game(game_id, name))

        @Slot(int, float)
        def on_session_updated(game_id: int, total_seconds: float):
            card = self._game_cards.get(game_id)
            if card:
                last_played_iso = None
                card.update_stats(total_seconds, last_played_iso)

        @Slot(int, float)
        def on_session_ended(game_id: int, final_total: float):
            card = self._game_cards.get(game_id)
            if card:
                last_played_iso = self.db.get_last_session_end_time(game_id)
                card.update_stats(final_total, last_played_iso)
            if hasattr(self, "discord_rpc"):
                self.discord_rpc.clear_presence()
            overlay = getattr(self, "overlay", None)
            if overlay and getattr(overlay, "_game_id", None) == game_id:
                QTimer.singleShot(0, lambda: overlay.set_active_game(None))

        tracker.session_started.connect(on_session_started)
        tracker.session_updated.connect(on_session_updated)
        tracker.session_ended.connect(on_session_ended)

        # Force-save session time on any quit path (window close, tray exit, app shutdown).
        QCoreApplication.instance().aboutToQuit.connect(self._on_about_to_quit)  # type: ignore[attr-defined]

    def _on_stats_updated(self, stats: dict) -> None:
        """Update the hardware sensors plaque from SystemMonitor signal."""
        parts = []
        if stats.get("gpu_name") is not None:
            # Shorten common vendor prefixes for compact display (e.g. "NVIDIA GeForce RTX 5070" -> "RTX 5070")
            short_name = stats["gpu_name"]
            for prefix in ("NVIDIA GeForce ", "GeForce "):
                if short_name.startswith(prefix):
                    short_name = short_name[len(prefix):]
            parts.append(f"🎮 {short_name}: {stats['gpu_load']}% ({stats['gpu_temp']}\u00b0C)")
        parts.append(f"CPU: {stats['cpu_percent']}%")
        parts.append(f"RAM: {stats['ram_used_gb']} / {stats['ram_total_gb']} GB")
        self.sensors_label.setText("  |  ".join(parts))

    def _on_about_to_quit(self) -> None:
        """Ensure tracker is stopped and current session saved before the app exits."""
        if getattr(self, "update_checker", None):
            try:
                self.update_checker.requestInterruption()
                self.update_checker.quit()
                self.update_checker.wait(1000)
            except Exception as e:
                print(f"Error stopping update checker on quit: {e}")
        if getattr(self, "hotkey_listener", None):
            try:
                self.hotkey_listener.stop()
            except Exception as e:
                print(f"Error stopping hotkey listener on quit: {e}")
        if getattr(self, "overlay", None):
            try:
                self.overlay.close()
            except Exception as e:
                print(f"Error closing overlay on quit: {e}")
        if getattr(self, "system_monitor", None):
            try:
                self.system_monitor.stop()
            except Exception as e:
                print(f"Error stopping system monitor on quit: {e}")
        if getattr(self, "tracker", None):
            try:
                self.tracker.stop()
            except Exception as e:
                print(f"Error stopping tracker on quit: {e}")

    def refresh_games_list(self) -> None:
        """Reload all games from DB and rebuild the grid with fixed-size cards."""
        from core.database import get_database

        db = get_database()
        games = db.get_all_games()

        # Filter by favorites if the checkbox is active, then sort favorites first
        search_term = self.search_input.text().strip().lower()
        show_favorites_only = hasattr(self, "favorites_checkbox") and self.favorites_checkbox.isChecked()

        if show_favorites_only:
            games = [g for g in games if g.get("is_favorite", 0) == 1]

        if search_term:
            games = [g for g in games if search_term in g["name"].lower()]

        # Sort by current sort combo, then stable-sort favorites on top
        sort_index = self.sort_combo.currentIndex()
        playtimes = {g["id"]: db.get_total_playtime_for_game(g["id"]) for g in games}
        last_played_map = {}
        for g in games:
            lp = db.get_last_session_end_time(g["id"])
            if lp:
                from datetime import datetime
                try:
                    last_played_map[g["id"]] = datetime.fromisoformat(lp.replace("Z", "+00:00"))
                except (ValueError, TypeError):
                    pass

        def sort_key(game):
            gid = game["id"]
            if sort_index == 0:  # By last played — most recent first
                return -(last_played_map[gid].timestamp()) if gid in last_played_map else float("-inf")
            elif sort_index == 1:  # By playtime — highest first
                return -playtimes.get(gid, 0)
            else:  # By name — alphabetical
                return game["name"].lower()

        games.sort(key=sort_key)
        # Stable sort: favorites float to the top while preserving chosen order within groups
        games.sort(key=lambda g: 0 if g.get("is_favorite", 0) == 1 else 1)

        # Clear existing cards
        for card in self._game_cards.values():
            self.content_grid.removeWidget(card)
            card.deleteLater()
        self._game_cards.clear()

        if not games:
            t = TRANSLATIONS[self.current_language]
            placeholder_label = QLabel(t["no_games_placeholder"])
            placeholder_label.setAlignment(Qt.AlignCenter)
            placeholder_label.setStyleSheet("""
                font-size: 16px; color: #8b9dc3; padding: 40px;
                background-color: transparent; border-radius: 8px;
            """)
            self.content_grid.addWidget(placeholder_label, 0, 0)
            return

        # Hide any leftover placeholder label from previous refresh
        for i in range(self.content_grid.count()):
            widget = self.content_grid.itemAt(i).widget()
            if isinstance(widget, QLabel):
                widget.setVisible(False)

        # Calculate dynamic number of columns based on window width (responsive layout)
        # Use minimum reasonable width to ensure grid works even before first render
        available_width = max(self.width() - 48, 700)  # fallback: assume at least ~3 cols fit
        card_width_with_spacing = 220 + 16  # card fixed width + grid spacing
        
        max_columns = int(available_width // card_width_with_spacing) if available_width > 500 else 1
        max_columns = max(1, min(max_columns, 4))  # Cap at 4 columns for better visual balance

        # Add each game as a fixed-size card in the grid (top-left aligned)
        for idx, game in enumerate(games):
            row = idx // max_columns
            col = idx % max_columns

            from ui.game_card import GameCard

            card = GameCard()  # Fixed size: 220x280 as set in _setup_ui()
            card.language = self.current_language
            
            card.set_game_data(
                game_id=game["id"],
                name=game["name"],
                exe_path=game["exe_path"],
                args=game.get("args", ""),
                workdir=game.get("workdir", ""),
                cover_blob=game.get("cover"),
                icon_cache_path=game.get("icon_cache_path", ""),
            )

            # Check for missing files
            exe_exists = Path(game["exe_path"]).exists()
            saves_exists = bool(game.get("saves_path")) and Path(game["saves_path"]).exists()

            if not exe_exists:
                card.enable_play_button(False)
                t = TRANSLATIONS[self.current_language]
                missing_paths = [f"{t['exe_missing']}{game['exe_path']}"]
                if game.get("saves_path") and not saves_exists:
                    missing_paths.append(f"{t['saves_missing']}{game['saves_path']}")
                card.set_missing_exe_warning(missing_paths)

            # Load current stats from DB (not ideal for performance, but fine for MVP)
            total_seconds = db.get_total_playtime_for_game(game["id"])
            last_played_iso = db.get_last_session_end_time(game["id"])
            card.update_stats(total_seconds, last_played_iso)

            # Connect play button click to launch logic
            @Slot(int)
            def on_play_clicked(gid: int):
                self._launch_game(gid)

            card.clicked.connect(on_play_clicked)
            
            # Handle delete signal from game card menu
            @Slot(int)
            def on_delete_card(gid: int):
                # Remove card widget from grid immediately
                if gid in self._game_cards:
                    card_widget = self._game_cards[gid]
                    self.content_grid.removeWidget(card_widget)
                    card_widget.deleteLater()
                    del self._game_cards[gid]
                
                # Refresh the grid to reflect deletion and re-layout remaining cards
                self.refresh_games_list()

            card.deleted.connect(on_delete_card)

            # Handle edit signal from game card menu
            @Slot(int)
            def on_edit_game(gid: int):
                self._on_edit_game(gid)

            card.edit_requested.connect(on_edit_game)

            # Active mod profile badge + mod profiles dialog signal
            active_profile = self.db.get_active_mod_profile(game["id"])
            if active_profile:
                card.set_active_mod_profile(active_profile["name"])

            @Slot(int)
            def on_mod_profiles(gid: int):
                self._on_mod_profiles_clicked(gid)

            card.mod_profiles_requested.connect(on_mod_profiles)

            # Screenshots & Notes dialog signal
            @Slot(int)
            def on_notes_requested(gid: int):
                self._on_notes_clicked(gid)

            card.notes_requested.connect(on_notes_requested)

            # Favorite state + signal (toggle persists in DB; refresh re-sorts favorites to top)
            card.set_favorite(bool(game.get("is_favorite", 0)))
            tooltip_key = "favorite_tooltip_remove" if game.get("is_favorite", 0) else "favorite_tooltip_add"
            card.favorite_button.setToolTip(TRANSLATIONS[self.current_language].get(tooltip_key, ""))

            @Slot(int)
            def on_favorite_toggled(gid: int):
                self.refresh_games_list()

            card.favorite_toggled.connect(on_favorite_toggled)

            # Add to grid — alignment is handled by content_grid.setAlignment(AlignTop | AlignLeft)
            self.content_grid.addWidget(card, row, col)
            self._game_cards[game["id"]] = card
        
        # Force scroll area viewport update after layout changes
        self.scroll_area.widget().adjustSize()

    def _on_add_game_clicked(self) -> None:
        """Open dialog to add a new game."""
        from ui.add_game_dialog import AddGameDialog

        dialog = AddGameDialog(parent=self)
        result = dialog.exec()

        if result == QDialog.Accepted:  # type: ignore[attr-defined]
            self.refresh_games_list()

    def _on_scan_games_clicked(self) -> None:
        """Open the scan-for-installed-games dialog."""
        from ui.scan_games_dialog import ScanGamesDialog

        dialog = ScanGamesDialog(
            self.db, cover_fetcher=None, language=self.current_language, parent=self
        )
        if dialog.exec() == QDialog.Accepted:  # type: ignore[attr-defined]
            self.refresh_games_list()

    def _on_edit_game(self, game_id: int) -> None:
        """Open dialog to edit an existing game."""
        from ui.add_game_dialog import AddGameDialog
        from core.database import get_database

        db = get_database()
        game_data = db.get_game_by_id(game_id)
        if not game_data:
            print(f"Error: Game with ID {game_id} not found")
            return

        dialog = AddGameDialog(parent=self, game_data=game_data)
        result = dialog.exec()

        if result == QDialog.Accepted:  # type: ignore[attr-defined]
            self.refresh_games_list()

    def _on_mod_profiles_clicked(self, game_id: int) -> None:
        """Open the mod profiles dialog for a game."""
        from ui.mod_profiles_dialog import ModProfilesDialog

        game_data = self.db.get_game_by_id(game_id)
        if not game_data:
            return

        dialog = ModProfilesDialog(self.db, self.mod_manager, game_data, self.current_language, self)
        result = dialog.exec()
        if result == QDialog.Accepted:  # type: ignore[attr-defined]
            self.refresh_games_list()

    def _on_notes_clicked(self, game_id: int) -> None:
        """Open the screenshots & notes dialog for a game."""
        from ui.game_notes_dialog import GameNotesDialog

        game_data = self.db.get_game_by_id(game_id)
        if not game_data:
            return

        dialog = GameNotesDialog(self.db, game_data, self.current_language, self)
        dialog.exec()

    def _launch_game(self, game_id: int) -> None:
        """Launch the selected game via subprocess.Popen + backup first."""
        from core.backup import get_backup_manager
        from core.database import get_database

        db = get_database()
        game = db.get_game_by_id(game_id)

        if not game:
            self.logger.error(f"Game {game_id} not found in DB")
            return

        exe_path = Path(game["exe_path"])
        if not exe_path.exists():
            QMessageBox.critical(self, "Ошибка", f"Исполняемый файл не найден:\n{exe_path}")
            return

        # Create backup before launching (non-blocking for MVP — can be threaded later)
        backup_manager = get_backup_manager()
        saves_path = game.get("saves_path", "")
        if saves_path and Path(saves_path).exists():
            try:
                zip_path = backup_manager.create_backup(game_id, saves_path, keep_count=3)
                if zip_path:
                    self.logger.info(f"Backup created: {zip_path}")
            except Exception as e:
                self.logger.error(f"Failed to create backup for game {game_id}: {e}")

        # Deploy active mod profile before launching (if any)
        try:
            active = self.db.get_active_mod_profile(game_id)
            if active:
                game_dir = str(exe_path.parent)
                self.mod_manager.deploy_profile(game_id, game_dir, active["id"])
        except Exception as e:
            self.logger.error(f"Failed to deploy mod profile for game {game_id}: {e}")

        # Launch the process
        try:
            import subprocess

            args_list = []
            if game.get("args"):
                args_list.extend(game["args"].split())

            full_cmd = [str(exe_path)] + args_list
            cwd = game.get("workdir") or str(exe_path.parent)

            self.logger.info(f"Launching: {' '.join(full_cmd)} (cwd={cwd})")
            subprocess.Popen(
                full_cmd,
                shell=False,
                cwd=cwd,
                creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if hasattr(subprocess, "CREATE_NEW_PROCESS_GROUP") else 0,
            )

        except FileNotFoundError:
            QMessageBox.critical(self, "Ошибка", f"Файл не найден:\n{exe_path}")
        except PermissionError:
            QMessageBox.critical(self, "Ошибка", f"Нет прав для запуска:\n{exe_path}")
        except Exception as e:
            self.logger.error(f"Failed to launch game {game_id}: {e}", exc_info=True)
            QMessageBox.critical(self, "Ошибка запуска", f"Не удалось запустить игру:\n{e}")

    def _on_stats_clicked(self) -> None:
        """Open statistics dialog."""
        dialog = StatsDialog(parent=self)
        dialog.exec()

    def _on_settings_clicked(self) -> None:
        """Open settings dialog."""
        dialog = SettingsDialog(parent=self)
        if dialog.exec() == QDialog.Accepted:
            # Update language and apply immediately (live retranslation without restart)
            new_language = dialog.get_language()
            self.current_language = new_language
            try:
                from core.database import get_database
                get_database().set_setting("language", self.current_language)
            except Exception as e:
                self.logger.error(f"Failed to persist language setting: {e}")
            self.retranslate_ui()
    
    def _update_ui_language(self) -> None:
        """Update UI text based on current language (alias for retranslate_ui)."""
        self.retranslate_ui()

    def retranslate_ui(self) -> None:
        """Live-update all visible texts from TRANSLATIONS[self.current_language]."""
        t = TRANSLATIONS[self.current_language]
        self.setWindowTitle(t["window_title"])
        self.search_input.setPlaceholderText(t["search_placeholder"])
        
        # Sort combo — preserve current index
        current_sort_idx = self.sort_combo.currentIndex()
        self.sort_combo.clear()
        self.sort_combo.addItems([t["sort_recent"], t["sort_playtime"], t["sort_name"]])
        if 0 <= current_sort_idx < self.sort_combo.count():
            self.sort_combo.setCurrentIndex(current_sort_idx)
        
        self.add_game_button.setText(t["add_game_button"])
        self.scan_games_button.setText(t["scan_games_button"])
        self.stats_button.setText(t["stats_button"])
        self.settings_button.setText(t["settings_button"])
        
        # System tray menu (if initialized)
        if hasattr(self, "_tray_open_action"):
            self._tray_open_action.setText(t.get("tray_open", "🖥️ Open ZeroHub"))
        if hasattr(self, "_tray_exit_action"):
            self._tray_exit_action.setText(t.get("tray_exit", "🚪 Exit"))
        
        # Refresh game cards with new language
        for card in self._game_cards.values():
            card.language = self.current_language
        self.refresh_games_list()


class StatsDialog(QDialog):
    """Dialog for displaying game statistics."""
    
    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        
        # Get language from parent if available
        language = getattr(parent, 'current_language', 'en')
        t = TRANSLATIONS[language]
        
        self.setWindowTitle(t["stats_dialog_title"])
        self.resize(700, 500)
        
        layout = QVBoxLayout(self)
        
        # Tab widget for different views
        tabs = QTabWidget()
        
        # Tab 1: Game list with playtime
        games_tab = QWidget()
        games_layout = QVBoxLayout(games_tab)
        
        self.games_table = QTableWidget()
        self.games_table.setColumnCount(4)
        self.games_table.setHorizontalHeaderLabels([
            t["game_name"], 
            t["total_time"], 
            t["last_played"], 
            t["sessions_count"]
        ])
        self.games_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.games_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        
        games_layout.addWidget(self.games_table)
        tabs.addTab(games_tab, t["games_tab"])
        
        # Tab 2: Summary
        summary_tab = QWidget()
        summary_layout = QVBoxLayout(summary_tab)
        
        self.total_time_label = QLabel(f"{t['total_time_label']}: 0ч 0м")
        self.total_time_label.setFont(QFont("Arial", 12, QFont.Weight.Bold))
        summary_layout.addWidget(self.total_time_label)
        
        self.most_played_label = QLabel(f"{t['most_played_label']}: -")
        summary_layout.addWidget(self.most_played_label)
        
        summary_layout.addStretch()
        tabs.addTab(summary_tab, t["summary_tab"])
        
        layout.addWidget(tabs)
        
        # Close button
        close_btn = QPushButton(t["close_button"])
        close_btn.clicked.connect(self.accept)
        layout.addWidget(close_btn)
        
        self.load_statistics()
    
    def load_statistics(self) -> None:
        """Load statistics from database."""
        from core.database import get_database
        
        # Get language from parent if available
        language = getattr(self.parent(), 'current_language', 'ru')
        t = TRANSLATIONS[language]
        
        db = get_database()
        games = db.get_all_games()
        
        self.games_table.setRowCount(len(games))
        
        total_seconds = 0
        most_played_game = None
        max_seconds = 0
        
        for row, game in enumerate(games):
            game_id = game["id"]
            game_name = game["name"]
            
            # Get total playtime
            total_secs = db.get_total_playtime_for_game(game_id)
            total_seconds += total_secs
            
            if total_secs > max_seconds:
                max_seconds = total_secs
                most_played_game = game_name
            
            # Format time
            hours = int(total_secs // 3600)
            minutes = int((total_secs % 3600) // 60)
            time_str = t["hours_minutes"].format(hours=hours, minutes=minutes)
            
            # Get last played from sessions table
            last_played = db.get_last_session_end_time(game_id)
            if last_played:
                try:
                    from datetime import datetime
                    dt = datetime.fromisoformat(last_played)
                    last_played = dt.strftime("%d.%m.%Y %H:%M")
                except:
                    pass
            else:
                last_played = t["never_played"]
            
            # Count sessions
            cursor = db._get_connection().cursor()
            cursor.execute("SELECT COUNT(*) FROM sessions WHERE game_id = ?", (game_id,))
            session_count = cursor.fetchone()[0]
            
            self.games_table.setItem(row, 0, QTableWidgetItem(game_name))
            self.games_table.setItem(row, 1, QTableWidgetItem(time_str))
            self.games_table.setItem(row, 2, QTableWidgetItem(last_played))
            self.games_table.setItem(row, 3, QTableWidgetItem(str(session_count)))
        
        # Update summary
        total_hours = int(total_seconds // 3600)
        total_minutes = int((total_seconds % 3600) // 60)
        self.total_time_label.setText(f"{t['total_time_label']}: {t['hours_minutes'].format(hours=total_hours, minutes=total_minutes)}")
        
        if most_played_game:
            self.most_played_label.setText(f"{t['most_played_label']}: {most_played_game}")


class SettingsDialog(QDialog):
    """Dialog for application settings."""
    
    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        
        # Get language from parent if available
        language = getattr(parent, 'current_language', 'en')
        t = TRANSLATIONS[language]
        
        self.setWindowTitle(t["settings_dialog_title"])
        self.resize(500, 450)
        
        layout = QVBoxLayout(self)
        
        # Load settings from DB (with fallbacks to defaults)
        try:
            from core.database import get_database
            db = get_database()
            afk_threshold_val = float(db.get_setting("afk_threshold", "5"))
            backup_count_val = int(db.get_setting("backup_count", "3"))
            auto_backup_val = db.get_setting("auto_backup", "1") == "1"
            track_processes_val = db.get_setting("track_processes", "1") == "1"
            discord_rpc_val = db.get_setting("discord_rpc", "1") == "1"
            game_boost_val = db.get_setting("game_boost", "1") == "1"
            theme_val = db.get_setting("theme", "midnight")
        except Exception:
            afk_threshold_val = 5.0
            backup_count_val = 3
            auto_backup_val = True
            track_processes_val = True
            discord_rpc_val = True
            game_boost_val = True
            theme_val = "midnight"
        
        # Language settings group
        lang_group = QGroupBox(t["language_group"])
        lang_layout = QFormLayout(lang_group)
        
        self.language_combo = QComboBox()
        self.language_combo.addItem("English", "en")
        self.language_combo.addItem("Русский", "ru")
        # Set current language
        current_index = 0 if language == "en" else 1
        self.language_combo.setCurrentIndex(current_index)
        lang_layout.addRow(t["language_label"], self.language_combo)
        
        # Theme selector (Module 4): applied live on change, persisted in SQLite under "theme"
        from ui.themes import THEMES as _THEMES
        theme_group = QGroupBox(t.get("theme_group", "🎨 Theme / Тема оформления"))
        theme_layout = QFormLayout(theme_group)

        self.theme_combo = QComboBox()
        for key, palette in _THEMES.items():
            self.theme_combo.addItem(f"🎨 {palette['name']}", key)
        # Select currently saved theme (fallback to first item if unknown key)
        theme_idx = self.theme_combo.findData(theme_val)
        self.theme_combo.setCurrentIndex(theme_idx if theme_idx >= 0 else 0)

        def _apply_theme_live():
            """Apply the selected theme instantly, without restarting the app."""
            from ui.themes import get_stylesheet
            qss = get_stylesheet(self.theme_combo.currentData())
            QApplication.instance().setStyleSheet(qss)
            # Sync parent MainWindow stylesheet so it doesn't override the app-level one
            if hasattr(self.parent(), "apply_theme"):
                self.parent().apply_theme(self.theme_combo.currentData())

        self.theme_combo.currentIndexChanged.connect(_apply_theme_live)
        theme_layout.addRow(t.get("theme_label", "Theme:"), self.theme_combo)

        layout.addWidget(theme_group)
        
        layout.addWidget(lang_group)
        
        # AFK settings group
        afk_group = QGroupBox(t["afk_group"])
        afk_layout = QFormLayout(afk_group)
        
        self.afk_threshold_spin = QDoubleSpinBox()
        self.afk_threshold_spin.setRange(1.0, 60.0)
        self.afk_threshold_spin.setValue(afk_threshold_val)
        self.afk_threshold_spin.setSuffix(t["minutes_suffix"])
        afk_layout.addRow(t["afk_threshold"], self.afk_threshold_spin)
        
        layout.addWidget(afk_group)
        
        # Backup settings group
        backup_group = QGroupBox(t["backup_group"])
        backup_layout = QFormLayout(backup_group)
        
        self.backup_count_spin = QSpinBox()
        self.backup_count_spin.setRange(1, 10)
        self.backup_count_spin.setValue(backup_count_val)
        backup_layout.addRow(t["backup_count"], self.backup_count_spin)
        
        self.auto_backup_check = QCheckBox(t["auto_backup"])
        self.auto_backup_check.setChecked(auto_backup_val)
        backup_layout.addRow(self.auto_backup_check)
        
        layout.addWidget(backup_group)
        
        # Tracking settings group
        tracking_group = QGroupBox(t["tracking_group"])
        tracking_layout = QFormLayout(tracking_group)
        
        self.track_processes_check = QCheckBox(t["track_processes"])
        self.track_processes_check.setChecked(track_processes_val)
        tracking_layout.addRow(self.track_processes_check)

        self.discord_rpc_check = QCheckBox(t.get("discord_rpc_label", "Discord Rich Presence"))
        self.discord_rpc_check.setChecked(discord_rpc_val)
        tracking_layout.addRow(self.discord_rpc_check)

        self.game_boost_check = QCheckBox(t.get("game_boost_label", "\u26a1 Game Boost (High Priority & Power Plan)"))
        self.game_boost_check.setChecked(game_boost_val)
        tracking_layout.addRow(self.game_boost_check)
        
        layout.addWidget(tracking_group)
        
        # Buttons
        button_layout = QHBoxLayout()
        
        save_btn = QPushButton(t["save_button"])
        save_btn.clicked.connect(self._on_save)
        
        cancel_btn = QPushButton(t["cancel_button"])
        cancel_btn.clicked.connect(self.reject)
        
        button_layout.addStretch()
        button_layout.addWidget(save_btn)
        button_layout.addWidget(cancel_btn)
        
        layout.addLayout(button_layout)
    
    def _on_save(self) -> None:
        """Save settings to DB and close dialog."""
        # Save all 5 settings via set_setting
        try:
            from core.database import get_database
            db = get_database()
            
            language_code = self.language_combo.currentData()
            afk_threshold_str = str(self.afk_threshold_spin.value())
            backup_count_str = str(self.backup_count_spin.value())
            auto_backup_str = "1" if self.auto_backup_check.isChecked() else "0"
            track_processes_str = "1" if self.track_processes_check.isChecked() else "0"
            discord_rpc_str = "1" if self.discord_rpc_check.isChecked() else "0"
            game_boost_str = "1" if self.game_boost_check.isChecked() else "0"
            theme_key = self.theme_combo.currentData() or "midnight"
            
            db.set_setting("language", language_code)
            db.set_setting("afk_threshold", afk_threshold_str)
            db.set_setting("backup_count", backup_count_str)
            db.set_setting("auto_backup", auto_backup_str)
            db.set_setting("track_processes", track_processes_str)
            db.set_setting("discord_rpc", discord_rpc_str)
            db.set_setting("game_boost", game_boost_str)
            db.set_setting("theme", theme_key)
            
            # Sync live state on the main window and toggle RPC connection accordingly
            parent = self.parent()
            if hasattr(parent, "discord_enabled"):
                parent.discord_enabled = discord_rpc_str == "1"
                if hasattr(parent, "discord_rpc") and not parent.discord_enabled:
                    parent.discord_rpc.clear_presence()
            
            # Update parent window's current_language and tracker AFK threshold if available
            if hasattr(self.parent(), 'current_language'):
                self.parent().current_language = language_code
            if hasattr(self.parent(), 'apply_theme'):
                self.parent().apply_theme(theme_key)
            if hasattr(self.parent(), 'tracker') and self.parent().tracker is not None:
                try:
                    afk_min = float(afk_threshold_str)
                    self.parent().tracker._afk_threshold_sec = afk_min * 60.0
                except (ValueError, AttributeError):
                    pass
            
        except Exception as e:
            # Log error but still close dialog with in-memory values
            import logging
            logging.getLogger(__name__).error(f"Failed to save settings to DB: {e}")
        
        self.accept()
    
    def get_language(self) -> str:
        """Get selected language code."""
        return self.language_combo.currentData()