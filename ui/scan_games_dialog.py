"""Dialog for scanning local drives and bulk-adding found games."""

import logging
from pathlib import Path
from typing import Optional

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import (
    QCheckBox, QDialog, QFileDialog, QHBoxLayout, QLabel, QListWidget,
    QListWidgetItem, QPushButton, QVBoxLayout, QProgressBar, QWidget,
)

logger = logging.getLogger(__name__)

TRANSLATIONS = {
    "en": {
        "title": "Scan for Installed Games",
        "scanning": "Scanning drives...",
        "add_folder_button": "+ Add Folder...",
        "select_all_button": "Select All",
        "deselect_all_button": "Deselect All",
        "auto_fetch_covers": "Auto-fetch Steam covers",
        "add_selected_button": "Add Selected",
        "cancel_button": "Cancel",
        "found_label": "Found {count} games:",
        "nothing_found": "No installed games found.",
        "select_folder_title": "Select Games Folder",
    },
    "ru": {
        "title": "Поиск установленных игр",
        "scanning": "Сканирование дисков...",
        "add_folder_button": "+ Добавить папку...",
        "select_all_button": "Выбрать все",
        "deselect_all_button": "Снять выделение",
        "auto_fetch_covers": "Автопоиск обложек в Steam",
        "add_selected_button": "Добавить выбранные",
        "cancel_button": "Отмена",
        "found_label": "Найдено игр: {count}",
        "nothing_found": "Установленные игры не найдены.",
        "select_folder_title": "Выберите папку с играми",
    },
}


class ScanThread(QThread):
    """Background thread that runs the game scanner."""

    finished_scan = Signal(list)
    progress = Signal(str)

    def __init__(self, custom_dirs: list[str] | None, already_added_paths: set[str], parent=None):
        super().__init__(parent)
        self.custom_dirs = custom_dirs or []
        self.already_added_paths = already_added_paths or set()

    def run(self) -> None:
        from core.game_scanner import scan_installed_games
        try:
            games = scan_installed_games(
                custom_dirs=self.custom_dirs,
                already_added_paths=self.already_added_paths,
            )
        except Exception as e:
            logger.error(f"Scan failed: {e}")
            games = []
        self.finished_scan.emit(games)


class ScanGamesDialog(QDialog):

    def __init__(self, db, cover_fetcher=None, language: str = "en", parent: Optional[QWidget] = None):
        super().__init__(parent)

        self.db = db
        self.cover_fetcher = cover_fetcher
        self.language = language if language in TRANSLATIONS else "en"

        self.setWindowTitle(self._t("title"))
        self.setMinimumSize(520, 480)

        self.custom_dirs: list[str] = []
        self.found_games: list[dict] = []
        self._scan_thread: Optional[ScanThread] = None

        self.status_label = QLabel(self._t("scanning"))
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 0)  # busy indicator while scanning

        self.games_list = QListWidget()
        self.games_list.setSelectionMode(QListWidget.SelectionMode.NoSelection)

        auto_fetch_layout = QHBoxLayout()
        self.auto_fetch_check = QCheckBox(self._t("auto_fetch_covers"))
        self.auto_fetch_check.setChecked(True)
        auto_fetch_layout.addWidget(self.auto_fetch_check)
        auto_fetch_layout.addStretch()

        controls_layout = QHBoxLayout()
        self.add_folder_button = QPushButton(self._t("add_folder_button"))
        self.select_all_button = QPushButton(self._t("select_all_button"))
        self.deselect_all_button = QPushButton(self._t("deselect_all_button"))
        controls_layout.addWidget(self.add_folder_button)
        controls_layout.addWidget(self.select_all_button)
        controls_layout.addWidget(self.deselect_all_button)
        controls_layout.addStretch()

        buttons_layout = QHBoxLayout()
        buttons_layout.addStretch()
        self.add_selected_button = QPushButton(self._t("add_selected_button"))
        self.cancel_button = QPushButton(self._t("cancel_button"))
        buttons_layout.addWidget(self.add_selected_button)
        buttons_layout.addWidget(self.cancel_button)

        layout = QVBoxLayout(self)
        layout.addWidget(self.status_label)
        layout.addWidget(self.progress_bar)
        layout.addWidget(self.games_list, 1)
        layout.addLayout(auto_fetch_layout)
        layout.addLayout(controls_layout)
        layout.addLayout(buttons_layout)

        self.add_folder_button.clicked.connect(self._on_add_folder)
        self.select_all_button.clicked.connect(lambda: self._set_all_checked(True))
        self.deselect_all_button.clicked.connect(lambda: self._set_all_checked(False))
        self.add_selected_button.clicked.connect(self._on_add_selected)
        self.cancel_button.clicked.connect(self.reject)

        self.start_scan()

    def _t(self, key: str) -> str:
        return TRANSLATIONS[self.language].get(key, TRANSLATIONS["en"].get(key, key))

    def start_scan(self) -> None:
        already_added = set()
        try:
            for game in self.db.get_all_games():
                if game.get("exe_path"):
                    already_added.add(str(game["exe_path"]).lower())
        except Exception as e:
            logger.warning(f"Could not load existing games: {e}")

        self.games_list.clear()
        self.status_label.setText(self._t("scanning"))
        self.progress_bar.setVisible(True)
        self.add_selected_button.setEnabled(False)

        self._scan_thread = ScanThread(self.custom_dirs, already_added, parent=self)
        self._scan_thread.finished_scan.connect(self._on_scan_finished)
        self._scan_thread.start()

    def _on_scan_finished(self, games: list[dict]) -> None:
        self.found_games = games
        self.progress_bar.setVisible(False)
        self.games_list.clear()

        if not games:
            self.status_label.setText(self._t("nothing_found"))
            return

        self.status_label.setText(self._t("found_label").format(count=len(games)))
        for game in games:
            list_item = QListWidgetItem(f"{game['title']} — {game['exe_path']}")
            list_item.setToolTip(f"{game['exe_path']}\n{game['workdir']}")
            list_item.setFlags(list_item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            list_item.setCheckState(Qt.CheckState.Checked)
            list_item.setData(Qt.ItemDataRole.UserRole, game)
            self.games_list.addItem(list_item)

        self.add_selected_button.setEnabled(True)

    def _set_all_checked(self, checked: bool) -> None:
        state = Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked
        for i in range(self.games_list.count()):
            item = self.games_list.item(i)
            if item is not None:
                item.setCheckState(state)

    def _on_add_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, self._t("select_folder_title"))
        if not folder or folder in self.custom_dirs:
            return
        self.custom_dirs.append(folder)
        self.start_scan()

    def _on_add_selected(self) -> None:
        selected: list[dict] = []
        for i in range(self.games_list.count()):
            item = self.games_list.item(i)
            if item is not None and item.checkState() == Qt.CheckState.Checked:
                game = item.data(Qt.ItemDataRole.UserRole)
                if isinstance(game, dict):
                    selected.append(game)

        fetch_covers = self.auto_fetch_check.isChecked()

        for game in selected:
            cover_blob = None
            if fetch_covers and self.cover_fetcher is not None:
                try:
                    cover_path = self.cover_fetcher.fetch_cover(game["title"])
                    if cover_path:
                        with open(cover_path, "rb") as f:
                            cover_blob = f.read()
                except Exception as e:
                    logger.warning(f"Cover fetch failed for '{game['title']}': {e}")

            try:
                self.db.add_game(
                    name=game["title"],
                    exe_path=game["exe_path"],
                    workdir=game["workdir"],
                    cover=cover_blob,
                )
            except Exception as e:
                logger.warning(f"Could not add game '{game['title']}': {e}")

        self.accept()