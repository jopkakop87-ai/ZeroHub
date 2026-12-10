"""Dialog for adding or editing a game."""

from pathlib import Path
from typing import Optional

from PySide6.QtCore import Qt, Signal, QThread
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QDialog, QFileDialog, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout
)


TRANSLATIONS = {
    "en": {
        "add_game_title": "Add Game",
        "edit_game_title": "Edit Game",
        "game_name_label": "Game Name:",
        "exe_path_label": "Executable Path:",
        "args_label": "Launch Arguments:",
        "workdir_label": "Working Directory:",
        "saves_label": "Saves Folder:",
        "cover_label": "Cover (optional)",
        "exe_placeholder": "Path to .exe / .bat / .ps1 file",
        "args_placeholder": "(optional)",
        "workdir_placeholder": "(default — exe folder)",
        "saves_placeholder": "(for save backups)",
        "browse_button": "📁 Browse...",
        "saves_button": "📂 Saves Folder...",
        "upload_cover_button": "Upload Cover...",
        "fetch_cover_button": "🔍 Fetch Cover",
        "fetching_button": "⏳ Searching...",
        "ok_button": "OK",
        "cancel_button": "Cancel",
        "error_name_exe_required": "Error: Name and executable path are required",
        "error_exe_not_found": "Warning: Executable does not exist at {path}",
        "error_cover_read": "Warning: Could not read cover image {path}: {error}",
        "error_save_game": "Error saving game to database: {error}",
        "error_update_game": "Error updating game {id}",
        "error_fetch_name_required": "Error: Enter game name first",
        "error_fetch_not_found": "Cover not found for '{name}'",
        "error_fetch_exception": "Error fetching cover: {error}",
        "success_added": "Game added with ID: {id}",
        "success_updated": "Game updated with ID: {id}",
        "select_cover_title": "Select Cover",
        "select_exe_title": "Select Executable",
        "select_saves_title": "Select Saves Folder",
        "image_filter": "Images (*.png *.jpg *.jpeg);;All files (*)",
    },
    "ru": {
        "add_game_title": "Добавить игру",
        "edit_game_title": "Редактировать игру",
        "game_name_label": "Название игры:",
        "exe_path_label": "Путь к файлу:",
        "args_label": "Аргументы запуска:",
        "workdir_label": "Рабочая директория:",
        "saves_label": "Папка сохранений:",
        "cover_label": "Обложка (опционально)",
        "exe_placeholder": "Путь к .exe / .bat / .ps1 файлу",
        "args_placeholder": "(опционально)",
        "workdir_placeholder": "(по умолчанию — папка с exe)",
        "saves_placeholder": "(для создания бэкапов)",
        "browse_button": "📁 Обзор...",
        "saves_button": "📂 Папка сохранений...",
        "upload_cover_button": "Загрузить обложку...",
        "fetch_cover_button": "🔍 Найти обложку",
        "fetching_button": "⏳ Поиск...",
        "ok_button": "OK",
        "cancel_button": "Отмена",
        "error_name_exe_required": "Ошибка: Название и путь к файлу обязательны",
        "error_exe_not_found": "Предупреждение: Файл не существует по пути {path}",
        "error_cover_read": "Предупреждение: Не удалось прочитать обложку {path}: {error}",
        "error_save_game": "Ошибка сохранения игры в базу данных: {error}",
        "error_update_game": "Ошибка обновления игры {id}",
        "error_fetch_name_required": "Ошибка: Сначала введите название игры",
        "error_fetch_not_found": "Обложка не найдена для '{name}'",
        "error_fetch_exception": "Ошибка при загрузке обложки: {error}",
        "success_added": "Игра добавлена с ID: {id}",
        "success_updated": "Игра обновлена с ID: {id}",
        "select_cover_title": "Выберите обложку",
        "select_exe_title": "Выберите исполняемый файл",
        "select_saves_title": "Выберите папку сохранений",
        "image_filter": "Изображения (*.png *.jpg *.jpeg);;Все файлы (*)",
    },
}


