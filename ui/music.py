import asyncio
import threading

from PySide6.QtCore import QObject, Signal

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

            session = self.manager.get_current_session()

            if session is None:
                self.emit_state(*NO_MUSIC, force=force)
                return

            properties = await (
                session.try_get_media_properties_async()
            )

            playback = session.get_playback_info()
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

            session = self.manager.get_current_session()

            if session is None:
                await self.refresh(force=True)
                return

            if action == "play_pause":
                await session.try_toggle_play_pause_async()
            elif action == "next":
                await session.try_skip_next_async()
            elif action == "previous":
                await session.try_skip_previous_async()

            await asyncio.sleep(0.3)
            await self.refresh(force=True)

        except Exception:
            await self.refresh(force=True)