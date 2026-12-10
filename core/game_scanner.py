"""Automatic scanning of installed games on local drives for ZeroHub."""

import string
from pathlib import Path

IGNORE_KEYWORDS = (
    "unins", "setup", "install", "redist", "vcredist", "directx", "dxsetup",
    "crash", "handler", "report", "updater", "launcher_helper", "easyanticheat",
    "battleye", "ue4prereq", "ueprereq", "dotnet",
)

MIN_EXE_SIZE = 500 * 1024  # 500 KB

STANDARD_DIR_TEMPLATES = (
    r"Program Files (x86)\Steam\steamapps\common",
    r"Program Files\Steam\steamapps\common",
    r"SteamLibrary\steamapps\common",
    r"Program Files\Epic Games",
    "Games",
    "Игры",
)


def _find_best_exe(game_folder: Path) -> Path | None:
    """Pick the most likely main executable inside a game folder."""
    candidates = []
    for exe in sorted(game_folder.rglob("*.exe")):
        if not exe.is_file():
            continue
        name_lower = exe.name.lower()
        stem_lower = exe.stem.lower()
        if any(kw in name_lower for kw in IGNORE_KEYWORDS):
            continue

        try:
            size = exe.stat().st_size
        except OSError:
            continue
        if size < MIN_EXE_SIZE and stem_lower != game_folder.name.lower():
            continue

        # Prefer executables at the folder root, then those matching the folder name.
        depth = len(exe.relative_to(game_folder).parts) - 1
        name_match = 0
        folder_name = game_folder.name.lower()
        if stem_lower == folder_name:
            name_match = 2
        elif folder_name in stem_lower or stem_lower in folder_name:
            name_match = 1

        candidates.append((name_match, -depth, size, exe))

    if not candidates:
        return None

    candidates.sort(key=lambda c: (-c[0], c[1], -c[2]))
    return candidates[0][3]


def _clean_folder_name(folder_name: str) -> str:
    """Turn a raw folder name into a display title (strip common suffixes)."""
    return folder_name.strip()


def scan_installed_games(
    custom_dirs: list[str] | None = None,
    already_added_paths: set[str] | None = None,
) -> list[dict]:
    """Scan standard game directories on all available drives for installed games.

    Returns a list of dicts {"title", "exe_path", "workdir"} with duplicates
    removed and games already present in the library excluded.
    """
    already_added_paths = {str(p).lower() for p in (already_added_paths or set())}
    results: list[dict] = []
    seen_exe_paths: set[str] = set()

    search_roots: list[Path] = []
    for letter in string.ascii_uppercase:
        drive_root = Path(f"{letter}:\\")
        if not drive_root.exists():
            continue
        for template in STANDARD_DIR_TEMPLATES:
            search_roots.append(drive_root / template)

    if custom_dirs:
        for folder in custom_dirs:
            try:
                path = Path(folder)
            except (ValueError, OSError):
                continue
            if path.exists():
                search_roots.append(path)

    for root in search_roots:
        if not root.is_dir():
            continue

        # Roots like "Games" contain game folders directly; Steam common dirs too.
        try:
            subfolders = [p for p in root.iterdir() if p.is_dir()]
        except OSError:
            continue

        for game_folder in subfolders:
            exe_path = _find_best_exe(game_folder)
            if exe_path is None:
                continue

            key = str(exe_path).lower()
            if key in seen_exe_paths or key in already_added_paths:
                continue
            seen_exe_paths.add(key)

            results.append({
                "title": _clean_folder_name(game_folder.name),
                "exe_path": str(exe_path),
                "workdir": str(game_folder),
            })

    return results