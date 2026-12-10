# 🎮 ZeroHub — Game Hub & Playtime Tracker `v0.6.0-beta`

Lightweight, minimalist desktop game hub for Windows with playtime tracking, AFK detection, and automatic save backups — built without store bloat or heavy background launchers.  
**Tech Stack:** Python 3.11+, PySide6 (Qt 6), psutil + ctypes WinAPI, SQLite.

🇷🇺 **Описание на русском ниже.**

---

## ✨ Features (`v0.6.0-beta`)

* ✅ **Store-Free Game Library:** Add any `.exe`, `.bat`, `.cmd`, or `.ps1` game/script via dialog or Drag & Drop.
* ✅ **Auto-Fetch Covers & Smart Icons:** Automatically downloads vertical game covers from Steam by title or cleanly centers `.exe` icons.
* ✅ **Smart Process Tracking:** Recursively tracks child processes (works with custom launchers and scripts).
* ✅ **AFK Detection:** Pauses playtime tracking automatically when there is no mouse/keyboard input for N minutes (`GetLastInputInfo`).
* ✅ **Automatic Save Backups:** Zips your save folder before launching a game with automatic rotation of the last N backups.
* ✅ **Statistics & Persistent Settings:** View total playtime, top games, weekly activity, and save AFK threshold, backup count, and Windows autostart in SQLite.
* ✅ **System Tray & Live Bilingual UI:** Minimizes cleanly to the Windows tray and switches instantly between **English** and **Русский** without restarting.

## 🚀 Quick Start (Windows)

1. Download **`ZeroHub.exe`** (~51 MB, standalone) from the **[Releases](https://github.com)** page.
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

## 🗺️ Roadmap (`v0.6.0` → `v1.0.0`)

* ✅ Center alignment and transparent margin cropping for small `.exe` icons
* ✅ Auto-fetch game covers by title via Steam API
* 🔄 Per-game mod profile switcher before launch
* 🔄 Discord Rich Presence integration

---

## 🇷🇺 О проекте (Русский)

Лёгкий игровой хаб для Windows с честным трекингом времени, AFK-детекцией и автоматическим бэкапом сохранений без лишнего «лаунчер-мусора».

* **Поддержка любых игр и скриптов:** добавление `.exe`, `.bat` и `.ps1` (включая фанатские сборки и лаунчеры) с рекурсивным отслеживанием дочерних процессов.
* **Автообложки и защита прогресса:** загрузка постеров из Steam по названию игры и автоматический ZIP-бэкап сохранений перед запуском.
* **Удобство и лёгкость:** сворачивание в системный трей Windows, статистика по дням недели, сохранение настроек в SQLite и живое переключение языка (**English** / **Русский**).

## 📄 License

MIT License — use freely.
