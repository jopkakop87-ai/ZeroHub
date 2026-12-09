"""Icon extraction from executables using ctypes (shell32.ExtractIconExW) with QFileIconProvider fallback."""

import ctypes
from ctypes import wintypes
from pathlib import Path
from typing import Optional

try:
    from PySide6.QtGui import QIcon, QPixmap
    from PySide6.QtWidgets import QFileIconProvider
    from PySide6.QtCore import QFileInfo
except ImportError:
    pass


class IconExtractor:
    """Extracts icons from .exe files and saves as PNG."""

    # Default icon for non-exe files (.bat, .ps1) or when extraction fails
    DEFAULT_ICON_PNG = b""  # TODO: embed a small default icon later

    def __init__(self):
        self.shell32 = ctypes.windll.shell32 if hasattr(ctypes, "windll") else None

    @staticmethod
    def _get_largest_icon_size(hicon_list: list[wintypes.HICON]) -> tuple[int, int]:
        """Get dimensions of the largest icon (rough estimate)."""
        # For simplicity, assume all are 32x32; could be enhanced with GetIconInfo()
        return (32, 32)

    def extract_icon_from_exe(
        self, exe_path: str | Path, output_dir: Path
    ) -> Optional[Path]:
        """Extract the largest icon from an executable and save as PNG.

        Args:
            exe_path: Path to .exe file
            output_dir: Directory where PNG should be saved (will create if needed)

        Returns:
            Path to saved PNG file, or None if extraction failed
        """
        # First try using Qt's QFileIconProvider as reliable fallback
        try:
            qfile_info = QFileInfo(str(exe_path))
            provider = QFileIconProvider()
            icon = provider.icon(qfile_info)
            
            if not icon.isNull():
                pixmap = icon.pixmap(64, 64)  # Large enough for card display
                
                output_dir.mkdir(parents=True, exist_ok=True)
                icon_file = output_dir / f"{Path(exe_path).stem}.png"
                
                success = pixmap.save(str(icon_file), "PNG")
                if success:
                    return icon_file
        except Exception as e:
            print(f"Qt QFileIconProvider failed for {exe_path}: {e}")

        # Fall back to native shell32 extraction (may not work on all systems)
        if self.shell32 is None or Path(exe_path).suffix.lower() != ".exe":
            return None

        exe_path_obj = Path(exe_path)
        if not exe_path_obj.exists():
            return None

        output_dir.mkdir(parents=True, exist_ok=True)
        icon_file = output_dir / f"{exe_path_obj.stem}.png"

        try:
            # ExtractIconExW returns HICON array; we want the largest one
            n_icons = self.shell32.ExtractIconExW(
                str(exe_path), 0, None, None, 1  # get first icon only for now
            )

            if n_icons <= 0:
                return None

            # Extract the actual icon handle(s)
            hicon_array = (wintypes.HICON * n_icons)()
            self.shell32.ExtractIconExW(str(exe_path), -1, hicon_array, None, n_icons)

            if not any(hicon_array):
                return None

            # NOTE: Converting HICON to QPixmap requires Qt GUI layer (QIcon.fromHIcon),
            # which is outside the scope of this core module. The QFileIconProvider path above
            # already handles most cases via Windows shell integration. If shell32 extraction
            # succeeds but conversion isn't implemented, we return None to let UI use default placeholder.

        except Exception as e:
            print(f"Error extracting icon from {exe_path}: {e}")
            return None
        
        # Extraction succeeded at Win32 level, but no conversion to image format yet — fall back gracefully
        return None


# Singleton instance
_extractor_instance: Optional[IconExtractor] = None


def get_icon_extractor() -> IconExtractor:
    global _extractor_instance
    if _extractor_instance is None:
        _extractor_instance = IconExtractor()
    return _extractor_instance