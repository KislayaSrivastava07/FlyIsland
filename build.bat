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

if not exist ".venv\Scripts\pyinstaller.exe" (
    pip install -r requirement.txt
    pip install pyinstaller
)

if exist build rmdir /s /q build
if exist dist rmdir /s /q dist

for /f "delims=" %%V in ('python -c "from ui.updater import APP_VERSION; print(APP_VERSION)"') do echo Building Fly Island v%%V...

pyinstaller --noconfirm --name FlyIsland --icon fly.ico %WINDOW% ^
  --collect-all winsdk ^
  main.py

echo.
echo Finished. Test it with: dist\FlyIsland\FlyIsland.exe
pause
