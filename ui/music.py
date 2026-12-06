import asyncio
import threading

from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton
)

from winsdk.windows.media.control import (
    GlobalSystemMediaTransportControlsSessionManager
)

NO_MUSIC = ("No music playing", "Open Spotify or another media app", "⏸")


class MusicController(QObject):
    updated = Signal(str, str, str)

    POLL_SECONDS = 1.0

    def __init__(self):
        super().__init__()

        self.loop = asyncio.new_event_loop()
        self.manager = None
        self.session = None
        self._last = None  # last (title, artist, state) we emitted

        self.thread = threading.Thread(
            target=self.run_loop,
            daemon=True
        )
        self.thread.start()

        asyncio.run_coroutine_threadsafe(
            self.initialize(), self.loop
        )

    def run_loop(self):
        asyncio.set_event_loop(self.loop)
        self.loop.run_forever()

    # ---------- helpers ----------

    def emit_state(self, title, artist, state, force=False):
        """Emit only when something changed (the poller runs every second)."""
        current = (title, artist, state)
        if force or current != self._last:
            self._last = current
            self.updated.emit(title, artist, state)

    def refresh_now(self):
        """Called by the UI when it wants a fresh, guaranteed update."""
        asyncio.run_coroutine_threadsafe(self.refresh(force=True), self.loop)

    # ---------- startup + polling ----------

    async def initialize(self):
        try:
            self.manager = await (
                GlobalSystemMediaTransportControlsSessionManager
                .request_async()
            )
        except Exception:
            self.emit_state(
                "Music unavailable",
                "Could not connect to Windows media controls",
                "⏸"
            )
            return

        await self.refresh(force=True)
        await self.poll()

    async def poll(self):
        # Windows does not push a message we listen to here, so check
        # regularly. This is what notices when the media app is closed.
        while True:
            await asyncio.sleep(self.POLL_SECONDS)
            await self.refresh()

    # ---------- reading state ----------

    async def refresh(self, force=False):
        try:
            if self.manager is None:
                return

            self.session = self.manager.get_current_session()

            if self.session is None:
                self.emit_state(*NO_MUSIC, force=force)
                return

            properties = await (
                self.session.try_get_media_properties_async()
            )

            playback = self.session.get_playback_info()
            status = playback.playback_status

            title = properties.title or "Unknown title"
            artist = properties.artist or "Unknown artist"

            if status == 4:
                state = "▶ Playing"
            elif status == 5:
                state = "⏸ Paused"
            else:
                state = "♪ Ready"

            self.emit_state(title, artist, state, force=force)

        except Exception:
            # The session usually throws while the media app is closing,
            # so treat it the same as "nothing is playing".
            self.session = None
            self.emit_state(*NO_MUSIC, force=force)

    # ---------- controls ----------

    def run_action(self, action):
        asyncio.run_coroutine_threadsafe(
            self.perform_action(action), self.loop
        )

    async def perform_action(self, action):
        try:
            if self.manager is None:
                return

            self.session = self.manager.get_current_session()

            if self.session is None:
                await self.refresh(force=True)
                return

            if action == "play_pause":
                await self.session.try_toggle_play_pause_async()
            elif action == "next":
                await self.session.try_skip_next_async()
            elif action == "previous":
                await self.session.try_skip_previous_async()

            await asyncio.sleep(0.3)
            await self.refresh(force=True)

        except Exception:
            await self.refresh(force=True)


class MusicWindow(QDialog):
    def __init__(self, controller):
        super().__init__()

        self.controller = controller

        self.setWindowTitle("Fly Island - Music")
        self.setFixedSize(360, 250)

        self.setStyleSheet("""
            QDialog {
                background-color: #111111;
                color: white;
            }
            QLabel {
                color: white;
            }
            QPushButton {
                background-color: #292929;
                color: white;
                border: none;
                border-radius: 12px;
                padding: 12px;
                font-size: 16px;
            }
            QPushButton:hover {
                background-color: #444444;
            }
        """)

        layout = QVBoxLayout(self)

        heading = QLabel("NOW PLAYING")
        heading.setStyleSheet(
            "color: #999999; font-size: 11px; font-weight: bold;"
        )

        self.song_label = QLabel("Connecting to Windows...")
        self.song_label.setStyleSheet(
            "font-size: 19px; font-weight: bold;"
        )
        self.song_label.setWordWrap(True)

        self.artist_label = QLabel("Please wait")
        self.artist_label.setStyleSheet(
            "color: #999999; font-size: 13px;"
        )

        self.status_label = QLabel("♪ Ready")

        layout.addWidget(heading)
        layout.addWidget(self.song_label)
        layout.addWidget(self.artist_label)
        layout.addWidget(self.status_label)

        controls = QHBoxLayout()

        previous_button = QPushButton("⏮")
        self.play_button = QPushButton("⏯")
        next_button = QPushButton("⏭")

        previous_button.clicked.connect(
            lambda: self.controller.run_action("previous")
        )
        self.play_button.clicked.connect(
            lambda: self.controller.run_action("play_pause")
        )
        next_button.clicked.connect(
            lambda: self.controller.run_action("next")
        )

        controls.addWidget(previous_button)
        controls.addWidget(self.play_button)
        controls.addWidget(next_button)

        layout.addLayout(controls)

        self.controller.updated.connect(self.update_track)

    def update_track(self, title, artist, status):
        self.song_label.setText(title)
        self.artist_label.setText(artist)
        self.status_label.setText(status)