import ctypes
import math
import sys
import time
from ctypes import wintypes

from PySide6.QtCore import Qt, QObject, QPointF, QRectF, QTimer, Signal
from PySide6.QtGui import QColor, QCursor, QLinearGradient, QPainter, QPainterPath, QPen, QPolygonF
from PySide6.QtWidgets import QWidget


# ---------- Shared cat coats (base fur, inner ear, nose, markings) ----------

CAT_COATS = {
    "Snow": {
        "fur": "#F5F5F7",
        "ear_inner": "#FF8FAB",
        "nose": "#FF6B8B",
        "whisker": (180, 180, 190, 180),
        "eye_dark": "#1C1C1E",
        "eye_bg": "#FFFFFF",
        "detail": None,
        "swatch": "#F5F5F7",
    },
    "Void": {
        "fur": "#26262B",
        "ear_inner": "#5A4458",
        "nose": "#9E7B9B",
        "whisker": (150, 150, 165, 190),
        "eye_dark": "#111111",
        "eye_bg": "#FFD60A",  # glowing yellow eyes!
        "detail": "void_outline",
        "swatch": "#26262B",
    },
    "Ginger": {
        "fur": "#FF9F43",
        "ear_inner": "#FFC4A3",
        "nose": "#E85D75",
        "whisker": (255, 225, 190, 195),
        "eye_dark": "#2C1B10",
        "eye_bg": "#FFFFFF",
        "detail": "tabby",
        "swatch": "#FF9F43",
    },
    "Tuxedo": {
        "fur": "#232329",
        "ear_inner": "#D98BA0",
        "nose": "#FF8FAB",
        "whisker": (220, 220, 230, 195),
        "eye_dark": "#111111",
        "eye_bg": "#9BF6FF",
        "detail": "tuxedo",
        "swatch": "#3A3A44",
    },
    "Calico": {
        "fur": "#FFF5E4",
        "ear_inner": "#FF9EB5",
        "nose": "#FF6B8B",
        "whisker": (185, 170, 155, 185),
        "eye_dark": "#221C18",
        "eye_bg": "#FFFFFF",
        "detail": "calico",
        "swatch": "#F4C28C",
    },
}

CAT_STYLE = {"coat": "Snow"}


def current_coat():
    return CAT_COATS.get(CAT_STYLE["coat"], CAT_COATS["Snow"])


def draw_cat_head(painter, ear_lift=0.0, coat=None):
    """Draw the shared chubby cat head, ears, coat markings, and whiskers centered at (0, 0)."""
    c = coat or current_coat()
    fur = QColor(c["fur"])
    ear_inner = QColor(c["ear_inner"])
    detail = c["detail"]

    outline_pen = (
        QPen(QColor(255, 255, 255, 70), 1.0)
        if detail in ("void_outline", "tuxedo")
        else Qt.PenStyle.NoPen
    )

    # Outer ears
    painter.setPen(outline_pen)
    painter.setBrush(fur)
    left_ear = QPolygonF([
        QPointF(-10.5, -3.5),
        QPointF(-11.5, -14.0 - ear_lift),
        QPointF(-3.0, -8.5),
    ])
    right_ear = QPolygonF([
        QPointF(10.5, -3.5),
        QPointF(11.5, -14.0 - ear_lift),
        QPointF(3.0, -8.5),
    ])
    painter.drawPolygon(left_ear)
    painter.drawPolygon(right_ear)

    # Calico colored right ear
    if detail == "calico":
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#E88D48"))
        painter.drawPolygon(right_ear)

    # Inner ears
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(ear_inner)
    painter.drawPolygon(QPolygonF([
        QPointF(-9.0, -5.2),
        QPointF(-9.8, -11.4 - ear_lift * 0.7),
        QPointF(-4.8, -8.2),
    ]))
    painter.drawPolygon(QPolygonF([
        QPointF(9.0, -5.2),
        QPointF(9.8, -11.4 - ear_lift * 0.7),
        QPointF(4.8, -8.2),
    ]))

    # Chubby round head
    head_rect = QRectF(-12.0, -9.0, 24.0, 19.5)
    painter.setPen(outline_pen)
    painter.setBrush(fur)
    painter.drawEllipse(head_rect)

    # Coat markings clipped to the head ellipse
    if detail in ("tabby", "tuxedo", "calico"):
        clip = QPainterPath()
        clip.addEllipse(head_rect)
        painter.save()
        painter.setClipPath(clip)
        painter.setPen(Qt.PenStyle.NoPen)
        if detail == "tabby":
            painter.setBrush(QColor("#D97224"))
            for sx, sh in ((-3.0, 4.2), (0.0, 5.2), (3.0, 4.2)):
                painter.drawRoundedRect(QRectF(sx - 0.9, -9.2, 1.8, sh), 0.9, 0.9)
        elif detail == "tuxedo":
            painter.setBrush(QColor("#F5F5F7"))
            painter.drawEllipse(QRectF(-7.5, 0.8, 15.0, 10.5))
        elif detail == "calico":
            painter.setBrush(QColor("#E88D48"))
            painter.drawEllipse(QRectF(2.5, -10.0, 12.0, 10.0))
            painter.setBrush(QColor("#36302E"))
            painter.drawEllipse(QRectF(-13.0, -9.5, 10.5, 9.5))
        painter.restore()

    # Whiskers
    painter.setPen(QPen(QColor(*c["whisker"]), 1.0))
    for side in (-1, 1):
        painter.drawLine(QPointF(side * 9.5, 1.0), QPointF(side * 14.2, 0.2))
        painter.drawLine(QPointF(side * 9.5, 3.0), QPointF(side * 14.0, 4.0))


