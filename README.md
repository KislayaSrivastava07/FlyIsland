<div align="center">

# Fly Island

**A lightweight Dynamic Island–style desktop widget for Windows — with live media controls, notification peeks, an interactive cat buddy, Pomodoro focus timer, clipboard history, to-dos, and playful system reactions.**

[![Latest Release](https://img.shields.io/github/v/release/KislayaSrivastava07/FlyIsland?style=for-the-badge&color=FF2D3F&label=Release)](https://github.com/KislayaSrivastava07/FlyIsland/releases/latest)
[![Platform](https://img.shields.io/badge/Platform-Windows%2010%20%2F%2011-0078D4?style=for-the-badge&logo=windows&logoColor=white)](https://github.com/KislayaSrivastava07/FlyIsland/releases/latest)
[![Python](https://img.shields.io/badge/Python-3.11-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![PySide6](https://img.shields.io/badge/PySide6-Qt%206-41CD52?style=for-the-badge&logo=qt&logoColor=white)](https://doc.qt.io/qtforpython-6/)
[![Downloads](https://img.shields.io/github/downloads/KislayaSrivastava07/FlyIsland/total?style=for-the-badge&color=30D158)](https://github.com/KislayaSrivastava07/FlyIsland/releases)
[![Stars](https://img.shields.io/github/stars/KislayaSrivastava07/FlyIsland?style=for-the-badge&color=FF9F0A)](https://github.com/KislayaSrivastava07/FlyIsland/stargazers)

<br />

[Download Latest Installer](https://github.com/KislayaSrivastava07/FlyIsland/releases/latest/download/FlyIslandSetup.exe) •
[Features](#features) •
[Screenshots](#screenshots) •
[Tech Stack](#tech-stack) •
[Build from Source](#build-from-source) •
[Privacy](#privacy--local-data)

</div>

---

## Screenshots

<div align="center">

| Collapsed Pill | Expanded Island |
| :---: | :---: |
| <img width="200" alt="Fly Island collapsed pill showing time and live equalizer" src="https://github.com/user-attachments/assets/154ba194-9413-487a-99a4-e19340180a66" /> | <img width="340" alt="Fly Island expanded view with media controls and quick widgets" src="https://github.com/user-attachments/assets/68197783-0e94-4e94-9320-d1dbd1a109bc" /> | <img width="297" height="131" alt="image" src="https://github.com/user-attachments/assets/af43526e-72d1-4592-8efb-2d17c5d926c4" />
<img width="297" height="173" alt="image" src="https://github.com/user-attachments/assets/8e43091a-cffc-4265-8ec9-fbca183ad0f5" />



</div>

<!-- Tip: Upload extra screenshots (Cat Buddy, Funny Peeks, Settings) to GitHub and add them here! -->

---

## Quick Install

1. **[Download `FlyIslandSetup.exe` (Latest Release)](https://github.com/KislayaSrivastava07/FlyIsland/releases/latest/download/FlyIslandSetup.exe)** — or browse all versions on the [Releases page](https://github.com/KislayaSrivastava07/FlyIsland/releases).
2. Run the installer (optional: enable **Start Fly Island when Windows starts** during setup).
3. Launch **Fly Island** — it appears at the top center of your screen and lives quietly in the system tray.

> [!NOTE]
> **Windows SmartScreen prompt:** Because the installer is not code-signed yet, Windows may show *"Windows protected your PC"*. Click **More info → Run anyway**, or [build it yourself from source](#build-from-source).

**System Requirements:** Windows 10 (version 2004 or newer) or Windows 11, 64-bit. No Python installation required.

---

## Features

### Media & Live Status
- **Collapsed Pill / Notch:** Displays the clock and, while media is playing, shows the live track title with an animated audio equalizer. Automatically clears when you close your player.
- **Universal Media Controls:** Syncs with Spotify, YouTube, browsers, and other Windows media apps via Windows Media Transport Controls — complete with previous/play-pause/next buttons, an **interactive seek bar**, and a headphone-vibing **Music Cat**.
- **Notification Peeks:** Briefly expands with a smooth spring animation whenever a Windows toast notification arrives, showing the app name, title, and message.

### Cat Buddy, Focus & Playful Peeks
- **Interactive Cat Buddy & Pomodoro Timer:** Open **Buddy** to pet an animated cat whose eyes track your cursor across the screen (purring with floating hearts when petted, or swatting grumpily if you poke it too fast). Start a Pomodoro focus session and the cat puts on study glasses, counts down in the collapsed island, naps with `Zzz` during breaks, and celebrates completion with confetti.
- **Battery & Charging Peeks:** Plugging in your charger triggers a zapped-to-purring animated cat with a live charge bar; expanding the island also shows an iOS-style battery percentage indicator.
- **Funny & Wellness Peeks:** Expressive cat reactions for **Caps Lock**, **unplugging your charger**, **low battery (≤ 15%)**, **USB devices**, **muting / maxing system volume**, **late-night bedtime reminders**, and **hydration & posture checks**.

### Built-In Productivity Tools
- **Clipboard History:** Automatically saves your last 100 copied text items locally in SQLite. Double-click any item to copy it again, or delete/clear anytime.
- **To-Do List:** Quickly add, check off, and clear daily tasks, saved persistently between sessions.
- **Month Calendar:** Clean interactive month calendar accessible right inside Settings.

### Customization & Polish
- **Themes, Coats & Shapes:** Choose from **6 accent colours** on a sleek black glass base (`Red`, `Orange`, `Green`, `Blue`, `Purple`, `Pink`), **5 cat coats** (`Snow`, `Void`, `Ginger`, `Tuxedo`, `Calico`), **Pill** or **Notch** shape, and a live **opacity slider**.
- **Thoughtful Extras:** Spring physics animations, optional hover-to-expand, **Hide from screen sharing** (`SetWindowDisplayAffinity`), procedurally synthesized soft sound effects, system tray menu, and **one-click in-app updates** via GitHub Releases.

---

## Tech Stack

<div align="center">

[![Python](https://img.shields.io/badge/Python%203.11-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![PySide6](https://img.shields.io/badge/PySide6%20(Qt%206)-41CD52?style=for-the-badge&logo=qt&logoColor=white)](https://doc.qt.io/qtforpython-6/)
[![WinSDK](https://img.shields.io/badge/Windows%20Runtime%20(winsdk)-0078D4?style=for-the-badge&logo=windows&logoColor=white)](https://github.com/pywinrt/python-winsdk)
[![Win32 API](https://img.shields.io/badge/Win32%20API%20%26%20WASAPI-005A9E?style=for-the-badge&logo=windows11&logoColor=white)](https://learn.microsoft.com/en-us/windows/win32/api/)
[![SQLite](https://img.shields.io/badge/SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white)](https://www.sqlite.org/)
[![PyInstaller](https://img.shields.io/badge/PyInstaller-FFCC00?style=for-the-badge&logo=python&logoColor=black)](https://pyinstaller.org/)
[![Inno Setup](https://img.shields.io/badge/Inno%20Setup-2C3E50?style=for-the-badge&logo=windows&logoColor=white)](https://jrsoftware.org/isinfo.php)
[![GitHub API](https://img.shields.io/badge/GitHub%20Releases%20API-181717?style=for-the-badge&logo=github&logoColor=white)](https://docs.github.com/en/rest/releases)

</div>

<br />

| Technology | Role in Fly Island |
| :--- | :--- |
| [**Python 3.11**](https://www.python.org/) | Core application runtime, background async/polling threads, and procedural WAV audio synthesis (`wave`, `winsound`) |
| [**PySide6-Essentials (Qt 6)**](https://doc.qt.io/qtforpython-6/) | Frameless translucent island UI, spring `QPropertyAnimation` transitions, custom `QPainter` vector cats, and system tray icon |
| [**winsdk (PyWinRT)**](https://github.com/pywinrt/python-winsdk) | Windows Global System Media Transport Controls (now playing & seeking) and `UserNotificationListener` for live toast peeks |
| [**Win32 API & WASAPI (`ctypes`)**](https://learn.microsoft.com/en-us/windows/win32/api/) | Zero-dependency native hooks for battery/AC power (`GetSystemPowerStatus`), Caps Lock (`GetKeyState`), master volume/mute (`IAudioEndpointVolume`), USB events, and screen-capture hiding |
| [**SQLite (`sqlite3`)**](https://www.sqlite.org/) | Lightweight local database storing the latest 100 clipboard history entries |
| [**GitHub Releases API**](https://docs.github.com/en/rest/releases) | In-app version checker and one-click silent updater (`ui/updater.py`) |
| [**PyInstaller**](https://pyinstaller.org/) | Bundles the app and `winsdk` bindings into a standalone `FlyIsland.exe` |
| [**Inno Setup**](https://jrsoftware.org/isinfo.php) | Builds the modern `FlyIslandSetup.exe` Windows installer with auto-startup support and automatic version syncing |

---

## Controls & Usage

| Action | Behavior |
| :--- | :--- |
| **Click** the pill (or **hover** if enabled) | Expands the island |
| **`⌄` / `⌃`** button | Expands or collapses the island |
| **`×`** button | Hides the island (keeps running in the system tray) |
| **Left-click** tray icon | Toggles showing or hiding the island |
| **Right-click** tray icon | Open / hide island, **Check for updates**, or **Quit Fly Island** |

> [!TIP]
> Windows often tucks new tray icons under the `^` overflow arrow near the taskbar clock. Drag the Fly Island icon onto the taskbar to keep it pinned.

### Settings Overview
Open the island and click **Settings** to configure:
- **General:** 24-hour clock, Show media in island, Expand on hover, Sounds, Hide from screen sharing
- **Peeks (with Test buttons):** Notification peek, Charging peek, Funny peeks (cycles through every reaction), Bedtime & water wellness peeks
- **Appearance:** Accent colour, Cat coat, Shape (`Pill` or `Notch`), Opacity slider
- **Extras:** Built-in **Calendar** and **Check for Updates**

---

## Project Structure

```text
FlyIsland/
├── main.py                # Application entry point & service wiring
├── ui/
│   ├── island.py          # Main FlyIsland UI: pages, spring animations, tray, settings, calendar
│   ├── music.py           # Windows GSMTC media session reader & seek/playback controls
│   ├── notifications.py   # Windows toast notification listener (winsdk)
│   ├── battery.py         # Win32 GetSystemPowerStatus battery & charger monitor
│   ├── peeks.py           # Cat coats, PetCat, MusicCat, MoodCat, Caps Lock & WASAPI volume monitors
│   ├── clipboard.py       # SQLite clipboard history monitor & viewer dialog
│   ├── sounds.py          # Procedural WAV sound-effect synthesizer (zero external audio files)
│   └── updater.py         # GitHub Releases update checker & silent Inno Setup launcher
├── build.bat              # One-command PyInstaller build script (test & release modes)
├── FlyIsland.spec         # PyInstaller build specification
├── FlyIsland.iss          # Inno Setup installer script (auto-reads APP_VERSION)
├── requirement.txt        # Minimal Python dependencies (PySide6-Essentials, winsdk)
└── fly.ico                # Application & installer icon
```

---

## Build from Source

Requires **Python 3.11** on **Windows 10/11**.

### 1. Run Locally

```powershell
git clone https://github.com/KislayaSrivastava07/FlyIsland.git
cd FlyIsland
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirement.txt
python main.py
```

### 2. Build Standalone `.exe` & Installer

```powershell
# Release build (no console window) -> creates dist\FlyIsland\FlyIsland.exe
.\build.bat release

# Debug build (keeps console window open for logs/errors)
.\build.bat
```

To package the Windows installer:
1. Bump `APP_VERSION` in `ui/updater.py` (both the app and `FlyIsland.iss` read this automatically).
2. Run `.\build.bat release`.
3. Open `FlyIsland.iss` in [Inno Setup](https://jrsoftware.org/isinfo.php) and press **Compile (`Ctrl+F9`)**.
4. The installer is generated at `installer\FlyIslandSetup.exe`.

---

## Privacy & Local Data

Everything stays **100% local on your PC**. Fly Island has no accounts, no analytics, and makes zero network requests unless you explicitly click **Check for updates** (which queries `api.github.com` for the latest release).

| Data | Local File Path |
| :--- | :--- |
| **Clipboard history** | `%APPDATA%\FlyIsland\clipboard.db` |
| **Settings** | `%USERPROFILE%\.fly_island_settings.json` |
| **To-do list** | `%USERPROFILE%\.fly_island_todos.json` |

> [!IMPORTANT]
> - **Clipboard history** is stored locally in plain text (including anything you copy). Use **Clear All** in the Clipboard window anytime.
> - **Notification peeks** display live notification text on screen — toggle **Hide from screen sharing** or disable **Notification peek** in Settings before presenting.
> - Uninstalling keeps the files above so your preferences survive updates; delete them manually for a full wipe.

---

## Troubleshooting

<details>
<summary><strong>Notification peek says "Windows blocked notification access"</strong></summary>

Windows requires explicit notification access permission. Check **Windows Settings → Privacy & security → Notifications**, and hover over the status message in Fly Island Settings for detailed diagnostics.
</details>

<details>
<summary><strong>No music is shown while playing audio</strong></summary>

Fly Island reads Windows' Global System Media Transport Controls (GSMTC). Make sure your media app or browser appears in the native Windows volume/media flyout (`Win + A`).
</details>

<details>
<summary><strong>Can't find the island on screen</strong></summary>

It may be hidden to the tray. Click the Fly Island icon in the system tray (check the `^` overflow menu near the clock) to bring it back.
</details>

<details>
<summary><strong>Antivirus flags the installer</strong></summary>

Unsigned executables packaged with PyInstaller occasionally trigger false positives in antivirus scanners. The entire source code is open in this repository if you prefer to inspect and build it locally.
</details>

---

## Contributing

Contributions, bug reports, and feature ideas are welcome!

1. Fork the repository
2. Create a feature branch (`git checkout -b feat/amazing-widget`)
3. Commit your changes (`git commit -m "Add amazing widget"`)
4. Push to the branch (`git push origin feat/amazing-widget`)
5. Open a [Pull Request](https://github.com/KislayaSrivastava07/FlyIsland/pulls)

---

## Author

Built by **[Kislaya Srivastava](https://github.com/KislayaSrivastava07)**

If you enjoy using **Fly Island**, consider giving the repository a **star**!
