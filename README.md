# 🎮 ZeroHub — Game Hub & Playtime Tracker `v0.5.0-beta`

Lightweight, minimalist desktop game hub for Windows with playtime tracking, AFK detection, and automatic save backups — built without store bloat or heavy background launchers.  
**Tech Stack:** Python 3.11+, PySide6 (Qt 6), psutil + ctypes WinAPI, SQLite.

🇷🇺 **Описание на русском ниже.**

---

## ✨ Features (`v0.5.0-beta`)

* ✅ **Store-Free Game Library:** Add any `.exe`, `.bat`, `.cmd`, or `.ps1` game/script via dialog or Drag & Drop.
* ✅ **Game Cards & Covers:** Grid view with automatic `.exe` icon extraction or custom covers, playtime counter, search, and sorting.
* ✅ **Smart Process Tracking:** Recursively tracks child processes (works with custom launchers and scripts).
* ✅ **AFK Detection:** Pauses playtime tracking automatically when there is no mouse/keyboard input for N minutes (`GetLastInputInfo`).
* ✅ **Automatic Save Backups:** Zips your save folder before launching a game with automatic rotation of the last N backups.
* ✅ **Statistics & Settings:** View total playtime, top games, weekly activity, configure AFK threshold, backup count, and Windows autostart.
* ✅ **System Tray & Bilingual UI:** Minimizes cleanly to the Windows tray and supports instant switching between **English** and **Русский**.

## 📸 Screenshots

| Game Library | Statistics |
| :---: | :---: |
| ![Main Window](docs/screenshot_main.png) | ![Statistics](docs/screenshot_stats.png) |

## 🚀 Quick Start (Windows)

1. Download **`ZeroHub.exe`** (~45 MB, standalone) from the **[Releases](../../releases)** page.
2. Place it in any folder and run `ZeroHub.exe`.

## 🛠️ Run from Source & Build `.exe`

```bash
# 1. Clone the repository
git clone https://github.com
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
├── main.py                  # Entry point & app initialization
├── build.bat                # One-file PyInstaller build script
├── build.spec               # PyInstaller configuration
├── requirements.txt         # Python dependencies
├── core/                    # Core logic: DB, tracker, backups, icons, i18n
│   ├── database.py          # SQLite wrapper & CRUD operations
│   ├── tracker.py           # Background daemon with recursive PID & AFK detection
│   ├── backup.py            # ZIP save backups + rotation
│   ├── icon_extractor.py    # Windows icon extraction & cache
│   └── i18n.py              # EN / RU localization
├── ui/                      # PySide6 GUI components
│   ├── main_window.py       # Main window, game grid, stats, settings & tray
│   ├── game_card.py         # Game card widget
│   └── add_game_dialog.py   # Add/Edit game dialog
└── data/                    # Created automatically on first launch (ignored by Git)
    ├── zerohub.db           # SQLite database
    └── backups/             # Save backup archives
```

## 🗺️ Roadmap (`v0.5.0` → `v1.0.0`)

* 🔄 Center alignment and clean scaling for small (`<64px`) `.exe` icons
* 🔄 Auto-fetch game covers by title (SteamGridDB / RAWG API)
* 🔄 Per-game mod profile switcher before launch
* 🔄 Discord Rich Presence integration

---

## 🇷🇺 О проекте (Русский)

Лёгкий игровой хаб для Windows с честным трекингом времени, AFK-детекцией и автоматическим бэкапом сохранений без лишнего «лаунчер-мусора».

* **Поддержка любых игр и скриптов:** добавление `.exe`, `.bat` и `.ps1` (включая фанатские сборки и лаунчеры) с рекурсивным отслеживанием дочерних процессов.
* **Защита прогресса:** автоматическое создание ZIP-архива папки сохранений перед каждым запуском игры.
* **Удобство и лёгкость:** сворачивание в системный трей Windows, статистика по дням недели и переключение языка (**English** / **Русский**) в настройках.

## 📄 License

MIT License — use freely.
