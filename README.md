# 🎮 ZeroHub — Game Hub & Playtime Tracker `v1.2.0`

![Platform](https://shields.io)
![Python](https://shields.io)
![UI](https://shields.io)
![Downloads](https://shields.io)
![License](https://shields.io)

Lightweight, minimalist desktop game hub for Windows with playtime tracking, AFK detection, automatic save backups, mod profile switching, auto-game scanning, and Discord Rich Presence — built without store bloat or heavy background launchers.

🇷🇺 **Описание на русском ниже.**

---

## ✨ Features (`v1.2.0`)

* ✅ **Store-Free Library & Auto-Scan:** Add any `.exe`, `.bat`, `.cmd`, or `.ps1` game via dialog, Drag & Drop, or automatically scan installed games across local drives (`Steam`, `Epic Games`, custom folders).
* ✅ **Favorites (`★`) & Instant Search:** Pin favorite games to the top of your library, filter favorites in one click, and sort by last played, playtime, or name.
* ✅ **Auto-Fetch Covers & Ambience Blur Icons:** Automatically downloads vertical posters from Steam by title or renders square `.exe` icons with a color-matched blurred background.
* ✅ **Per-Game Mod Profiles & ZIP Installer:** Switch between custom mod presets and **Vanilla (No Mods)** in one click, install mods directly from `.zip` archives, and automatically back up/restore original game files.
* ✅ **Smart Process Tracking:** Recursively tracks child processes (works with custom launchers and scripts) with accurate local timestamps.
* ✅ **AFK Detection:** Pauses playtime tracking automatically when there is no mouse/keyboard input for N minutes (`GetLastInputInfo`).
* ✅ **Automatic Save Backups:** Zips your save folder before launching a game with automatic rotation of the last N backups.
* ✅ **Discord Rich Presence:** Shows your active game and session timer in Discord (toggleable in Settings).
* ✅ **Single-Instance System Tray & Live Bilingual UI:** Minimizes cleanly to the Windows tray, focuses the existing window on relaunch, and switches instantly between **English** and **Русский** without restarting.

## 📸 Screenshots

| Game Library & Mod Profiles | Statistics |
| :---: | :---: |
| ![Main Window](docs/screenshot_main.png) | ![Statistics](docs/screenshot_stats.png) |

## 🚀 Quick Start (Windows)

1. Download **`ZeroHub.exe`** (standalone, no Python required) from the **[Releases](https://github.com)** page.
2. Place it in any folder and run `ZeroHub.exe`.

## 🛠️ Run from Source & Build `.exe`

```bash
# 1. Clone the repository
git clone https://github.com/jopkakop87-ai/ZeroHub.git
cd ZeroHub

# 2. Create a virtual environment (recommended)
python -m venv .venv
.venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the application
python main.py
```

To build a standalone single-file `.exe` using **PyInstaller**:

```bash
build.bat
```

## 📁 Project Structure

```text
ZeroHub/
├── main.py                    # Entry point, single-instance lock & app init
├── build.bat                  # One-file PyInstaller build script
├── build.spec                 # PyInstaller configuration
├── requirements.txt           # Python dependencies
├── assets/                    # App icons (.ico / .png)
├── core/                      # Core logic
│   ├── database.py            # SQLite wrapper, migrations & CRUD operations
│   ├── tracker.py             # Background daemon with recursive PID & AFK detection
│   ├── backup.py              # ZIP save backups + rotation
│   ├── cover_fetcher.py       # Steam Store API cover downloader & cache
│   ├── game_scanner.py        # Local drive installed game scanner
│   ├── mod_manager.py         # Per-game mod profile deployer, ZIP installer & vanilla backup
│   ├── discord_rpc.py         # Discord Rich Presence IPC integration
│   └── icon_extractor.py      # Windows icon extraction & cache
├── ui/                        # PySide6 GUI components
│   ├── main_window.py         # Main window, game grid, stats, settings & tray
│   ├── game_card.py           # Game card widget with ambience blur, favorite star & mod badge
│   ├── add_game_dialog.py     # Add/Edit game dialog with Steam cover fetch
│   ├── scan_games_dialog.py   # Auto-scan installed games dialog
│   └── mod_profiles_dialog.py # Per-game mod profile manager dialog
└── data/                      # Created automatically on first launch (ignored by Git)
    ├── zerohub.db             # SQLite database
    ├── covers/                # Cached game covers
    ├── mod_profiles/          # Isolated mod folders & vanilla backups
    └── backups/               # Save backup archives
```

---

## 🇷🇺 О проекте (Русский)

Лёгкий игровой хаб для Windows с честным трекингом времени, AFK-детекцией, автоматическим бэкапом сохранений, менеджером профилей модов, автопоиском установленных игр и интеграцией с Discord без лишнего «лаунчер-мусора».

* **Автопоиск игр и поддержка любых скриптов:** сканирование локальных дисков (`Steam`, `Epic Games`, пользовательские папки), а также добавление `.exe`, `.bat` и `.ps1` с рекурсивным отслеживанием дочерних процессов.
* **Избранное (`★`) и быстрый поиск:** закрепление любимых игр вверху библиотеки, фильтрация избранного в один клик и сортировка по времени игры.
* **Менеджер профилей модов:** переключение между сборками модов и чистой версией (`Vanilla`) в один клик, установка модов прямо из `.zip` архивов и автоматический бэкап оригинальных файлов игры.
* **Автообложки и красивый фон иконок:** загрузка постеров из Steam по названию игры и мягкий размытый фон (`Ambience Blur`) для квадратных `.exe`-иконок.
* **Удобство и лёгкость:** защита от запуска дубликатов в трее Windows, Discord Rich Presence, статистика по дням недели, сохранение настроек в SQLite и живое переключение языка (**English** / **Русский**).

## 📄 License

MIT License — use freely.
