import json
import math
import time
from pathlib import Path

from PySide6.QtCore import (
    Qt, QTimer, QPropertyAnimation, QEasingCurve,
    QDateTime, QDate, QRect, QRectF, QPointF, QUrl, Signal
)
from PySide6.QtGui import (
    QColor, QCursor, QDesktopServices, QIcon, QLinearGradient,
    QPainter, QPainterPath, QPalette, QPen, QPixmap, QPolygonF
)
from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QFrame, QStackedWidget, QSizePolicy,
    QLineEdit, QListWidget, QListWidgetItem, QSlider,
    QMenu, QSystemTrayIcon, QScrollArea, QButtonGroup
)

from ui import sounds
from ui.peeks import (
    CAT_COATS,
    CAT_STYLE,
    CapsLockMonitor,
    MoodCat,
    MusicCat,
    PetCat,
    VolumeMonitor,
    current_coat,
    draw_cat_head,
    draw_cat_nose_and_smile,
)
from ui.updater import APP_VERSION

TODO_FILE = Path.home() / ".fly_island_todos.json"
SETTINGS_FILE = Path.home() / ".fly_island_settings.json"
NO_MEDIA_TITLES = {"", "no music playing", "music unavailable"}
DEFAULT_SETTINGS = {
    "clock_24h": False,
    "show_media": True,
    "notification_peek": True,
    "battery_peek": True,
    "funny_peeks": True,
    "wellness_peeks": True,
    "hover_expand": True,
    "hide_from_capture": False,
    "shape": "pill",
    "sound": True,
    "opacity": 93,
    "accent": "Red",
    "cat_coat": "Snow",
}

# Accent colours (the base stays black)
THEMES = {
    "Red": "#FF2D3F",
    "Orange": "#FF9F0A",
    "Green": "#30D158",
    "Blue": "#0A84FF",
    "Purple": "#BF5AF2",
    "Pink": "#FF5C9A",
}
THEME = {"accent": QColor(THEMES["Red"])}


def accent_alpha(alpha):
    color = QColor(THEME["accent"])
    color.setAlpha(alpha)
    return color


def accent_light(alpha=255, factor=125):
    color = THEME["accent"].lighter(factor)
    color.setAlpha(alpha)
    return color


class ToggleSwitch(QPushButton):
    """iOS-style on/off switch."""

    def __init__(self, checked=False, parent=None):
        super().__init__(parent)
        self.setCheckable(True)
        self.setChecked(checked)
        self.setFixedSize(40, 22)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        w, h = self.width(), self.height()
        painter.setBrush(THEME["accent"] if self.isChecked() else QColor(255, 255, 255, 45))
        painter.drawRoundedRect(QRectF(0, 0, w, h), h / 2, h / 2)
        knob = h - 4
        x = w - knob - 2 if self.isChecked() else 2
        painter.setBrush(QColor("white"))
        painter.drawEllipse(QRectF(x, 2, knob, knob))


class CalendarGrid(QWidget):
    """Month view: weekday header plus a 6x7 grid of days (Sunday first)."""

    dateSelected = Signal(QDate)
    HEADER_H = 20
    ROW_H = 28

    def __init__(self, parent=None):
        super().__init__(parent)
        today = QDate.currentDate()
        self.year, self.month = today.year(), today.month()
        self.selected = today
        self.setFixedHeight(self.HEADER_H + 6 * self.ROW_H)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def month_title(self):
        return QDate(self.year, self.month, 1).toString("MMMM yyyy")

    def shift_month(self, delta):
        d = QDate(self.year, self.month, 1).addMonths(delta)
        self.year, self.month = d.year(), d.month()
        self.update()

    def go_today(self):
        today = QDate.currentDate()
        self.year, self.month = today.year(), today.month()
        self.selected = today
        self.update()
        self.dateSelected.emit(today)

    def _start_date(self):
        first = QDate(self.year, self.month, 1)
        return first.addDays(-(first.dayOfWeek() % 7))  # Qt: Mon=1 ... Sun=7

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        cell_w = self.width() / 7
        align = Qt.AlignmentFlag.AlignCenter
        today = QDate.currentDate()

        font = self.font()
        font.setPixelSize(10)
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(accent_light(210))
        for col, name in enumerate("SMTWTFS"):
            painter.drawText(QRectF(col * cell_w, 0, cell_w, self.HEADER_H), align, name)

        start = self._start_date()
        for i in range(42):
            row, col = divmod(i, 7)
            day = start.addDays(i)
            rect = QRectF(col * cell_w, self.HEADER_H + row * self.ROW_H, cell_w, self.ROW_H)
            circle = QRectF(rect.center().x() - 12, rect.center().y() - 12, 24, 24)

            font = self.font()
            font.setPixelSize(12)
            font.setBold(day == today)
            painter.setFont(font)

            if day == today:
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(THEME["accent"])
                painter.drawEllipse(circle)
                painter.setPen(QColor("white"))
            else:
                if day == self.selected:
                    painter.setPen(Qt.PenStyle.NoPen)
                    painter.setBrush(accent_alpha(75))
                    painter.drawEllipse(circle)
                in_month = day.month() == self.month
                text_color = accent_light(255, 135) if col == 0 else QColor(255, 255, 255)
                text_color.setAlpha(235 if in_month else 90)
                painter.setPen(text_color)
            painter.drawText(rect, align, str(day.day()))

    def mousePressEvent(self, event):
        pos = event.position()
        if pos.y() < self.HEADER_H:
            return
        col = min(6, max(0, int(pos.x() / (self.width() / 7))))
        row = min(5, max(0, int((pos.y() - self.HEADER_H) / self.ROW_H)))
        day = self._start_date().addDays(row * 7 + col)
        self.selected = day
        self.year, self.month = day.year(), day.month()
        self.update()
        self.dateSelected.emit(day)


class AccentSwatch(QPushButton):
    """Round colour swatch for the accent picker."""

    def __init__(self, name, color, parent=None):
        super().__init__(parent)
        self.name = name
        self.color = QColor(color)
        self.selected = False
        self.setFixedSize(30, 30)
        self.setToolTip(name)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        center = QPointF(self.width() / 2, self.height() / 2)
        radius = 10 if not self.underMouse() else 11
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(self.color)
        painter.drawEllipse(center, radius, radius)
        if self.selected:
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QColor(255, 255, 255, 230))
            painter.drawEllipse(center, 13.5, 13.5)


class CatCoatSwatch(QPushButton):
    """Mini cat-head swatch for picking the mascot's coat."""

    def __init__(self, name, parent=None):
        super().__init__(parent)
        self.name = name
        self.coat = CAT_COATS[name]
        self.selected = False
        self.setFixedSize(32, 32)
        self.setToolTip(name)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        center = QPointF(self.width() / 2.0, self.height() / 2.0)

        # Subtle dark backdrop so Snow and Void both pop cleanly
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(255, 255, 255, 28 if self.underMouse() else 16))
        painter.drawEllipse(center, 12.5, 12.5)

        painter.save()
        painter.translate(center.x(), center.y() + 1.5)
        painter.scale(0.62, 0.62)
        draw_cat_head(painter, coat=self.coat)
        # Tiny eyes so Void's yellow eyes stand out immediately
        eye_col = (
            QColor(self.coat["eye_bg"])
            if self.coat["detail"] == "void_outline"
            else QColor(self.coat["eye_dark"])
        )
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(eye_col)
        painter.drawEllipse(QPointF(-4.4, -0.8), 2.1, 2.1)
        painter.drawEllipse(QPointF(4.4, -0.8), 2.1, 2.1)
        painter.restore()

        if self.selected:
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(THEME["accent"], 1.8))
            painter.drawEllipse(center, 14.2, 14.2)


class ElidedLabel(QLabel):
    """Single-line label that shows "…" instead of growing when text is too long."""

    def __init__(self, text="", parent=None):
        super().__init__(text, parent)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.setMinimumWidth(0)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setPen(self.palette().color(QPalette.ColorRole.WindowText))
        elided = self.fontMetrics().elidedText(
            self.text(), Qt.TextElideMode.ElideRight, self.width()
        )
        painter.drawText(
            self.rect(), int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter), elided
        )


class MediaButton(QPushButton):
    """Round media button that draws its own icon (prev / play / pause / next)."""

    def __init__(self, kind, parent=None):
        super().__init__(parent)
        self.kind = kind
        self.setFixedSize(44, 44)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)

    def set_kind(self, kind):
        self.kind = kind
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        cx, cy = self.width() / 2, self.height() / 2

        highlight = 60 if self.isDown() else 28 if self.underMouse() else 0
        painter.setPen(Qt.PenStyle.NoPen)
        if highlight:
            painter.setBrush(accent_alpha(highlight))
            painter.drawEllipse(QPointF(cx, cy), 20, 20)

        painter.setBrush(QColor(245, 245, 247))

        def triangle(x1, x2):
            # x1 = flat edge, x2 = tip
            painter.drawPolygon(QPolygonF([
                QPointF(x1, cy - 9), QPointF(x1, cy + 9), QPointF(x2, cy)
            ]))

        if self.kind == "play":
            painter.drawPolygon(QPolygonF([
                QPointF(cx - 7, cy - 11), QPointF(cx - 7, cy + 11), QPointF(cx + 11, cy)
            ]))
        elif self.kind == "pause":
            painter.drawRoundedRect(QRectF(cx - 9, cy - 11, 6, 22), 2, 2)
            painter.drawRoundedRect(QRectF(cx + 3, cy - 11, 6, 22), 2, 2)
        elif self.kind == "next":
            triangle(cx - 11, cx)
            triangle(cx, cx + 11)
        elif self.kind == "prev":
            triangle(cx + 11, cx)
            triangle(cx, cx - 11)


class EqualizerBars(QWidget):
    """Little animated equalizer shown while music is playing."""

    BAR_WIDTH = 4
    GAP = 3

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(28, 24)
        self._phase = 0.0
        self._active = False
        self._timer = QTimer(self)
        self._timer.setInterval(80)
        self._timer.timeout.connect(self._tick)

    def set_active(self, active):
        if active == self._active:
            return
        self._active = active
        if active:
            self._timer.start()
        else:
            self._timer.stop()
        self.update()

    def _tick(self):
        self._phase += 0.55
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(THEME["accent"])
        for i in range(4):
            level = 0.3 + 0.7 * abs(math.sin(self._phase + i * 1.3)) if self._active else 0.15
            bar_height = level * self.height()
            x = i * (self.BAR_WIDTH + self.GAP)
            painter.drawRoundedRect(
                QRectF(x, (self.height() - bar_height) / 2, self.BAR_WIDTH, bar_height), 2, 2
            )


class SeekSlider(QSlider):
    """Phone-style music scrub bar: click anywhere or drag to seek."""

    seekCommitted = Signal(int)

    def __init__(self, parent=None):
        super().__init__(Qt.Orientation.Horizontal, parent)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._dragging = False

    def _value_for_x(self, x):
        span = self.maximum() - self.minimum()
        if span <= 0 or self.width() <= 1:
            return self.minimum()
        ratio = max(0.0, min(1.0, x / float(self.width())))
        return self.minimum() + round(ratio * span)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.isEnabled():
            self._dragging = True
            self.sliderPressed.emit()
            val = self._value_for_x(event.position().x())
            self.setValue(val)
            self.sliderMoved.emit(val)
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._dragging and self.isEnabled():
            val = self._value_for_x(event.position().x())
            self.setValue(val)
            self.sliderMoved.emit(val)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if self._dragging and event.button() == Qt.MouseButton.LeftButton:
            self._dragging = False
            val = self._value_for_x(event.position().x())
            self.setValue(val)
            self.sliderReleased.emit()
            self.seekCommitted.emit(val)
            event.accept()
            return
        super().mouseReleaseEvent(event)


