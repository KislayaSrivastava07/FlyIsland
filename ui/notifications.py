import asyncio
import threading

from PySide6.QtCore import QObject, Signal

try:
    from winsdk.windows.ui.notifications import (
        NotificationKinds,
        KnownNotificationBindings,
    )
    from winsdk.windows.ui.notifications.management import (
        UserNotificationListener,
        UserNotificationListenerAccessStatus,
    )
    WINSDK_AVAILABLE = True
except Exception:  # not Windows, or winsdk missing
    WINSDK_AVAILABLE = False


class NotificationListener(QObject):
    """
    Watches Windows toast notifications and emits `received` for each new one.

    received(app, title, body)
    access("allowed" | "denied" | "unavailable")
    """

    received = Signal(str, str, str)
    access = Signal(str)

    POLL_SECONDS = 1.0

    def __init__(self):
        super().__init__()

        self.status = "pending"  # lets the UI read it if it connects late
        self.error = ""          # last error text, shown as a tooltip in Settings
        self.listener = None
        self._seen = set()
        self._primed = False  # first scan only records what's already there

        self.loop = asyncio.new_event_loop()
        self.thread = threading.Thread(target=self._run_loop, daemon=True)
        self.thread.start()

        asyncio.run_coroutine_threadsafe(self._start(), self.loop)

    def _run_loop(self):
        asyncio.set_event_loop(self.loop)
        self.loop.run_forever()

    def _set_status(self, status):
        self.status = status
        self.access.emit(status)

    async def _start(self):
        if not WINSDK_AVAILABLE:
            self._set_status("unavailable")
            return

        try:
            # In winsdk, static properties are plain attributes (not get_...())
            self.listener = UserNotificationListener.current
            status = self.listener.get_access_status()

            if status == UserNotificationListenerAccessStatus.UNSPECIFIED:
                status = await self.listener.request_access_async()
        except Exception as exc:
            self.error = f"{type(exc).__name__}: {exc}"
            self._set_status("unavailable")
            return

        if status != UserNotificationListenerAccessStatus.ALLOWED:
            self._set_status("denied")
            return

        self._set_status("allowed")
        await self._poll()

    async def _poll(self):
        # Change events are not reliably available to desktop apps,
        # so check for new notifications once a second.
        while True:
            try:
                await self._check()
            except Exception as exc:
                self.error = f"{type(exc).__name__}: {exc}"
            await asyncio.sleep(self.POLL_SECONDS)

    async def _check(self):
        notifications = await self.listener.get_notifications_async(
            NotificationKinds.TOAST
        )

        current_ids = set()
        fresh = []
        for notification in notifications:
            current_ids.add(notification.id)
            if notification.id not in self._seen:
                fresh.append(notification)

        self._seen = current_ids

        if not self._primed:
            self._primed = True  # ignore notifications that already existed
            return

        for notification in fresh:
            app, title, body = self._parse(notification)
            if title or body:
                self.received.emit(app, title, body)

    @staticmethod
    def _parse(notification):
        app = ""
        title = ""
        body = ""

        try:
            app = notification.app_info.display_info.display_name or ""
        except Exception:
            pass

        try:
            binding = notification.notification.visual.get_binding(
                KnownNotificationBindings.toast_generic
            )
            if binding is not None:
                texts = [element.text for element in binding.get_text_elements()]
                if texts:
                    title = texts[0]
                    body = " ".join(texts[1:])
        except Exception:
            pass

        return app, title, body