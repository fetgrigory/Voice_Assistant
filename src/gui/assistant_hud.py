import math
import random

from PySide6.QtCore import QPoint, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QPushButton,
    QSizePolicy,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from src.gui.theme import color

# Name, role and the theme color of the face
PERSONAS = [
    ("Астра", "исследователь", "ACCENT_VIVID"),
]


# k=0 gives the first color, k=1 gives the second one
def mix(a, b, k):
    ca, cb = QColor(a), QColor(b)
    return QColor(
        round(ca.red() + (cb.red() - ca.red()) * k),
        round(ca.green() + (cb.green() - ca.green()) * k),
        round(ca.blue() + (cb.blue() - ca.blue()) * k),
    )


def make_button(text, callback=None, name=None):
    button = QPushButton(text)
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    if name:
        button.setObjectName(name)
    if callback:
        # The "checked" flag of the signal is not passed on
        button.clicked.connect(lambda _=False: callback())
    return button


def make_card(name):
    card = QFrame()
    card.setObjectName(name)
    return card


# Qt applies property selectors only after the style is polished again
def set_property(widget, name, value):
    if widget.property(name) == value:
        return
    widget.setProperty(name, value)
    widget.style().unpolish(widget)
    widget.style().polish(widget)


# The animated face of the assistant
class Avatar(QWidget):
    clicked = Signal()

    def __init__(self):
        super().__init__()
        self.mood = "idle"
        self.color = PERSONAS[0][2]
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


class Reader(QDialog):
    def __init__(self, parent, question, answer):
        super().__init__(parent)
        self.setWindowTitle("Ответ целиком")
        self.resize(420, 330)

        layout = QVBoxLayout(self)
        title = QLabel("Ответ целиком")
        title.setObjectName("readerTitle")
        layout.addWidget(title)

        text = QTextEdit()
        text.setReadOnly(True)
        text.setObjectName("readerText")
        text.setPlainText(f"{question}\n\n{answer}")
        layout.addWidget(text)


