# 🎮 ZeroHub — Game Hub & Playtime Tracker `v2.0.0`

![Platform](https://shields.io)
![Python](https://shields.io)
![UI](https://shields.io)
![Downloads](https://shields.io)
![License](https://shields.io)

Lightweight, minimalist desktop game hub for Windows with live hardware monitoring, Game Boost, an `Alt + H` in-game HUD overlay, screenshot gallery, mod profile switching, auto-game scanning, and Discord Rich Presence — built without store bloat or heavy background launchers.

🇷🇺 **Описание на русском ниже.**

---

## ✨ Features (`v2.0.0`)

* ✅ **Live Hardware Monitor & Game Boost:** Real-time GPU (utilization & temperature), CPU, and RAM stats in the bottom bar, plus automatic High Performance power plan & process priority boost while gaming.
* ✅ **In-Game HUD Overlay (`Alt + H`):** Translucent always-on-top HUD with session timer, clock, GPU/CPU telemetry, one-click **Screenshot** capture, and **Close Game** button.
* ✅ **Screenshot Gallery & Game Notes:** View captured screenshots and save custom notes, cheat codes, or server IPs per game.
* ✅ **4 Custom Themes & Live Bilingual UI:** Switch instantly between **Midnight Blue**, **OLED Pitch Black**, **Cyberpunk Neon**, and **Emerald Dark**, as well as **English** and **Русский**, without restarting.
* ✅ **Store-Free Library & Auto-Scan:** Add `.exe`, `.bat`, `.cmd`, or `.ps1` games via dialog, Drag & Drop, or auto-scan installed games across local drives (`Steam`, `Epic Games`, custom folders).
* ✅ **Favorites (`★`) & Auto-Fetch Covers:** Pin favorite games to the top, download vertical posters from Steam, or render square `.exe` icons with a color-matched blurred background.
* ✅ **Per-Game Mod Profiles & ZIP Installer:** Switch between custom mod presets and **Vanilla (No Mods)** in one click, install mods directly from `.zip` archives, and back up original files automatically.
* ✅ **Smart Process Tracking & AFK Detection:** Recursively tracks child processes with accurate local timestamps and pauses when idle (`GetLastInputInfo`).
* ✅ **Automatic Save Backups & Discord Rich Presence:** Zips save folders with rotation before launch and displays your active game in Discord.
* ✅ **Single-Instance System Tray & Update Checker:** Minimizes cleanly to the Windows tray, focuses the existing window on relaunch, and notifies you when a new GitHub release is available.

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
├── main.py                    # Entry point, single-instance lock & app init
├── build.bat                  # One-file PyInstaller build script
├── build.spec                 # PyInstaller configuration
├── requirements.txt           # Python dependencies
├── assets/                    # App icons (.ico / .png)
├── core/                      # Core logic
│   ├── database.py            # SQLite wrapper, migrations & CRUD operations
│   ├── tracker.py             # Background daemon with recursive PID & AFK detection
│   ├── system_monitor.py      # Live GPU/CPU/RAM telemetry & Game Boost manager
│   ├── hotkey_listener.py     # Global WinAPI Alt+H hotkey listener
│   ├── backup.py              # ZIP save backups + rotation
│   ├── cover_fetcher.py       # Steam Store API cover downloader & cache
│   ├── game_scanner.py        # Local drive installed game scanner
│   ├── mod_manager.py         # Per-game mod profile deployer, ZIP installer & vanilla backup
│   ├── discord_rpc.py         # Discord Rich Presence IPC integration
│   ├── update_checker.py      # GitHub release update checker
│   └── icon_extractor.py      # Windows icon extraction & cache
├── ui/                        # PySide6 GUI components
│   ├── main_window.py         # Main window, game grid, stats, settings & tray
│   ├── game_card.py           # Game card widget with ambience blur, favorite star & mod badge
│   ├── overlay_window.py      # Translucent Alt+H in-game HUD overlay
│   ├── game_notes_dialog.py   # Per-game screenshot gallery & notes dialog
│   ├── add_game_dialog.py     # Add/Edit game dialog with Steam cover fetch
│   ├── scan_games_dialog.py   # Auto-scan installed games dialog
│   ├── mod_profiles_dialog.py # Per-game mod profile manager dialog
│   └── themes.py              # 4 built-in QSS color themes
└── data/                      # Created automatically on first launch (ignored by Git)
    ├── zerohub.db             # SQLite database
    ├── covers/                # Cached game covers
    ├── screenshots/           # Captured in-game screenshots
    ├── mod_profiles/          # Isolated mod folders & vanilla backups
    └── backups/               # Save backup archives
```

---

## 🇷🇺 О проекте (Русский)

Лёгкий игровой хаб для Windows с живым мониторингом железа, игровым бустом, внутриигровым HUD-оверлеем `Alt + H`, галереей скриншотов, заметками к играм, менеджером профилей модов, автопоиском установленных игр и интеграцией с Discord без лишнего «лаунчер-мусора».

* **Мониторинг железа и Game Boost:** загрузка и температура GPU, CPU и RAM в реальном времени, а также автоматический перевод игры в высокий приоритет и режим «Высокая производительность» при запуске.
* **Внутриигровой HUD-оверлей (`Alt + H`):** полупрозрачная панель поверх игры с таймером сессии, часами, датчиками GPU/CPU и мгновенным сохранением скриншотов.
* **Галерея скриншотов и заметки:** просмотр сделанных снимков экрана и личный блокнот для каждой игры в библиотеке.
* **4 темы оформления и живой перевод:** мгновенное переключение между темами (**Midnight Blue**, **OLED Pitch Black**, **Cyberpunk Neon**, **Emerald Dark**) и языками (**English** / **Русский**).
* **Автопоиск игр, избранное (`★`) и профили модов:** сканирование локальных дисков, закрепление любимых игр сверху, переключение сборок модов и чистой версии (`Vanilla`) в один клик, установка модов из `.zip` и бэкап сохранений.

## 📄 License

MIT License — use freely.
