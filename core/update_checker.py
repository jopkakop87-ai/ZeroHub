"""Background GitHub release checker — silent, dependency-free update detection."""

import json
import logging
from typing import Optional, Tuple

from PySide6.QtCore import QThread, Signal


APP_VERSION = "2.0.0"
GITHUB_API_URL = (
    "https://api.github.com/repos/ZeroHub-Launcher/ZeroHub/releases/latest"
)
REQUEST_TIMEOUT_SEC = 4
USER_AGENT = {"User-Agent": "ZeroHub"}


def _parse_version(version_str: str) -> Tuple[int, ...]:
    """Parse '1.2.3' style version into a tuple of ints for comparison."""
    parts = []
    for chunk in version_str.split("."):
        digits = ""
        for ch in chunk:
            if ch.isdigit():
                digits += ch
            else:
                break
        parts.append(int(digits) if digits else 0)
    return tuple(parts)


class UpdateChecker(QThread):
    """QThread that checks GitHub latest release and emits update_available if newer."""

    update_available = Signal(str, str)  # (latest_version, release_url)

    def __init__(self, current_version: str = APP_VERSION, parent=None):
        super().__init__(parent)
        self.current_version = current_version
        self.logger = logging.getLogger(__name__)

    def run(self) -> None:
        """Fetch latest release tag; emit update_available only if strictly newer."""
        try:
            payload = self._fetch_latest_release()
            if not payload:
                return

            tag_name = (payload.get("tag_name") or "").strip()
            release_url = (payload.get("html_url") or "").strip()
            latest_version = tag_name.lstrip("vV")

            if not latest_version or not release_url:
                return

            if _parse_version(latest_version) > _parse_version(self.current_version):
                self.update_available.emit(latest_version, release_url)

        except Exception as e:
            # Silent by design: network errors / API limits must never crash the app
            self.logger.debug(f"Update check skipped: {e}")

    def _fetch_latest_release(self) -> Optional[dict]:
        """Perform blocking HTTP request with timeout; returns parsed JSON or None."""
        import urllib.request

        req = urllib.request.Request(GITHUB_API_URL, headers=USER_AGENT)

        with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT_SEC) as resp:
            if resp.status != 200:
                return None
            data = json.loads(resp.read().decode("utf-8"))
            return data if isinstance(data, dict) else None