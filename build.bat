@echo off
REM Build Fly Island into dist\FlyIsland\
REM   build.bat           -> test build (shows a console window with errors)
REM   build.bat release   -> final build (no console window)
cd /d "%~dp0"

if not exist ".venv\Scripts\activate.bat" (
    echo Could not find .venv. Run this from your project root.
    pause
    exit /b 1
)
call .venv\Scripts\activate.bat

set WINDOW=
if /i "%1"=="release" set WINDOW=--noconsole

pip install -r requirement.txt
pip install pyinstaller

if exist build rmdir /s /q build
if exist dist rmdir /s /q dist

pyinstaller --noconfirm --name FlyIsland --icon fly.ico %WINDOW% ^
  --hidden-import ui.clipboard ^
  --hidden-import ui.music ^
  --hidden-import ui.notifications ^
  --hidden-import ui.sounds ^
  --collect-all winsdk ^
  main.py

echo.
echo Finished. Test it with: dist\FlyIsland\FlyIsland.exe
pause