class BatteryGauge(QWidget):
    """Animated Dynamic Island-style battery pill with fill sweep, sheen and bolt."""

    displayPercentChanged = Signal(int)

    FILL_SECONDS = 0.65
    CHARGE_GREEN = QColor("#30D158")

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(46, 22)
        self._start_level = 0.0
        self._target_level = 0.0
        self._current_level = 0.0
        self._started_at = 0.0
        self._shimmer = 0.0
        self._last_reported = -1
        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._tick)

    def animate_to(self, percent):
        """Sweep the charge bar up to `percent` and run the charging shimmer."""
        pct = max(0, min(100, int(percent)))
        self._start_level = 0.0
        self._target_level = pct / 100.0
        self._current_level = 0.0
        self._started_at = time.monotonic()
        self._shimmer = 0.0
        self._last_reported = 0
        self.displayPercentChanged.emit(0)
        self._timer.start()
        self.update()

    def update_level(self, percent):
        """Smoothly adjust target level if battery changes mid-peek."""
        pct = max(0, min(100, int(percent)))
        self._start_level = self._current_level
        self._target_level = pct / 100.0
        self._started_at = time.monotonic()
        if not self._timer.isActive():
            self._timer.start()

    def stop(self):
        self._timer.stop()

    def _tick(self):
        elapsed = time.monotonic() - self._started_at
        t = min(1.0, elapsed / self.FILL_SECONDS)
        eased = 1.0 - (1.0 - t) ** 3  # smooth ease-out cubic
        self._current_level = (
            self._start_level + (self._target_level - self._start_level) * eased
        )
        self._shimmer = (elapsed * 0.9) % 1.6

        shown = round(self._current_level * 100)
        if shown != self._last_reported:
            self._last_reported = shown
            self.displayPercentChanged.emit(shown)

        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Battery body outline + subtle track
        body = QRectF(1.0, 2.0, 39.0, 18.0)
        painter.setPen(QPen(QColor(255, 255, 255, 115), 1.4))
        painter.setBrush(QColor(255, 255, 255, 24))
        painter.drawRoundedRect(body, 5.5, 5.5)

        # Positive terminal nub
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(255, 255, 255, 125))
        painter.drawRoundedRect(QRectF(41.5, 7.0, 3.0, 8.0), 1.5, 1.5)

        # Green animated charge fill
        inner = QRectF(3.5, 4.5, 34.0, 13.0)
        fill_w = inner.width() * max(0.0, min(1.0, self._current_level))
        if fill_w > 0.5:
            clip = QPainterPath()
            clip.addRoundedRect(inner, 3.2, 3.2)
            painter.save()
            painter.setClipPath(clip)

            fill_rect = QRectF(inner.left(), inner.top(), fill_w, inner.height())
            painter.setBrush(self.CHARGE_GREEN)
            painter.drawRoundedRect(fill_rect, 3.0, 3.0)

            # Soft moving shimmer highlight along the charge bar
            sheen_x = inner.left() + (self._shimmer - 0.3) * inner.width()
            grad = QLinearGradient(sheen_x - 8, 0, sheen_x + 8, 0)
            grad.setColorAt(0.0, QColor(255, 255, 255, 0))
            grad.setColorAt(0.5, QColor(255, 255, 255, 95))
            grad.setColorAt(1.0, QColor(255, 255, 255, 0))
            painter.setBrush(grad)
            painter.drawRect(fill_rect)
            painter.restore()

        # Crisp lightning bolt centered on the battery
        cx, cy = body.center().x(), body.center().y()
        bolt = QPolygonF([
            QPointF(cx + 1.0, cy - 6.0),
            QPointF(cx - 4.0, cy + 0.6),
            QPointF(cx - 0.3, cy + 0.6),
            QPointF(cx - 1.5, cy + 6.0),
            QPointF(cx + 4.0, cy - 0.6),
            QPointF(cx + 0.3, cy - 0.6),
        ])
        painter.setPen(QPen(QColor(0, 0, 0, 130), 1.0))
        painter.setBrush(QColor("white"))
        painter.drawPolygon(bolt)


