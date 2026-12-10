"""Game screenshots gallery and notes dialog (en/ru)."""

import os
import subprocess
from pathlib import Path
from typing import Optional

from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QDialog, QTabWidget, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QListWidget, QListWidgetItem, QTextEdit, QFileDialog, QMessageBox, QApplication,
)


SCREENSHOT_DIR = Path("data/screenshots")

TRANSLATIONS = {
    "en": {
        "tab_screenshots": "📸 Screenshots",
        "tab_notes": "📝 Notes",
        "empty_hint": "No screenshots yet. Press Alt+H in-game to capture!",
        "btn_open_folder": "Open Folder",
        "btn_delete": "Delete",
        "notes_placeholder": "Write your notes here...",
        "btn_save_notes": "Save Notes",
        "notes_saved": "Notes saved!",
    },
    "ru": {
        "tab_screenshots": "📸 Скриншоты",
        "tab_notes": "📝 Заметки",
        "empty_hint": "Скриншотов пока нет. Нажмите Alt+H в игре, чтобы сделать снимок!",
        "btn_open_folder": "Открыть папку",
        "btn_delete": "Удалить",
        "notes_placeholder": "Пишите свои заметки здесь...",
        "btn_save_notes": "Сохранить заметки",
        "notes_saved": "Заметки сохранены!",
    },
}


class GameNotesDialog(QDialog):
    """Two-tab dialog: screenshots gallery + notes editor for a game."""

    def __init__(self, db, game_data: dict, language: str = "en", parent=None):
        super().__init__(parent)
        self.db = db
        self.game_id = game_data["id"]
        self.game_name = game_data.get("name", f"Game #{game_data['id']}")
        self.lang = language if language in TRANSLATIONS else "en"

        self.setWindowTitle(f"{self.game_name} — Screenshots & Notes")
        self.setMinimumSize(700, 500)

        layout = QVBoxLayout(self)

        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)

        # Tab 1: Screenshots
        self._build_screenshots_tab()
        # Tab 2: Notes
        self._build_notes_tab()

    def _t(self, key: str) -> str:
        return TRANSLATIONS[self.lang].get(key, key)

    def _build_screenshots_tab(self) -> None:
        tab = QWidget()
        layout = QVBoxLayout(tab)

        empty_label = QLabel(self._t("empty_hint"))
        empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_label.setStyleSheet("color: #7aa2f7; font-size: 14px; padding: 20px;")

        self.screenshot_list = QListWidget()
        self.screenshot_list.setIconSize(QSize(180, 120))
        self.screenshot_list.setViewMode(QListWidget.ViewMode.IconMode)
        self.screenshot_list.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.screenshot_list.setSpacing(12)
        self.screenshot_list.itemClicked.connect(self._on_screenshot_clicked)

        layout.addWidget(empty_label)
        layout.addWidget(self.screenshot_list)

        btn_row = QHBoxLayout()
        self.btn_open_folder = QPushButton(self._t("btn_open_folder"))
        self.btn_open_folder.clicked.connect(self._open_folder)
        self.btn_delete = QPushButton(self._t("btn_delete"))
        self.btn_delete.clicked.connect(self._delete_screenshot)
        btn_row.addWidget(self.btn_open_folder)
        btn_row.addWidget(self.btn_delete)
        btn_row.addStretch()
        layout.addLayout(btn_row)

        self.tabs.addTab(tab, self._t("tab_screenshots"))
        self._load_screenshots(empty_label)

    def _build_notes_tab(self) -> None:
        tab = QWidget()
        layout = QVBoxLayout(tab)

        self.notes_text = QTextEdit()
        self.notes_text.setPlaceholderText(self._t("notes_placeholder"))
        layout.addWidget(self.notes_text)

        btn_row = QHBoxLayout()
        self.btn_save = QPushButton(self._t("btn_save_notes"))
        self.btn_save.clicked.connect(self._save_notes)
        btn_row.addStretch()
        btn_row.addWidget(self.btn_save)
        layout.addLayout(btn_row)

        self.tabs.addTab(tab, self._t("tab_notes"))
        self._load_notes()

    def _get_screenshot_dir(self) -> Path:
        return SCREENSHOT_DIR / str(self.game_id)

    def _load_screenshots(self, empty_label: QLabel) -> None:
        folder = self._get_screenshot_dir()
        if not folder.exists():
            empty_label.show()
            self.screenshot_list.hide()
            return

        files = sorted(folder.glob("*.png")) + sorted(folder.glob("*.jpg"))
        if not files:
            empty_label.show()
            self.screenshot_list.hide()
            return

        empty_label.hide()
        self.screenshot_list.show()
        self.screenshot_list.clear()

        for f in files:
            pixmap = QPixmap(str(f))
            if pixmap.isNull():
                continue
            item = QListWidgetItem(self.screenshot_list)
            item.setData(Qt.ItemDataRole.UserRole, str(f))
            icon_pixmap = pixmap.scaled(180, 120, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            from PySide6.QtGui import QIcon

            item.setIcon(QIcon(icon_pixmap))
            item.setToolTip(f.name)

    def _on_screenshot_clicked(self, item: QListWidgetItem) -> None:
        path = item.data(Qt.ItemDataRole.UserRole)
        if not path or not Path(path).exists():
            return
        # Open full-size in default viewer (Windows: start file)
        try:
            os.startfile(path)  # type: ignore[attr-defined]
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Cannot open screenshot:\n{e}")

    def _open_folder(self) -> None:
        folder = self._get_screenshot_dir()
        folder.mkdir(parents=True, exist_ok=True)
        try:
            subprocess.Popen(["explorer", str(folder)])
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Cannot open folder:\n{e}")

    def _delete_screenshot(self) -> None:
        items = self.screenshot_list.selectedItems()
        if not items:
            return
        confirm = QMessageBox.question(
            self,
            "Delete",
            f"Delete {len(items)} screenshot(s)?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if confirm != QMessageBox.StandardButton.Yes:
            return

        for item in items:
            path = item.data(Qt.ItemDataRole.UserRole)
            try:
                Path(path).unlink()
            except Exception as e:
                self.parent().logger.warning(f"Cannot delete {path}: {e}")

        empty_label = self.tabs.widget(0).findChild(QLabel)
        if empty_label:
            self._load_screenshots(empty_label)

    def _load_notes(self) -> None:
        notes = self.db.get_game_notes(self.game_id)
        self.notes_text.setPlainText(notes)

    def _save_notes(self) -> None:
        text = self.notes_text.toPlainText()
        success = self.db.save_game_notes(self.game_id, text)
        if success:
            QMessageBox.information(self, "Success", self._t("notes_saved"))
        else:
            QMessageBox.warning(self, "Error", "Failed to save notes.")