# The small floating window shown on startup
class Hud(QWidget):
    AVATAR_BIG, AVATAR_SMALL = 228, 150

    def __init__(self, on_open_chat, on_quit):
        super().__init__()
        self._on_open_chat = on_open_chat
        self._on_quit = on_quit

        self.setObjectName("hud")
        self.setWindowTitle("Voice Assistant")
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(300, 420)

        self.persona = PERSONAS[0]
        self.mood = "idle"
        self.muted = False
        self.voice_on = True
        self.ask_open = False
        self.cap_visible = False
        self.cap_waiting = False
        self.corners_shown = False
        self.drag_pos = None
        self.phase = 0.0

        self.create_widgets()
        self.create_timers()
        self.set_state("idle")
        self.update_layout()

    def create_widgets(self):
        card = make_card("hudCard")
        card.setParent(self)
        card.setGeometry(0, 0, 300, 420)

        root = QVBoxLayout(card)
        root.setContentsMargins(10, 8, 10, 10)
        root.setSpacing(5)

        self.create_corners(root)
        root.addStretch(1)
        self.create_avatar(root)
        self.create_status(root)
        self.create_middle(root)
        root.addStretch(1)
        self.create_toolbar(root)
        self.create_team_menu()

    def create_corners(self, root):
        row = QHBoxLayout()
        self.corner_buttons = []
        left = (("🐞", None), ("⟳", None), ("💡", None))
        right = (("🗒", None), ("☕", None), ("—", self.to_tray), ("✕", self._on_quit))

        for group in (left, right):
            for symbol, callback in group:
                button = make_button(symbol, callback, "corner")
                # A hidden button keeps its place, so nothing jumps on hover
                policy = button.sizePolicy()
                policy.setRetainSizeWhenHidden(True)
                button.setSizePolicy(policy)
                button.hide()
                row.addWidget(button)
                self.corner_buttons.append(button)
            if group is left:
                row.addStretch()

        root.addLayout(row)

    def create_avatar(self, root):
        self.avatar = Avatar()
        self.avatar.setFixedSize(self.AVATAR_BIG, self.AVATAR_BIG)
        self.avatar.clicked.connect(self.avatar_clicked)
        root.addWidget(self.avatar, alignment=Qt.AlignmentFlag.AlignHCenter)

    def create_status(self, root):
        self.pill = make_card("pill")
        layout = QHBoxLayout(self.pill)
        layout.setContentsMargins(13, 3, 8, 3)
        layout.setSpacing(6)

        self.dot = QLabel("●")
        self.dot.setObjectName("dot")
        self.level = QLabel()
        self.level.setFixedWidth(24)
        self.say = QLabel()
        self.say.setObjectName("status")
        self.stop_btn = make_button("■  Стоп", self.stop, "stop")

        for widget in (self.dot, self.level, self.say, self.stop_btn):
            layout.addWidget(widget)
        root.addWidget(self.pill, alignment=Qt.AlignmentFlag.AlignHCenter)

    def create_middle(self, root):
        middle = QWidget()
        layout = QVBoxLayout(middle)
        layout.setContentsMargins(4, 3, 4, 2)
        layout.setSpacing(7)

        # The card with the last question and answer
        self.cap = make_card("hudBubble")
        cap_layout = QVBoxLayout(self.cap)
        cap_layout.setContentsMargins(13, 9, 13, 7)
        self.you = QLabel()
        self.you.setWordWrap(True)
        self.you.setObjectName("question")
        self.bot = QLabel()
        self.bot.setWordWrap(True)
        self.bot.setObjectName("answer")
        more = make_button("Открыть целиком ›", self.open_reader, "more")
        cap_layout.addWidget(self.you)
        cap_layout.addWidget(self.bot)
        cap_layout.addWidget(more, alignment=Qt.AlignmentFlag.AlignRight)
        layout.addWidget(self.cap)

        # The text input
        self.ask = make_card("hudInput")
        ask_layout = QVBoxLayout(self.ask)
        ask_layout.setContentsMargins(9, 7, 9, 5)
        self.entry = QLineEdit()
        self.entry.setPlaceholderText("Спросите что-нибудь…")
        self.entry.setObjectName("hudEntry")
        self.entry.returnPressed.connect(self.send)
        self.entry.textChanged.connect(self.ask_changed)
        ask_layout.addWidget(self.entry)

        row = QHBoxLayout()
        row.addWidget(make_button("📎"))
        hint = QLabel("Enter — отправить")
        hint.setObjectName("hint")
        row.addWidget(hint, 1)
        self.send_btn = make_button("→", self.send, "hudSend")
        row.addWidget(self.send_btn)
        ask_layout.addLayout(row)
        layout.addWidget(self.ask)

        root.addWidget(middle)

    def create_toolbar(self, root):
        bar = make_card("toolbar")
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(7, 3, 7, 3)
        layout.setSpacing(1)

        self.b_mic = make_button("🎙", self.toggle_mic)
        self.b_voice = make_button("🔊", self.toggle_voice)
        self.b_type = make_button("⌨", self.toggle_ask)
        self.b_team = make_button("☺ ⌄", self.toggle_team)
        b_calendar = make_button("📅")
        b_notes = make_button("🗒")
        b_chat = make_button("💬", self._on_open_chat)

        self.bar_buttons = [self.b_mic, self.b_voice, self.b_type, self.b_team,
                            b_calendar, b_notes, b_chat]
        for button in self.bar_buttons:
            layout.addWidget(button)
        root.addWidget(bar, alignment=Qt.AlignmentFlag.AlignHCenter)

    def create_team_menu(self):
        self.team_menu = QMenu(self)
        for persona in PERSONAS:
            action = self.team_menu.addAction(f"☺  {persona[0]}      {persona[1]}")
            action.triggered.connect(lambda _=False, p=persona: self.set_persona(p))

    def create_timers(self):
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(33)

        self.hover_timer = QTimer(self)
        self.hover_timer.timeout.connect(self.hover_poll)
        self.hover_timer.start(150)

        # One timer for the demo reply, so "Stop" can cancel it
        self.reply_timer = QTimer(self)
        self.reply_timer.setSingleShot(True)
        self.reply_timer.timeout.connect(self.next_reply_step)

        self.cap_timer = QTimer(self)
        self.cap_timer.setSingleShot(True)
        self.cap_timer.timeout.connect(self.hide_cap)

    def set_state(self, state):
        self.mood = state
        live = state != "idle"
        labels = {
            "idle": self.persona[0],
            "listening": "Слушаю…",
            "thinking": "Думаю…",
            "speaking": "Говорю…",
        }
        self.say.setText(labels[state])
        set_property(self.say, "live", live)
        set_property(self.pill, "live", live)
        self.level.setVisible(state == "listening")
        self.stop_btn.setVisible(state in ("thinking", "speaking"))
        if not live:
            set_property(self.dot, "on", False)
        self.avatar.set_mood(state)

    def avatar_clicked(self):
        if self.mood == "idle" and not self.muted:
            self.set_state("listening")
        elif self.mood == "listening":
            self.set_state("idle")

    def stop(self):
        self.reply_timer.stop()
        self.set_state("idle")
        self.hide_cap()

    def toggle_mic(self):
        self.muted = not self.muted
        self.refresh_toolbar()
        if self.muted and self.mood == "listening":
            self.set_state("idle")

    def toggle_voice(self):
        self.voice_on = not self.voice_on
        self.b_voice.setText("🔊" if self.voice_on else "🔇")
        self.refresh_toolbar()

    # Switched off buttons stay red
    def refresh_toolbar(self):
        set_property(self.b_mic, "off", self.muted)
        set_property(self.b_voice, "off", not self.voice_on)

    def set_persona(self, persona):
        self.persona = persona
        self.avatar.set_persona_color(persona[2])
        self.set_state(self.mood)

    def toggle_team(self):
        height = self.team_menu.sizeHint().height()
        self.team_menu.exec(self.b_team.mapToGlobal(QPoint(0, -height)))

    def toggle_ask(self):
        self.ask_open = not self.ask_open
        self.update_layout()
        if self.ask_open:
            self.entry.setFocus()

    def ask_changed(self):
        has_text = bool(self.entry.text().strip())
        set_property(self.send_btn, "active", has_text)

    def send(self):
        question = self.entry.text().strip()
        if not question:
            return
        self.entry.clear()
        self.ask_open = False
        self.set_state("thinking")
        self.show_cap(question)
        self.reply_timer.start(1800)

    # A demo reply: the real assistant is not connected yet
    def next_reply_step(self):
        if self.mood == "thinking":
            self.set_state("speaking")
            self.cap_waiting = False
            self.bot.setText("Это демонстрационный ответ.")
            self.reply_timer.start(4000)
        elif self.mood == "speaking":
            self.set_state("idle")
            self.cap_timer.start(6000)

    def show_cap(self, question):
        self.cap_timer.stop()
        self.you.setText(f"Вы: {question}")
        self.bot.clear()
        self.cap_waiting = True
        self.cap_visible = True
        self.update_layout()

    def hide_cap(self):
        self.cap_visible = False
        self.update_layout()

    def update_layout(self):
        self.cap.setVisible(self.cap_visible)
        self.ask.setVisible(self.ask_open)
        busy = self.cap_visible or self.ask_open
        size = self.AVATAR_SMALL if busy else self.AVATAR_BIG
        self.avatar.setFixedSize(size, size)

    def open_reader(self):
        Reader(self, self.you.text(), self.bot.text()).exec()

    def to_tray(self):
        self.hide()
        QTimer.singleShot(2500, self.show)

    def tick(self):
        self.phase += .033
        self.avatar.advance()
        if self.mood != "idle":
            on = math.sin(self.phase * 3.5) > -.3
            set_property(self.dot, "on", on)
        if self.mood == "listening":
            self.level.setText(random.choice(("▂▅▇▅▂", "▃▆▅▆▃")))
        if self.cap_waiting and self.mood == "thinking":
            active = int(self.phase * 3) % 3
            self.bot.setText("  ".join("●" if i == active else "○" for i in range(3)))

    def hover_poll(self):
        inside = self.rect().contains(self.mapFromGlobal(self.cursor().pos()))
        if inside == self.corners_shown:
            return
        self.corners_shown = inside
        for button in self.corner_buttons:
            button.setVisible(inside)

    # The assistant has to shut down first, so the window does not close by itself
    def closeEvent(self, event):
        event.ignore()
        self._on_quit()

    # The window has no frame, so it is dragged with the mouse
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, event):
        if self.drag_pos is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self.drag_pos)

    def mouseReleaseEvent(self, event):
        self.drag_pos = None
