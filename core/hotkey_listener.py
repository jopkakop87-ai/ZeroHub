"""Global hotkey listener (Alt + H) via Win32 RegisterHotKey bound to a hidden QWidget hwnd."""

import ctypes
import ctypes.wintypes
import logging
import sys
import time
from typing import Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QWidget


WM_HOTKEY = 0x0312
MOD_ALT = 0x0001
MOD_NOREPEAT = 0x4000
VK_H = 0x48
HOTKEY_ID = 1


class HotkeyListener(QWidget):
    """Registers a global Alt + H hotkey on a hidden 0x0 tool window's hwnd.

    WM_HOTKEY arrives through the widget's own nativeEvent, so no global event
    filter is needed — this is the most reliable approach for PySide6/Windows.
    Call `stop()` to unregister before shutdown; never destroy the widget itself.
    """

    hotkey_triggered = Signal()

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.logger = logging.getLogger(__name__)
        self._registered = False
        self._hwnd: int = 0
        self._last_trigger_time: float = 0.0

        self.setWindowFlags(Qt.WindowType.Tool)
        self.setFixedSize(0, 0)
        self.setWindowTitle("")
        # Hidden but NOT destroyed — the hwnd must stay alive for RegisterHotKey.
        self.hide()

    def nativeEvent(self, eventType, message):  # noqa: N802 (Qt signature)
        try:
            msg = ctypes.wintypes.MSG.from_address(int(message))  # type: ignore[attr-defined]
            if msg.message == WM_HOTKEY and msg.wParam == HOTKEY_ID:
                now = time.monotonic()
                if now - self._last_trigger_time < 0.35:
                    return True, 0
                self._last_trigger_time = now
                self.hotkey_triggered.emit()
                return True, 0
        except Exception as e:
            self.logger.debug(f"nativeEvent parse failed: {e}")
        return False, 0

    def start(self) -> bool:
        if sys.platform != "win32":
            self.logger.warning("Hotkeys only supported on Windows")
            return False
        if self._registered:
            return True
        try:
            self._hwnd = int(self.winId())
            user32 = ctypes.windll.user32  # type: ignore[attr-defined]
            ok = user32.RegisterHotKey(
                self._hwnd, HOTKEY_ID, MOD_ALT | MOD_NOREPEAT, VK_H
            )
            if not ok:
                err = ctypes.get_last_error() if hasattr(ctypes, "get_last_error") else 0
                self.logger.warning(
                    f"Failed to register Alt+H hotkey on hwnd={self._hwnd} (already taken? code={err})"
                )
                return False

            # Keep the tool window alive so its message loop receives WM_HOTKEY.
            # Tool windows are hidden from taskbar; show() with 0x0 size is invisible.
            self.show()
            self._registered = True
            self.logger.info(f"Alt+H hotkey registered successfully on hwnd={self._hwnd}")
            return True
        except Exception as e:
            self.logger.error(f"Hotkey registration failed: {e}")
            return False

    def stop(self) -> None:
        if not self._registered or sys.platform != "win32":
            return
        try:
            ctypes.windll.user32.UnregisterHotKey(self._hwnd, HOTKEY_ID)  # type: ignore[attr-defined]
            self.logger.info(f"Alt+H hotkey unregistered from hwnd={self._hwnd}")
        except Exception as e:
            self.logger.debug(f"UnregisterHotKey failed: {e}")
        finally:
            self._registered = False
            self._hwnd = 0