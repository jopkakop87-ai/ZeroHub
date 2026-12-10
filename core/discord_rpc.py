"""Discord Rich Presence integration via pypresence — fully fault-tolerant."""

import logging
import time
from typing import Optional

DEFAULT_CLIENT_ID = "1315999999999999999"


class DiscordRPCManager:
    """Manages a Discord Rich Presence connection.

    Every IPC call is wrapped in try/except so the app never crashes when
    Discord is not installed, not running, or closes mid-session.
    """

    def __init__(self, client_id: Optional[str] = None):
        self.logger = logging.getLogger(__name__)
        self.client_id = client_id or DEFAULT_CLIENT_ID
        self._presence = None
        self._connected = False

    def connect(self) -> bool:
        """Attempt to connect to Discord IPC. Returns True on success."""
        try:
            from pypresence import Presence

            self._presence = Presence(self.client_id)
            self._presence.connect()
            self._connected = True
            self.logger.info("Discord RPC connected")
            return True
        except Exception as e:
            self._connected = False
            self._presence = None
            self.logger.debug(f"Discord RPC connect failed (Discord not running?): {e}")
            return False

    def update_presence(self, game_name: str, start_timestamp: Optional[int] = None) -> None:
        """Update presence to show the given game. Safe to call at any time."""
        try:
            if self._presence is None or not self._connected:
                if not self.connect():
                    return

            start = int(start_timestamp) if start_timestamp else int(time.time())
            self._presence.update(
                details=f"Playing {game_name}",
                state="via ZeroHub",
                start=start,
            )
            self.logger.debug(f"Discord RPC updated: playing {game_name}")
        except Exception as e:
            # Connection may have dropped — mark as disconnected for lazy reconnect
            if "not connected" in str(e).lower() or "broken pipe" in str(e).lower():
                self._connected = False
            self.logger.debug(f"Discord RPC update failed (ignored): {e}")

    def clear_presence(self) -> None:
        """Clear the current presence. Safe if never connected."""
        try:
            if self._presence and self._connected:
                self._presence.clear()
                self.logger.debug("Discord RPC presence cleared")
        except Exception as e:
            self.logger.debug(f"Discord RPC clear failed (ignored): {e}")

    def close(self) -> None:
        """Close the IPC connection. Safe if never connected."""
        try:
            if self._presence and self._connected:
                self._presence.clear()
                self._presence.close()
                self.logger.info("Discord RPC closed")
        except Exception as e:
            self.logger.debug(f"Discord RPC close failed (ignored): {e}")
        finally:
            self._presence = None
            self._connected = False