class CoverFetchThread(QThread):
    """Background thread for fetching game cover from Steam."""
    
    cover_fetched = Signal(str)  # Emits cover file path on success
    fetch_failed = Signal(str)   # Emits error message on failure
    
    def __init__(self, game_name: str, parent=None):
        super().__init__(parent)
        self.game_name = game_name
        self._fetcher = None
    
    def run(self):
        """Fetch cover in background thread."""
        try:
            from core.cover_fetcher import get_cover_fetcher
            
            fetcher = get_cover_fetcher()
            cover_path = fetcher.fetch_cover(self.game_name)
            
            if cover_path:
                self.cover_fetched.emit(cover_path)
            else:
                self.fetch_failed.emit(f"Cover not found for '{self.game_name}'")
        except BaseException as e:
            try:
                self.fetch_failed.emit(str(e))
            except Exception:
                pass


class AddGameDialog(QDialog):
    """Modal dialog to add a new game entry or edit an existing one."""

    def __init__(self, parent: Optional[QDialog] = None, game_data: Optional[dict] = None):
        super().__init__(parent)

        # Determine language from parent or default to English
        self.language = getattr(parent, 'current_language', 'en')
        self._t = lambda key: TRANSLATIONS[self.language].get(key, TRANSLATIONS['en'].get(key, key))

        self.setWindowTitle(self._t("add_game_title"))
        self.setMinimumWidth(500)

        # Input fields
        self.name_input = QLineEdit()
        self.exe_path_input = QLineEdit()
        self.args_input = QLineEdit()
        self.workdir_input = QLineEdit()
        self.saves_path_input = QLineEdit()
        self.cover_label = QLabel(self._t("cover_label"))

        # Store cover image path temporarily until game is saved to DB
        self._cover_path: Optional[str] = None
        
        # Track game_id for edit mode
        self._game_id: Optional[int] = None

        # Buttons
        self.browse_exe_button = QPushButton(self._t("browse_button"))
        self.browse_saves_button = QPushButton(self._t("saves_button"))
        self.upload_cover_button = QPushButton(self._t("upload_cover_button"))
        self.fetch_cover_button = QPushButton(self._t("fetch_cover_button"))
        self.ok_button = QPushButton(self._t("ok_button"))
        self.cancel_button = QPushButton(self._t("cancel_button"))
        
        # Cover fetch thread
        self._fetch_thread: Optional[CoverFetchThread] = None

        self._setup_ui()
        self._connect_signals()
        
        # Populate fields if editing existing game
        if game_data:
            self._populate_from_game_data(game_data)

    def _populate_from_game_data(self, game_data: dict) -> None:
        """Fill form fields from existing game data (edit mode)."""
        self._game_id = game_data.get("id")
        self.setWindowTitle(self._t("edit_game_title"))
        
        self.name_input.setText(game_data.get("name", ""))
        self.exe_path_input.setText(game_data.get("exe_path", ""))
        self.args_input.setText(game_data.get("args", ""))
        self.workdir_input.setText(game_data.get("workdir", ""))
        self.saves_path_input.setText(game_data.get("saves_path", ""))
        
        # Load cover from BLOB if present
        cover_blob = game_data.get("cover")
        if cover_blob and len(cover_blob) > 0:
            pixmap = QPixmap()
            pixmap.loadFromData(cover_blob)
            if not pixmap.isNull():
                scaled_pixmap = pixmap.scaledToWidth(100, Qt.SmoothTransformation)
                self.cover_label.setPixmap(scaled_pixmap)
                # Store temp path so _on_ok_clicked can read it
                self._cover_blob = cover_blob

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        # Game name
        layout.addWidget(QLabel(self._t("game_name_label")))
        layout.addWidget(self.name_input)

        # Executable path (required)
        layout.addWidget(QLabel(self._t("exe_path_label")))
        exe_layout = QHBoxLayout()
        self.exe_path_input.setPlaceholderText(self._t("exe_placeholder"))
        exe_layout.addWidget(self.exe_path_input, 1)
        exe_layout.addWidget(self.browse_exe_button)
        layout.addLayout(exe_layout)

        # Arguments (optional)
        layout.addWidget(QLabel(self._t("args_label")))
        self.args_input.setPlaceholderText(self._t("args_placeholder"))
        layout.addWidget(self.args_input)

        # Working directory (optional — defaults to exe folder)
        layout.addWidget(QLabel(self._t("workdir_label")))
        workdir_layout = QHBoxLayout()
        self.workdir_input.setPlaceholderText(self._t("workdir_placeholder"))
        workdir_layout.addWidget(self.workdir_input, 1)
        browse_workdir_button = QPushButton(self._t("browse_button"))
        workdir_layout.addWidget(browse_workdir_button)
        layout.addLayout(workdir_layout)

        # Saves path (optional but recommended for backups)
        layout.addWidget(QLabel(self._t("saves_label")))
        saves_layout = QHBoxLayout()
        self.saves_path_input.setPlaceholderText(self._t("saves_placeholder"))
        saves_layout.addWidget(self.saves_path_input, 1)
        saves_layout.addWidget(self.browse_saves_button)
        layout.addLayout(saves_layout)

        # Cover upload
        cover_layout = QHBoxLayout()
        self.cover_label.setText(self._t("cover_label"))
        cover_layout.addWidget(self.cover_label, 1)
        cover_layout.addWidget(self.fetch_cover_button)
        cover_layout.addWidget(self.upload_cover_button)
        layout.addLayout(cover_layout)

        # OK / Cancel buttons
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        button_layout.addWidget(self.cancel_button)
        button_layout.addWidget(self.ok_button)
        layout.addLayout(button_layout)

    def _connect_signals(self) -> None:
        """Wire up all interactions."""
        self.browse_exe_button.clicked.connect(lambda: self._browse_for_file("exe"))
        self.browse_saves_button.clicked.connect(lambda: self._browse_for_folder())
        self.upload_cover_button.clicked.connect(self._upload_cover)
        self.fetch_cover_button.clicked.connect(self._fetch_cover_clicked)

        # Also allow direct file dialog on exe path field click (nice UX touch)
        self.exe_path_input.mousePressEvent = lambda e: self._browse_for_file("exe")

        # Connect OK/Cancel buttons to their handlers
        self.ok_button.clicked.connect(self._on_ok_clicked)
        self.cancel_button.clicked.connect(self._on_cancel_clicked)

    def _browse_for_file(self, purpose: str) -> None:
        """Open file picker for executable."""
        if purpose == "exe":
            filters = "Executable files (*.exe);;Scripts (.bat .ps1);;All files (*)" if self.language == "en" else "Исполняемые файлы (*.exe);;Скрипты (.bat .ps1);;Все файлы (*)"
        else:
            filters = "All files (*)"

        file_path, _ = QFileDialog.getOpenFileName(
            self, self._t("select_exe_title"), "", filters, options=QFileDialog.Option.DontUseNativeDialog  # type: ignore[attr-defined]
        )

        if file_path:
            self.exe_path_input.setText(file_path)

    def _browse_for_folder(self) -> None:
        """Open folder picker for saves directory."""
        dir_path = QFileDialog.getExistingDirectory(
            self, self._t("select_saves_title"), options=QFileDialog.Option.DontUseNativeDialog  # type: ignore[attr-defined]
        )

        if dir_path:
            self.saves_path_input.setText(dir_path)

    def _upload_cover(self) -> None:
        """Let user choose an image file as cover."""
        img_filter = self._t("image_filter")
        img_path, _ = QFileDialog.getOpenFileName(
            self, self._t("select_cover_title"), "", img_filter
        )

        if img_path:
            pixmap = QPixmap(img_path)
            if pixmap.isNull():
                print(f"Warning: Could not load image {img_path}")
                return

            scaled_pixmap = pixmap.scaledToWidth(100, Qt.SmoothTransformation)

            self.cover_label.setPixmap(scaled_pixmap)
            self._cover_path = img_path

    def _fetch_cover_clicked(self) -> None:
        """Start cover fetch from Steam by game name."""
        game_name = self.name_input.text().strip()
        
        if not game_name:
            print(self._t("error_fetch_name_required"))
            return
        
        # Disable button while fetching
        self.fetch_cover_button.setEnabled(False)
        self.fetch_cover_button.setText(self._t("fetching_button"))
        
        # Start background thread
        self._fetch_thread = CoverFetchThread(game_name, parent=self)
        self._fetch_thread.cover_fetched.connect(self._on_cover_fetched)
        self._fetch_thread.fetch_failed.connect(self._on_cover_fetch_failed)
        self._fetch_thread.start()
    
    def _on_cover_fetched(self, cover_path: str) -> None:
        """Handle successful cover fetch."""
        pixmap = QPixmap(cover_path)
        if pixmap.isNull():
            print(f"Warning: Could not load fetched cover {cover_path}")
            self._reset_fetch_button()
            return
        
        scaled_pixmap = pixmap.scaledToWidth(100, Qt.SmoothTransformation)
        self.cover_label.setPixmap(scaled_pixmap)
        self._cover_path = cover_path
        self._reset_fetch_button()
    
    def _on_cover_fetch_failed(self, error_msg: str) -> None:
        """Handle cover fetch failure."""
        print(f"Cover fetch failed: {error_msg}")
        self._reset_fetch_button()
    
    def _reset_fetch_button(self) -> None:
        """Reset fetch button to initial state."""
        self.fetch_cover_button.setEnabled(True)
        self.fetch_cover_button.setText(self._t("fetch_cover_button"))

    def get_game_data(self) -> dict:
        """Return collected game data as a dictionary."""
        return {
            "name": self.name_input.text().strip(),
            "exe_path": self.exe_path_input.text().strip(),
            "args": self.args_input.text().strip(),
            "workdir": self.workdir_input.text().strip() or None,  # empty = use exe parent dir
            "saves_path": self.saves_path_input.text().strip() or None,
        }

    def _on_ok_clicked(self) -> None:
        """Validate and accept the dialog."""
        name = self.name_input.text().strip()
        exe_path = self.exe_path_input.text().strip()

        if not name or not exe_path:
            print(self._t("error_name_exe_required"))
            return

        # Validate that exe file exists
        from pathlib import Path
        exe_file = Path(exe_path)
        if not exe_file.exists():
            print(self._t("error_exe_not_found").format(path=exe_path))
            # Could show confirmation dialog here, but for MVP we'll accept anyway

        # Save game to database BEFORE closing dialog
        from core.database import get_database
        
        try:
            db = get_database()  # <-- Add this line!
            
            # If user selected a cover image, read it as bytes for storage in DB BLOB field
            cover_blob = None
            if self._cover_path:
                try:
                    with open(self._cover_path, "rb") as f:
                        cover_blob = f.read()
                except Exception as e:
                    print(self._t("error_cover_read").format(path=self._cover_path, error=e))
            elif self._game_id and hasattr(self, '_cover_blob'):
                # Keep existing cover blob when editing and no new cover selected
                cover_blob = self._cover_blob
            
            if self._game_id:
                # Edit mode: update existing game
                success = db.update_game(
                    game_id=self._game_id,
                    name=name,
                    exe_path=str(exe_file.resolve()),
                    args=self.args_input.text().strip(),
                    workdir=self.workdir_input.text().strip() or "",
                    saves_path=self.saves_path_input.text().strip() or "",
                    cover=cover_blob,
                )
                if success:
                    print(self._t("success_updated").format(id=self._game_id))
                else:
                    print(self._t("error_update_game").format(id=self._game_id))
                    return
            else:
                # Add mode: create new game
                game_id = db.add_game(
                    name=name,
                    exe_path=str(exe_file.resolve()),
                    args=self.args_input.text().strip(),
                    workdir=self.workdir_input.text().strip() or "",
                    saves_path=self.saves_path_input.text().strip() or "",
                    cover=cover_blob,
                )
                print(self._t("success_added").format(id=game_id))
        except Exception as e:
            print(self._t("error_save_game").format(error=e))
            return

        self.accept()  # This will close the dialog with Accepted result code

    def _on_cancel_clicked(self) -> None:
        """Reject and close the dialog."""
        self.reject()


# Note: The following lines were in original file as comments at end, now implemented above.