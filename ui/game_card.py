"""Game card widget — displays a single game with play button and stats."""

import subprocess
from pathlib import Path
from typing import Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QDesktopServices, QIcon, QPixmap, QFontMetrics, QImage, QColor, QPainter
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget, QSizePolicy
)

from ui.main_window import TRANSLATIONS


class GameCard(QFrame):
    """A card displaying a single game with icon, name, time, and play button."""

    clicked = Signal(int)  # game_id — emitted when user clicks "Play" or opens context menu actions
    deleted = Signal(int)  # game_id — emitted after successful deletion so main window can refresh grid
    edit_requested = Signal(int)  # game_id — emitted when user clicks "Edit" in context menu
    mod_profiles_requested = Signal(int)  # game_id — emitted when user opens mod profiles dialog
    favorite_toggled = Signal(int)  # game_id — emitted after user toggles the ★ favorite star
    notes_requested = Signal(int)  # game_id — emitted when user clicks "Screenshots & Notes" menu item

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)

        self.mod_profile_label = QLabel("")
        self.game_id: int = -1
        self.is_favorite: bool = False
        self.game_name: str = ""
        self.exe_path: str = ""
        self.args: str = ""
        self.workdir: str = ""
        self.language: str = "en"

        # UI elements
        self.icon_label = QLabel()
        self.name_label = QLabel()
        self.time_label = QLabel()
        self.last_played_label = QLabel()
        self.play_button = QPushButton(TRANSLATIONS[self.language]["play_button"])
        self.warning_icon = QLabel("")  # TODO: use actual warning icon

        self._setup_ui()

    def _t(self) -> dict:
        return TRANSLATIONS.get(self.language, TRANSLATIONS["en"])

    def _setup_ui(self) -> None:
        """Initialize the card layout."""
        self.setFrameStyle(QFrame.StyledPanel | QFrame.Raised)
        
        # Fixed size per spec (220x290) with QSizePolicy.Fixed to prevent stretching/shrinking
        fixed_width = 220
        fixed_height = 290
        
        self.setFixedSize(fixed_width, fixed_height)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)

        # Dark theme styling with rounded corners and gradient background for header area
        self.setStyleSheet("""
            GameCard {
                background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #3d425a, stop:1 #24262e);
                border-radius: 8px;
            }
        """)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # === TOP SECTION: Cover/Icon area (height ~180px per spec) ===
        header_area = QFrame()
        header_area.setFixedHeight(180)
        header_area.setStyleSheet("""
            background-color: qlineargradient(x1:0, y1:0, x2:0.3, y2:1, stop:0 #4a5178, stop:1 #2d3350);
            border-top-left-radius: 8px;
            border-top-right-radius: 8px;
        """)

        header_layout = QVBoxLayout(header_area)
        header_layout.setContentsMargins(0, 0, 0, 0)
        
        # Cover/icon display (centered, large size — will be scaled appropriately)
        self.icon_label.setFixedSize(220, 180)
        self.icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        header_layout.addWidget(self.icon_label, 1)

        # Favorite star button (top-right corner overlay on the cover area)
        self.favorite_button = QPushButton("☆", header_area)
        self.favorite_button.setFixedSize(32, 32)
        self.favorite_button.setToolTip("")
        self.favorite_button.setStyleSheet("""
            QPushButton {
                background-color: rgba(0, 0, 0, 90);
                color: #8b9dc3;
                border: none;
                border-radius: 16px;
                font-size: 18px;
                padding: 0px;
            }
            QPushButton:hover { background-color: rgba(0, 0, 0, 150); color: #FFD700; }
        """)
        self.favorite_button.clicked.connect(self._on_favorite_clicked)

        main_layout.addWidget(header_area)

        # === BOTTOM SECTION: Info + Buttons (remaining ~110px height) ===
        bottom_panel = QFrame()
        bottom_panel.setStyleSheet("""
            background-color: transparent;
            border-bottom-left-radius: 8px;
            border-bottom-right-radius: 8px;
        """)
        
        bottom_layout = QVBoxLayout(bottom_panel)
        bottom_layout.setContentsMargins(12, 8, 12, 12)
        bottom_layout.setSpacing(6)

        # Game name (bold, larger font, truncate if too long with ellipsis)
        self.name_label.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.name_label.setStyleSheet("font-size: 15px; font-weight: bold; color: white;")
        bottom_layout.addWidget(self.name_label)

        # Total playtime (smaller gray text, formatted as "0 мин" or "X.X ч")
        time_row = QHBoxLayout()
        self.time_label.setText(f"0 {self._t()['minutes']}")
        self.time_label.setStyleSheet("font-size: 12px; color: #8b9dc3; font-weight: normal;")
        time_row.addWidget(self.time_label)
        time_row.addStretch()
        
        # Warning icon (if exe/saves missing) - hidden by default, shown when needed
        warning_layout = QHBoxLayout()
        self.warning_icon.setText("⚠️")
        self.warning_icon.setToolTip("")
        warning_layout.addWidget(self.warning_icon)
        warning_layout.addStretch()
        
        bottom_layout.addLayout(time_row)

        # Active mod profile badge (hidden unless a profile is active)
        self.mod_profile_label.setVisible(False)
        self.mod_profile_label.setStyleSheet("font-size: 11px; color: #9ece6a;")
        bottom_layout.addWidget(self.mod_profile_label)

        # Last played date (optional — hidden if None)
        self.last_played_label.setVisible(False)
        self.last_played_label.setStyleSheet("font-size: 10px; color: #6b7db3;")
        bottom_layout.addWidget(self.last_played_label)

        # Button row at bottom: Play button + Menu (three dots)
        button_row = QHBoxLayout()
        
        # Play button (prominent, blue accent, changes to green indicator when running)
        self.play_button.setText(self._t()["play_button"])
        self.play_button.clicked.connect(lambda: self._on_play_clicked())
        self.play_button.setStyleSheet("""
            QPushButton {
                background-color: #7aa2f7;
                color: white;
                border: none;
                padding: 6px 16px;
                border-radius: 4px;
                font-weight: bold;
                font-size: 13px;
            }
            QPushButton:hover { background-color: #5a8de6; }
        """)
        
        button_row.addWidget(self.play_button)
        
        # Menu button (three dots, more subtle style for context actions)
        self.menu_button = QPushButton("⋮")
        self.menu_button.setFixedSize(24, 24)
        self.menu_button.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #8b9dc3;
                border: none;
                font-size: 16px;
                padding: 0px;
            }
            QPushButton:hover { 
                background-color: rgba(255,255,255,0.1);
                color: white;
            }
        """)
        
        # Connect menu button click to open context menu
        self.menu_button.clicked.connect(self._show_context_menu)
        
        button_row.addWidget(self.menu_button)

        bottom_layout.addLayout(button_row)

        main_layout.addWidget(bottom_panel)

    def resizeEvent(self, event) -> None:
        """Keep the favorite star pinned to the top-right corner of the card."""
        super().resizeEvent(event)
        if hasattr(self, "favorite_button"):
            self.favorite_button.move(self.width() - self.favorite_button.width() - 8, 8)

    def set_favorite(self, is_favorite: bool) -> None:
        """Update the star button appearance for favorite state."""
        self.is_favorite = is_favorite
        if is_favorite:
            self.favorite_button.setText("★")
            self.favorite_button.setStyleSheet("""
                QPushButton {
                    background-color: rgba(0, 0, 0, 90);
                    color: #FFD700;
                    border: none;
                    border-radius: 16px;
                    font-size: 18px;
                    padding: 0px;
                }
                QPushButton:hover { background-color: rgba(0, 0, 0, 150); }
            """)
        else:
            self.favorite_button.setText("☆")
            self.favorite_button.setStyleSheet("""
                QPushButton {
                    background-color: rgba(0, 0, 0, 90);
                    color: #8b9dc3;
                    border: none;
                    border-radius: 16px;
                    font-size: 18px;
                    padding: 0px;
                }
                QPushButton:hover { background-color: rgba(0, 0, 0, 150); color: #FFD700; }
            """)

    def _on_favorite_clicked(self) -> None:
        """Handle star click — persist via DB and notify main window."""
        try:
            from core.database import get_database

            new_state = get_database().toggle_favorite(self.game_id)
        except Exception as e:
            print(f"Error toggling favorite for game {self.game_id}: {e}")
            return
        self.set_favorite(new_state)
        tooltip_key = "favorite_tooltip_remove" if new_state else "favorite_tooltip_add"
        self.favorite_button.setToolTip(self._t().get(tooltip_key, ""))
        self.favorite_toggled.emit(self.game_id)

    def set_game_data(
        self,
        game_id: int,
        name: str,
        exe_path: str,
        args: str = "",
        workdir: str = "",
        cover_blob: bytes | None = None,
        icon_cache_path: str = "",
    ) -> None:
        """Populate the card with game data."""
        self.game_id = game_id
        self.game_name = name
        self.exe_path = exe_path
        self.args = args
        self.workdir = workdir

        self.name_label.setText(name)

        # Load cover or icon from cache
        pixmap: Optional[QPixmap] = None

        if cover_blob and len(cover_blob) > 0:
            pixmap = QPixmap()
            pixmap.loadFromData(cover_blob)
        elif icon_cache_path and Path(icon_cache_path).exists():
            # Load from extracted PNG cache (64x64 per spec)
            pixmap = QPixmap(icon_cache_path)

        if pixmap is None or pixmap.isNull():
            # Extract icon using core.icon_extractor as fallback before showing default placeholder
            try:
                from core.icon_extractor import get_icon_extractor

                extractor = get_icon_extractor()
                output_dir = Path("data") / "icons"
                extracted_path = extractor.extract_icon_from_exe(self.exe_path, output_dir)

                if extracted_path and extracted_path.exists():
                    pixmap = QPixmap(str(extracted_path))
            except Exception as e:
                print(f"Error extracting icon for {self.game_name}: {e}")

        if pixmap is None or pixmap.isNull():
            # Default placeholder — emoji fallback
            self.icon_label.setStyleSheet("")
            self.icon_label.setPixmap(QPixmap())
            self.icon_label.setText("🎮")
        else:
            self.icon_label.setText("")
            self.icon_label.setStyleSheet("")
            
            # Check if this is a custom cover (cover_blob present)
            has_custom_cover = cover_blob and len(cover_blob) > 0
            
            if has_custom_cover:
                # Custom cover: fill entire header area (220x180) with center-crop
                scaled_pixmap = pixmap.scaled(
                    220, 180,
                    Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                    Qt.TransformationMode.SmoothTransformation,
                )
                # Center-crop to exactly 220x180 so the cover fills the whole header
                x = (scaled_pixmap.width() - 220) // 2
                y = (scaled_pixmap.height() - 180) // 2
                scaled_pixmap = scaled_pixmap.copy(x, y, 220, 180)
            else:
                # No custom cover: build an "ambience" card — soft blurred icon-colored
                # background (220x180) with a sharp 88x88 icon centered on top.
                scaled_pixmap = self._build_ambience_icon(pixmap)

            self.icon_label.setPixmap(scaled_pixmap)

    def _build_ambience_icon(self, pixmap: QPixmap) -> QPixmap:
        """Compose a blurred ambient background from the icon colors + sharp icon overlay."""
        canvas = QPixmap(220, 180)
        canvas.fill(Qt.GlobalColor.transparent)

        painter = QPainter(canvas)
        try:
            # Blurred backdrop: downscale to 16x16 then stretch smoothly back up,
            # which averages icon colors into a soft ambient gradient.
            blurred = pixmap.scaled(
                16, 16,
                Qt.AspectRatioMode.IgnoreAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            painter.drawPixmap(0, 0, 220, 180, blurred)

            # Dark overlay to keep the sharp icon readable on top.
            painter.fillRect(0, 0, 220, 180, QColor(15, 18, 30, 140))
        finally:
            painter.end()

        # Sharp foreground icon: trim transparent padding, fit into 88x88, center it.
        trimmed = self._trim_transparent(pixmap)
        sharp = trimmed.scaled(
            88, 88,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        x = (220 - sharp.width()) // 2
        y = (180 - sharp.height()) // 2

        painter = QPainter(canvas)
        try:
            painter.drawPixmap(x, y, sharp)
        finally:
            painter.end()

        return canvas

    def _trim_transparent(self, pixmap: QPixmap, alpha_threshold: int = 10) -> QPixmap:
        """Trim empty transparent borders from a pixmap.
        
        Finds the bounding box of pixels with alpha > alpha_threshold and crops
        to that box, so small icons on large transparent canvases are cropped
        and can be scaled up to fill the target area.
        """
        image = pixmap.toImage().convertToFormat(QImage.Format.Format_ARGB32)
        if image.isNull():
            return pixmap

        width = image.width()
        height = image.height()

        min_x, min_y = width, height
        max_x, max_y = -1, -1

        for y in range(height):
            for x in range(width):
                alpha = (image.pixel(x, y) >> 24) & 0xFF
                if alpha > alpha_threshold:
                    if x < min_x:
                        min_x = x
                    if x > max_x:
                        max_x = x
                    if y < min_y:
                        min_y = y
                    if y > max_y:
                        max_y = y

        # No opaque pixels found — return original
        if max_x < 0 or max_y < 0:
            return pixmap

        # Already fully opaque bounding box — return original
        if min_x == 0 and min_y == 0 and max_x == width - 1 and max_y == height - 1:
            return pixmap

        cropped = image.copy(min_x, min_y, max_x - min_x + 1, max_y - min_y + 1)
        return QPixmap.fromImage(cropped)

    def update_stats(self, total_seconds: float, last_played_iso: str | None = None) -> None:
        """Update playtime and last played display."""
        t = self._t()
        # Format time as "X ч Y мин" or just minutes if < 60
        hours = int(total_seconds // 3600)
        minutes = int((total_seconds % 3600) // 60)

        if hours > 0:
            self.time_label.setText(f"{hours} {t['hours']} {minutes} {t['minutes']}")
        else:
            self.time_label.setText(f"{minutes} {t['minutes']}")

        # Update last played date (ISO string → human-readable)
        if last_played_iso:
            try:
                from datetime import datetime, timezone

                dt = datetime.fromisoformat(last_played_iso.replace("Z", "+00:00"))
                formatted_date = dt.strftime("%d.%m.%Y %H:%M")
                self.last_played_label.setText(f"{t['last_played_prefix']}{formatted_date}")
                self.last_played_label.setVisible(True)
            except Exception as e:
                print(f"Error formatting date {last_played_iso}: {e}")

    def set_missing_exe_warning(self, missing_paths: list[str]) -> None:
        """Show warning icon if exe or saves path is missing."""
        if len(missing_paths) > 0:
            self.warning_icon.setText("⚠️")
            tooltip_text = "\n".join(f"{self._t()['missing_prefix']}{p}" for p in missing_paths)
            self.warning_icon.setToolTip(tooltip_text)

    def enable_play_button(self, enabled: bool) -> None:
        """Enable/disable the play button based on file existence."""
        self.play_button.setEnabled(enabled)
        if not enabled:
            self.play_button.setText(self._t()["no_access"])

    def set_active_mod_profile(self, profile_name: str | None) -> None:
        """Show or hide the active mod profile badge on the card."""
        if profile_name:
            self.mod_profile_label.setText(f"🧩 {profile_name}")
            self.mod_profile_label.setVisible(True)
        else:
            self.mod_profile_label.setVisible(False)

    def _on_play_clicked(self) -> None:
        """Handle play button click — emit signal for main window to handle launch logic."""
        self.clicked.emit(self.game_id)

    def _show_context_menu(self) -> None:
        """Show context menu with edit/delete options when user clicks three-dot button."""
        from PySide6.QtWidgets import QMenu
        
        # Create and style the popup menu (dark theme matching card)
        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu { 
                background-color: #2d3350; 
                color: white; 
                border: 1px solid #4a5178;
                padding: 4px;
            }
            QMenu::item:selected { background-color: #3d425a; }
        """)
        
        # Edit action — emit edit_requested so main window opens edit dialog
        edit_action = menu.addAction(self._t()["edit_action"], self._on_edit_clicked)
        
        # Delete action — call main window handler to remove from DB + refresh grid
        delete_action = menu.addAction(self._t()["delete_action"], self._on_delete_clicked)

        # Mod profiles action — emit signal so main window opens the dialog
        t = self._t()
        mod_profiles_label = t.get("mod_profiles_action", "🧩 Mod Profiles")
        menu.addAction(mod_profiles_label, lambda: self.mod_profiles_requested.emit(self.game_id))

        # Screenshots & Notes action — open gallery/notes dialog
        notes_label = t.get("notes_action", "📸 Screenshots & Notes")
        menu.addAction(notes_label, lambda: self.notes_requested.emit(self.game_id))
        
        # Show menu at mouse position (relative to card widget, not screen coords)
        from PySide6.QtCore import QPoint
        
        pos = self.menu_button.mapToGlobal(QPoint(0, 24))  # Position below the button
        menu.exec(pos)

    def _on_edit_clicked(self) -> None:
        """Handle edit action — emit signal so main window opens edit dialog."""
        self.edit_requested.emit(self.game_id)

    def _on_delete_clicked(self) -> None:
        """Handle delete action — remove game from database and refresh UI."""
        from PySide6.QtWidgets import QMessageBox
        
        t = self._t()
        reply = QMessageBox.question(
            self,
            t["delete_title"],
            t["delete_confirm"].format(name=self.game_name),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,  # Default focus on No for safety
        )

        if reply == QMessageBox.StandardButton.Yes:
            try:
                from core.database import get_database
                
                db = get_database()
                
                # Check if game exists first
                game = db.get_game_by_id(self.game_id)
                if not game:
                    raise ValueError(f"Game ID {self.game_id} not found")
                
                success = db.delete_game(self.game_id)
                
                if success:
                    print(f"Game '{self.game_name}' deleted successfully (ID: {self.game_id}")
                    
                    # Notify main window to remove card from grid and refresh stats
                    self.deleted.emit(self.game_id)  # Signal for external handler
                    
                else:
                    QMessageBox.warning(
                        self, 
                        t["delete_error_title"], 
                        t["delete_error"].format(name=self.game_name)
                    )
                    
            except Exception as e:
                print(f"Error deleting game {self.game_id}: {e}")
                QMessageBox.critical(
                    self, 
                    t["critical_error_title"], 
                    t["critical_error"].format(error=str(e))
                )


# TODO: Context menu (right-click): Edit / Delete / Open saves folder