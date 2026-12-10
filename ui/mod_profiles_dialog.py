"""Mod profiles management dialog for ZeroHub."""

import os
from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog, QFileDialog, QHBoxLayout, QInputDialog, QLabel, QListWidget, QListWidgetItem,
    QMessageBox, QPushButton, QVBoxLayout
)


TRANSLATIONS = {
    "en": {
        "title": "Mod Profiles — {name}",
        "vanilla": "Vanilla (No Mods)",
        "new_profile": "+ New Profile",
        "open_folder": "Open Folder",
        "delete": "Delete",
        "apply_close": "Apply & Close",
        "profile_name_prompt": "Profile name:",
        "profile_name_title": "New Mod Profile",
        "empty_name": "Profile name cannot be empty.",
        "delete_confirm": "Delete profile '{name}'?\nThe mod files will be removed and rolled back if it was active.",
        "no_selection": "Select a profile first.",
        "install_zip": "📦 Install from ZIP",
        "zip_install_ok": "Installed {count} file(s) into profile '{name}'.",
        "zip_install_empty": "The selected archive is empty.",
        "zip_install_error": "Could not install the archive: {error}",
    },
    "ru": {
        "title": "Профили модов — {name}",
        "vanilla": "Vanilla (Без модов)",
        "new_profile": "+ Новый профиль",
        "open_folder": "Открыть папку",
        "delete": "Удалить",
        "apply_close": "Применить и закрыть",
        "profile_name_prompt": "Название профиля:",
        "profile_name_title": "Новый профиль модов",
        "empty_name": "Название профиля не может быть пустым.",
        "delete_confirm": "Удалить профиль '{name}'?\nФайлы модов будут удалены, а активные файлы откачены.",
        "no_selection": "Сначала выберите профиль.",
        "install_zip": "📦 Установить из ZIP",
        "zip_install_ok": "Установлено файлов: {count} в профиль '{name}'.",
        "zip_install_empty": "Выбранный архив пуст.",
        "zip_install_error": "Не удалось установить архив: {error}",
    },
}


