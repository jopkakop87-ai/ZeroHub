"""Semi-transparent in-game HUD overlay toggled by the global Alt+H hotkey."""

import logging
from datetime import datetime
from pathlib import Path
from typing import Optional

from PySide6.QtCore import Qt, QTimer, QPoint, QPropertyAnimation, Property, QEasingCurve
from PySide6.QtGui import QColor, QPainter, QFont
from PySide6.QtWidgets import (
    QApplication, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget,
)

import time


SCREENSHOT_DIR = Path("data/screenshots")


class GameOverlayWindow(QWidget):
    """Frameless always-on-top HUD showing game info, clock and hardware stats.

    Hidden by default; `toggle_overlay()` fades it in/out smoothly.
    """

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)

        self.logger = logging.getLogger(__name__)
        self._game_id: Optional[int] = None
        self._game_name: str = "ZeroHub HUD"
        self._session_start: Optional[datetime] = None
        self._last_stats: dict = {}
        self._restore_after_screenshot: bool = False
        self._last_toggle_time: float = 0.0

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setMouseTracking(False)

        # Fade animation on window opacity (0..1)
        self._opacity = 0.0
        self._fade_anim = QPropertyAnimation(self, b"overlayOpacity", self)
        self._fade_anim.setDuration(200)
        self._fade_anim.setEasingCurve(QEasingCurve.Type.InOutQuad)
        self._fade_anim.finished.connect(self._on_fade_finished)

        self._build_ui()
        self._reposition_top_center()

        # Session timer / clock refresh
        self._clock_timer = QTimer(self)
        self._clock_timer.setInterval(1000)
        self._clock_timer.timeout.connect(self._refresh_time_labels)

        self.hide()  # hidden by default per spec

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 12, 16, 12)
        root.setSpacing(8)

        top_row = QHBoxLayout()

        self.game_label = QLabel("ZeroHub HUD")
        self.game_label.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
        self.game_label.setStyleSheet("color: #c0caf5; background: transparent;")

        self.session_timer_label = QLabel("00:00:00")
        self.session_timer_label.setStyleSheet(
            "color: #9ece6a; font-family: 'Consolas', monospace; font-size: 13px; background: transparent;"
        )

        top_row.addWidget(self.game_label)
        top_row.addStretch()
        top_row.addWidget(self.session_timer_label)
        root.addLayout(top_row)

        self.stats_label = QLabel("--:--   GPU -- / CPU --")
        self.stats_label.setStyleSheet(
            "color: #7aa2f7; font-family: 'Consolas', monospace; font-size: 13px; background: transparent;"
        )
        root.addWidget(self.stats_label)

        buttons_row = QHBoxLayout()
        buttons_row.setSpacing(8)

        self.screenshot_button = QPushButton("📸 Screenshot")
        self.screenshot_button.setStyleSheet(
            "QPushButton { background-color: #7aa2f7; color: white; border: none;"
            " padding: 6px 14px; border-radius: 4px; font-weight: bold; }"
            "QPushButton:hover { background-color: #5a8de6; }"
        )
        self.screenshot_button.clicked.connect(self._take_screenshot)

        self.close_game_button = QPushButton("✖ Close Game")
        self.close_game_button.setStyleSheet(
            "QPushButton { background-color: #f7768e; color: white; border: none;"
            " padding: 6px 14px; border-radius: 4px; font-weight: bold; }"
            "QPushButton:hover { background-color: #e05a75; }"
        )
        self.close_game_button.clicked.connect(self._on_close_game_clicked)
        self.close_game_button.setEnabled(False)

        buttons_row.addWidget(self.screenshot_button)
        buttons_row.addWidget(self.close_game_button)
        buttons_row.addStretch()
        root.addLayout(buttons_row)

        # Notification label ("Saved!" etc.)
        self.notification_label = QLabel("")
        self.notification_label.setStyleSheet("color: #e0af68; background: transparent; font-size: 12px;")
        self.notification_label.hide()
        root.addWidget(self.notification_label)

    def _overlay_opacity_fget(self) -> float:
        return self._opacity

    def _overlay_opacity_fset(self, value: float) -> None:
        self._opacity = value
        self.setWindowOpacity(value if value > 0.01 else 0.0)
        self.update()

    overlayOpacity = Property(float, _overlay_opacity_fget, _overlay_opacity_fset)

    def paintEvent(self, event) -> None:  # noqa: N802 (Qt signature)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setBrush(QColor(15, 18, 30, 220))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(self.rect(), 10, 10)

    def _reposition_top_center(self) -> None:
        screen = QApplication.primaryScreen()
        if not screen:
            return
        geo = screen.availableGeometry()
        self.adjustSize()
        x = geo.x() + (geo.width() - self.width()) // 2
        y = geo.y() + 16
        self.move(QPoint(x, y))

    def toggle_overlay(self) -> None:
        """Smoothly show or hide the overlay (debounced against rapid double-press)."""
        now = time.monotonic()
        if now - self._last_toggle_time < 0.35:
            return
        self._last_toggle_time = now

        if self.isVisible():
            self._fade_anim.stop()
            self._fade_anim.setStartValue(self.windowOpacity())
            self._fade_anim.setEndValue(0.0)
            self._fade_anim.start()
        else:
            self._reposition_top_center()
            self.setWindowOpacity(0.0)
            self.show()
            self._refresh_time_labels()
            self._fade_anim.stop()
            self._fade_anim.setStartValue(self.windowOpacity())
            self._fade_anim.setEndValue(1.0)
            self._clock_timer.start()
            self._fade_anim.start()

    def _on_fade_finished(self) -> None:
        """Hide the overlay only after a fade-out animation (not fade-in)."""
        if self._fade_anim.endValue() == 0.0:
            self.hide()
            self._clock_timer.stop()

    def set_active_game(self, game_id: Optional[int], name: str = "") -> None:
        """Update the tracked game; starts the session timer when a game begins."""
        if game_id is None:
            self._game_id = None
            self._game_name = "ZeroHub HUD"
            self._session_start = None
            self.close_game_button.setEnabled(False)
        else:
            self._game_id = game_id
            self._game_name = name or f"Game #{game_id}"
            self._session_start = datetime.now()
            self.close_game_button.setEnabled(True)
        self.game_label.setText(self._game_name)

    def update_stats(self, stats: dict) -> None:
        """Live GPU/CPU line from SystemMonitor.stats_updated."""
        self._last_stats = stats or {}
        self._refresh_time_labels()

    def _refresh_time_labels(self) -> None:
        now = datetime.now()
        clock_text = now.strftime("%H:%M")

        parts = [clock_text]
        gpu_load = self._last_stats.get("gpu_load")
        gpu_temp = self._last_stats.get("gpu_temp")
        cpu_percent = self._last_stats.get("cpu_percent")
        if gpu_load is not None and gpu_temp is not None:
            parts.append(f"GPU {gpu_load}%/{gpu_temp}\u00b0C")
        else:
            parts.append("GPU n/a")
        parts.append(f"CPU {cpu_percent}%" if cpu_percent is not None else "CPU n/a")
        self.stats_label.setText("   |   ".join(parts))

        if self._session_start is not None:
            elapsed = int((now - self._session_start).total_seconds())
            h, rem = divmod(elapsed, 3600)
            m, s = divmod(rem, 60)
            self.session_timer_label.setText(f"{h:02d}:{m:02d}:{s:02d}")
        else:
            self.session_timer_label.setText("00:00:00")

    def _take_screenshot(self) -> None:
        """Hide overlay briefly, grab the screen, save PNG under data/screenshots/<game_id>/."""
        self.hide()  # hide instantly so the HUD isn't in the shot
        QApplication.processEvents()
        self._restore_after_screenshot = True
        QTimer.singleShot(150, self._grab_screen_after_hide)

    def _grab_screen_after_hide(self) -> None:
        try:
            stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            folder_id = str(self._game_id) if self._game_id is not None else "none"
            out_dir = SCREENSHOT_DIR / folder_id
            out_dir.mkdir(parents=True, exist_ok=True)
            path = out_dir / f"screenshot_{stamp}.png"

            screen = QApplication.primaryScreen()
            pixmap = screen.grabWindow(0)  # type: ignore[union-attr]
            if not pixmap.save(str(path), "PNG"):
                raise IOError("pixmap.save returned False")
            self.logger.info(f"Screenshot saved: {path}")
        except Exception as e:
            self.logger.error(f"Screenshot failed: {e}")

        # Re-show overlay with a short notification.
        if not self._restore_after_screenshot:
            return
        self.setWindowOpacity(0.0)
        self.show()
        self._fade_anim.stop()
        self._fade_anim.setStartValue(self.windowOpacity())
        self._fade_anim.setEndValue(1.0)
        self._clock_timer.start()
        self._fade_anim.start()
        self.notification_label.setText("Saved!")
        self.notification_label.show()
        QTimer.singleShot(2000, self.notification_label.hide)

    def _on_close_game_clicked(self) -> None:
        """Terminate the currently active game process."""
        if self._game_id is None:
            return
        try:
            import psutil

            tracker = None
            try:
                from core.tracker import get_tracker

                tracker = get_tracker()
            except RuntimeError:
                pass

            killed = False
            sessions = getattr(tracker, "_active_sessions", {}) if tracker else {}
            info = sessions.get(self._game_id)
            pids = [info["pid"]] if info and info.get("pid") else []

            for pid in list(pids):
                try:
                    psutil.Process(pid).terminate()
                    killed = True
                except Exception as e:
                    self.logger.debug(f"Could not terminate PID {pid}: {e}")

            if not killed:
                self.notification_label.setText("No running game process")
                self.notification_label.show()
                QTimer.singleShot(2000, self.notification_label.hide)
        except Exception as e:
            self.logger.error(f"Close Game failed: {e}")