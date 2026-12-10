"""Cover fetcher module for ZeroHub v0.6.0.

Searches Steam for game covers by name and downloads vertical posters.
Uses only stdlib (urllib.request + ssl) so the PyInstaller .exe works
without requests/urllib3/chardet bundled dependencies.
"""

import hashlib
import json
import re
import ssl
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Optional


def _make_ssl_context() -> ssl.SSLContext:
    """Create a permissive SSL context (no cert verification) for the frozen exe."""
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    return ctx


class CoverFetcher:
    """Fetches game cover images from Steam."""

    STEAM_SEARCH_URL = "https://store.steampowered.com/api/storesearch/?term={query}&l=english&cc=US"
    STEAM_COVER_URL = "https://cdn.cloudflare.steamstatic.com/steam/apps/{app_id}/library_600x900.jpg"
    STEAM_HEADER_URL = "https://cdn.cloudflare.steamstatic.com/steam/apps/{app_id}/header.jpg"

    USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"

    def __init__(self, output_dir: str = "data/covers"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self._ssl_ctx = _make_ssl_context()

    def _get_cache_path(self, game_name: str) -> Path:
        """Generate cache filename from game name hash."""
        name_hash = hashlib.md5(game_name.lower().encode()).hexdigest()[:12]
        return self.output_dir / f"{name_hash}.jpg"

    def _http_get(self, url: str, timeout: int = 10) -> bytes:
        """GET url via urllib and return raw response body."""
        request = urllib.request.Request(url, headers={"User-Agent": self.USER_AGENT})
        with urllib.request.urlopen(request, timeout=timeout, context=self._ssl_ctx) as response:
            return response.read()

    def search_steam_app_id(self, game_name: str) -> Optional[int]:
        """Search Steam store for game and return first matching app ID."""
        try:
            url = self.STEAM_SEARCH_URL.format(query=urllib.parse.quote_plus(game_name))
            body = self._http_get(url, timeout=10)
            data = json.loads(body.decode("utf-8", errors="replace"))
            items = data.get("items", [])

            if items and len(items) > 0:
                app_id = items[0].get("id")
                if app_id:
                    return int(app_id)

            return None
        except Exception as e:
            print(f"Error searching Steam for '{game_name}': {e}")
            return None

    def download_cover(self, game_name: str, app_id: Optional[int] = None) -> Optional[str]:
        """Download cover image for game. Returns path to downloaded file or None."""
        cache_path = self._get_cache_path(game_name)

        # Return cached version if exists
        if cache_path.exists():
            return str(cache_path)

        # Use provided app_id or search for it
        if app_id is None:
            app_id = self.search_steam_app_id(game_name)

        if app_id is None:
            return None

        # Try vertical poster first, fallback to header
        for url_template in [self.STEAM_COVER_URL, self.STEAM_HEADER_URL]:
            try:
                url = url_template.format(app_id=app_id)
                content = self._http_get(url, timeout=15)

                # Save to cache
                with open(cache_path, "wb") as f:
                    f.write(content)

                return str(cache_path)
            except Exception as e:
                print(f"Error downloading cover from {url}: {e}")
                continue

        return None

    def fetch_cover(self, game_name: str, game_id: Optional[int] = None) -> Optional[str]:
        """Main entry point: fetch cover for game by name.

        Args:
            game_name: Name of the game to search for
            game_id: Optional game ID (unused currently, reserved for future use)

        Returns:
            Path to downloaded cover image or None if not found
        """
        return self.download_cover(game_name)


# Singleton instance
_fetcher: Optional[CoverFetcher] = None


def get_cover_fetcher() -> CoverFetcher:
    """Get or create singleton CoverFetcher instance."""
    global _fetcher
    if _fetcher is None:
        _fetcher = CoverFetcher()
    return _fetcher