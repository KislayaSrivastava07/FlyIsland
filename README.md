# Fly Island
A Dynamic Island-style widget for Windows. It sits at the top of your screen as a small pill, grows with a spring animation when you need it, and gives you music controls, notification peeks, clipboard history, a to-do list and a calendar in one place.
<img width="182" height="41" alt="image" src="https://github.com/user-attachments/assets/154ba194-9413-487a-99a4-e19340180a66" />
<img width="308" height="143" alt="image" src="https://github.com/user-attachments/assets/68197783-4018-4e94-9320-d1dbd1a109bc" />

## Download
**[Download the latest installer](https://github.com/KislayaSrivastava07/FlyIsland/releases/download/v1.0/FlyIslandSetup.exe)** and run `FlyIslandSetup.exe`.

> **Windows may show "Windows protected your PC".** The app isn't code-signed yet, which triggers this for any new installer. Click **More info → Run anyway**. The full source code is in this repository if you'd like to check it or build it yourself.

**Requirements:** Windows 10 (version 2004 or newer) or Windows 11, 64-bit. No Python needed.

## Features

- **Collapsed pill:** shows the clock. Click it, or rest your cursor on it, to expand.
- **Music:** shows what's playing from Spotify, YouTube, browsers and other media apps, with an interactive seek/progress bar, previous, play/pause, next controls and a headphone-vibing cat. While something plays, the collapsed pill shows the title and an animated equalizer. Close the player and it disappears.
- **Cat Buddy & Focus Timer:** open **Buddy** to pet an interactive cat whose eyes follow your cursor (hearts when petted, grumpy swat if you poke it too fast!) and run a Pomodoro focus/break timer — the cat puts on study glasses while focusing, ticks down in the collapsed island, and throws confetti when done.
- **Notification peek:** when a Windows notification arrives, the island briefly grows to show the app, title and message, then collapses.
- **Battery & charging peek:** when you plug in your charger, an animated cat gets zapped while the charge bar fills up; expanding the island also shows an iOS-style battery percentage icon.
- **Funny & wellness peeks:** animated cat reactions for **Caps Lock**, **unplugging your charger**, **low battery**, **USB devices**, **muting / maxing volume**, **late-night bedtime reminders**, and **hydration & posture checks**.
- **Clipboard history:** keeps your last 100 copied items. Double-click one to copy it again.
- **To-do list:** add, tick off and clear tasks. Saved between sessions.
- **Calendar:** a month view you can open from Settings.
- **Themes, cat coats & shape:** six accent colours on a black base, five cat coats (**Snow**, **Void**, **Ginger**, **Tuxedo**, **Calico**), **Pill** or **Notch** shape, plus an opacity slider.
- **Details:** spring animations, hover to expand, hide from screen sharing, soft sounds, a tray icon, and one-click in-app updates.

## Using it

| Action | What happens |
| --- | --- |
| Click the pill, or hover for a moment | Expands the island |
| `⌄` / `⌃` button | Expands or collapses it |
| `×` button | Hides the island (the app keeps running in the tray) |
| Click the tray icon | Shows or hides the island |
| Right-click the tray icon | Open / hide the island, **Check for updates**, or **Quit Fly Island** |

Windows often tucks new tray icons under the `^` arrow near the clock. Drag the icon onto the taskbar to keep it visible.

### Settings

Open the island, then **Settings**:

- 24-hour clock
- Show media in the island
- Expand on hover
- Sounds
- Hide from screen sharing
- Notification peek (with a **Test** button)
- Charging peek (with a **Test** button)
- Funny peeks (with a **Test** button that cycles through every reaction)
- Bedtime & water peeks
- **Appearance:** accent colour, cat coat, shape (Pill or Notch), and opacity
- **Updates:** check GitHub Releases for a newer version and download/install it directly
- **Calendar**

## Privacy

Everything stays on your PC. Fly Island has no accounts and sends nothing over the internet unless you click **Check for updates**, which queries GitHub Releases (`api.github.com`) for the latest version.

- **Clipboard history** is saved as plain text on your PC, which includes anything you copy, such as passwords. Use **Clear All** in the clipboard window whenever you like.
- **Notification peek** shows the real text of your notifications, so it will be visible if you share your whole screen. Turn it off in Settings before presenting.

Your data lives in:

| Data | Location |
| --- | --- |
| Clipboard history | `%APPDATA%\FlyIsland\clipboard.db` |
| Settings | `%USERPROFILE%\.fly_island_settings.json` |
| To-dos | `%USERPROFILE%\.fly_island_todos.json` |

Uninstalling the app keeps these files. Delete them if you want to remove everything.

## Troubleshooting

- **Notification peek says "Windows blocked notification access":** hover over the message in Settings to see the details. Notification access is a Windows permission, so check Windows Settings → Privacy & security → Notifications.
- **No music shown:** the app reads Windows' media controls. Check the player appears in the Windows volume or media flyout.
- **Can't find the island:** it may be hidden. Click the tray icon (check the `^` overflow).
- **Antivirus flags the installer:** this is a known false positive for apps packaged with PyInstaller. You can build it yourself from source (below).

## Build from source

Requires Python 3.11 on Windows.

```
git clone https://github.com/KislayaSrivastava07/FlyIsland.git
cd FlyIsland
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirement.txt
python main.py
```

To build the app and the installer:

```
.\build.bat release
```

This creates `dist\FlyIsland\FlyIsland.exe`. To make the installer, open `FlyIsland.iss` in [Inno Setup](https://jrsoftware.org/isinfo.php) and press **Compile**. The result is `installer\FlyIslandSetup.exe`. Run `.\build.bat` without `release` to see a console window with error messages while testing.

## Project structure

```
main.py                  App entry point
ui/island.py             The island: pages, animations, tray icon, settings
ui/music.py              Reads Windows media controls
ui/notifications.py      Listens for Windows notifications
ui/battery.py            Detects charger plug-in and battery level
ui/peeks.py              Cat coats, funny peek animations, PetCat, MusicCat, Caps Lock & volume monitors
ui/clipboard.py          Clipboard history and its window
ui/sounds.py             Generates the small open sounds
ui/updater.py            Checks GitHub Releases and installs updates
build.bat                Builds the app with PyInstaller
FlyIsland.iss            Inno Setup installer script
fly.ico                  App icon
requirement.txt          Python dependencies
```

## Built with

- [Python](https://www.python.org/) and [PySide6](https://doc.qt.io/qtforpython-6/) (Qt) for the interface
- [winsdk](https://github.com/pywinrt/python-winsdk) for Windows media and notification access
- [PyInstaller](https://pyinstaller.org/) and [Inno Setup](https://jrsoftware.org/isinfo.php) for packaging

## Author

Made by **Kislaya**: [GitHub](https://github.com/KislayaSrivastava07)