class ModProfilesDialog(QDialog):
    """Dialog for managing mod profiles of a single game."""

    def __init__(self, db, mod_manager, game_data: dict, language: str = "en", parent=None):
        super().__init__(parent)

        self.db = db
        self.mod_manager = mod_manager
        self.game_data = game_data
        self.language = language if language in TRANSLATIONS else "en"

        self.game_id: int = game_data["id"]
        self._game_dir: str = game_data.get("workdir") or os.path.dirname(game_data["exe_path"])

        t = self._t()
        title_text = t["title"].format(name=game_data.get("name", ""))
        self.setWindowTitle(title_text)
        self.resize(420, 380)

        layout = QVBoxLayout(self)

        title_label = QLabel(title_text)
        title_label.setStyleSheet("font-size: 15px; font-weight: bold; color: white;")
        layout.addWidget(title_label)

        self.profile_list = QListWidget()
        self.profile_list.itemDoubleClicked.connect(lambda _item: self._on_apply())
        layout.addWidget(self.profile_list, 1)

        button_row = QHBoxLayout()

        self.new_button = QPushButton(t["new_profile"])
        self.new_button.clicked.connect(self._on_new_profile)
        button_row.addWidget(self.new_button)

        self.open_folder_button = QPushButton(t["open_folder"])
        self.open_folder_button.clicked.connect(self._on_open_folder)
        button_row.addWidget(self.open_folder_button)

        self.delete_button = QPushButton(t["delete"])
        self.delete_button.clicked.connect(self._on_delete)
        button_row.addWidget(self.delete_button)

        self.install_zip_button = QPushButton(t["install_zip"])
        self.install_zip_button.clicked.connect(self._on_install_zip)
        button_row.addWidget(self.install_zip_button)

        layout.addLayout(button_row)

        apply_row = QHBoxLayout()
        apply_row.addStretch()
        self.apply_button = QPushButton(t["apply_close"])
        self.apply_button.clicked.connect(self._on_apply)
        apply_row.addWidget(self.apply_button)
        layout.addLayout(apply_row)

        self.reload_list()

    def _t(self) -> dict:
        return TRANSLATIONS.get(self.language, TRANSLATIONS["en"])

    # --- List handling ---

    @staticmethod
    def _item_profile_id(item) -> Optional[int]:
        """Return profile id from list item data (None = Vanilla)."""
        value = item.data(Qt.ItemDataRole.UserRole)
        if value in ("", None):
            return None
        return int(value)

    def reload_list(self, selected_id: Optional[int] = None) -> None:
        """Rebuild the profile list; Vanilla is always first."""
        t = self._t()
        active_profile = self.db.get_active_mod_profile(self.game_id)
        active_id = active_profile["id"] if active_profile else None

        current_row = self.profile_list.currentRow()
        self.profile_list.clear()

        vanilla_text = f"✓ {t['vanilla']}" if active_id is None else t["vanilla"]
        vanilla_item = QListWidgetItem(vanilla_text)
        vanilla_item.setData(Qt.ItemDataRole.UserRole, "")
        self.profile_list.addItem(vanilla_item)

        for profile in self.db.get_mod_profiles(self.game_id):
            text = f"✓ {profile['name']}" if profile["id"] == active_id else profile["name"]
            item = QListWidgetItem(text)
            item.setData(Qt.ItemDataRole.UserRole, str(profile["id"]))
            self.profile_list.addItem(item)

        # Restore selection where possible
        target_row = None
        if selected_id is not None:
            for row in range(self.profile_list.count()):
                item = self.profile_list.item(row)
                pid = self._item_profile_id(item)
                if (selected_id is None and pid is None) or pid == selected_id:
                    target_row = row
                    break
        elif 0 <= current_row < self.profile_list.count():
            target_row = current_row

        if target_row is not None:
            self.profile_list.setCurrentRow(target_row)

    def _selected_profile(self):
        """Return (profile_id_or_None, profile_name)."""
        item = self.profile_list.currentItem()
        if item is None:
            return None, ""
        pid = self._item_profile_id(item)
        text = item.text().removeprefix("✓ ").strip()
        return pid, text

    def _open_path(self, folder: str) -> None:
        try:
            os.startfile(folder)
        except OSError as e:
            print(f"Could not open folder {folder}: {e}")

    # --- Actions ---

    def _on_new_profile(self) -> None:
        t = self._t()
        name, ok = QInputDialog.getText(self, t["profile_name_title"], t["profile_name_prompt"])
        if not ok:
            return
        name = name.strip()
        if not name:
            QMessageBox.warning(self, t["profile_name_title"], t["empty_name"])
            return

        profile_id, folder_path = self.mod_manager.create_profile(self.game_id, name)
        self.reload_list(selected_id=profile_id)
        # Open the new profile folder so user can drop mod files into it right away
        self._open_path(folder_path)

    def _on_open_folder(self) -> None:
        pid, _name = self._selected_profile()
        if pid is None:
            self._open_path(self._game_dir)
        else:
            self._open_path(str(self.mod_manager.profile_dir(self.game_id, pid)))

    def _on_delete(self) -> None:
        t = self._t()
        pid, name = self._selected_profile()
        if pid is None:
            return  # Vanilla cannot be deleted

        reply = QMessageBox.question(
            self,
            t["delete"],
            t["delete_confirm"].format(name=name),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        try:
            self.mod_manager.delete_profile(self.game_id, pid, game_dir=self._game_dir)
        except ValueError as e:
            QMessageBox.warning(self, t["delete"], str(e))
            return
        except Exception as e:
            print(f"Error deleting profile {pid}: {e}")
            return

        self.reload_list()

    def _on_install_zip(self) -> None:
        t = self._t()
        pid, name = self._selected_profile()
        if pid is None or not name:
            QMessageBox.information(self, t["install_zip"], t["no_selection"])
            return

        zip_path, _filter = QFileDialog.getOpenFileName(
            self, t["install_zip"], "", "Archives (*.zip)"
        )
        if not zip_path:
            return

        try:
            count = self.mod_manager.install_zip_to_profile(self.game_id, pid, zip_path)
        except Exception as e:
            QMessageBox.warning(
                self, t["install_zip"], t["zip_install_error"].format(error=e)
            )
            return

        if count == 0:
            QMessageBox.information(self, t["install_zip"], t["zip_install_empty"])
        else:
            QMessageBox.information(
                self, t["install_zip"], t["zip_install_ok"].format(count=count, name=name)
            )

    def _on_apply(self) -> None:
        item = self.profile_list.currentItem()
        if item is None:
            QMessageBox.information(self, self._t()["apply_close"], self._t()["no_selection"])
            return

        pid, _name = self._selected_profile()
        try:
            self.mod_manager.deploy_profile(self.game_id, self._game_dir, pid)
        except Exception as e:
            print(f"Error deploying profile {pid}: {e}")
            return

        self.accept()