import math

from PySide6.QtCore import QPointF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QRadialGradient
from PySide6.QtWidgets import QSizePolicy, QWidget

from src.gui.theme import color


POINT_COUNT = 700
SOURCE_RADIUS = 170.0   # dot sizes were tuned for this radius
FACE_SHARE = .34        # as big as the old face, so the layout stays
MIN_DOT_SCALE = .6      # keeps the dots visible on a small ball

# Moods must look different: (wave strength, wave speed, rotation speed, glow)
MOODS = {
    "idle": (0.012, 1.0, 0.18, 0.75),
    "listening": (0.070, 3.5, 0.28, 1.00),
    "thinking": (0.030, 2.0, 0.90, 0.90),
    "speaking": (0.095, 4.5, 0.30, 1.15),
}


# A spiral keeps the dots from bunching at the poles
def fibonacci_sphere(n):
    golden = math.pi * (3 - math.sqrt(5))
    points = []
    for i in range(n):
        y = 1 - 2 * (i + 0.5) / n
        r = math.sqrt(1 - y * y)
        points.append(
            (r * math.cos(golden * i), y, r * math.sin(golden * i))
        )
    return points


# Drawn in code, so it can follow the theme and mood
class Ball(QWidget):
    clicked = Signal()

    def __init__(self, color_key="ACCENT_VIVID"):
        super().__init__()
        self.mood = "idle"
        self.color = color_key
        self.points = fibonacci_sphere(POINT_COUNT)
        self.amp, self.wave_speed, self.spin, self.glow = MOODS["idle"]
        self.angle = self.phase = self.time = 0.0
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def set_mood(self, mood):
        self.mood = mood
        self.update()

    def set_persona_color(self, color):
        self.color = color
        self.update()

    def advance(self, dt=0.033):
        # A sudden jump between moods looks like a glitch
        k = 1 - math.exp(-5 * dt)
        now = (self.amp, self.wave_speed, self.spin, self.glow)
        self.amp, self.wave_speed, self.spin, self.glow = (
            a + (b - a) * k for a, b in zip(now, MOODS[self.mood])
        )
        self.time += dt
        self.phase += self.wave_speed * dt
        self.angle += self.spin * dt
        self.update()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()

    # Radius 1 fits any widget size: (x, y, depth)
    def ball_points(self):
        ph = self.phase
        voice = 0.75 + 0.25 * (
            math.sin(self.time * 7.3) * math.sin(self.time * 3.1)
        )
        ca, sa = math.cos(self.angle), math.sin(self.angle)
        ct, st = math.cos(0.4), math.sin(0.4)

        for x, y, z in self.points:
            wave = (
                math.sin(5 * x + 3 * y + ph * 2.1)
                + math.sin(6 * y - 4 * z - ph * 1.7)
                + math.sin(7 * z + 5 * x + ph * 2.9)
            ) / 3
            r = 1 + self.amp * voice * wave * 1.8
            x, z = x * ca + z * sa, z * ca - x * sa
            y, z = y * ct - z * st, y * st + z * ct
            yield x * r, y * r, z

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.translate(self.width() / 2, self.height() / 2)
        painter.setPen(Qt.PenStyle.NoPen)

        radius = min(self.width(), self.height()) * FACE_SHARE
        self.draw_glow(painter, radius)
        self.draw_ball(painter, radius)

    # Read on every frame, so a new theme or accent applies at once
    def draw_glow(self, painter, radius):
        outer = radius * 1.45
        base = QColor(color(self.color))
        gradient = QRadialGradient(QPointF(0, 0), outer)

        for pos, alpha in (
            (0.00, 110),
            (0.25, 90),
            (0.50, 60),
            (0.72, 32),
            (1.00, 0),
        ):
            stop = QColor(base)
            stop.setAlpha(min(255, int(alpha * self.glow)))
            gradient.setColorAt(pos, stop)

        painter.setBrush(gradient)
        painter.drawEllipse(QPointF(0, 0), outer, outer)

    # Dots must stand out on both light and dark themes
    def draw_ball(self, painter, radius):
        scale = max(radius / SOURCE_RADIUS, MIN_DOT_SCALE)
        accent = QColor(color(self.color))
        text = QColor(color("TEXT"))
        dot = QColor(
            (accent.red() + text.red()) // 2,
            (accent.green() + text.green()) // 2,
            (accent.blue() + text.blue()) // 2,
        )

        for x, y, z in sorted(self.ball_points(), key=lambda q: q[2]):
            depth = (z + 1) / 2
            alpha = int(25 + 225 * depth ** 2)
            size = (0.8 + 1.5 * depth) * scale
            center = QPointF(x * radius, y * radius)

            dot.setAlpha(alpha // 6)
            painter.setBrush(dot)
            painter.drawEllipse(center, size * 2, size * 2)

            dot.setAlpha(alpha)
            painter.setBrush(dot)
            painter.drawEllipse(center, size, size)
