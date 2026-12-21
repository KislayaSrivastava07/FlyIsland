import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import urllib.error
import urllib.request
from pathlib import Path

from PySide6.QtCore import QObject, Signal

# Single source of truth for the app version (FlyIsland.iss reads this too)
APP_VERSION = "1.4"
GITHUB_REPO = "KislayaSrivastava07/FlyIsland"
REQUEST_TIMEOUT = 15


def parse_version(text):
    """Extract numeric version parts (e.g. 'v1.2.1' -> (1, 2, 1))."""
    numbers = re.findall(r"\d+", str(text or ""))
    return tuple(int(n) for n in numbers) if numbers else (0,)


def is_newer(latest, current=APP_VERSION):
    """Return True if `latest` is strictly newer than `current`."""
    a = parse_version(latest)
    b = parse_version(current)
    width = max(len(a), len(b))
    return a + (0,) * (width - len(a)) > b + (0,) * (width - len(b))


def _pick_installer_asset(assets):
    """Choose the Windows installer .exe from a GitHub release's assets."""
    exe_assets = []
    for asset in assets or []:
        name = str(asset.get("name") or "")
        url = str(asset.get("browser_download_url") or "")
        if name.lower().endswith(".exe") and url.startswith("https://"):
            exe_assets.append((name, url))

    for name, url in exe_assets:
        if "setup" in name.lower() or "flyisland" in name.lower():
            return url
    return exe_assets[0][1] if exe_assets else ""


class UpdateChecker(QObject):
    """Checks GitHub Releases for a newer Fly Island version and installs it."""

    checked = Signal(dict)
    progress = Signal(int)          # 0..100, or -1 if size is unknown
    ready_to_install = Signal(str)  # path to downloaded installer
    download_failed = Signal(str)

    def __init__(self, current_version=APP_VERSION, repo=GITHUB_REPO):
        super().__init__()
        self.current_version = current_version
        self.repo = repo
        self._busy = False

    @property
    def api_url(self):
        return f"https://api.github.com/repos/{self.repo}/releases/latest"

    def check(self):
        """Check GitHub Releases in a background thread."""
        if self._busy:
            return
        self._busy = True
        threading.Thread(target=self._check_worker, daemon=True).start()

    def _check_worker(self):
        try:
            req = urllib.request.Request(
                self.api_url,
                headers={
                    "Accept": "application/vnd.github+json",
                    "User-Agent": f"FlyIsland/{self.current_version}",
                },
            )
            with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT) as resp:
                data = json.loads(resp.read().decode("utf-8"))

            tag = str(data.get("tag_name") or "").strip()
            latest = tag.lstrip("vV") or tag
            release_url = str(data.get("html_url") or "")
            download_url = _pick_installer_asset(data.get("assets"))

            if not latest:
                result = {
                    "status": "error",
                    "error": "No version found in latest release",
                }
            elif is_newer(latest, self.current_version):
                result = {
                    "status": "available",
                    "current_version": self.current_version,
                    "latest_version": latest,
                    "download_url": download_url,
                    "release_url": release_url,
                }
            else:
                result = {
                    "status": "up_to_date",
                    "current_version": self.current_version,
                    "latest_version": latest,
                }
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                msg = "No published releases found on GitHub"
            elif exc.code == 403:
                msg = "GitHub rate limit reached; try again later"
            else:
                msg = f"GitHub returned HTTP {exc.code}"
            result = {"status": "error", "error": msg}
        except urllib.error.URLError as exc:
            result = {
                "status": "error",
                "error": f"Could not reach GitHub ({exc.reason})",
            }
        except Exception as exc:
            result = {"status": "error", "error": f"{type(exc).__name__}: {exc}"}
        finally:
            self._busy = False

        self.checked.emit(result)

    def download(self, download_url, version):
        """Download the installer .exe in a background thread."""
        if self._busy:
            return
        if not download_url or not download_url.startswith("https://"):
            self.download_failed.emit("Invalid installer download URL")
            return
        self._busy = True
        threading.Thread(
            target=self._download_worker,
            args=(download_url, version),
            daemon=True,
        ).start()

    def _download_worker(self, download_url, version):
        safe_version = re.sub(r"[^0-9A-Za-z._-]", "_", str(version or "latest"))
        dest = Path(tempfile.gettempdir()) / f"FlyIslandSetup-{safe_version}.exe"
        part = dest.with_suffix(".exe.part")

        try:
            req = urllib.request.Request(
                download_url,
                headers={"User-Agent": f"FlyIsland/{self.current_version}"},
            )
            with urllib.request.urlopen(req, timeout=60) as resp:
                total = int(resp.headers.get("Content-Length") or 0)
                downloaded = 0
                last_pct = -1

                with open(part, "wb") as handle:
                    while True:
                        chunk = resp.read(65536)
                        if not chunk:
                            break
                        handle.write(chunk)
                        downloaded += len(chunk)
                        if total > 0:
                            pct = min(100, int(downloaded * 100 / total))
                            if pct != last_pct:
                                last_pct = pct
                                self.progress.emit(pct)
                        elif last_pct != -1:
                            pass
                        else:
                            last_pct = -2
                            self.progress.emit(-1)

            os.replace(part, dest)
        except Exception as exc:
            try:
                if part.exists():
                    part.unlink()
            except OSError:
                pass
            self._busy = False
            self.download_failed.emit(f"Download failed: {exc}")
            return

        self._busy = False
        self.ready_to_install.emit(str(dest))

    @staticmethod
    def launch_installer(installer_path):
        """Run the downloaded Inno Setup installer silently and detach."""
        args = [str(installer_path), "/SILENT", "/SP-"]
        flags = 0
        if sys.platform == "win32":
            flags = (
                getattr(subprocess, "DETACHED_PROCESS", 0)
                | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
            )
        subprocess.Popen(args, creationflags=flags, close_fds=True)