def draw_cat_nose_and_smile(painter, coat=None):
    c = coat or current_coat()
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(c["nose"]))
    painter.drawPolygon(QPolygonF([
        QPointF(-1.5, 1.5), QPointF(1.5, 1.5), QPointF(0.0, 3.1)
    ]))
    line_color = QColor("#E5E5EA") if c["detail"] == "void_outline" else QColor(c["eye_dark"])
    painter.setPen(QPen(line_color, 1.3, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    mouth = QPainterPath()
    mouth.moveTo(-3.2, 4.2)
    mouth.quadTo(-1.5, 6.2, 0.0, 4.0)
    mouth.quadTo(1.5, 6.2, 3.2, 4.2)
    painter.drawPath(mouth)


# ---------- System Monitors (Caps Lock + Windows Master Volume/Mute) ----------

def is_caps_lock_on():
    """Return True if Caps Lock is currently toggled on (Windows only)."""
    if sys.platform != "win32":
        return False
    try:
        return bool(ctypes.windll.user32.GetKeyState(0x14) & 1)
    except Exception:
        return False


class CapsLockMonitor(QObject):
    """Lightweight poller that emits `toggled(bool)` when Caps Lock changes."""

    toggled = Signal(bool)
    POLL_MS = 200

    def __init__(self, parent=None):
        super().__init__(parent)
        self._state = is_caps_lock_on()
        self._timer = QTimer(self)
        self._timer.setInterval(self.POLL_MS)
        self._timer.timeout.connect(self.poll)
        self._timer.start()

    def poll(self):
        current = is_caps_lock_on()
        if current != self._state:
            self._state = current
            self.toggled.emit(current)


class _GUID(ctypes.Structure):
    _fields_ = [
        ("Data1", wintypes.DWORD),
        ("Data2", wintypes.WORD),
        ("Data3", wintypes.WORD),
        ("Data4", ctypes.c_ubyte * 8),
    ]

    @classmethod
    def from_str(cls, text):
        parts = text.strip("{}").split("-")
        d4 = bytes.fromhex(parts[3] + parts[4])
        return cls(
            int(parts[0], 16),
            int(parts[1], 16),
            int(parts[2], 16),
            (ctypes.c_ubyte * 8)(*d4),
        )


def _com_vtable(ptr, index, restype, *argtypes):
    vtable = ctypes.cast(ptr, ctypes.POINTER(ctypes.c_void_p)).contents.value
    fn_addr = ctypes.cast(vtable, ctypes.POINTER(ctypes.c_void_p))[index]
    return ctypes.WINFUNCTYPE(restype, ctypes.c_void_p, *argtypes)(fn_addr)


def _com_release(ptr):
    if ptr:
        try:
            _com_vtable(ptr, 2, ctypes.c_ulong)(ptr)
        except Exception:
            pass


def read_master_volume():
    """
    Read Windows default audio output master volume and mute via WASAPI COM.
    Returns (percent: int 0..100, muted: bool) or (None, None) if unavailable.
    """
    if sys.platform != "win32":
        return None, None

    ole32 = ctypes.windll.ole32
    ole32.CoInitialize(None)
    enum_ptr = ctypes.c_void_p()
    dev_ptr = ctypes.c_void_p()
    vol_ptr = ctypes.c_void_p()

    try:
        clsid_enum = _GUID.from_str("{BCDE0395-E52F-467C-8E3D-C4579291692E}")
        iid_enum = _GUID.from_str("{A95664D2-9614-4F35-A746-DE8DB63617E6}")
        iid_vol = _GUID.from_str("{5CDF2C82-841E-4546-9722-0CF74078229A}")

        hr = ole32.CoCreateInstance(
            ctypes.byref(clsid_enum),
            None,
            23,  # CLSCTX_ALL
            ctypes.byref(iid_enum),
            ctypes.byref(enum_ptr),
        )
        if hr != 0 or not enum_ptr.value:
            return None, None

        get_default = _com_vtable(
            enum_ptr, 4, ctypes.c_long,
            ctypes.c_int, ctypes.c_int, ctypes.POINTER(ctypes.c_void_p),
        )
        if get_default(enum_ptr, 0, 1, ctypes.byref(dev_ptr)) != 0 or not dev_ptr.value:
            return None, None

        activate = _com_vtable(
            dev_ptr, 3, ctypes.c_long,
            ctypes.POINTER(_GUID), wintypes.DWORD, ctypes.c_void_p,
            ctypes.POINTER(ctypes.c_void_p),
        )
        if activate(dev_ptr, ctypes.byref(iid_vol), 23, None, ctypes.byref(vol_ptr)) != 0 or not vol_ptr.value:
            return None, None

        scalar = ctypes.c_float(0.0)
        muted = wintypes.BOOL(0)
        get_scalar = _com_vtable(vol_ptr, 9, ctypes.c_long, ctypes.POINTER(ctypes.c_float))
        get_mute = _com_vtable(vol_ptr, 15, ctypes.c_long, ctypes.POINTER(wintypes.BOOL))

        if get_scalar(vol_ptr, ctypes.byref(scalar)) != 0:
            return None, None
        if get_mute(vol_ptr, ctypes.byref(muted)) != 0:
            return None, None

        pct = max(0, min(100, round(scalar.value * 100)))
        return pct, bool(muted.value)
    except Exception:
        return None, None
    finally:
        _com_release(vol_ptr)
        _com_release(dev_ptr)
        _com_release(enum_ptr)


class VolumeMonitor(QObject):
    """Polls Windows master volume/mute and emits funny threshold events."""

    muted = Signal()
    maxed = Signal()
    POLL_MS = 350

    def __init__(self, parent=None):
        super().__init__(parent)
        self._primed = False
        self._last_pct = None
        self._last_muted = None
        self._timer = QTimer(self)
        self._timer.setInterval(self.POLL_MS)
        self._timer.timeout.connect(self.poll)
        self.poll()
        self._timer.start()

    def poll(self):
        pct, is_muted = read_master_volume()
        if pct is None:
            return

        if not self._primed:
            self._primed = True
            self._last_pct = pct
            self._last_muted = is_muted
            return

        was_muted = self._last_muted
        was_pct = self._last_pct
        self._last_pct = pct
        self._last_muted = is_muted

        if is_muted and not was_muted:
            self.muted.emit()
        elif not is_muted and pct >= 99 and (was_pct is None or was_pct < 99):
            self.maxed.emit()


# ---------- Animated Reaction Cat (Peeks) ----------

class MoodCat(QWidget):
    """
    Animated comic cat mascot supporting funny peek moods:
      - "yell"      : Caps Lock ON (shaking shouting cat + ! marks)
      - "shh"       : Caps Lock OFF (calm relieved cat)
      - "sleepy"    : Low battery (droopy swaying cat + floating Zzz)
      - "unplugged" : Charger pulled <80% (skeptical o_O cat + sliding sweat drop)
      - "cool"      : Charger pulled >=80% (bouncing cat wearing sunglasses)
      - "curious"   : USB device connected (head-tilting sparkly-eyed cat + ?)
      - "muted"     : Volume muted (cat covering both ears with paws)
      - "loud"      : Volume at 100% (cat blown sideways by sound waves)
      - "night"     : Late-night bedtime reminder (cat in a starry nightcap)
      - "hydrate"   : Drink water reminder (cat holding a blue water cup)
      - "posture"   : Stretch / posture check (stretching arched cat)
      - "confetti"  : Pomodoro finished (cheering cat with falling confetti)
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(50, 38)
        self._mood = "curious"
        self._started_at = 0.0
        self._elapsed = 0.0
        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._tick)

    def start(self, mood):
        self._mood = mood
        self._started_at = time.monotonic()
        self._elapsed = 0.0
        self._timer.start()
        self.update()

    def stop(self):
        self._timer.stop()

    def _tick(self):
        self._elapsed = time.monotonic() - self._started_at
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        t = self._elapsed
        mood = self._mood
        coat = current_coat()

        dx = dy = tilt = 0.0
        if mood == "yell":
            dx = math.sin(t * 68.0) * 2.2
            dy = math.cos(t * 60.0) * 1.2
        elif mood == "loud":
            dx = 3.2 + math.sin(t * 75.0) * 1.6
            tilt = 14.0 + math.sin(t * 45.0) * 3.0
        elif mood == "shh":
            dy = math.sin(t * 3.5) * 1.3
        elif mood in ("sleepy", "night"):
            tilt = math.sin(t * 2.4) * 7.0
            dy = 1.5 + math.sin(t * 2.4) * 1.2
        elif mood == "unplugged":
            dx = math.sin(t * 32.0) * 1.4 if t < 0.45 else 0.0
            tilt = -4.0
        elif mood in ("cool", "confetti"):
            dy = -abs(math.sin(t * 8.5)) * 3.0
            tilt = math.sin(t * 8.5) * 5.0
        elif mood == "curious":
            tilt = math.sin(t * 4.5) * 11.0
            dy = -abs(math.sin(t * 4.5)) * 1.4
        elif mood == "muted":
            dy = math.sin(t * 5.0) * 1.0
        elif mood == "hydrate":
            dy = -abs(math.sin(t * 5.5)) * 1.6
        elif mood == "posture":
            dy = -2.2 * (0.5 + 0.5 * math.sin(t * 4.0))

        cx, cy = 22.0 + dx, 21.5 + dy

        painter.save()
        painter.translate(cx, cy)
        if tilt:
            painter.rotate(tilt)

        ear_lift = (
            1.8 if mood in ("yell", "curious", "confetti")
            else (-1.5 if mood in ("sleepy", "night", "muted") else 0.0)
        )
        draw_cat_head(painter, ear_lift=ear_lift, coat=coat)

        if mood in ("yell", "loud"):
            self._draw_yell_face(painter, coat)
        elif mood in ("shh", "muted"):
            self._draw_shh_face(painter, coat)
        elif mood in ("sleepy", "night"):
            self._draw_sleepy_face(painter, coat)
        elif mood == "unplugged":
            self._draw_unplugged_face(painter, coat, t)
        elif mood == "cool":
            self._draw_cool_face(painter, coat, t)
        elif mood == "confetti":
            self._draw_happy_face(painter, coat)
        else:
            self._draw_curious_face(painter, coat)

        # Head-attached props
        if mood == "muted":
            self._draw_ear_paws(painter, coat)
        elif mood == "night":
            self._draw_nightcap(painter, t)
        elif mood == "hydrate":
            self._draw_water_cup(painter, t)
        elif mood == "posture":
            self._draw_stretch_paws(painter, coat, t)

        painter.restore()

        # Floating comic props outside rotated head
        if mood == "yell":
            self._draw_yell_marks(painter, t)
        elif mood == "loud":
            self._draw_sound_waves(painter, t)
        elif mood in ("sleepy", "night"):
            self._draw_zzz(painter, t)
        elif mood == "curious":
            self._draw_question_mark(painter, t)
        elif mood == "shh":
            self._draw_soft_sparkles(painter, t)
        elif mood == "confetti":
            self._draw_confetti(painter, t)

    def _eye_stroke(self, coat):
        return QColor("#FFD60A") if coat["detail"] == "void_outline" else QColor(coat["eye_dark"])

    def _draw_yell_face(self, painter, coat):
        for side in (-1, 1):
            ex = side * 4.6
            painter.setPen(QPen(QColor("#1C1C1E"), 1.1))
            painter.setBrush(QColor(coat["eye_bg"]))
            painter.drawEllipse(QPointF(ex, -1.6), 2.7, 2.7)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(coat["eye_dark"]))
            painter.drawEllipse(QPointF(ex, -1.6), 1.2, 1.2)
            painter.setPen(QPen(self._eye_stroke(coat), 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            painter.drawLine(QPointF(ex - side * 2.8, -5.0), QPointF(ex + side * 2.2, -3.4))

        painter.setPen(QPen(QColor("#1C1C1E"), 1.1))
        painter.setBrush(QColor("#FF453A"))
        painter.drawEllipse(QPointF(0.0, 4.6), 4.2, 3.6)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#FF8FAB"))
        painter.drawEllipse(QPointF(0.0, 6.4), 2.3, 1.3)

    def _draw_shh_face(self, painter, coat):
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(255, 110, 150, 110))
        painter.drawEllipse(QPointF(-7.2, 2.5), 2.5, 1.5)
        painter.drawEllipse(QPointF(7.2, 2.5), 2.5, 1.5)
        painter.setPen(QPen(self._eye_stroke(coat), 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        for side in (-1, 1):
            ex = side * 4.6
            arc = QPainterPath()
            arc.moveTo(ex - 2.6, -1.0)
            arc.quadTo(ex, 1.4, ex + 2.6, -1.0)
            painter.drawPath(arc)
        draw_cat_nose_and_smile(painter, coat)

    def _draw_happy_face(self, painter, coat):
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(255, 110, 150, 125))
        painter.drawEllipse(QPointF(-7.2, 2.5), 2.5, 1.5)
        painter.drawEllipse(QPointF(7.2, 2.5), 2.5, 1.5)
        painter.setPen(QPen(self._eye_stroke(coat), 1.7, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        for side in (-1, 1):
            ex = side * 4.6
            arc = QPainterPath()
            arc.moveTo(ex - 2.6, 0.5)
            arc.quadTo(ex, -2.8, ex + 2.6, 0.5)
            painter.drawPath(arc)
        draw_cat_nose_and_smile(painter, coat)

    def _draw_sleepy_face(self, painter, coat):
        painter.setPen(QPen(self._eye_stroke(coat), 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        for side in (-1, 1):
            ex = side * 4.6
            painter.drawLine(QPointF(ex - 2.6, -0.5), QPointF(ex + 2.6, -0.5))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(coat["nose"]))
        painter.drawEllipse(QPointF(0.0, 4.6), 1.8, 2.2)

    def _draw_unplugged_face(self, painter, coat, t):
        painter.setPen(QPen(self._eye_stroke(coat), 1.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawLine(QPointF(-7.2, -1.0), QPointF(-2.2, -1.0))

        painter.setPen(QPen(QColor("#1C1C1E"), 1.2))
        painter.setBrush(QColor(coat["eye_bg"]))
        painter.drawEllipse(QPointF(4.8, -1.3), 3.3, 3.3)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(coat["eye_dark"]))
        painter.drawEllipse(QPointF(4.8, -1.3), 1.3, 1.3)

        painter.setPen(QPen(self._eye_stroke(coat), 1.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawLine(QPointF(-2.5, 4.5), QPointF(2.5, 4.0))

        drop_y = -6.5 + ((t * 5.0) % 5.5)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#5AC8FA"))
        drop = QPainterPath()
        drop.moveTo(8.2, drop_y - 2.8)
        drop.quadTo(10.2, drop_y + 1.0, 8.2, drop_y + 2.2)
        drop.quadTo(6.2, drop_y + 1.0, 8.2, drop_y - 2.8)
        painter.drawPath(drop)

    def _draw_cool_face(self, painter, coat, t):
        painter.setPen(QPen(QColor(255, 255, 255, 80), 0.7))
        painter.setBrush(QColor("#111111"))
        painter.drawRoundedRect(QRectF(-9.8, -4.4, 8.6, 5.6), 2.0, 2.0)
        painter.drawRoundedRect(QRectF(1.2, -4.4, 8.6, 5.6), 2.0, 2.0)
        painter.setPen(QPen(QColor("#111111"), 1.8))
        painter.drawLine(QPointF(-1.5, -2.4), QPointF(1.5, -2.4))

        glint = ((t * 1.4) % 1.4) * 7.0 - 2.0
        painter.setPen(QPen(QColor(255, 255, 255, 190), 1.3, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        for lx in (-8.0, 3.0):
            gx = lx + max(0.0, min(5.0, glint))
            painter.drawLine(QPointF(gx, -3.5), QPointF(gx - 1.6, 0.2))

        draw_cat_nose_and_smile(painter, coat)

    def _draw_curious_face(self, painter, coat):
        for side in (-1, 1):
            ex = side * 4.7
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(coat["eye_bg"]) if coat["detail"] == "void_outline" else QColor(coat["eye_dark"]))
            painter.drawEllipse(QPointF(ex, -1.0), 3.1, 3.3)
            if coat["detail"] == "void_outline":
                painter.setBrush(QColor("#111111"))
                painter.drawEllipse(QPointF(ex, -1.0), 1.6, 2.3)
            painter.setBrush(QColor("white"))
            painter.drawEllipse(QPointF(ex - 1.0, -2.1), 1.1, 1.1)
            painter.drawEllipse(QPointF(ex + 0.9, 0.3), 0.55, 0.55)
        draw_cat_nose_and_smile(painter, coat)

    def _draw_ear_paws(self, painter, coat):
        painter.setPen(QPen(QColor(0, 0, 0, 70), 0.9))
        painter.setBrush(QColor(coat["fur"]))
        painter.drawEllipse(QRectF(-15.0, -9.0, 6.5, 9.5))
        painter.drawEllipse(QRectF(8.5, -9.0, 6.5, 9.5))

    def _draw_nightcap(self, painter, t):
        sway = math.sin(t * 3.0) * 2.0
        cap = QPainterPath()
        cap.moveTo(-10.0, -7.0)
        cap.quadTo(0.0, -17.5, 11.0, -12.0 + sway)
        cap.quadTo(8.0, -6.5, 9.5, -7.0)
        cap.closeSubpath()
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#4B7BEC"))
        painter.drawPath(cap)
        painter.setBrush(QColor("#F5F5F7"))
        painter.drawRoundedRect(QRectF(-10.5, -8.8, 20.5, 3.2), 1.5, 1.5)
        painter.drawEllipse(QPointF(12.2, -11.2 + sway), 2.6, 2.6)

    def _draw_water_cup(self, painter, t):
        bob = math.sin(t * 6.0) * 1.2
        cup = QPolygonF([
            QPointF(11.0, 0.0 + bob),
            QPointF(18.5, 0.0 + bob),
            QPointF(17.5, 10.0 + bob),
            QPointF(12.0, 10.0 + bob),
        ])
        painter.setPen(QPen(QColor(220, 240, 255, 220), 1.0))
        painter.setBrush(QColor("#38BDF8"))
        painter.drawPolygon(cup)
        painter.setPen(QPen(QColor("#FF6B8B"), 1.3))
        painter.drawLine(QPointF(15.5, 0.5 + bob), QPointF(17.2, -4.5 + bob))

    def _draw_stretch_paws(self, painter, coat, t):
        reach = 2.0 * (0.5 + 0.5 * math.sin(t * 4.0))
        painter.setPen(QPen(QColor(0, 0, 0, 60), 0.9))
        painter.setBrush(QColor(coat["fur"]))
        painter.drawRoundedRect(QRectF(-15.5, -11.0 - reach, 4.8, 9.0), 2.4, 2.4)
        painter.drawRoundedRect(QRectF(10.7, -11.0 - reach, 4.8, 9.0), 2.4, 2.4)

    def _draw_yell_marks(self, painter, t):
        pulse = 0.7 + 0.3 * abs(math.sin(t * 24.0))
        font = self.font()
        font.setPixelSize(round(12 * pulse))
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(QColor("#FF453A"))
        painter.drawText(QRectF(36, 1, 14, 16), Qt.AlignmentFlag.AlignCenter, "!")
        painter.setPen(QColor("#FFD60A"))
        painter.drawText(QRectF(0, 2, 12, 14), Qt.AlignmentFlag.AlignCenter, "!")

    def _draw_sound_waves(self, painter, t):
        shift = (t * 20.0) % 10.0
        for i, color in enumerate(("#FF453A", "#FF9F0A", "#FFD60A")):
            x = 2.0 + ((shift + i * 3.5) % 10.0)
            alpha = max(40, int(230 - x * 16))
            c = QColor(color)
            c.setAlpha(alpha)
            painter.setPen(QPen(c, 1.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            arc = QPainterPath()
            arc.moveTo(x, 12.0 - i * 1.5)
            arc.quadTo(x + 4.0, 20.0, x, 28.0 + i * 1.5)
            painter.drawPath(arc)

    def _draw_zzz(self, painter, t):
        font = self.font()
        font.setBold(True)
        for i, (size, phase) in enumerate(((8, 0.0), (10, 0.55), (12, 1.1))):
            cycle = (t * 0.8 + phase) % 1.6
            alpha = max(0, min(230, int(230 * (1.0 - cycle / 1.6))))
            x = 34.0 + i * 3.5 + math.sin(cycle * 4.0) * 1.5
            y = 19.0 - cycle * 11.0
            font.setPixelSize(size)
            painter.setFont(font)
            painter.setPen(QColor(170, 210, 255, alpha))
            painter.drawText(QPointF(x, y), "z" if i == 0 else "Z")

    def _draw_question_mark(self, painter, t):
        bob = math.sin(t * 8.0) * 2.0
        font = self.font()
        font.setPixelSize(13)
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(QColor("#FFD60A"))
        painter.drawText(QRectF(36, 2 + bob, 14, 16), Qt.AlignmentFlag.AlignCenter, "?")

    def _draw_soft_sparkles(self, painter, t):
        alpha = int(120 + 100 * abs(math.sin(t * 4.0)))
        painter.setPen(QPen(QColor(180, 235, 255, alpha), 1.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        for sx, sy, r in ((40.0, 9.0, 2.5), (44.0, 17.0, 1.8)):
            painter.drawLine(QPointF(sx - r, sy), QPointF(sx + r, sy))
            painter.drawLine(QPointF(sx, sy - r), QPointF(sx, sy + r))

    def _draw_confetti(self, painter, t):
        colors = ("#FF453A", "#FFD60A", "#30D158", "#0A84FF", "#BF5AF2", "#FF5C9A")
        painter.setPen(Qt.PenStyle.NoPen)
        for i, col in enumerate(colors):
            x = (4.0 + i * 8.0 + math.sin(t * 5.0 + i) * 3.0) % 48.0
            y = (t * 28.0 + i * 9.0) % 36.0
            painter.setBrush(QColor(col))
            painter.drawRoundedRect(QRectF(x, y, 3.2, 3.2), 1.0, 1.0)


# ---------- Headphone-Vibing Music Cat (Music Page) ----------

class MusicCat(QWidget):
    """56x56 accent-backed cat wearing headphones that bobs to the beat while playing."""

    def __init__(self, accent_getter, parent=None):
        super().__init__(parent)
        self.setFixedSize(56, 56)
        self._accent_getter = accent_getter
        self._playing = False
        self._phase = 0.0
        self._timer = QTimer(self)
        self._timer.setInterval(33)
        self._timer.timeout.connect(self._tick)

    def set_playing(self, playing):
        if playing == self._playing:
            return
        self._playing = playing
        if playing:
            self._timer.start()
        else:
            self._timer.stop()
            self._phase = 0.0
        self.update()

    def _tick(self):
        self._phase += 0.22
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Accent gradient rounded tile (matches original albumArt)
        accent = self._accent_getter()
        grad = QLinearGradient(0, 0, self.width(), self.height())
        grad.setColorAt(0.0, accent)
        grad.setColorAt(1.0, accent.darker(300))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(grad)
        painter.drawRoundedRect(QRectF(0, 0, self.width(), self.height()), 14, 14)

        coat = current_coat()
        bob = -abs(math.sin(self._phase)) * 3.0 if self._playing else 0.0
        tilt = math.sin(self._phase * 0.5) * 6.0 if self._playing else 0.0

        painter.save()
        painter.translate(self.width() / 2.0, self.height() / 2.0 + 4.0 + bob)
        if tilt:
            painter.rotate(tilt)
        painter.scale(1.12, 1.12)

        draw_cat_head(painter, ear_lift=0.8 if self._playing else 0.0, coat=coat)

        # Face: vibing closed happy eyes when playing, cute wide eyes when paused
        eye_col = QColor("#FFD60A") if coat["detail"] == "void_outline" else QColor(coat["eye_dark"])
        if self._playing:
            painter.setPen(QPen(eye_col, 1.7, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            for side in (-1, 1):
                ex = side * 4.6
                arc = QPainterPath()
                arc.moveTo(ex - 2.5, 0.5)
                arc.quadTo(ex, -2.5, ex + 2.5, 0.5)
                painter.drawPath(arc)
        else:
            painter.setPen(Qt.PenStyle.NoPen)
            for side in (-1, 1):
                ex = side * 4.6
                painter.setBrush(eye_col)
                painter.drawEllipse(QPointF(ex, -0.8), 2.3, 2.5)
                painter.setBrush(QColor("white"))
                painter.drawEllipse(QPointF(ex - 0.7, -1.6), 0.8, 0.8)

        draw_cat_nose_and_smile(painter, coat)

        # Headphones band + earcups
        band = QPainterPath()
        band.moveTo(-12.8, -1.0)
        band.cubicTo(-13.5, -16.5, 13.5, -16.5, 12.8, -1.0)
        painter.setPen(QPen(QColor("#1C1C1E"), 2.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(band)

        painter.setPen(QPen(QColor(255, 255, 255, 160), 0.9))
        painter.setBrush(QColor("#1C1C1E"))
        painter.drawRoundedRect(QRectF(-15.4, -4.5, 4.4, 8.5), 2.0, 2.0)
        painter.drawRoundedRect(QRectF(11.0, -4.5, 4.4, 8.5), 2.0, 2.0)

        painter.restore()

        # Floating music note while playing
        if self._playing:
            cycle = (self._phase * 0.25) % 1.0
            alpha = int(230 * (1.0 - cycle))
            font = self.font()
            font.setPixelSize(11)
            font.setBold(True)
            painter.setFont(font)
            painter.setPen(QColor(255, 255, 255, alpha))
            painter.drawText(QPointF(42.0 + math.sin(cycle * 5) * 2.0, 14.0 - cycle * 9.0), "♪")


# ---------- Interactive Cursor-Tracking & Pettable Cat Buddy ----------

class PetCat(QWidget):
    """
    Interactive desktop cat buddy:
      - Eyes smoothly follow the user's mouse cursor across the screen
      - Click to pet -> purr squint + floating pink hearts
      - Poke 5+ times fast -> grumpy swatting cat ("Stop poking me!")
      - Study mode (Pomodoro running) -> puts on round reading glasses
      - Break mode -> naps with floating Zzz
    """

    petted = Signal(int)
    annoyed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(116, 84)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._mode = "idle"  # "idle" | "study" | "break"
        self._pet_count = 0
        self._poke_times = []
        self._happy_until = 0.0
        self._grumpy_until = 0.0
        self._hearts = []  # list of (born_time, x_offset)
        self._timer = QTimer(self)
        self._timer.setInterval(33)
        self._timer.timeout.connect(self._tick)

    def showEvent(self, event):
        super().showEvent(event)
        self._timer.start()

    def hideEvent(self, event):
        super().hideEvent(event)
        self._timer.stop()

    def set_mode(self, mode):
        self._mode = mode
        self.update()

    def mousePressEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton:
            return super().mousePressEvent(event)
        now = time.monotonic()
        self._poke_times = [ts for ts in self._poke_times if now - ts <= 2.2]
        self._poke_times.append(now)

        if len(self._poke_times) >= 5:
            self._poke_times.clear()
            self._grumpy_until = now + 2.2
            self._happy_until = 0.0
            self.annoyed.emit()
        else:
            self._pet_count += 1
            self._happy_until = now + 1.4
            self._grumpy_until = 0.0
            self._hearts.append((now, ((self._pet_count % 3) - 1) * 14.0))
            self.petted.emit(self._pet_count)
        self.update()

    def _tick(self):
        now = time.monotonic()
        self._hearts = [h for h in self._hearts if now - h[0] < 1.2]
        self.update()

    def _pupil_offset(self):
        global_center = self.mapToGlobal(self.rect().center())
        cursor = QCursor.pos()
        dx = cursor.x() - global_center.x()
        dy = cursor.y() - global_center.y()
        dist = math.hypot(dx, dy)
        if dist < 1.0:
            return 0.0, 0.0
        mag = min(1.5, dist / 90.0)
        return (dx / dist) * mag, (dy / dist) * mag

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        now = time.monotonic()
        coat = current_coat()
        happy = now < self._happy_until
        grumpy = now < self._grumpy_until
        napping = self._mode == "break" and not happy and not grumpy
        studying = self._mode == "study" and not grumpy

        # Cozy soft cushion shadow under the cat
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(255, 255, 255, 20))
        painter.drawEllipse(QRectF(18, 63, 80, 16))

        # Motion
        dx = dy = tilt = 0.0
        if grumpy:
            dx = math.sin(now * 60.0) * 2.5
        elif happy:
            dy = -abs(math.sin(now * 9.0)) * 3.5
        elif napping:
            dy = math.sin(now * 2.2) * 1.4
            tilt = math.sin(now * 2.2) * 4.0
        else:
            dy = math.sin(now * 3.0) * 1.2

        painter.save()
        painter.translate(self.width() / 2.0 + dx, 46.0 + dy)
        if tilt:
            painter.rotate(tilt)
        painter.scale(1.85, 1.85)

        # Tiny sitting paws at the bottom
        painter.setPen(QPen(QColor(0, 0, 0, 50), 0.7))
        painter.setBrush(QColor(coat["fur"]))
        painter.drawEllipse(QRectF(-8.5, 7.5, 6.0, 4.2))
        painter.drawEllipse(QRectF(2.5, 7.5, 6.0, 4.2))

        draw_cat_head(painter, ear_lift=1.5 if grumpy else (-1.2 if napping else 0.0), coat=coat)

        eye_stroke = QColor("#FFD60A") if coat["detail"] == "void_outline" else QColor(coat["eye_dark"])

        if happy:
            # Rosy purring ^ ^ eyes
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(255, 110, 150, 130))
            painter.drawEllipse(QPointF(-7.2, 2.5), 2.5, 1.5)
            painter.drawEllipse(QPointF(7.2, 2.5), 2.5, 1.5)
            painter.setPen(QPen(eye_stroke, 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            for side in (-1, 1):
                ex = side * 4.6
                arc = QPainterPath()
                arc.moveTo(ex - 2.6, 0.5)
                arc.quadTo(ex, -2.5, ex + 2.6, 0.5)
                painter.drawPath(arc)
            draw_cat_nose_and_smile(painter, coat)
        elif napping:
            painter.setPen(QPen(eye_stroke, 1.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            for side in (-1, 1):
                ex = side * 4.6
                painter.drawLine(QPointF(ex - 2.4, -0.5), QPointF(ex + 2.4, -0.5))
            draw_cat_nose_and_smile(painter, coat)
        else:
            # Cursor-tracking eyes!
            px, py = self._pupil_offset()
            for side in (-1, 1):
                ex, ey = side * 4.6, -1.2
                painter.setPen(QPen(QColor("#1C1C1E"), 0.8))
                painter.setBrush(QColor(coat["eye_bg"]))
                painter.drawEllipse(QPointF(ex, ey), 3.1, 3.1)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor(coat["eye_dark"]))
                painter.drawEllipse(QPointF(ex + px, ey + py), 1.55, 1.55)
                painter.setBrush(QColor("white"))
                painter.drawEllipse(QPointF(ex + px - 0.5, ey + py - 0.6), 0.55, 0.55)

            if grumpy:
                # Furrowed angry brows + flat hiss mouth
                painter.setPen(QPen(eye_stroke, 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                for side in (-1, 1):
                    ex = side * 4.6
                    painter.drawLine(QPointF(ex - side * 2.8, -5.0), QPointF(ex + side * 2.2, -3.2))
                painter.setPen(QPen(QColor("#FF453A"), 1.3, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                painter.drawLine(QPointF(-2.8, 4.4), QPointF(2.8, 4.4))
            else:
                draw_cat_nose_and_smile(painter, coat)

        # Round study glasses when Pomodoro is active!
        if studying:
            painter.setPen(QPen(QColor("#FFD60A"), 1.2))
            painter.setBrush(QColor(255, 255, 255, 22))
            painter.drawEllipse(QPointF(-4.6, -1.2), 3.8, 3.8)
            painter.drawEllipse(QPointF(4.6, -1.2), 3.8, 3.8)
            painter.drawLine(QPointF(-0.8, -1.2), QPointF(0.8, -1.2))

        painter.restore()

        # Floating pink hearts when petted
        font = self.font()
        font.setPixelSize(13)
        font.setBold(True)
        painter.setFont(font)
        for born, x_off in self._hearts:
            age = (now - born) / 1.2
            alpha = max(0, int(245 * (1.0 - age)))
            painter.setPen(QColor(255, 92, 154, alpha))
            painter.drawText(
                QPointF(self.width() / 2.0 + x_off - 5, 24.0 - age * 20.0), "♥"
            )

        # Floating Zzz when on break
        if napping:
            for i, phase in enumerate((0.0, 0.6)):
                cycle = (now * 0.7 + phase) % 1.4
                alpha = max(0, int(220 * (1.0 - cycle / 1.4)))
                font.setPixelSize(10 + i * 3)
                painter.setFont(font)
                painter.setPen(QColor(170, 210, 255, alpha))
                painter.drawText(QPointF(82.0 + i * 7.0, 28.0 - cycle * 14.0), "Z")
