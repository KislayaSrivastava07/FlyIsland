import asyncio
from datetime import datetime, timezone
import threading

from PySide6.QtCore import QObject, Signal

from winsdk.windows.media.control import (
    GlobalSystemMediaTransportControlsSessionManager
)

NO_MUSIC = ("No music playing", "Open Spotify or another media app", "⏸")
TICKS_PER_SECOND = 10_000_000


def _to_seconds(timespan):
    """Convert a WinRT TimeSpan (timedelta) to float seconds."""
    if timespan is None:
        return 0.0
    if hasattr(timespan, "total_seconds"):
        return float(timespan.total_seconds())
    return float(timespan) / TICKS_PER_SECOND


class MusicController(QObject):
    updated = Signal(str, str, str)
    timeline_updated = Signal(float, float, bool)  # (position_sec, duration_sec, can_seek)

    POLL_SECONDS = 1.0

    def __init__(self):
        super().__init__()

        self.loop = asyncio.new_event_loop()
        self.manager = None
        self._last = None  # last (title, artist, state) we emitted
        self._last_timeline = None  # last (pos_int, dur_int, can_seek)
        self._start_offset = 0.0  # start_time in seconds for accurate seeking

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

    def emit_timeline(self, position, duration, can_seek, force=False):
        key = (round(position), round(duration), bool(can_seek))
        if force or key != self._last_timeline:
            self._last_timeline = key
            self.timeline_updated.emit(float(position), float(duration), bool(can_seek))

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
                self._start_offset = 0.0
                self.emit_state(*NO_MUSIC, force=force)
                self.emit_timeline(0.0, 0.0, False, force=force)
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

            # Read live timeline (start/end/position + extrapolation while playing)
            try:
                tl = session.get_timeline_properties()
                start_sec = _to_seconds(tl.start_time)
                end_sec = _to_seconds(tl.end_time)
                pos_sec = _to_seconds(tl.position)
                duration = max(0.0, end_sec - start_sec)
                self._start_offset = start_sec

                if duration > 0.0:
                    elapsed = max(0.0, pos_sec - start_sec)
                    if status == 4:
                        updated_at = tl.last_updated_time
                        if updated_at is not None and updated_at.year > 1970:
                            if updated_at.tzinfo is None:
                                updated_at = updated_at.replace(tzinfo=timezone.utc)
                            delta = (datetime.now(timezone.utc) - updated_at).total_seconds()
                            rate = getattr(playback, "playback_rate", None) or 1.0
                            if delta > 0.0:
                                elapsed += delta * float(rate)
                    elapsed = max(0.0, min(duration, elapsed))
                    self.emit_timeline(elapsed, duration, True, force=force)
                else:
                    self.emit_timeline(0.0, 0.0, False, force=force)
            except Exception:
                self.emit_timeline(0.0, 0.0, False, force=force)

        except Exception:
            # The session usually throws while the media app is closing,
            # so treat it the same as "nothing is playing".
            self._start_offset = 0.0
            self.emit_state(*NO_MUSIC, force=force)
            self.emit_timeline(0.0, 0.0, False, force=force)

    # ---------- controls ----------

    def seek(self, seconds):
        """Seek the current media session to `seconds` from track start."""
        asyncio.run_coroutine_threadsafe(
            self.perform_seek(seconds), self.loop
        )

    async def perform_seek(self, seconds):
        try:
            if self.manager is None:
                return
            session = self.manager.get_current_session()
            if session is None:
                return
            target_sec = max(0.0, self._start_offset + float(seconds))
            ticks = int(round(target_sec * TICKS_PER_SECOND))
            await session.try_change_playback_position_async(ticks)
            await asyncio.sleep(0.2)
            await self.refresh(force=True)
        except Exception:
            await self.refresh(force=True)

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