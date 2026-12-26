import math
import random

from PySide6.QtCore import QObject, QPoint, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QSizePolicy, QWidget

from src.gui.theme import color


# Blends two colors: k is the share of the second one, from 0 to 1
def mix(a, b, k):
    ca, cb = QColor(a), QColor(b)
    return QColor(
        round(ca.red() + (cb.red() - ca.red()) * k),
        round(ca.green() + (cb.green() - ca.green()) * k),
        round(ca.blue() + (cb.blue() - ca.blue()) * k),
    )


# The status dot is on for most of every blink period
def is_dot_on(phase):
    return math.sin(phase * 3.5) > -.3


# A random frame of the microphone level
def level_bars():
    return random.choice(("▂▅▇▅▂", "▃▆▅▆▃"))


# Three dots, the filled one runs while the answer is not ready
def loading_dots(phase):
    active = int(phase * 3) % 3
    return "  ".join("●" if i == active else "○" for i in range(3))


# The animated face of the assistant
class Avatar(QWidget):
    clicked = Signal()

    def __init__(self, color_key="ACCENT_VIVID"):
        super().__init__()
        self.mood = "idle"
        self.color = color_key
        self.phase = 0.0
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def set_mood(self, mood):
        self.mood = mood
        self.update()

    def set_persona_color(self, color):
        self.color = color
        self.update()

    def advance(self):
        self.phase += 0.033
        self.update()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()

    def paintEvent(self, event):
        painter = QPainter(self)
        back, face, text = color("BG"), color(self.color), color("TEXT")
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        size = min(self.width(), self.height())
        cx, cy = self.width() / 2, self.height() / 2
        center = QPoint(int(cx), int(cy))
        amp = {"idle": .015, "listening": .04, "thinking": .02, "speaking": .05}[self.mood]
        radius = size * .34 * (1 + amp * math.sin(self.phase * 2.2))

        # Glow
        painter.setPen(Qt.PenStyle.NoPen)
        for i in range(9, 0, -1):
            glow = int(radius + i * size * .014)
            painter.setBrush(mix(back, face, .03 * (10 - i)))
            painter.drawEllipse(center, glow, glow)

        # Body and highlight
        painter.setPen(QPen(mix(back, face, .75), 2))
        painter.setBrush(mix(back, face, .20))
        painter.drawEllipse(center, int(radius), int(radius))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(mix(back, face, .32))
        width = radius * .55
        painter.drawEllipse(QRectF(cx - radius * .55, cy - radius * .62, width, width * .6))

        # Eyes
        blink = .15 if self.phase % 4.0 < .12 else 1.0
        painter.setBrush(QColor(text))
        for dx in (-.32, .32):
            ex, ey = cx + radius * dx, cy - radius * .12
            painter.drawEllipse(QRectF(ex - radius * .09, ey - radius * .17 * blink,
                                       radius * .18, radius * .34 * blink))

        # Mouth
        if self.mood == "speaking":
            height = radius * .12 * (.3 + abs(math.sin(self.phase * 9)))
            painter.drawEllipse(QRectF(cx - radius * .16, cy + radius * .3 - height,
                                       radius * .32, height * 2))
        else:
            painter.setPen(QPen(QColor(text), 2))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawArc(QRectF(cx - radius * .22, cy + radius * .12,
                                   radius * .44, radius * .34), 210 * 16, 120 * 16)

        # Ring around the face
        painter.setBrush(Qt.BrushStyle.NoBrush)
        if self.mood == "listening":
            progress = (self.phase * 1.2) % 1
            ring = int(radius * (1.1 + .3 * progress))
            painter.setPen(QPen(mix(face, back, progress), 2))
            painter.drawEllipse(center, ring, ring)
        elif self.mood == "thinking":
            ring = radius * 1.18
            painter.setPen(QPen(QColor(face), 3))
            painter.drawArc(QRectF(cx - ring, cy - ring, 2 * ring, 2 * ring),
                            int(-self.phase * 220 * 16), 80 * 16)


# Drives all the animation of the HUD window
class HudAnimator(QObject):
    def __init__(self, hud, set_property):
        super().__init__(hud)
        self.hud = hud
        self.set_property = set_property
        self.phase = 0.0

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(33)

    def tick(self):
        hud = self.hud
        self.phase += .033
        hud.avatar.advance()
        if hud.mood != "idle":
            self.set_property(hud.dot, "on", is_dot_on(self.phase))
        if hud.mood == "listening":
            hud.level.setText(level_bars())
        if hud.cap_waiting and hud.mood == "thinking":
            hud.bot.setText(loading_dots(self.phase))
