"""Dialog for adding or editing a game."""

from pathlib import Path
from typing import Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QDialog, QFileDialog, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout
)


class AddGameDialog(QDialog):
    """Modal dialog to add a new game entry."""

    def __init__(self, parent: Optional[QDialog] = None):
        super().__init__(parent)

        self.setWindowTitle("Добавить игру")
        self.setMinimumWidth(500)

        # Input fields
        self.name_input = QLineEdit()
        self.exe_path_input = QLineEdit()
        self.args_input = QLineEdit()
        self.workdir_input = QLineEdit()
        self.saves_path_input = QLineEdit()
        self.cover_label = QLabel("Обложка (опционально)")

        # Store cover image path temporarily until game is saved to DB
        self._cover_path: Optional[str] = None

        # Buttons
        self.browse_exe_button = QPushButton("📁 Обзор...")
        self.browse_saves_button = QPushButton("📂 Папка сохранений...")
        self.upload_cover_button = QPushButton("Загрузить обложку...")
        self.ok_button = QPushButton("OK")
        self.cancel_button = QPushButton("Отмена")

        self._setup_ui()
        self._connect_signals()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        # Game name
        layout.addWidget(QLabel("Название игры:"))
        layout.addWidget(self.name_input)

        # Executable path (required)
        exe_layout = QHBoxLayout()
        self.exe_path_input.setPlaceholderText("Путь к .exe / .bat / .ps1 файлу")
        exe_layout.addWidget(self.exe_path_input, 1)
        exe_layout.addWidget(self.browse_exe_button)
        layout.addLayout(exe_layout)

        # Arguments (optional)
        layout.addWidget(QLabel("Аргументы запуска:"))
        layout.addWidget(self.args_input)

        # Working directory (optional — defaults to exe folder)
        layout.addWidget(QLabel("Рабочая директория:"))
        workdir_layout = QHBoxLayout()
        self.workdir_input.setPlaceholderText("(по умолчанию — папка с exe)")
        workdir_layout.addWidget(self.workdir_input, 1)
        browse_workdir_button = QPushButton("📁 Обзор...")
        workdir_layout.addWidget(browse_workdir_button)
        layout.addLayout(workdir_layout)

        # Saves path (optional but recommended for backups)
        saves_layout = QHBoxLayout()
        self.saves_path_input.setPlaceholderText("(для создания бэкапов)")
        saves_layout.addWidget(self.saves_path_input, 1)
        saves_layout.addWidget(self.browse_saves_button)
        layout.addLayout(saves_layout)

        # Cover upload
        cover_layout = QHBoxLayout()
        self.cover_label.setText("Обложка: не выбрана")
        cover_layout.addWidget(self.cover_label, 1)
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

        # Also allow direct file dialog on exe path field click (nice UX touch)
        self.exe_path_input.mousePressEvent = lambda e: self._browse_for_file("exe")

        # Connect OK/Cancel buttons to their handlers
        self.ok_button.clicked.connect(self._on_ok_clicked)
        self.cancel_button.clicked.connect(self._on_cancel_clicked)

    def _browse_for_file(self, purpose: str) -> None:
        """Open file picker for executable."""
        filters = {
            "exe": "Исполняемые файлы (*.exe);;Скрипты (.bat .ps1);;Все файлы (*)",
        }[purpose]

        file_path, _ = QFileDialog.getOpenFileName(
            self, "Выберите файл", "", filters, options=QFileDialog.Option.DontUseNativeDialog  # type: ignore[attr-defined]
        )

        if file_path:
            self.exe_path_input.setText(file_path)

    def _browse_for_folder(self) -> None:
        """Open folder picker for saves directory."""
        dir_path = QFileDialog.getExistingDirectory(
            self, "Выберите папку с сохранениями", options=QFileDialog.Option.DontUseNativeDialog  # type: ignore[attr-defined]
        )

        if dir_path:
            self.saves_path_input.setText(dir_path)

    def _upload_cover(self) -> None:
        """Let user choose an image file as cover."""
        img_filter = "Изображения (*.png *.jpg *.jpeg);;Все файлы (*)"
        img_path, _ = QFileDialog.getOpenFileName(
            self, "Выберите обложку", "", img_filter
        )

        if img_path:
            pixmap = QPixmap(img_path)
            if pixmap.isNull():
                print(f"Warning: Could not load image {img_path}")
                return

            scaled_pixmap = pixmap.scaledToWidth(100, Qt.SmoothTransformation)

            self.cover_label.setPixmap(scaled_pixmap)
            self._cover_path = img_path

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
            # Show error message (could use QMessageBox here for MVP just print)
            print("Error: Name and executable path are required")
            return

        # Validate that exe file exists
        from pathlib import Path
        exe_file = Path(exe_path)
        if not exe_file.exists():
            print(f"Warning: Executable does not exist at {exe_path}")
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
                    print(f"Warning: Could not read cover image {self._cover_path}: {e}")
            
            game_id = db.add_game(
                name=name,
                exe_path=str(exe_file.resolve()),
                args=self.args_input.text().strip(),
                workdir=self.workdir_input.text().strip() or "",
                saves_path=self.saves_path_input.text().strip() or "",
                cover=cover_blob,
            )
            print(f"Game added with ID: {game_id}")
        except Exception as e:
            print(f"Error adding game to database: {e}")
            return

        self.accept()  # This will close the dialog with Accepted result code

    def _on_cancel_clicked(self) -> None:
        """Reject and close the dialog."""
        self.reject()


# Note: The following lines were in original file as comments at end, now implemented above.