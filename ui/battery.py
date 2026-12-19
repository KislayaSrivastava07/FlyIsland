import ctypes
import sys

from PySide6.QtCore import QObject, QTimer, Signal


class _SYSTEM_POWER_STATUS(ctypes.Structure):
    _fields_ = [
        ("ACLineStatus", ctypes.c_ubyte),
        ("BatteryFlag", ctypes.c_ubyte),
        ("BatteryLifePercent", ctypes.c_ubyte),
        ("SystemStatusFlag", ctypes.c_ubyte),
        ("BatteryLifeTime", ctypes.c_ulong),
        ("BatteryFullLifeTime", ctypes.c_ulong),
    ]


def read_battery_status():
    """
    Read Windows battery status via GetSystemPowerStatus.

    Returns (has_battery, percent, plugged_in):
      - has_battery: False on desktops or non-Windows platforms
      - percent: int 0..100 (or None if unknown)
      - plugged_in: bool (True when AC power is connected)
    """
    if sys.platform != "win32":
        return False, None, False

    try:
        status = _SYSTEM_POWER_STATUS()
        ok = ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(status))
        if not ok:
            return False, None, False
    except Exception:
        return False, None, False

    no_battery = bool(status.BatteryFlag & 128) or status.BatteryFlag == 255
    has_battery = not no_battery
    percent = None if status.BatteryLifePercent == 255 else min(100, int(status.BatteryLifePercent))
    plugged_in = status.ACLineStatus == 1
    return has_battery, percent, plugged_in


class BatteryMonitor(QObject):
    """
    Polls Windows power status and emits:
      - `plugged_in(percent)` when the charger is connected
      - `unplugged(percent)` when the charger is disconnected
      - `low_battery(percent)` once per discharge cycle when battery <= 15%
      - `changed(percent, plugged_in)` whenever level or AC state changes
    """

    plugged_in = Signal(int)
    unplugged = Signal(int)
    low_battery = Signal(int)
    changed = Signal(int, bool)

    POLL_MS = 700
    LOW_THRESHOLD = 15

    def __init__(self, parent=None):
        super().__init__(parent)
        self.has_battery = False
        self.percent = None
        self.is_plugged_in = False
        self._primed = False
        self._low_alerted = False

        self._timer = QTimer(self)
        self._timer.setInterval(self.POLL_MS)
        self._timer.timeout.connect(self.poll)
        self.poll()
        self._timer.start()

    def poll(self):
        has_battery, percent, plugged = read_battery_status()
        self.has_battery = has_battery

        if not has_battery or percent is None:
            return

        if not self._primed:
            self._primed = True
            self.percent = percent
            self.is_plugged_in = plugged
            # Avoid firing an immediate low-battery alert at startup if already low
            self._low_alerted = not plugged and percent <= self.LOW_THRESHOLD
            return

        was_plugged = self.is_plugged_in
        prev_percent = self.percent
        self.percent = percent
        self.is_plugged_in = plugged

        if plugged != was_plugged or percent != prev_percent:
            self.changed.emit(percent, plugged)

        if plugged and not was_plugged:
            self._low_alerted = False
            self.plugged_in.emit(percent)
        elif not plugged and was_plugged:
            self.unplugged.emit(percent)

        if plugged or percent >= self.LOW_THRESHOLD + 5:
            self._low_alerted = False
        elif not plugged and percent <= self.LOW_THRESHOLD and not self._low_alerted:
            self._low_alerted = True
            self.low_battery.emit(percent)
