"""Cover fetcher module for ZeroHub v0.6.0.

Searches Steam for game covers by name and downloads vertical posters.
"""

import hashlib
import re
from pathlib import Path
from typing import Optional
from urllib.parse import quote_plus

import requests


class CoverFetcher:
    """Fetches game cover images from Steam."""

    STEAM_SEARCH_URL = "https://store.steampowered.com/api/storesearch/?term={query}&l=english&cc=US"
    STEAM_COVER_URL = "https://cdn.cloudflare.steamstatic.com/steam/apps/{app_id}/library_600x900.jpg"
    STEAM_HEADER_URL = "https://cdn.cloudflare.steamstatic.com/steam/apps/{app_id}/header.jpg"

    def __init__(self, output_dir: str = "data/covers"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        })

    def _get_cache_path(self, game_name: str) -> Path:
        """Generate cache filename from game name hash."""
        name_hash = hashlib.md5(game_name.lower().encode()).hexdigest()[:12]
        return self.output_dir / f"{name_hash}.jpg"

    def search_steam_app_id(self, game_name: str) -> Optional[int]:
        """Search Steam store for game and return first matching app ID."""
        try:
            url = self.STEAM_SEARCH_URL.format(query=quote_plus(game_name))
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            
            data = response.json()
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
                response = self.session.get(url, timeout=15)
                response.raise_for_status()
                
                # Save to cache
                with open(cache_path, "wb") as f:
                    f.write(response.content)
                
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