class CompactBatteryIcon(QWidget):
    """Compact iOS-style battery icon with the percentage drawn inside."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(33, 15)
        self._percent = 100
        self._charging = False

    def set_status(self, percent, charging=False):
        self._percent = max(0, min(100, int(percent)))
        self._charging = bool(charging)
        if self._charging:
            tip = f"{self._percent}% · {'Fully charged' if self._percent >= 100 else 'Charging'}"
        else:
            tip = f"{self._percent}%"
        self.setToolTip(tip)
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Shift slightly left when charging to make room for the tiny bolt on the right
        ox = 0.8 if self._charging else 3.0
        body = QRectF(ox, 1.0, 24.0, 13.0)

        # Level fill color
        if self._charging:
            fill_color = QColor("#30D158")
            border_color = QColor(48, 209, 88, 190)
            dark_text_on_fill = True
        elif self._percent <= 15:
            fill_color = QColor("#FF453A")
            border_color = QColor(255, 69, 58, 190)
            dark_text_on_fill = False
        elif self._percent <= 25:
            fill_color = QColor("#FF9F0A")
            border_color = QColor(255, 159, 10, 185)
            dark_text_on_fill = True
        else:
            fill_color = QColor(255, 255, 255, 225)
            border_color = QColor(255, 255, 255, 150)
            dark_text_on_fill = True

        # Battery body outline + dark track
        painter.setPen(QPen(border_color, 1.1))
        painter.setBrush(QColor(255, 255, 255, 26))
        painter.drawRoundedRect(body, 3.6, 3.6)

        # Positive terminal nub
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(border_color)
        painter.drawRoundedRect(QRectF(ox + 24.9, 4.7, 1.9, 5.6), 0.9, 0.9)

        # Charge level fill clipped cleanly to the inner rounded rect
        inner = QRectF(ox + 1.6, 2.5, 20.8, 10.0)
        fill_w = inner.width() * (self._percent / 100.0)
        inner_clip = QPainterPath()
        inner_clip.addRoundedRect(inner, 2.3, 2.3)

        fill_rect = QRectF(inner.left(), inner.top(), fill_w, inner.height())
        if fill_w > 0.5:
            painter.save()
            painter.setClipPath(inner_clip)
            painter.setBrush(fill_color)
            painter.drawRect(fill_rect)
            painter.restore()

        # Crisp percentage number centered inside the battery (dual-clip for high contrast)
        font = self.font()
        font.setPixelSize(8 if self._percent >= 100 else 9)
        font.setBold(True)
        painter.setFont(font)
        text = str(self._percent)
        align = Qt.AlignmentFlag.AlignCenter

        painter.setPen(QColor(255, 255, 255, 240))
        painter.drawText(body, align, text)

        if fill_w > 0.5 and dark_text_on_fill:
            painter.save()
            painter.setClipPath(inner_clip)
            painter.setClipRect(fill_rect, Qt.ClipOperation.IntersectClip)
            painter.setPen(QColor("#111111"))
            painter.drawText(body, align, text)
            painter.restore()

        # Tiny green lightning bolt next to the nub when charging
        if self._charging:
            cx, cy = ox + 29.8, 7.5
            bolt = QPolygonF([
                QPointF(cx + 0.5, cy - 4.0),
                QPointF(cx - 2.0, cy + 0.4),
                QPointF(cx - 0.1, cy + 0.4),
                QPointF(cx - 0.7, cy + 4.0),
                QPointF(cx + 2.0, cy - 0.4),
                QPointF(cx + 0.1, cy - 0.4),
            ])
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#30D158"))
            painter.drawPolygon(bolt)


class ChargingCat(QWidget):
    """Funny animated cat that gets zapped while charging, then happily purrs."""

    phaseChanged = Signal(str)  # "zap" -> "purr"

    ZAP_SECONDS = 0.65
    CHARGE_GREEN = QColor("#30D158")
    SPARK_YELLOW = QColor("#FFD60A")

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(50, 38)
        self._percent = 50
        self._started_at = 0.0
        self._elapsed = 0.0
        self._phase = "zap"
        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._tick)

    def start(self, percent):
        self._percent = max(0, min(100, int(percent)))
        self._started_at = time.monotonic()
        self._elapsed = 0.0
        self._phase = "zap"
        self.phaseChanged.emit("zap")
        self._timer.start()
        self.update()

    def set_percent(self, percent):
        self._percent = max(0, min(100, int(percent)))
        self.update()

    def stop(self):
        self._timer.stop()

    def _tick(self):
        self._elapsed = time.monotonic() - self._started_at
        if self._phase == "zap" and self._elapsed >= self.ZAP_SECONDS:
            self._phase = "purr"
            self.phaseChanged.emit("purr")
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        t = self._elapsed
        zapping = self._phase == "zap"
        zoomies = self._percent >= 100

        # Comic jitter during zap, happy bounce during purr/zoomies
        if zapping:
            dx = math.sin(t * 58.0) * 2.0
            dy = math.cos(t * 49.0) * 1.1
        else:
            bounce_speed = 11.0 if zoomies else 6.5
            bounce_amp = 3.2 if zoomies else 2.2
            dx = math.sin(t * 9.0) * 0.9 if zoomies else 0.0
            dy = -abs(math.sin((t - self.ZAP_SECONDS) * bounce_speed)) * bounce_amp

        cx = 20.0 + dx
        cy = 21.5 + dy
        coat = current_coat()

        # Wagging tail that ends in a tiny green power plug
        wag = math.sin(t * (26.0 if zapping else 10.0)) * 5.0
        tail = QPainterPath()
        tail.moveTo(cx + 10.0, cy + 6.0)
        tail.cubicTo(
            cx + 18.0, cy + 6.0,
            cx + 16.0, cy - 3.0 + wag * 0.5,
            cx + 22.0, cy - 4.0 + wag,
        )
        tail_color = QColor("#6E6E78") if coat["detail"] == "void_outline" else QColor(coat["fur"])
        painter.setPen(QPen(tail_color, 2.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(tail)

        # Tiny glowing power plug tip on the tail
        px, py = cx + 22.0, cy - 4.0 + wag
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(self.CHARGE_GREEN)
        painter.drawRoundedRect(QRectF(px - 2.5, py - 2.5, 5.0, 5.0), 1.5, 1.5)
        painter.setPen(QPen(self.SPARK_YELLOW if zapping else self.CHARGE_GREEN, 1.3))
        painter.drawLine(QPointF(px + 2.5, py - 1.3), QPointF(px + 5.0, py - 1.3))
        painter.drawLine(QPointF(px + 2.5, py + 1.3), QPointF(px + 5.0, py + 1.3))

        # Cat head in current coat
        painter.save()
        painter.translate(cx, cy)
        draw_cat_head(painter, ear_lift=2.0 if zapping else 0.0, coat=coat)

        eye_stroke = QColor("#FFD60A") if coat["detail"] == "void_outline" else QColor(coat["eye_dark"])
        if zapping:
            # Huge comic shocked O_O eyes
            for side in (-1, 1):
                ex = side * 4.7
                painter.setPen(QPen(QColor("#1C1C1E"), 1.2))
                painter.setBrush(QColor(coat["eye_bg"]))
                painter.drawEllipse(QPointF(ex, -1.2), 3.7, 3.7)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor(coat["eye_dark"]))
                painter.drawEllipse(QPointF(ex, -1.2), 1.3, 1.3)
            painter.setBrush(QColor(coat["nose"]))
            painter.drawEllipse(QPointF(0.0, 4.6), 2.0, 2.3)
        else:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(255, 110, 150, 115))
            painter.drawEllipse(QPointF(-7.3, 2.5), 2.6, 1.6)
            painter.drawEllipse(QPointF(7.3, 2.5), 2.6, 1.6)

            if zoomies:
                painter.setPen(QPen(self.CHARGE_GREEN, 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                for side in (-1, 1):
                    ex = side * 4.7
                    painter.drawLine(QPointF(ex - 2.4, -1.0), QPointF(ex + 2.4, -1.0))
                    painter.drawLine(QPointF(ex, -3.4), QPointF(ex, 1.4))
            else:
                painter.setPen(QPen(eye_stroke, 1.7, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                painter.setBrush(Qt.BrushStyle.NoBrush)
                for side in (-1, 1):
                    ex = side * 4.7
                    arc = QPainterPath()
                    arc.moveTo(ex - 2.8, 0.5)
                    arc.quadTo(ex, -3.1, ex + 2.8, 0.5)
                    painter.drawPath(arc)

            draw_cat_nose_and_smile(painter, coat)
        painter.restore()

        # Comic electric sparks around the head while zapping (or at 100% zoomies)
        if zapping or zoomies:
            pulse = 0.6 + 0.4 * abs(math.sin(t * 22.0))
            sparks = [
                (cx - 14.5, cy - 11.0, self.SPARK_YELLOW),
                (cx + 14.5, cy - 12.0, self.CHARGE_GREEN),
                (cx, cy - 15.5, self.SPARK_YELLOW),
            ]
            for sx, sy, color in sparks:
                r = 2.6 * pulse
                painter.setPen(QPen(color, 1.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                painter.drawLine(QPointF(sx - r, sy), QPointF(sx + r, sy))
                painter.drawLine(QPointF(sx, sy - r), QPointF(sx, sy + r))


STYLE = """
            QWidget {
                color: #F5F5F7;
                font-family: "Segoe UI";
                background: transparent;
            }

            QFrame#glassIsland {
                border: 1px solid rgba(@RGB@, 170);
            }

            QLabel#activityIcon {
                color: @HEX@;
                font-size: 18px;
                font-weight: 600;
            }
            QLabel#compactTitle {
                color: rgba(255, 255, 255, 225);
                font-size: 12px;
                font-weight: 600;
            }
            QLabel#clock {
                color: rgba(255, 255, 255, 190);
                font-size: 11px;
            }
            QLabel#sectionTitle {
                color: @HEX@;
                font-size: 10px;
                font-weight: 700;
                letter-spacing: 1.5px;
            }
            QLabel#songTitle {
                color: white;
                font-size: 15px;
                font-weight: 700;
            }
            QLabel#peekBadge {
                background-color: @HEX@;
                border-radius: 17px;
                color: white;
                font-size: 15px;
                font-weight: 700;
            }
            QLabel#peekTitle {
                color: white;
                font-size: 12px;
                font-weight: 700;
            }
            QLabel#batteryPercent {
                color: #30D158;
                font-size: 13px;
                font-weight: 700;
            }
            QLabel#moodBadge {
                color: white;
                background-color: rgba(255, 255, 255, 26);
                border-radius: 10px;
                padding: 3px 8px;
                font-size: 11px;
                font-weight: 700;
            }
            QLabel#albumArt {
                background-color: qlineargradient(
                    x1: 0, y1: 0, x2: 1, y2: 1,
                    stop: 0 @HEX@, stop: 1 @DARK@
                );
                border-radius: 14px;
                color: white;
                font-size: 24px;
            }
            QLabel#mutedText {
                color: rgba(235, 235, 245, 155);
                font-size: 11px;
            }

            QPushButton {
                background-color: rgba(@RGB@, 24);
                border: 1px solid rgba(@RGB@, 80);
                border-radius: 13px;
                padding: 6px;
                font-size: 11px;
            }
            QPushButton:hover {
                background-color: rgba(@RGB@, 80);
                border: 1px solid rgba(@RGB@, 190);
            }
            QPushButton:pressed {
                background-color: rgba(@RGB@, 130);
            }
            QPushButton#shortcutButton {
                min-width: 54px;
                min-height: 58px;
                font-size: 10px;
                font-weight: 600;
                border-radius: 15px;
                background-color: rgba(@RGB@, 30);
            }
            QLabel#pomoTimer {
                color: white;
                font-size: 20px;
                font-weight: 700;
            }
            QPushButton#pomoPreset {
                font-size: 10px;
                font-weight: 600;
                padding: 3px 8px;
                border-radius: 10px;
            }
            QPushButton#toggleButton {
                background: transparent;
                border: none;
                border-radius: 11px;
                color: rgba(255, 255, 255, 190);
                font-size: 13px;
                padding: 0;
            }
            QPushButton#toggleButton:hover {
                background-color: rgba(@RGB@, 80);
            }
            QPushButton#backButton {
                font-size: 17px;
                padding: 0;
            }
            QPushButton#closeButton {
                background: transparent;
                border: none;
                border-radius: 11px;
                color: rgba(255, 255, 255, 190);
                font-size: 16px;
                padding: 0;
            }
            QPushButton#closeButton:hover {
                background-color: rgba(@RGB@, 255);
                color: white;
            }
            QScrollArea#settingsScroll, QWidget#settingsContent {
                background: transparent;
                border: none;
            }
            QScrollBar:vertical {
                background: transparent;
                width: 6px;
                margin: 0;
            }
            QScrollBar::handle:vertical {
                background: rgba(@RGB@, 150);
                border-radius: 3px;
                min-height: 24px;
            }
            QScrollBar::handle:vertical:hover {
                background: @HEX@;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0;
            }
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
                background: transparent;
            }
            QPushButton#segButton {
                font-size: 11px;
                font-weight: 600;
                padding: 2px 14px;
                border-radius: 12px;
            }
            QPushButton#segButton:checked {
                background-color: @HEX@;
                border: 1px solid @HEX@;
                color: white;
            }
            QLabel#settingLabel {
                color: rgba(255, 255, 255, 225);
                font-size: 12px;
            }
            QSlider#opacitySlider::groove:horizontal {
                height: 4px;
                border-radius: 2px;
                background: rgba(255, 255, 255, 45);
            }
            QSlider#opacitySlider::sub-page:horizontal {
                height: 4px;
                border-radius: 2px;
                background: @HEX@;
            }
            QSlider#opacitySlider::handle:horizontal {
                width: 14px;
                height: 14px;
                margin: -5px 0;
                border-radius: 7px;
                background: white;
            }
            QLabel#timeLabel {
                color: rgba(235, 235, 245, 165);
                font-size: 10px;
                font-weight: 600;
            }
            QSlider#seekSlider::groove:horizontal {
                height: 5px;
                border-radius: 2px;
                background: rgba(255, 255, 255, 42);
            }
            QSlider#seekSlider::sub-page:horizontal {
                height: 5px;
                border-radius: 2px;
                background: @HEX@;
            }
            QSlider#seekSlider::sub-page:horizontal:disabled {
                background: rgba(255, 255, 255, 60);
            }
            QSlider#seekSlider::handle:horizontal {
                width: 12px;
                height: 12px;
                margin: -4px 0;
                border-radius: 6px;
                background: white;
            }
            QSlider#seekSlider::handle:horizontal:disabled {
                width: 0px;
                height: 0px;
                background: transparent;
            }
            QLabel#calendarTitle {
                color: white;
                font-size: 13px;
                font-weight: 700;
            }
            QPushButton#openButton {
                font-size: 11px;
                font-weight: 600;
                padding: 2px 12px;
                border-radius: 12px;
            }
            QPushButton#installButton {
                background-color: @HEX@;
                border: 1px solid @HEX@;
                color: white;
                font-size: 11px;
                font-weight: 700;
                padding: 2px 12px;
                border-radius: 12px;
            }
            QPushButton#installButton:hover {
                background-color: rgba(@RGB@, 220);
            }
            QPushButton#calendarNav {
                font-size: 15px;
                padding: 0;
                border-radius: 13px;
            }
            QPushButton#addButton {
                font-size: 17px;
                padding: 0;
                border-radius: 15px;
            }
            QPushButton#clearButton {
                font-size: 10px;
                border-radius: 14px;
            }
            QLineEdit#todoInput {
                background-color: rgba(@RGB@, 22);
                border: 1px solid rgba(@RGB@, 80);
                border-radius: 14px;
                padding: 5px 12px;
                font-size: 11px;
                selection-background-color: rgba(@RGB@, 140);
            }
            QLineEdit#todoInput:focus {
                border: 1px solid rgba(@RGB@, 220);
                border-radius: 14px;
            }
            QListWidget#todoList {
                background: transparent;
                border: none;
                outline: none;
                font-size: 12px;
            }
            QListWidget#todoList::item {
                padding: 4px 2px;
                border-radius: 8px;
            }
            QListWidget#todoList::item:hover {
                background-color: rgba(@RGB@, 32);
            }
            QListWidget#todoList::indicator {
                width: 14px;
                height: 14px;
                border-radius: 4px;
                border: 1px solid rgba(@RGB@, 200);
                background: transparent;
            }
            QListWidget#todoList::indicator:checked {
                background-color: @HEX@;
                border: 1px solid @HEX@;
            }
        """


class FlyIsland(QWidget):
    """
    Dynamic Island-style desktop widget for Windows.
    Drawn as a smooth, antialiased dark glass pill (no native blur, so no square edges).
    """

    def __init__(
        self,
        clipboard_monitor,
        music_controller=None,
        notification_listener=None,
        updater=None,
        battery_monitor=None,
    ):
        super().__init__()

        # Closing the clipboard window must not shut the whole app down
        QApplication.setQuitOnLastWindowClosed(False)

        self.clipboard_monitor = clipboard_monitor
        self.music_controller = music_controller
        self.notification_listener = notification_listener
        self.updater = updater
        self.battery_monitor = battery_monitor
        self._pending_update = None
        self.expanded = False
        self.playing = False
        self._seeking = False
        self._track_duration = 0.0
        self.tray = None  # set up after the UI exists
        self._tray_hint_shown = False
        self.peeking = False
        self._peek_kind = None  # "notification" | "battery"
        self._expanded_by_hover = False
        self._hover_armed = True      # must leave the island before hover can re-expand it
        self._entered_at = None
        self._left_at = None
        self._hover_timer = QTimer(self)
        self._hover_timer.setInterval(80)
        self._hover_timer.timeout.connect(self._hover_tick)
        self.peek_width = 340
        self.peek_height = 58
        self.peek_seconds = 4.5
        self.battery_peek_width = 310
        self.battery_peek_height = 56
        self.battery_peek_seconds = 3.8
        self.mood_peek_width = 310
        self.mood_peek_height = 56
        self.mood_peek_seconds = 3.2
        self._last_usb_peek = 0.0
        self._funny_test_index = 0
        self._started_at = time.monotonic()
        self._last_night_hour = None
        self._next_wellness = "hydrate"
        self._pomo_total = 25 * 60
        self._pomo_remaining = 25 * 60
        self._pomo_running = False
        self._pomo_is_break = False
        self._pomo_timer = QTimer(self)
        self._pomo_timer.setInterval(1000)
        self._pomo_timer.timeout.connect(self._pomo_tick)
        self.caps_monitor = CapsLockMonitor(self)
        self.caps_monitor.toggled.connect(self.on_caps_lock_toggled)
        self.volume_monitor = VolumeMonitor(self)
        self.volume_monitor.muted.connect(self.on_volume_muted)
        self.volume_monitor.maxed.connect(self.on_volume_maxed)
        self.wellness_timer = QTimer(self)
        self.wellness_timer.setInterval(45 * 60 * 1000)
        self.wellness_timer.timeout.connect(self.on_wellness_tick)
        self.wellness_timer.start()
        self._peek_timer = QTimer(self)
        self._peek_timer.setSingleShot(True)
        self._peek_timer.timeout.connect(self.end_peek)
        self.current_title = ""
        self.settings = self.load_settings()
        THEME["accent"] = QColor(THEMES[self.settings["accent"]])
        CAT_STYLE["coat"] = self.settings["cat_coat"]
        self._settings_save_timer = QTimer(self)
        self._settings_save_timer.setSingleShot(True)
        self._settings_save_timer.setInterval(400)
        self._settings_save_timer.timeout.connect(self.save_settings)
        self._animation = None
        self.clipboard_window = None

        self.expanded_width = 370

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.resize(self.collapsed_width, self.collapsed_height)

        self.create_ui()
        self.position_island()

        self.clock_timer = QTimer(self)
        self.clock_timer.timeout.connect(self.update_clock)
        self.clock_timer.start(1000)
        self.update_clock()

        self.create_tray()
        sounds.prepare()
        self.apply_hover_setting()

        self.show()
        if self.settings["hide_from_capture"]:
            self.apply_capture_setting()

    # ---------- UI ----------

    def create_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        self.container = QFrame()
        self.container.setObjectName("glassIsland")
        outer.addWidget(self.container)

        self.container_layout = QVBoxLayout(self.container)
        self.container_layout.setContentsMargins(16, 8, 16, 10)
        self.container_layout.setSpacing(10)

        # Compact pill row
        compact_row = QHBoxLayout()
        self.compact_row = compact_row
        compact_row.setContentsMargins(0, 0, 0, 0)
        compact_row.setSpacing(9)

        self.activity_icon = QLabel("♪")
        self.activity_icon.setObjectName("activityIcon")
        self.activity_icon.setFixedWidth(22)
        self.activity_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.compact_title = ElidedLabel("Fly Island")
        self.compact_title.setObjectName("compactTitle")

        self.clock = QLabel("--:--")
        self.clock.setObjectName("clock")
        self.clock.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )

        # Real button (was a plain label) so it can collapse the island
        self.toggle_button = QPushButton("⌄")
        self.toggle_button.setObjectName("toggleButton")
        self.toggle_button.setFixedSize(22, 22)
        self.toggle_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.toggle_button.setToolTip("Expand / collapse")
        self.toggle_button.clicked.connect(self.toggle_island)

        self.close_button = QPushButton("×")
        self.close_button.setObjectName("closeButton")
        self.close_button.setFixedSize(22, 22)
        self.close_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.close_button.setToolTip("Hide island (open it again from the tray icon)")
        self.close_button.clicked.connect(self.close_island)

        compact_row.addWidget(self.activity_icon)
        self.compact_equalizer = EqualizerBars()
        self.compact_equalizer.setFixedSize(26, 16)
        self.compact_equalizer.hide()

        self.compact_battery = CompactBatteryIcon()
        self.compact_battery.hide()

        compact_row.addWidget(self.compact_title, 1)
        compact_row.addWidget(self.compact_equalizer)
        compact_row.addWidget(self.clock)
        compact_row.addWidget(self.compact_battery)
        compact_row.addWidget(self.toggle_button)
        compact_row.addWidget(self.close_button)
        self.compact_widget = QWidget()
        self.compact_widget.setLayout(compact_row)
        self.container_layout.addWidget(self.compact_widget)

        # Notification peek row (shown instead of the compact row)
        self.peek_widget = QWidget()
        peek_layout = QHBoxLayout(self.peek_widget)
        peek_layout.setContentsMargins(0, 0, 0, 0)
        peek_layout.setSpacing(10)

        self.peek_badge = QLabel("!")
        self.peek_badge.setObjectName("peekBadge")
        self.peek_badge.setFixedSize(34, 34)
        self.peek_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)

        peek_text = QVBoxLayout()
        peek_text.setContentsMargins(0, 0, 0, 0)
        peek_text.setSpacing(1)
        self.peek_title = ElidedLabel("")
        self.peek_title.setObjectName("peekTitle")
        self.peek_body = ElidedLabel("")
        self.peek_body.setObjectName("mutedText")
        peek_text.addWidget(self.peek_title)
        peek_text.addWidget(self.peek_body)

        peek_layout.addWidget(self.peek_badge)
        peek_layout.addLayout(peek_text, 1)
        self.peek_widget.hide()
        self.container_layout.addWidget(self.peek_widget)

        # Battery charging peek row (shown instead of the compact row)
        self.battery_peek_widget = QWidget()
        battery_peek_layout = QHBoxLayout(self.battery_peek_widget)
        battery_peek_layout.setContentsMargins(2, 0, 4, 0)
        battery_peek_layout.setSpacing(10)

        self.charging_cat = ChargingCat()
        self.charging_cat.phaseChanged.connect(self.on_cat_phase_changed)

        battery_text = QVBoxLayout()
        battery_text.setContentsMargins(0, 0, 0, 0)
        battery_text.setSpacing(1)
        self.battery_label = QLabel("ZAP!!")
        self.battery_label.setObjectName("peekTitle")
        self.battery_sub = QLabel("Charging")
        self.battery_sub.setObjectName("mutedText")
        battery_text.addStretch(1)
        battery_text.addWidget(self.battery_label)
        battery_text.addWidget(self.battery_sub)
        battery_text.addStretch(1)

        self.battery_percent = QLabel("0%")
        self.battery_percent.setObjectName("batteryPercent")

        self.battery_gauge = BatteryGauge()
        self.battery_gauge.displayPercentChanged.connect(
            lambda pct: self.battery_percent.setText(f"{pct}%")
        )

        battery_peek_layout.addWidget(self.charging_cat)
        battery_peek_layout.addLayout(battery_text, 1)
        battery_peek_layout.addWidget(self.battery_percent)
        battery_peek_layout.addWidget(self.battery_gauge)
        self.battery_peek_widget.hide()
        self.container_layout.addWidget(self.battery_peek_widget)

        # Funny reaction peek row (Caps Lock, unplug, low battery, USB)
        self.mood_peek_widget = QWidget()
        mood_peek_layout = QHBoxLayout(self.mood_peek_widget)
        mood_peek_layout.setContentsMargins(2, 0, 4, 0)
        mood_peek_layout.setSpacing(10)

        self.mood_cat = MoodCat()

        mood_text = QVBoxLayout()
        mood_text.setContentsMargins(0, 0, 0, 0)
        mood_text.setSpacing(1)
        self.mood_title = ElidedLabel("")
        self.mood_title.setObjectName("peekTitle")
        self.mood_sub = ElidedLabel("")
        self.mood_sub.setObjectName("mutedText")
        mood_text.addStretch(1)
        mood_text.addWidget(self.mood_title)
        mood_text.addWidget(self.mood_sub)
        mood_text.addStretch(1)

        self.mood_badge = QLabel("")
        self.mood_badge.setObjectName("moodBadge")
        self.mood_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)

        mood_peek_layout.addWidget(self.mood_cat)
        mood_peek_layout.addLayout(mood_text, 1)
        mood_peek_layout.addWidget(self.mood_badge)
        self.mood_peek_widget.hide()
        self.container_layout.addWidget(self.mood_peek_widget)

        # Expanded content
        self.expanded_panel = QWidget()
        expanded_layout = QVBoxLayout(self.expanded_panel)
        expanded_layout.setContentsMargins(0, 2, 0, 0)
        expanded_layout.setSpacing(10)

        self.pages = QStackedWidget()
        self.pages.setObjectName("pages")
        self.pages.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Ignored
        )
        expanded_layout.addWidget(self.pages)

        # Home page
        self.home_page = QWidget()
        home_layout = QVBoxLayout(self.home_page)
        home_layout.setContentsMargins(0, 0, 0, 0)
        home_layout.setSpacing(10)

        home_heading = QLabel("Your shortcuts")
        home_heading.setObjectName("sectionTitle")
        home_layout.addWidget(home_heading)

        shortcut_row = QHBoxLayout()
        shortcut_row.setSpacing(6)

        clipboard_button = self.make_shortcut("▤", "Clipboard")
        music_button = self.make_shortcut("♫", "Music")
        todo_button = self.make_shortcut("✓", "To-do")
        buddy_button = self.make_shortcut("🐱", "Buddy")
        settings_button = self.make_shortcut("⚙", "Settings")

        clipboard_button.clicked.connect(self.open_clipboard)
        music_button.clicked.connect(self.show_music)
        todo_button.clicked.connect(self.show_todo)
        buddy_button.clicked.connect(self.show_buddy)
        settings_button.clicked.connect(self.show_settings)

        for button in (clipboard_button, music_button, todo_button, buddy_button, settings_button):
            shortcut_row.addWidget(button)
        home_layout.addLayout(shortcut_row)

        # Music page (Dynamic Island "now playing" layout)
        self.music_page = QWidget()
        music_layout = QVBoxLayout(self.music_page)
        music_layout.setContentsMargins(0, 0, 0, 0)
        music_layout.setSpacing(10)

        now_playing_row = QHBoxLayout()
        now_playing_row.setSpacing(12)

        self.music_cat = MusicCat(lambda: THEME["accent"])

        text_column = QVBoxLayout()
        text_column.setSpacing(2)
        self.song_label = ElidedLabel("No music playing")
        self.song_label.setObjectName("songTitle")
        self.artist_label = ElidedLabel("Open Spotify or another media app")
        self.artist_label.setObjectName("mutedText")
        text_column.addStretch(1)
        text_column.addWidget(self.song_label)
        text_column.addWidget(self.artist_label)
        text_column.addStretch(1)

        self.equalizer = EqualizerBars()

        now_playing_row.addWidget(self.music_cat)
        now_playing_row.addLayout(text_column, 1)
        now_playing_row.addWidget(self.equalizer, 0, Qt.AlignmentFlag.AlignVCenter)
        music_layout.addLayout(now_playing_row)

        progress_row = QHBoxLayout()
        progress_row.setContentsMargins(0, 0, 0, 0)
        progress_row.setSpacing(8)

        self.elapsed_label = QLabel("0:00")
        self.elapsed_label.setObjectName("timeLabel")
        self.elapsed_label.setFixedWidth(40)

        self.seek_slider = SeekSlider()
        self.seek_slider.setObjectName("seekSlider")
        self.seek_slider.setRange(0, 0)
        self.seek_slider.setEnabled(False)
        self.seek_slider.sliderPressed.connect(self.on_seek_started)
        self.seek_slider.sliderMoved.connect(self.on_seek_moved)
        self.seek_slider.seekCommitted.connect(self.on_seek_committed)

        self.duration_label = QLabel("0:00")
        self.duration_label.setObjectName("timeLabel")
        self.duration_label.setFixedWidth(40)
        self.duration_label.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )

        progress_row.addWidget(self.elapsed_label)
        progress_row.addWidget(self.seek_slider, 1)
        progress_row.addWidget(self.duration_label)
        music_layout.addLayout(progress_row)

        controls = QHBoxLayout()
        controls.setSpacing(6)

        back_button = QPushButton("‹")
        back_button.setObjectName("backButton")
        back_button.setFixedSize(28, 28)
        back_button.clicked.connect(self.show_home)

        previous_button = MediaButton("prev")
        self.play_button = MediaButton("play")
        next_button = MediaButton("next")
        previous_button.clicked.connect(lambda: self.music_action("previous"))
        self.play_button.clicked.connect(lambda: self.music_action("play_pause"))
        next_button.clicked.connect(lambda: self.music_action("next"))

        balance = QWidget()  # keeps the controls visually centred
        balance.setFixedSize(28, 28)

        controls.addWidget(back_button)
        controls.addStretch(1)
        controls.addWidget(previous_button)
        controls.addWidget(self.play_button)
        controls.addWidget(next_button)
        controls.addStretch(1)
        controls.addWidget(balance)
        music_layout.addLayout(controls)

        # To-do page
        self.todo_page = QWidget()
        todo_layout = QVBoxLayout(self.todo_page)
        todo_layout.setContentsMargins(0, 0, 0, 0)
        todo_layout.setSpacing(8)

        todo_top = QHBoxLayout()
        todo_back = QPushButton("‹")
        todo_back.setObjectName("backButton")
        todo_back.setFixedSize(28, 28)
        todo_back.clicked.connect(self.show_home)
        todo_heading = QLabel("TO-DO")
        todo_heading.setObjectName("sectionTitle")
        self.todo_count = QLabel("")
        self.todo_count.setObjectName("mutedText")
        todo_top.addWidget(todo_back)
        todo_top.addWidget(todo_heading)
        todo_top.addStretch(1)
        todo_top.addWidget(self.todo_count)
        todo_layout.addLayout(todo_top)

        todo_input_row = QHBoxLayout()
        todo_input_row.setSpacing(6)
        self.todo_input = QLineEdit()
        self.todo_input.setObjectName("todoInput")
        self.todo_input.setPlaceholderText("Add a task…")
        self.todo_input.returnPressed.connect(self.add_todo)
        add_button = QPushButton("+")
        add_button.setObjectName("addButton")
        add_button.setFixedSize(30, 30)
        add_button.clicked.connect(self.add_todo)
        todo_input_row.addWidget(self.todo_input)
        todo_input_row.addWidget(add_button)
        todo_layout.addLayout(todo_input_row)

        self.todo_list = QListWidget()
        self.todo_list.setObjectName("todoList")
        self.todo_list.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.todo_list.itemChanged.connect(self.on_todo_changed)
        todo_layout.addWidget(self.todo_list, 1)

        clear_button = QPushButton("Clear completed")
        clear_button.setObjectName("clearButton")
        clear_button.setFixedHeight(28)
        clear_button.clicked.connect(self.clear_completed)
        todo_layout.addWidget(clear_button)

        # Settings page
        self.settings_page = QWidget()
        settings_layout = QVBoxLayout(self.settings_page)
        settings_layout.setContentsMargins(0, 0, 0, 0)
        settings_layout.setSpacing(8)

        settings_top = QHBoxLayout()
        settings_back = QPushButton("‹")
        settings_back.setObjectName("backButton")
        settings_back.setFixedSize(28, 28)
        settings_back.clicked.connect(self.show_home)
        settings_heading = QLabel("SETTINGS")
        settings_heading.setObjectName("sectionTitle")
        settings_top.addWidget(settings_back)
        settings_top.addWidget(settings_heading)
        settings_top.addStretch(1)
        settings_layout.addLayout(settings_top)

        # Everything below the header scrolls, so the page can stay compact
        self.settings_scroll = QScrollArea()
        self.settings_scroll.setObjectName("settingsScroll")
        self.settings_scroll.setWidgetResizable(True)
        self.settings_scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        self.settings_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        settings_content = QWidget()
        settings_content.setObjectName("settingsContent")
        self.settings_scroll.setWidget(settings_content)
        settings_layout.addWidget(self.settings_scroll, 1)
        settings_layout = QVBoxLayout(settings_content)  # rows below go in here
        settings_layout.setContentsMargins(0, 0, 10, 0)  # gap for the scrollbar
        settings_layout.setSpacing(8)

        open_calendar = QPushButton("Open  ›")
        open_calendar.setObjectName("openButton")
        open_calendar.setFixedHeight(24)
        open_calendar.setCursor(Qt.CursorShape.PointingHandCursor)
        open_calendar.clicked.connect(self.show_calendar)
        settings_layout.addLayout(self.make_setting_row("Calendar", open_calendar))

        self.clock_24h_switch = ToggleSwitch(self.settings["clock_24h"])
        self.clock_24h_switch.toggled.connect(
            lambda on: self.change_setting("clock_24h", on)
        )
        settings_layout.addLayout(self.make_setting_row("24-hour clock", self.clock_24h_switch))

        self.show_media_switch = ToggleSwitch(self.settings["show_media"])
        self.show_media_switch.toggled.connect(
            lambda on: self.change_setting("show_media", on)
        )
        settings_layout.addLayout(self.make_setting_row("Show media in island", self.show_media_switch))

        self.hover_switch = ToggleSwitch(self.settings["hover_expand"])
        self.hover_switch.toggled.connect(
            lambda on: self.change_setting("hover_expand", on)
        )
        settings_layout.addLayout(self.make_setting_row("Expand on hover", self.hover_switch))

        self.sound_switch = ToggleSwitch(self.settings["sound"])
        self.sound_switch.toggled.connect(
            lambda on: self.change_setting("sound", on)
        )
        settings_layout.addLayout(self.make_setting_row("Sounds", self.sound_switch))

        self.capture_switch = ToggleSwitch(self.settings["hide_from_capture"])
        self.capture_switch.toggled.connect(self.on_capture_toggled)
        settings_layout.addLayout(
            self.make_setting_row("Hide from screen sharing", self.capture_switch)
        )
        self.capture_status = QLabel("")
        self.capture_status.setObjectName("mutedText")
        self.capture_status.hide()
        settings_layout.addWidget(self.capture_status)

        self.peek_switch = ToggleSwitch(self.settings["notification_peek"])
        self.peek_switch.toggled.connect(
            lambda on: self.change_setting("notification_peek", on)
        )
        test_peek_button = QPushButton("Test")
        test_peek_button.setObjectName("openButton")
        test_peek_button.setFixedHeight(24)
        test_peek_button.clicked.connect(self.test_peek)
        peek_controls = QWidget()
        peek_controls_layout = QHBoxLayout(peek_controls)
        peek_controls_layout.setContentsMargins(0, 0, 0, 0)
        peek_controls_layout.setSpacing(8)
        peek_controls_layout.addWidget(test_peek_button)
        peek_controls_layout.addWidget(self.peek_switch)
        settings_layout.addLayout(self.make_setting_row("Notification peek", peek_controls))

        self.notification_status = QLabel("")
        self.notification_status.setObjectName("mutedText")
        self.notification_status.hide()
        settings_layout.addWidget(self.notification_status)

        self.battery_peek_switch = ToggleSwitch(self.settings["battery_peek"])
        self.battery_peek_switch.toggled.connect(
            lambda on: self.change_setting("battery_peek", on)
        )
        test_battery_button = QPushButton("Test")
        test_battery_button.setObjectName("openButton")
        test_battery_button.setFixedHeight(24)
        test_battery_button.clicked.connect(self.test_battery_peek)
        battery_controls = QWidget()
        battery_controls_layout = QHBoxLayout(battery_controls)
        battery_controls_layout.setContentsMargins(0, 0, 0, 0)
        battery_controls_layout.setSpacing(8)
        battery_controls_layout.addWidget(test_battery_button)
        battery_controls_layout.addWidget(self.battery_peek_switch)
        settings_layout.addLayout(self.make_setting_row("Charging peek", battery_controls))

        self.funny_peeks_switch = ToggleSwitch(self.settings["funny_peeks"])
        self.funny_peeks_switch.toggled.connect(
            lambda on: self.change_setting("funny_peeks", on)
        )
        test_funny_button = QPushButton("Test")
        test_funny_button.setObjectName("openButton")
        test_funny_button.setFixedHeight(24)
        test_funny_button.setToolTip("Cycle through the funny cat peeks")
        test_funny_button.clicked.connect(self.test_funny_peek)
        funny_controls = QWidget()
        funny_controls_layout = QHBoxLayout(funny_controls)
        funny_controls_layout.setContentsMargins(0, 0, 0, 0)
        funny_controls_layout.setSpacing(8)
        funny_controls_layout.addWidget(test_funny_button)
        funny_controls_layout.addWidget(self.funny_peeks_switch)
        settings_layout.addLayout(self.make_setting_row("Funny peeks", funny_controls))

        self.wellness_switch = ToggleSwitch(self.settings["wellness_peeks"])
        self.wellness_switch.toggled.connect(
            lambda on: self.change_setting("wellness_peeks", on)
        )
        settings_layout.addLayout(
            self.make_setting_row("Bedtime & water peeks", self.wellness_switch)
        )

        open_appearance = QPushButton("Open  ›")
        open_appearance.setObjectName("openButton")
        open_appearance.setFixedHeight(24)
        open_appearance.setCursor(Qt.CursorShape.PointingHandCursor)
        open_appearance.clicked.connect(self.show_appearance)
        settings_layout.addLayout(self.make_setting_row("Appearance", open_appearance))

        self.update_button = QPushButton("Check")
        self.update_button.setObjectName("openButton")
        self.update_button.setFixedHeight(24)
        self.update_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.update_button.clicked.connect(self.on_update_button_clicked)
        settings_layout.addLayout(
            self.make_setting_row(f"Updates (v{APP_VERSION})", self.update_button)
        )
        self.update_status = QLabel("")
        self.update_status.setObjectName("mutedText")
        self.update_status.setWordWrap(True)
        self.update_status.hide()
        settings_layout.addWidget(self.update_status)
        settings_layout.addStretch(1)

        # Appearance page: accent colour + opacity
        self.appearance_page = QWidget()
        appearance_layout = QVBoxLayout(self.appearance_page)
        appearance_layout.setContentsMargins(0, 0, 0, 0)
        appearance_layout.setSpacing(12)

        appearance_top = QHBoxLayout()
        appearance_back = QPushButton("‹")
        appearance_back.setObjectName("backButton")
        appearance_back.setFixedSize(28, 28)
        appearance_back.clicked.connect(self.show_settings)
        appearance_heading = QLabel("APPEARANCE")
        appearance_heading.setObjectName("sectionTitle")
        appearance_top.addWidget(appearance_back)
        appearance_top.addWidget(appearance_heading)
        appearance_top.addStretch(1)
        appearance_layout.addLayout(appearance_top)

        accent_label = QLabel("Accent colour")
        accent_label.setObjectName("settingLabel")
        appearance_layout.addWidget(accent_label)

        swatch_row = QHBoxLayout()
        swatch_row.setSpacing(10)
        self.swatches = {}
        for name, color in THEMES.items():
            swatch = AccentSwatch(name, color)
            swatch.clicked.connect(lambda _=False, n=name: self.set_accent(n))
            self.swatches[name] = swatch
            swatch_row.addWidget(swatch)
        swatch_row.addStretch(1)
        appearance_layout.addLayout(swatch_row)

        coat_label = QLabel("Cat coat")
        coat_label.setObjectName("settingLabel")
        appearance_layout.addWidget(coat_label)

        coat_row = QHBoxLayout()
        coat_row.setSpacing(10)
        self.coat_swatches = {}
        for name in CAT_COATS:
            swatch = CatCoatSwatch(name)
            swatch.clicked.connect(lambda _=False, n=name: self.set_cat_coat(n))
            self.coat_swatches[name] = swatch
            coat_row.addWidget(swatch)
        coat_row.addStretch(1)
        appearance_layout.addLayout(coat_row)

        shape_controls = QWidget()
        shape_layout = QHBoxLayout(shape_controls)
        shape_layout.setContentsMargins(0, 0, 0, 0)
        shape_layout.setSpacing(6)
        self.shape_group = QButtonGroup(self)
        self.shape_group.setExclusive(True)
        for key, label in (("pill", "Pill"), ("notch", "Notch")):
            button = QPushButton(label)
            button.setObjectName("segButton")
            button.setCheckable(True)
            button.setFixedHeight(24)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setChecked(self.settings["shape"] == key)
            button.clicked.connect(lambda _=False, k=key: self.set_shape(k))
            self.shape_group.addButton(button)
            shape_layout.addWidget(button)
        appearance_layout.addLayout(self.make_setting_row("Shape", shape_controls))

        opacity_controls = QWidget()
        opacity_layout = QHBoxLayout(opacity_controls)
        opacity_layout.setContentsMargins(0, 0, 0, 0)
        opacity_layout.setSpacing(8)
        self.opacity_slider = QSlider(Qt.Orientation.Horizontal)
        self.opacity_slider.setObjectName("opacitySlider")
        self.opacity_slider.setRange(40, 100)
        self.opacity_slider.setValue(self.settings["opacity"])
        self.opacity_slider.setFixedWidth(110)
        self.opacity_value = QLabel("")
        self.opacity_value.setObjectName("mutedText")
        self.opacity_value.setFixedWidth(30)
        self.opacity_slider.valueChanged.connect(self.on_opacity_changed)
        opacity_layout.addWidget(self.opacity_slider)
        opacity_layout.addWidget(self.opacity_value)

        appearance_layout.addLayout(self.make_setting_row("Opacity", opacity_controls))
        appearance_layout.addStretch(1)

        # Calendar page
        self.calendar_page = QWidget()
        calendar_layout = QVBoxLayout(self.calendar_page)
        calendar_layout.setContentsMargins(0, 0, 0, 0)
        calendar_layout.setSpacing(8)

        calendar_top = QHBoxLayout()
        calendar_top.setSpacing(6)
        calendar_back = QPushButton("‹")
        calendar_back.setObjectName("backButton")
        calendar_back.setFixedSize(28, 28)
        calendar_back.clicked.connect(self.show_settings)

        self.calendar_title = QLabel("")
        self.calendar_title.setObjectName("calendarTitle")

        today_button = QPushButton("Today")
        today_button.setObjectName("openButton")
        today_button.setFixedHeight(24)
        previous_month = QPushButton("‹")
        previous_month.setObjectName("calendarNav")
        previous_month.setFixedSize(26, 26)
        next_month = QPushButton("›")
        next_month.setObjectName("calendarNav")
        next_month.setFixedSize(26, 26)

        calendar_top.addWidget(calendar_back)
        calendar_top.addWidget(self.calendar_title)
        calendar_top.addStretch(1)
        calendar_top.addWidget(today_button)
        calendar_top.addWidget(previous_month)
        calendar_top.addWidget(next_month)
        calendar_layout.addLayout(calendar_top)

        self.calendar_grid = CalendarGrid()
        calendar_layout.addWidget(self.calendar_grid)

        today_button.clicked.connect(self.calendar_grid.go_today)
        previous_month.clicked.connect(lambda: self.shift_calendar(-1))
        next_month.clicked.connect(lambda: self.shift_calendar(1))
        self.calendar_grid.dateSelected.connect(lambda _: self.update_calendar_title())
        self.update_calendar_title()

        # Cat Buddy + Focus Timer (Pomodoro) page
        self.buddy_page = QWidget()
        buddy_layout = QVBoxLayout(self.buddy_page)
        buddy_layout.setContentsMargins(0, 0, 0, 0)
        buddy_layout.setSpacing(8)

        buddy_top = QHBoxLayout()
        buddy_back = QPushButton("‹")
        buddy_back.setObjectName("backButton")
        buddy_back.setFixedSize(28, 28)
        buddy_back.clicked.connect(self.show_home)
        buddy_heading = QLabel("CAT BUDDY")
        buddy_heading.setObjectName("sectionTitle")
        self.buddy_status = QLabel("Click to pet!")
        self.buddy_status.setObjectName("mutedText")
        buddy_top.addWidget(buddy_back)
        buddy_top.addWidget(buddy_heading)
        buddy_top.addStretch(1)
        buddy_top.addWidget(self.buddy_status)
        buddy_layout.addLayout(buddy_top)

        buddy_center = QHBoxLayout()
        buddy_center.setSpacing(12)
        self.pet_cat = PetCat()
        self.pet_cat.petted.connect(self.on_cat_petted)
        self.pet_cat.annoyed.connect(self.on_cat_annoyed)
        buddy_center.addWidget(self.pet_cat)

        pomo_col = QVBoxLayout()
        pomo_col.setSpacing(6)
        self.pomo_display = QLabel("25:00")
        self.pomo_display.setObjectName("pomoTimer")
        self.pomo_display.setAlignment(Qt.AlignmentFlag.AlignCenter)
        pomo_col.addWidget(self.pomo_display)

        pomo_actions = QHBoxLayout()
        pomo_actions.setSpacing(6)
        self.pomo_start_btn = QPushButton("Start Focus")
        self.pomo_start_btn.setObjectName("installButton")
        self.pomo_start_btn.setFixedHeight(26)
        self.pomo_start_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.pomo_start_btn.clicked.connect(self.toggle_pomodoro)
        pomo_reset_btn = QPushButton("Reset")
        pomo_reset_btn.setObjectName("openButton")
        pomo_reset_btn.setFixedHeight(26)
        pomo_reset_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        pomo_reset_btn.clicked.connect(self.reset_pomodoro)
        pomo_actions.addWidget(self.pomo_start_btn, 1)
        pomo_actions.addWidget(pomo_reset_btn)
        pomo_col.addLayout(pomo_actions)
        buddy_center.addLayout(pomo_col, 1)
        buddy_layout.addLayout(buddy_center)

        preset_row = QHBoxLayout()
        preset_row.setSpacing(6)
        for label, mins, is_break in (
            ("5m", 5, False),
            ("15m", 15, False),
            ("25m", 25, False),
            ("Break 5m", 5, True),
        ):
            btn = QPushButton(label)
            btn.setObjectName("pomoPreset")
            btn.setFixedHeight(24)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(
                lambda _=False, m=mins, b=is_break: self.set_pomodoro(m, b)
            )
            preset_row.addWidget(btn)
        buddy_layout.addLayout(preset_row)

        self.pages.addWidget(self.home_page)
        self.pages.addWidget(self.music_page)
        self.pages.addWidget(self.todo_page)
        self.pages.addWidget(self.buddy_page)
        self.pages.addWidget(self.settings_page)
        self.pages.addWidget(self.calendar_page)
        self.pages.addWidget(self.appearance_page)
        self.pages.setCurrentWidget(self.home_page)

        # Each page gets its own island height (tweak these to taste)
        self.page_heights = {
            self.home_page: 175,
            self.music_page: 208,
            self.todo_page: 290,
            self.buddy_page: 230,
            self.settings_page: 205,
            self.calendar_page: 290,
            self.appearance_page: 305,
        }

        self.load_todos()
        self.apply_opacity()

        if self.music_controller is not None:
            self.music_controller.updated.connect(self.update_music_info)
            if hasattr(self.music_controller, "timeline_updated"):
                self.music_controller.timeline_updated.connect(self.update_music_timeline)

        if self.notification_listener is not None:
            self.notification_listener.received.connect(self.show_notification)
            self.notification_listener.access.connect(self.on_notification_access)
            self.on_notification_access(self.notification_listener.status)

        if self.updater is not None:
            self.updater.checked.connect(self.on_update_checked)
            self.updater.progress.connect(self.on_update_progress)
            self.updater.ready_to_install.connect(self.on_update_ready)
            self.updater.download_failed.connect(self.on_update_download_failed)

        if self.battery_monitor is not None:
            self.battery_monitor.plugged_in.connect(self.show_charging_peek)
            self.battery_monitor.unplugged.connect(self.on_charger_unplugged)
            self.battery_monitor.low_battery.connect(self.on_low_battery)
            self.battery_monitor.changed.connect(self.on_battery_changed)
            if self.battery_monitor.has_battery and self.battery_monitor.percent is not None:
                self.compact_battery.set_status(
                    self.battery_monitor.percent, self.battery_monitor.is_plugged_in
                )

        self.expanded_panel.hide()
        self.container_layout.addWidget(self.expanded_panel)

        self.apply_theme()
        self.refresh_compact()

    def make_setting_row(self, text, control):
        row = QHBoxLayout()
        label = QLabel(text)
        label.setObjectName("settingLabel")
        row.addWidget(label)
        row.addStretch(1)
        row.addWidget(control)
        return row

    def make_shortcut(self, symbol, name):
        button = QPushButton(f"{symbol}\n{name}")
        button.setObjectName("shortcutButton")
        button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        return button

    # ---------- Position and clock ----------

    def has_compact_battery(self):
        return (
            self.battery_monitor is not None
            and self.battery_monitor.has_battery
            and self.battery_monitor.percent is not None
        )

    # Collapsed size: the notch is smaller and more compact than the pill
    @property
    def collapsed_width(self):
        return 120 if self.settings["shape"] == "notch" else 250

    @property
    def collapsed_height(self):
        return 34 if self.settings["shape"] == "notch" else 48

    @property
    def collapsed_extra_width(self):
        # extra room for the title when media is playing
        return 130 if self.settings["shape"] == "notch" else 50

    def is_compact_notch(self):
        return self.settings["shape"] == "notch" and not self.expanded and not self.peeking

    def update_layout_for_shape(self):
        """Tighter margins and corners for the collapsed notch."""
        compact = self.is_compact_notch()
        margins = (12, 3, 12, 3) if compact else (16, 8, 16, 10)
        self.container_layout.setContentsMargins(*margins)
        self.compact_row.setSpacing(6 if compact else 9)
        self.apply_container_style()

    def collapsed_target_width(self):
        showing_media = self.playing and self.settings["show_media"]
        extra = self.collapsed_extra_width if showing_media else 0
        return self.collapsed_width + extra

    def refresh_compact(self):
        """Collapsed + playing: show the media title and live bars instead of
        'Fly Island' and the clock."""
        show_media = self.playing and not self.expanded and self.settings["show_media"]
        compact = self.is_compact_notch()
        idle_title = "" if compact else "Fly Island"
        self.compact_title.setText(
            self.current_title if show_media and self.current_title else idle_title
        )
        # Collapsed notch: only the time (or the media title) and the expand button
        self.activity_icon.setVisible(not compact)
        self.close_button.setVisible(not compact)
        self.compact_title.setVisible(not compact or show_media)
        self.clock.setVisible(not show_media)
        self.compact_battery.setVisible(self.expanded and self.has_compact_battery())
        self.compact_equalizer.setVisible(show_media)
        self.compact_equalizer.set_active(show_media)
        self.update_layout_for_shape()

    def island_rect(self, width, height):
        screen = QApplication.primaryScreen()
        if screen is None:
            return None
        geometry = screen.availableGeometry()
        return QRect(
            geometry.center().x() - width // 2, geometry.top() + self.top_gap(), width, height
        )

    def top_gap(self):
        # Pill floats a little below the top edge; notch is attached to it
        return 0 if self.settings["shape"] == "notch" else 8

    def position_island(self):
        rect = self.island_rect(self.collapsed_width, self.collapsed_height)
        if rect is not None:
            self.move(rect.topLeft())

    def update_clock(self):
        now = QDateTime.currentDateTime()
        if self._pomo_running and not self.expanded:
            mins, secs = divmod(self._pomo_remaining, 60)
            self.clock.setText(f"{mins:02d}:{secs:02d}")
        else:
            fmt = "HH:mm" if self.settings["clock_24h"] else "hh:mm AP"
            self.clock.setText(now.toString(fmt))

        # Late-night "go to bed" cat peek (12 AM - 4:59 AM, once per hour after 20s uptime)
        hour = now.time().hour()
        if (
            self.settings["wellness_peeks"]
            and 0 <= hour < 5
            and self._last_night_hour != hour
            and time.monotonic() - self._started_at >= 20.0
        ):
            self._last_night_hour = hour
            fmt = "HH:mm" if self.settings["clock_24h"] else "h:mm AP"
            self.show_mood_peek(
                "night",
                "Still awake?! Go sleep!",
                f"It's {now.toString(fmt)}",
                badge="ZZZ",
                badge_color="#64D2FF",
                sound_name="night",
                seconds=4.2,
                force=True,
            )

    # ---------- Expand / collapse ----------

    def mousePressEvent(self, event):
        # Clicking a peeking notification dismisses it; clicking the collapsed
        # pill expands it; collapsing is done via the toggle button.
        if self.peeking:
            self.end_peek()
            return
        if event.button() == Qt.MouseButton.LeftButton and not self.expanded:
            self.toggle_island()
        super().mousePressEvent(event)

    def toggle_island(self):
        if self.peeking:
            self.cancel_peek()
        self.expanded = not self.expanded
        self._expanded_by_hover = False
        if self.expanded:
            self.play_sound("open")
        else:
            self._hover_armed = False  # don't pop back open until the mouse leaves

        if self.expanded:
            self.expanded_panel.show()
            self.toggle_button.setText("⌃")
            width = self.expanded_width
            height = self.page_heights[self.pages.currentWidget()]
        else:
            self.expanded_panel.hide()
            self.pages.setCurrentWidget(self.home_page)
            self.toggle_button.setText("⌄")
            width, height = self.collapsed_target_width(), self.collapsed_height

        self.refresh_compact()
        self.update_clock()
        self.animate_to(width, height)

    def animate_to(self, width, height):
        target = self.island_rect(width, height)
        if target is None:
            return

        if self._animation is not None:
            self._animation.stop()

        # Growing springs past its target and settles (like the real island);
        # shrinking is a quick, clean ease-out.
        growing = target.width() * target.height() >= self.width() * self.height()
        if growing:
            curve = QEasingCurve(QEasingCurve.Type.OutBack)
            curve.setOvershoot(2.2)
            duration = 520
        else:
            curve = QEasingCurve(QEasingCurve.Type.OutCubic)
            duration = 340

        self._animation = QPropertyAnimation(self, b"geometry", self)
        self._animation.setDuration(duration)
        self._animation.setStartValue(self.geometry())
        self._animation.setEndValue(target)
        self._animation.setEasingCurve(curve)
        self._animation.start()

    # ---------- Features ----------

    def open_clipboard(self):
        if self.clipboard_monitor is None:
            return
        from ui.clipboard import ClipboardWindow
        self.clipboard_window = ClipboardWindow(self.clipboard_monitor)
        self.clipboard_window.show()
        self.clipboard_window.raise_()
        self.clipboard_window.activateWindow()

    def set_page(self, page):
        self.pages.setCurrentWidget(page)
        if self.expanded:
            self.animate_to(self.expanded_width, self.page_heights[page])

    def show_music(self):
        self.set_page(self.music_page)
        if self.music_controller is None:
            self.song_label.setText("Music unavailable")
            self.artist_label.setText("Music controller is not connected")
            return
        if hasattr(self.music_controller, "refresh_now"):
            self.music_controller.refresh_now()

    def show_todo(self):
        self.set_page(self.todo_page)
        self.todo_input.setFocus()

    def show_buddy(self):
        self.set_page(self.buddy_page)

    def on_cat_petted(self, count):
        self.play_sound("purr")
        lines = (
            "Purrr~ ♥",
            "Right behind the ears!",
            "Happy kitty ♥",
            f"Pets: {count} ♥",
        )
        self.buddy_status.setText(lines[(count - 1) % len(lines)])

    def on_cat_annoyed(self):
        self.play_sound("poke")
        self.buddy_status.setText("Hey! Stop poking me!")

    def _refresh_pomo_label(self):
        mins, secs = divmod(max(0, self._pomo_remaining), 60)
        self.pomo_display.setText(f"{mins:02d}:{secs:02d}")
        self.update_clock()

    def set_pomodoro(self, minutes, is_break=False):
        self._pomo_timer.stop()
        self._pomo_running = False
        self._pomo_is_break = is_break
        self._pomo_total = minutes * 60
        self._pomo_remaining = self._pomo_total
        self.pomo_start_btn.setText("Start Break" if is_break else "Start Focus")
        self.pet_cat.set_mode("idle")
        self.buddy_status.setText("Nap time ready!" if is_break else "Ready to focus!")
        self._refresh_pomo_label()

    def toggle_pomodoro(self):
        if self._pomo_running:
            self._pomo_timer.stop()
            self._pomo_running = False
            self.pomo_start_btn.setText("Resume")
            self.pet_cat.set_mode("idle")
            self.buddy_status.setText("Paused")
        else:
            if self._pomo_remaining <= 0:
                self._pomo_remaining = self._pomo_total
            self._pomo_running = True
            self._pomo_timer.start()
            self.pomo_start_btn.setText("Pause")
            self.pet_cat.set_mode("break" if self._pomo_is_break else "study")
            self.buddy_status.setText(
                "Zzz… recharging!" if self._pomo_is_break else "Focus mode! No distractions!"
            )
        self.update_clock()

    def reset_pomodoro(self):
        self._pomo_timer.stop()
        self._pomo_running = False
        self._pomo_remaining = self._pomo_total
        self.pomo_start_btn.setText("Start Break" if self._pomo_is_break else "Start Focus")
        self.pet_cat.set_mode("idle")
        self.buddy_status.setText("Click to pet!")
        self._refresh_pomo_label()

    def _pomo_tick(self):
        self._pomo_remaining -= 1
        if self._pomo_remaining <= 0:
            self._pomo_remaining = 0
            self._pomo_timer.stop()
            self._pomo_running = False
            self.pet_cat.set_mode("idle")
            self.pomo_start_btn.setText("Start Break" if self._pomo_is_break else "Start Focus")
            self._refresh_pomo_label()
            was_break = self._pomo_is_break
            self.buddy_status.setText("Break's over!" if was_break else "Focus complete! ♥")
            if self.expanded:
                self.toggle_island()
            if was_break:
                self.show_mood_peek(
                    "curious",
                    "Break's over!",
                    "Back to conquering tasks",
                    badge="GO!",
                    badge_color="#FFD60A",
                    sound_name="curious",
                    seconds=3.6,
                    force=True,
                )
            else:
                self.show_mood_peek(
                    "confetti",
                    "Focus complete! Treat time!",
                    "Study session finished",
                    badge="DONE!",
                    badge_color="#30D158",
                    sound_name="celebrate",
                    seconds=4.2,
                    force=True,
                )
        else:
            self._refresh_pomo_label()

    def add_todo_item(self, text, done=False):
        item = QListWidgetItem(text)
        item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
        item.setCheckState(
            Qt.CheckState.Checked if done else Qt.CheckState.Unchecked
        )
        self.style_todo_item(item)
        self.todo_list.addItem(item)

    def style_todo_item(self, item):
        done = item.checkState() == Qt.CheckState.Checked
        font = item.font()
        font.setStrikeOut(done)
        item.setFont(font)
        item.setForeground(QColor(255, 255, 255, 110 if done else 235))

    def add_todo(self):
        text = self.todo_input.text().strip()
        if not text:
            return
        self.todo_list.blockSignals(True)
        self.add_todo_item(text)
        self.todo_list.blockSignals(False)
        self.todo_input.clear()
        self.todo_list.scrollToBottom()
        self.save_todos()
        self.update_todo_count()

    def on_todo_changed(self, item):
        # Restyling an item re-emits itemChanged, so block signals meanwhile
        self.todo_list.blockSignals(True)
        self.style_todo_item(item)
        self.todo_list.blockSignals(False)
        self.save_todos()
        self.update_todo_count()

    def clear_completed(self):
        for row in reversed(range(self.todo_list.count())):
            if self.todo_list.item(row).checkState() == Qt.CheckState.Checked:
                self.todo_list.takeItem(row)
        self.save_todos()
        self.update_todo_count()

    def update_todo_count(self):
        remaining = sum(
            self.todo_list.item(i).checkState() != Qt.CheckState.Checked
            for i in range(self.todo_list.count())
        )
        self.todo_count.setText(f"{remaining} left")

    def save_todos(self):
        data = [
            {
                "text": self.todo_list.item(i).text(),
                "done": self.todo_list.item(i).checkState() == Qt.CheckState.Checked,
            }
            for i in range(self.todo_list.count())
        ]
        try:
            TODO_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")
        except OSError:
            pass

    def load_todos(self):
        try:
            data = json.loads(TODO_FILE.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            data = []
        self.todo_list.blockSignals(True)
        for entry in data:
            if isinstance(entry, dict) and entry.get("text"):
                self.add_todo_item(str(entry["text"]), bool(entry.get("done")))
        self.todo_list.blockSignals(False)
        self.update_todo_count()

    def show_home(self):
        self.set_page(self.home_page)

    # ---------- Tray icon: hide / show the island ----------

    def create_tray(self):
        self.tray = QSystemTrayIcon(self)
        self.tray.setToolTip("Fly Island")

        self.tray_menu = QMenu()
        self.tray_toggle_action = self.tray_menu.addAction("Hide island")
        self.tray_toggle_action.triggered.connect(self.toggle_visibility)
        update_action = self.tray_menu.addAction("Check for updates")
        update_action.triggered.connect(self.open_and_check_updates)
        self.tray_menu.addSeparator()
        quit_action = self.tray_menu.addAction("Quit Fly Island")
        quit_action.triggered.connect(self.quit_app)
        self.tray_menu.aboutToShow.connect(self.refresh_tray_menu)

        self.tray.setContextMenu(self.tray_menu)
        self.tray.activated.connect(self.on_tray_activated)
        self.update_tray_icon()
        self.tray.show()

    def update_tray_icon(self):
        """Draw a small ring-and-dot 'O' in the current accent colour."""
        accent = THEME["accent"]
        pixmap = QPixmap(64, 64)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(10, 10, 10))
        painter.drawEllipse(QRectF(2, 2, 60, 60))
        painter.setPen(QPen(accent, 7))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawEllipse(QRectF(9, 9, 46, 46))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(accent)
        painter.drawEllipse(QPointF(32, 32), 8, 8)
        painter.end()
        self.tray.setIcon(QIcon(pixmap))

    def refresh_tray_menu(self):
        self.tray_toggle_action.setText(
            "Hide island" if self.isVisible() else "Open island"
        )

    def on_tray_activated(self, reason):
        # Single left click on the tray icon opens / hides the island
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.toggle_visibility()

    def toggle_visibility(self):
        if self.isVisible():
            self.hide_island()
        else:
            self.show_island()

    def reset_collapsed(self):
        """Return to the plain collapsed pill instantly (no animation)."""
        if self._animation is not None:
            self._animation.stop()
        self.cancel_peek()
        self.expanded = False
        self._expanded_by_hover = False
        self._hover_armed = True
        self.expanded_panel.hide()
        self.pages.setCurrentWidget(self.home_page)
        self.toggle_button.setText("⌄")
        self.refresh_compact()
        self.compact_widget.show()
        self.layout().activate()  # refresh minimum size before resizing
        rect = self.island_rect(self.collapsed_target_width(), self.collapsed_height)
        if rect is not None:
            self.setGeometry(rect)

    def hide_island(self):
        self.reset_collapsed()
        self.hide()
        if not self._tray_hint_shown:
            self._tray_hint_shown = True
            self.tray.showMessage(
                "Fly Island",
                "Still running. Click the tray icon to open it again.",
                QSystemTrayIcon.MessageIcon.NoIcon,
                3000,
            )

    def show_island(self):
        self.reset_collapsed()
        self.show()
        self.raise_()
        if self.settings["hide_from_capture"]:
            self.apply_capture_setting()
        self.play_sound("open")

    def close_island(self):
        # The x button: hide to the tray. Without a tray there would be no way
        # to bring it back, so quit instead.
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.hide_island()
        else:
            self.quit_app()

    def quit_app(self):
        self.tray.hide()  # otherwise a ghost icon lingers until you hover it
        QApplication.quit()

    # ---------- Hide from screen sharing ----------

    def set_capture_hidden(self, hidden):
        """Ask Windows to leave this window out of screen capture / sharing.
        Needs Windows 10 version 2004 or newer. Returns True on success."""
        import sys
        if sys.platform != "win32":
            return False
        try:
            import ctypes
            from ctypes import wintypes

            WDA_NONE = 0x0
            WDA_EXCLUDEFROMCAPTURE = 0x11
            func = ctypes.windll.user32.SetWindowDisplayAffinity
            func.argtypes = [wintypes.HWND, wintypes.DWORD]
            func.restype = wintypes.BOOL
            return bool(
                func(int(self.winId()), WDA_EXCLUDEFROMCAPTURE if hidden else WDA_NONE)
            )
        except Exception:
            return False

    def apply_capture_setting(self):
        hidden = self.settings["hide_from_capture"]
        ok = self.set_capture_hidden(hidden)
        if hidden and not ok:
            # Not supported here: switch it back off and say so
            self.settings["hide_from_capture"] = False
            self.capture_switch.blockSignals(True)
            self.capture_switch.setChecked(False)
            self.capture_switch.blockSignals(False)
            self.capture_status.setText("Needs Windows 10 (2004) or newer")
            self.capture_status.show()
            self.save_settings()
        else:
            self.capture_status.hide()

    def on_capture_toggled(self, on):
        self.settings["hide_from_capture"] = on
        self.save_settings()
        self.apply_capture_setting()

    # ---------- Hover to expand + sound ----------

    def play_sound(self, name):
        if self.settings["sound"]:
            sounds.play(name)

    def apply_hover_setting(self):
        self._entered_at = None
        self._left_at = None
        if self.settings["hover_expand"]:
            self._hover_timer.start()
        else:
            self._hover_timer.stop()

    def hover_expand(self):
        self.toggle_island()
        self._expanded_by_hover = True  # toggle_island clears it, so set it after

    def _hover_tick(self):
        if not self.isVisible():
            return
        now = time.monotonic()
        inside = self.frameGeometry().contains(QCursor.pos())

        if inside:
            self._left_at = None
            if self.expanded or self.peeking or not self._hover_armed:
                self._entered_at = None
            elif self._entered_at is None:
                self._entered_at = now
            elif now - self._entered_at >= 0.30:
                self._entered_at = None
                self.hover_expand()
        else:
            self._entered_at = None
            self._hover_armed = True
            if self.expanded and self._expanded_by_hover:
                if self._left_at is None:
                    self._left_at = now
                elif now - self._left_at >= 0.6 and not self.todo_input.hasFocus():
                    self._left_at = None
                    self.toggle_island()
            else:
                self._left_at = None

    # ---------- Notification peek ----------

    def show_notification(self, app="", title="", body=""):
        """Briefly grow the collapsed island to show an incoming notification."""
        if not self.isVisible() or self.expanded or not self.settings["notification_peek"]:
            return
        self.charging_cat.stop()
        self.battery_gauge.stop()
        self.mood_cat.stop()
        self.battery_peek_widget.hide()
        self.mood_peek_widget.hide()
        self.peek_badge.setText((app or title or "!")[:1].upper())
        self.peek_title.setText(title or app or "Notification")
        self.peek_body.setText(body or app)
        self.peeking = True
        self._peek_kind = "notification"
        self.update_layout_for_shape()
        self.play_sound("peek")
        self.compact_widget.hide()
        self.peek_widget.show()
        self.animate_to(self.peek_width, self.peek_height)
        self._peek_timer.start(int(self.peek_seconds * 1000))

    def _cat_caption(self, percent, phase):
        if phase == "zap":
            return "ZAP!!"
        if percent >= 100:
            return "MAX ZOOMIES!"
        if percent < 20:
            return "Feed me juice!"
        return "Purr-powered!"

    def on_cat_phase_changed(self, phase):
        self.battery_label.setText(
            self._cat_caption(self.charging_cat._percent, phase)
        )

    def show_charging_peek(self, percent, force=False):
        """Briefly grow the collapsed island with a funny charging cat animation."""
        if not self.isVisible() or self.expanded:
            return
        if not force and not self.settings["battery_peek"]:
            return
        pct = max(0, min(100, int(percent)))
        self.mood_cat.stop()
        self.mood_peek_widget.hide()
        self.battery_sub.setText("Fully charged" if pct >= 100 else "Charging")
        self.peeking = True
        self._peek_kind = "battery"
        self.update_layout_for_shape()
        self.play_sound("charge")
        self.compact_widget.hide()
        self.peek_widget.hide()
        self.battery_peek_widget.show()
        self.charging_cat.start(pct)
        self.battery_gauge.animate_to(pct)
        self.animate_to(self.battery_peek_width, self.battery_peek_height)
        self._peek_timer.start(int(self.battery_peek_seconds * 1000))

    def show_mood_peek(
        self,
        mood,
        title,
        subtitle,
        badge="",
        badge_color="",
        sound_name=None,
        seconds=None,
        force=False,
    ):
        """Show one of the funny reaction cat peeks (Caps Lock, unplug, low battery, USB)."""
        if not self.isVisible() or self.expanded:
            return
        if not force and not self.settings["funny_peeks"]:
            return
        self.charging_cat.stop()
        self.battery_gauge.stop()
        self.battery_peek_widget.hide()
        self.peek_widget.hide()
        self.compact_widget.hide()

        self.mood_title.setText(title)
        self.mood_sub.setText(subtitle)
        self.mood_badge.setText(badge)
        self.mood_badge.setVisible(bool(badge))
        if badge and badge_color:
            self.mood_badge.setStyleSheet(
                f"QLabel#moodBadge {{ color: {badge_color}; background-color: rgba(255, 255, 255, 22); "
                f"border: 1px solid {badge_color}; border-radius: 10px; padding: 2px 8px; "
                "font-size: 11px; font-weight: 700; }"
            )
        else:
            self.mood_badge.setStyleSheet("")

        self.peeking = True
        self._peek_kind = "mood"
        self.update_layout_for_shape()
        if sound_name:
            self.play_sound(sound_name)
        self.mood_peek_widget.show()
        self.mood_cat.start(mood)
        self.animate_to(self.mood_peek_width, self.mood_peek_height)
        duration = seconds if seconds is not None else self.mood_peek_seconds
        self._peek_timer.start(int(duration * 1000))

    def on_caps_lock_toggled(self, is_on):
        if is_on:
            self.show_mood_peek(
                "yell",
                "WHY ARE WE YELLING?!",
                "CAPS LOCK ON",
                badge="CAPS",
                badge_color="#FF453A",
                sound_name="yell",
                seconds=2.6,
            )
        else:
            self.show_mood_peek(
                "shh",
                "Okay, inside voice.",
                "Caps Lock off",
                badge="abc",
                badge_color="#64D2FF",
                sound_name="shh",
                seconds=2.2,
            )

    def on_charger_unplugged(self, percent):
        pct = max(0, min(100, int(percent)))
        if pct >= 80:
            self.show_mood_peek(
                "cool",
                "I'm freeee!",
                "Running on battery",
                badge=f"{pct}%",
                badge_color="#30D158",
                sound_name="unplug",
                seconds=3.2,
            )
        else:
            self.show_mood_peek(
                "unplugged",
                "Hey! Who pulled it?!",
                "Charger unplugged",
                badge=f"{pct}%",
                badge_color="#FF9F0A",
                sound_name="unplug",
                seconds=3.2,
            )

    def on_low_battery(self, percent):
        pct = max(0, min(100, int(percent)))
        title = "SOS!! Feed me!" if pct <= 5 else "I'm fading..."
        self.show_mood_peek(
            "sleepy",
            title,
            "Battery is low",
            badge=f"{pct}%",
            badge_color="#FF453A",
            sound_name="low_battery",
            seconds=4.0,
        )

    def on_usb_connected(self):
        now = time.monotonic()
        if now - self._last_usb_peek < 1.5:
            return
        self._last_usb_peek = now
        self.show_mood_peek(
            "curious",
            "Ooh, what's this?!",
            "New device connected",
            badge="USB",
            badge_color="#FFD60A",
            sound_name="curious",
            seconds=3.2,
        )

    def on_volume_muted(self):
        self.show_mood_peek(
            "muted",
            "Peace & quiet…",
            "Volume muted",
            badge="MUTED",
            badge_color="#64D2FF",
            sound_name="mute",
            seconds=2.6,
        )

    def on_volume_maxed(self):
        self.show_mood_peek(
            "loud",
            "MY EARS!!",
            "Volume at 100%",
            badge="100%",
            badge_color="#FF453A",
            sound_name="loud",
            seconds=2.8,
        )

    def on_wellness_tick(self):
        if not self.settings["wellness_peeks"] or not self.isVisible() or self.expanded:
            return
        if self._next_wellness == "hydrate":
            self._next_wellness = "posture"
            self.show_mood_peek(
                "hydrate",
                "Drink water, hooman!",
                "Hydration check",
                badge="H2O",
                badge_color="#38BDF8",
                sound_name="hydrate",
                seconds=4.0,
                force=True,
            )
        else:
            self._next_wellness = "hydrate"
            self.show_mood_peek(
                "posture",
                "Shrimp check! Sit up!",
                "Stretch your back",
                badge="POSTURE",
                badge_color="#30D158",
                sound_name="curious",
                seconds=4.0,
                force=True,
            )

    def nativeEvent(self, eventType, message):
        # Detect newly connected USB / storage devices via WM_DEVICECHANGE
        if eventType == b"windows_generic_MSG":
            try:
                import ctypes
                from ctypes import wintypes

                class _MSG(ctypes.Structure):
                    _fields_ = [
                        ("hwnd", wintypes.HWND),
                        ("message", wintypes.UINT),
                        ("wParam", wintypes.WPARAM),
                        ("lParam", wintypes.LPARAM),
                    ]

                msg = _MSG.from_address(int(message))
                if msg.message == 0x0219 and msg.wParam == 0x8000:
                    QTimer.singleShot(0, self.on_usb_connected)
            except Exception:
                pass
        return super().nativeEvent(eventType, message)

    def test_funny_peek(self):
        samples = [
            ("yell", "WHY ARE WE YELLING?!", "CAPS LOCK ON", "CAPS", "#FF453A", "yell"),
            ("shh", "Okay, inside voice.", "Caps Lock off", "abc", "#64D2FF", "shh"),
            ("unplugged", "Hey! Who pulled it?!", "Charger unplugged", "54%", "#FF9F0A", "unplug"),
            ("cool", "I'm freeee!", "Running on battery", "92%", "#30D158", "unplug"),
            ("sleepy", "I'm fading...", "Battery is low", "12%", "#FF453A", "low_battery"),
            ("curious", "Ooh, what's this?!", "New device connected", "USB", "#FFD60A", "curious"),
            ("muted", "Peace & quiet…", "Volume muted", "MUTED", "#64D2FF", "mute"),
            ("loud", "MY EARS!!", "Volume at 100%", "100%", "#FF453A", "loud"),
            ("night", "Still awake?! Go sleep!", "It's 1:00 AM", "ZZZ", "#64D2FF", "night"),
            ("hydrate", "Drink water, hooman!", "Hydration check", "H2O", "#38BDF8", "hydrate"),
            ("posture", "Shrimp check! Sit up!", "Stretch your back", "POSTURE", "#30D158", "curious"),
            ("confetti", "Focus complete! Treat time!", "Study session finished", "DONE!", "#30D158", "celebrate"),
        ]
        sample = samples[self._funny_test_index % len(samples)]
        self._funny_test_index += 1
        if self.expanded:
            self.toggle_island()
        QTimer.singleShot(
            500,
            lambda s=sample: self.show_mood_peek(
                s[0], s[1], s[2], badge=s[3], badge_color=s[4], sound_name=s[5], force=True
            ),
        )

    def on_battery_changed(self, percent, plugged_in):
        pct = max(0, min(100, int(percent)))
        self.compact_battery.set_status(pct, plugged_in)
        if not self.peeking or self._peek_kind != "battery":
            return
        if not plugged_in:
            self.end_peek()
            return
        self.battery_sub.setText("Fully charged" if pct >= 100 else "Charging")
        self.charging_cat.set_percent(pct)
        self.battery_label.setText(
            self._cat_caption(pct, self.charging_cat._phase)
        )
        self.battery_gauge.update_level(pct)

    def test_battery_peek(self):
        if self.expanded:
            self.toggle_island()
        percent = (
            self.battery_monitor.percent
            if self.battery_monitor is not None and self.battery_monitor.percent is not None
            else 78
        )
        QTimer.singleShot(
            500, lambda p=percent: self.show_charging_peek(p, force=True)
        )

    def cancel_peek(self):
        self._peek_timer.stop()
        self.charging_cat.stop()
        self.battery_gauge.stop()
        self.mood_cat.stop()
        self.peeking = False
        self._peek_kind = None
        self.peek_widget.hide()
        self.battery_peek_widget.hide()
        self.mood_peek_widget.hide()
        self.compact_widget.show()
        self.update_layout_for_shape()

    def end_peek(self):
        if not self.peeking:
            return
        self.cancel_peek()
        self.refresh_compact()
        self.animate_to(self.collapsed_target_width(), self.collapsed_height)

    def test_peek(self):
        if self.expanded:
            self.toggle_island()
        QTimer.singleShot(
            500,
            lambda: self.show_notification(
                "Fly Island", "Test notification", "This is how a peek looks"
            ),
        )

    def on_notification_access(self, status):
        messages = {
            "denied": "Windows blocked notification access",
            "unavailable": "Notification access isn't available here",
        }
        text = messages.get(status, "")
        self.notification_status.setText(text)
        self.notification_status.setToolTip(
            getattr(self.notification_listener, "error", "") or ""
        )
        self.notification_status.setVisible(bool(text))

    def show_settings(self):
        self.set_page(self.settings_page)

    # ---------- Updates ----------

    def _set_update_button(self, text, object_name="openButton", enabled=True):
        self.update_button.setText(text)
        self.update_button.setEnabled(enabled)
        if self.update_button.objectName() != object_name:
            self.update_button.setObjectName(object_name)
            self.update_button.style().unpolish(self.update_button)
            self.update_button.style().polish(self.update_button)

    def _set_update_status(self, text, tooltip=""):
        self.update_status.setText(text)
        self.update_status.setToolTip(tooltip)
        self.update_status.setVisible(bool(text))

    def open_and_check_updates(self):
        if not self.isVisible():
            self.show_island()
        if not self.expanded:
            self.toggle_island()
        self.show_settings()
        bar = self.settings_scroll.verticalScrollBar()
        QTimer.singleShot(0, lambda: bar.setValue(bar.maximum()))
        self.check_for_updates()

    def on_update_button_clicked(self):
        if self._pending_update is None:
            self.check_for_updates()
            return

        download_url = self._pending_update.get("download_url") or ""
        release_url = self._pending_update.get("release_url") or ""
        latest = self._pending_update.get("latest_version") or ""

        if download_url and self.updater is not None:
            self._set_update_button("Downloading…", "openButton", enabled=False)
            self._set_update_status(f"Downloading v{latest}…")
            self.updater.download(download_url, latest)
        elif release_url:
            QDesktopServices.openUrl(QUrl(release_url))

    def check_for_updates(self):
        if self.updater is None:
            self._set_update_status("Updater is not available")
            return
        self._pending_update = None
        self._set_update_button("Checking…", "openButton", enabled=False)
        self._set_update_status("Checking GitHub for updates…")
        self.updater.check()

    def on_update_checked(self, result):
        status = result.get("status")
        if status == "available":
            self._pending_update = result
            latest = result.get("latest_version", "")
            label = f"Install v{latest}" if result.get("download_url") else "Open release"
            self._set_update_button(label, "installButton", enabled=True)
            self._set_update_status(f"Update v{latest} is available")
        elif status == "up_to_date":
            self._pending_update = None
            self._set_update_button("Check", "openButton", enabled=True)
            self._set_update_status(f"You're up to date (v{APP_VERSION})")
        else:
            self._pending_update = None
            err = result.get("error") or "Unknown error"
            self._set_update_button("Retry", "openButton", enabled=True)
            self._set_update_status(err, tooltip=err)

    def on_update_progress(self, pct):
        if pct >= 0:
            self._set_update_status(f"Downloading update… {pct}%")
        else:
            self._set_update_status("Downloading update…")

    def on_update_ready(self, installer_path):
        self._set_update_button("Installing…", "openButton", enabled=False)
        self._set_update_status("Launching installer…")
        try:
            self.updater.launch_installer(installer_path)
        except Exception as exc:
            msg = f"Could not start installer: {exc}"
            self._set_update_button("Retry", "installButton", enabled=True)
            self._set_update_status(msg, tooltip=msg)
            return
        QTimer.singleShot(300, self.quit_app)

    def on_update_download_failed(self, error):
        self._set_update_button("Retry", "installButton", enabled=True)
        self._set_update_status(error, tooltip=error)

    def show_appearance(self):
        self.set_page(self.appearance_page)

    def build_stylesheet(self):
        accent = THEME["accent"]
        return (
            STYLE.replace("@RGB@", f"{accent.red()}, {accent.green()}, {accent.blue()}")
            .replace("@HEX@", accent.name())
            .replace("@DARK@", accent.darker(300).name())
        )

    def apply_theme(self):
        THEME["accent"] = QColor(THEMES[self.settings["accent"]])
        CAT_STYLE["coat"] = self.settings["cat_coat"]
        self.setStyleSheet(self.build_stylesheet())
        for name, swatch in self.swatches.items():
            swatch.selected = name == self.settings["accent"]
            swatch.update()
        for name, swatch in self.coat_swatches.items():
            swatch.selected = name == self.settings["cat_coat"]
            swatch.update()
        if self.tray is not None:
            self.update_tray_icon()
        # custom-painted widgets read the accent/coat in paintEvent
        for kind in (
            ToggleSwitch,
            CalendarGrid,
            MediaButton,
            EqualizerBars,
            ChargingCat,
            MoodCat,
            MusicCat,
            PetCat,
        ):
            for widget in self.findChildren(kind):
                widget.update()

    def set_accent(self, name):
        self.settings["accent"] = name
        self.apply_theme()
        self.save_settings()

    def set_cat_coat(self, name):
        if name not in CAT_COATS:
            return
        self.settings["cat_coat"] = name
        self.apply_theme()
        self.save_settings()

    def show_calendar(self):
        self.calendar_grid.go_today()
        self.update_calendar_title()
        self.set_page(self.calendar_page)

    def shift_calendar(self, delta):
        self.calendar_grid.shift_month(delta)
        self.update_calendar_title()

    def update_calendar_title(self):
        self.calendar_title.setText(self.calendar_grid.month_title())

    def load_settings(self):
        settings = dict(DEFAULT_SETTINGS)
        try:
            saved = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
            if isinstance(saved, dict):
                for key, default in DEFAULT_SETTINGS.items():
                    if isinstance(saved.get(key), type(default)):
                        settings[key] = saved[key]
        except (OSError, ValueError):
            pass
        settings["opacity"] = max(40, min(100, settings["opacity"]))
        if settings["shape"] not in ("pill", "notch"):
            settings["shape"] = DEFAULT_SETTINGS["shape"]
        if settings["accent"] not in THEMES:
            settings["accent"] = DEFAULT_SETTINGS["accent"]
        if settings["cat_coat"] not in CAT_COATS:
            settings["cat_coat"] = DEFAULT_SETTINGS["cat_coat"]
        return settings

    def save_settings(self):
        try:
            SETTINGS_FILE.write_text(json.dumps(self.settings, indent=2), encoding="utf-8")
        except OSError:
            pass

    def change_setting(self, key, value):
        self.settings[key] = value
        if key == "clock_24h":
            self.update_clock()
        elif key == "hover_expand":
            self.apply_hover_setting()
        self.save_settings()

    def on_opacity_changed(self, value):
        self.settings["opacity"] = value
        self.apply_opacity()
        self._settings_save_timer.start()  # debounced save while dragging

    def apply_opacity(self):
        value = self.settings["opacity"]
        self.opacity_value.setText(f"{value}%")
        self.apply_container_style()

    def apply_container_style(self):
        alpha = round(self.settings["opacity"] * 255 / 100)
        if self.settings["shape"] == "notch":
            # Flat top that meets the screen edge, rounded bottom corners.
            # (Qt ignores a radius larger than half the height.)
            radius = 14 if self.is_compact_notch() else 22
            shape_css = (
                "border-top: none; border-top-left-radius: 0px; "
                f"border-top-right-radius: 0px; border-bottom-left-radius: {radius}px; "
                f"border-bottom-right-radius: {radius}px;"
            )
        else:
            shape_css = "border-radius: 24px;"
        self.container.setStyleSheet(
            f"QFrame#glassIsland {{ background-color: rgba(8, 8, 8, {alpha}); {shape_css} }}"
        )

    def set_shape(self, shape):
        self.settings["shape"] = shape
        self.refresh_compact()  # also updates margins, corners and the idle title
        self.save_settings()
        # Move to the new top gap, keeping the current size
        if self.expanded:
            width = self.expanded_width
            height = self.page_heights[self.pages.currentWidget()]
        elif self.peeking:
            if self._peek_kind == "battery":
                width, height = self.battery_peek_width, self.battery_peek_height
            elif self._peek_kind == "mood":
                width, height = self.mood_peek_width, self.mood_peek_height
            else:
                width, height = self.peek_width, self.peek_height
        else:
            width, height = self.collapsed_target_width(), self.collapsed_height
        self.animate_to(width, height)

    def music_action(self, action):
        if self.music_controller is not None:
            self.music_controller.run_action(action)

    @staticmethod
    def _format_media_time(seconds):
        total = max(0, int(round(seconds)))
        hours, rem = divmod(total, 3600)
        mins, secs = divmod(rem, 60)
        if hours:
            return f"{hours}:{mins:02d}:{secs:02d}"
        return f"{mins}:{secs:02d}"

    def update_music_timeline(self, position, duration, can_seek):
        self._track_duration = max(0.0, float(duration))
        dur_int = max(0, int(round(self._track_duration)))
        if dur_int <= 0:
            self.elapsed_label.setText("--:--")
            self.duration_label.setText("--:--")
            self.seek_slider.setEnabled(False)
            self.seek_slider.setRange(0, 0)
            self.seek_slider.setValue(0)
            return

        pos_int = max(0, min(dur_int, int(round(position))))
        self.duration_label.setText(self._format_media_time(dur_int))
        self.seek_slider.setEnabled(bool(can_seek))
        if not self._seeking:
            self.seek_slider.setRange(0, dur_int)
            self.seek_slider.setValue(pos_int)
            self.elapsed_label.setText(self._format_media_time(pos_int))

    def on_seek_started(self):
        self._seeking = True

    def on_seek_moved(self, seconds):
        self.elapsed_label.setText(self._format_media_time(seconds))

    def on_seek_committed(self, seconds):
        self._seeking = False
        self.elapsed_label.setText(self._format_media_time(seconds))
        if self.music_controller is not None and hasattr(self.music_controller, "seek"):
            self.music_controller.seek(seconds)

    def update_music_info(self, title, artist, status):
        title = (title or "").strip()
        status = status or ""
        has_track = title.lower() not in NO_MEDIA_TITLES

        if has_track:
            self.song_label.setText(title)
            self.artist_label.setText(artist)
        else:
            # Media closed: reset the music page and the island header
            self.song_label.setText("No music playing")
            self.artist_label.setText("Open Spotify or another media app")
            self.update_music_timeline(0.0, 0.0, False)

        # Guess play state from the controller's status text
        state = status.lower()
        paused = "⏸" in status or any(
            w in state for w in ("pause", "stop", "ready", "closed", "no media")
        )
        self.current_title = title if has_track else ""
        self.set_playing(has_track and not paused)

    def set_playing(self, playing):
        changed = playing != self.playing
        self.playing = playing
        self.equalizer.set_active(playing)
        self.music_cat.set_playing(playing)
        self.play_button.set_kind("pause" if playing else "play")
        self.refresh_compact()
        if changed and not self.expanded and not self.peeking and self.settings["show_media"]:
            self.animate_to(self.collapsed_target_width(), self.collapsed_height)