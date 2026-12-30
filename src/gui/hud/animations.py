import math
import random

from PySide6.QtCore import QObject, QTimer
from PySide6.QtGui import QColor


# QColor cannot blend; k (0..1) is the share of b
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
        hud.ball.advance()
        if hud.mood != "idle":
            self.set_property(hud.dot, "on", is_dot_on(self.phase))
        if hud.mood == "listening":
            hud.level.setText(level_bars())
        if hud.cap_waiting and hud.mood == "thinking":
            hud.bot.setText(loading_dots(self.phase))
