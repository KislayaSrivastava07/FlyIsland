
import sys

from PySide6.QtWidgets import QApplication
from ui.island import FlyIsland
from ui.clipboard import ClipboardMonitor
from ui.music import MusicController
from ui.notifications import NotificationListener
from ui.updater import UpdateChecker
from ui.battery import BatteryMonitor

def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Fly Island Python")

    # Initialize clipboard monitoring
    clipboard_monitor = ClipboardMonitor()
    clipboard_monitor.start(app.clipboard())

    # Initialize Windows music controller
    music_controller = MusicController()

    # Initialize notification listener
    notification_listener = NotificationListener()

    # Initialize update checker
    updater = UpdateChecker()

    # Initialize battery / charging monitor
    battery_monitor = BatteryMonitor()

    # Create and show the Dynamic Island
    island = FlyIsland(
        clipboard_monitor,
        music_controller,
        notification_listener,
        updater,
        battery_monitor,
    )

    # Start application event loop
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
