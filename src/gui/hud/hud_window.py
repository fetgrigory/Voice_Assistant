import threading

from PySide6.QtCore import QPoint, Qt, QTimer, Signal, Slot
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from src.gui.hud.animations import HudAnimator
from src.gui.hud.ball import Ball
from src.gui.tabs.chat.assistant_worker import AssistantWorker


PERSONAS = [
    ("исследователь", "ACCENT_VIVID"),
]


# Callbacks do not need the click flag
def make_button(text, callback=None, name=None):
    button = QPushButton(text)
    button.setCursor(Qt.CursorShape.PointingHandCursor)

    if name:
        button.setObjectName(name)

    if callback:
        button.clicked.connect(lambda _=False: callback())

    return button


def make_card(name):
    card = QFrame()
    card.setObjectName(name)
    return card


# Qt does not refresh styles by itself
def set_property(widget, name, value):
    if widget.property(name) == value:
        return

    widget.setProperty(name, value)
    widget.style().unpolish(widget)
    widget.style().polish(widget)


def shorten(text, limit):
    return text if len(text) <= limit else text[:limit].rstrip() + "…"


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


class Hud(QWidget):
    BALL_BIG, BALL_SMALL = 228, 150

    _posted = Signal(object)

    def __init__(self, on_open_chat, on_quit, assistant):
        super().__init__()

        self._on_open_chat = on_open_chat
        self._on_quit = on_quit
        self.assistant = assistant

        self._posted.connect(
            self._run,
            Qt.ConnectionType.QueuedConnection,
        )

        self._request_lock = threading.Lock()
        self._request_id = 0
        self._threads = {}

        self.worker = AssistantWorker(
            process=self._process,
            post_to_ui=self._posted.emit,
        )

        assistant.tts.listener = self._on_tts
        assistant.name_listener = lambda: self._posted.emit(
            self.refresh_name
        )
        assistant.voice_listener = self._on_voice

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
        self.full_question = ""
        self.full_answer = ""

        self.corner_buttons = []
        self.ball = Ball(PERSONAS[0][1])
        self.pill = make_card("pill")
        self.dot = QLabel("●")
        self.say = QLabel()
        self.stop_btn = make_button("■  Стоп", self.stop, "stop")
        self.cap = make_card("hudBubble")
        self.you = QLabel()
        self.bot = QLabel()
        self.ask = make_card("hudInput")
        self.entry = QLineEdit()
        self.send_btn = make_button("→", self.send, "hudSend")
        self.b_mic = make_button("🎙", self.toggle_mic)
        self.b_voice = make_button("🔊", self.toggle_voice)
        self.b_type = make_button("⌨", self.toggle_ask)
        self.b_team = make_button("☺ ⌄", self.toggle_team)
        self.team_menu = QMenu(self)
        self.bar_buttons = []

        self.create_widgets()
        self.animator = HudAnimator(self, set_property)

        self.hover_timer = QTimer(self)
        self.hover_timer.timeout.connect(self.hover_poll)
        self.hover_timer.start(150)

        self.cap_timer = QTimer(self)
        self.cap_timer.setSingleShot(True)
        self.cap_timer.timeout.connect(self.hide_cap)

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
        self.create_ball(root)
        self.create_status(root)
        self.create_middle(root)
        root.addStretch(1)
        self.create_toolbar(root)
        self.create_team_menu()

    def create_corners(self, root):
        row = QHBoxLayout()

        left = (("🐞", None), ("⟳", None), ("💡", None))
        right = (
            ("🗒", None),
            ("☕", None),
            ("—", self.to_tray),
            ("✕", self._on_quit),
        )

        for group in (left, right):
            for symbol, callback in group:
                button = make_button(symbol, callback, "corner")

                policy = button.sizePolicy()
                policy.setRetainSizeWhenHidden(True)
                button.setSizePolicy(policy)
                button.hide()

                row.addWidget(button)
                self.corner_buttons.append(button)

            if group is left:
                row.addStretch()

        root.addLayout(row)

    def create_ball(self, root):
        self.ball.setFixedSize(self.BALL_BIG, self.BALL_BIG)
        self.ball.setAttribute(
            Qt.WidgetAttribute.WA_TransparentForMouseEvents
        )
        root.addWidget(
            self.ball,
            alignment=Qt.AlignmentFlag.AlignHCenter,
        )

    def create_status(self, root):
        layout = QHBoxLayout(self.pill)
        layout.setContentsMargins(13, 3, 8, 3)
        layout.setSpacing(6)

        self.dot.setObjectName("dot")
        self.say.setObjectName("status")

        for widget in (self.dot, self.say, self.stop_btn):
            layout.addWidget(widget)

        root.addWidget(
            self.pill,
            alignment=Qt.AlignmentFlag.AlignHCenter,
        )

    def create_middle(self, root):
        middle = QWidget()
        layout = QVBoxLayout(middle)
        layout.setContentsMargins(4, 3, 4, 2)
        layout.setSpacing(7)

        cap_layout = QVBoxLayout(self.cap)
        cap_layout.setContentsMargins(13, 9, 13, 7)

        self.you.setWordWrap(True)
        self.you.setObjectName("question")
        self.bot.setWordWrap(True)
        self.bot.setObjectName("answer")

        more = make_button("Открыть целиком ›", self.open_reader, "more")

        cap_layout.addWidget(self.you)
        cap_layout.addWidget(self.bot)
        cap_layout.addWidget(
            more,
            alignment=Qt.AlignmentFlag.AlignRight,
        )
        layout.addWidget(self.cap)

        ask_layout = QVBoxLayout(self.ask)
        ask_layout.setContentsMargins(9, 7, 9, 5)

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
        row.addWidget(self.send_btn)

        ask_layout.addLayout(row)
        layout.addWidget(self.ask)

        root.addWidget(middle)

    def create_toolbar(self, root):
        bar = make_card("toolbar")
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(7, 3, 7, 3)
        layout.setSpacing(1)

        b_calendar = make_button("📅")
        b_notes = make_button("🗒")
        b_chat = make_button("💬", self._on_open_chat)

        self.bar_buttons += [
            self.b_mic,
            self.b_voice,
            self.b_type,
            self.b_team,
            b_calendar,
            b_notes,
            b_chat,
        ]

        for button in self.bar_buttons:
            layout.addWidget(button)

        root.addWidget(
            bar,
            alignment=Qt.AlignmentFlag.AlignHCenter,
        )

    def create_team_menu(self):
        self.team_menu.clear()
        name = self.assistant.settings_manager.assistant_name

        for persona in PERSONAS:
            action = self.team_menu.addAction(
                f"☺  {name}      {persona[0]}"
            )
            action.triggered.connect(
                lambda _=False, p=persona: self.set_persona(p)
            )

    def refresh_name(self):
        self.create_team_menu()
        self.set_state(self.mood)

    def set_state(self, state):
        self.mood = state
        live = state != "idle"

        labels = {
            "idle": self.assistant.settings_manager.assistant_name,
            "listening": "Слушаю…",
            "thinking": "Думаю…",
            "speaking": "Говорю…",
        }

        self.say.setText(labels[state])
        set_property(self.say, "live", live)
        set_property(self.pill, "live", live)

        self.stop_btn.setVisible(state in ("thinking", "speaking"))

        if not live:
            set_property(self.dot, "on", False)

        self.ball.set_mood(state)

    # Runs in the voice thread: no widgets here
    def _on_voice(self, event, data):
        thread_id = threading.get_ident()

        if event == "question":
            with self._request_lock:
                self._request_id += 1
                request_id = self._request_id
                self._threads[thread_id] = request_id

            self._posted.emit(
                lambda: self.on_voice_question(request_id, data)
            )

        elif event == "answer":
            with self._request_lock:
                request_id = self._threads.pop(thread_id, None)

            self.assistant.tts.unmute_thread(thread_id)
            self._posted.emit(lambda: self.on_reply(request_id, data))

        else:
            self._posted.emit(lambda: self.on_voice_state(event))

    def on_voice_question(self, request_id, question):
        with self._request_lock:
            if request_id != self._request_id:
                return

        self.show_cap(question)
        self.set_state("thinking")

    def on_voice_state(self, event):
        if event == "activated":
            self.hide_cap()
            self.set_state("listening")

        elif event == "idle":
            if self.mood == "listening":
                self.set_state("idle")

        else:
            if self.mood != "listening":
                self.set_state("listening")

    def stop(self):
        self.cancel_request()
        self.set_state("idle")
        self.hide_cap()

    # Old results must not show up
    def cancel_request(self):
        self.assistant.cancel_listen()

        with self._request_lock:
            self._request_id += 1
            thread_ids = list(self._threads)

        for thread_id in thread_ids:
            self.assistant.tts.mute_thread(thread_id)

        if self.mood == "speaking":
            self.assistant.tts.stop()

    def toggle_mic(self):
        self.muted = not self.muted
        self.assistant.speech_recognizer.set_muted(self.muted)
        self.refresh_toolbar()

        if self.muted and self.mood == "listening":
            self.cancel_request()
            self.set_state("idle")

    def toggle_voice(self):
        self.voice_on = not self.voice_on
        self.assistant.tts.enabled = self.voice_on

        if not self.voice_on:
            self.assistant.tts.stop()

        self.b_voice.setText("🔊" if self.voice_on else "🔇")
        self.refresh_toolbar()

    def refresh_toolbar(self):
        set_property(self.b_mic, "off", self.muted)
        set_property(self.b_voice, "off", not self.voice_on)

    def set_persona(self, persona):
        self.persona = persona
        self.ball.set_persona_color(persona[1])
        self.set_state(self.mood)

    def toggle_team(self):
        height = self.team_menu.sizeHint().height()
        self.team_menu.exec(
            self.b_team.mapToGlobal(QPoint(0, -height))
        )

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

        if question:
            self.entry.clear()
            self.submit(question)

    def submit(self, question):
        self.cancel_request()

        with self._request_lock:
            request_id = self._request_id

        self.ask_open = False
        self.set_state("thinking")
        self.show_cap(question)

        self.worker.submit(
            (request_id, question),
            on_result=lambda response: self.on_reply(
                request_id,
                response,
            ),
            on_error=lambda error: self.on_reply(
                request_id,
                f"Ошибка: {error}",
            ),
        )

    # Late workers must stay silent
    def _process(self, request):
        request_id, question = request
        thread_id = threading.get_ident()

        with self._request_lock:
            self._threads[thread_id] = request_id
            is_stale = request_id != self._request_id

        if is_stale:
            self.assistant.tts.mute_thread(thread_id)

        try:
            return self.assistant.process_command(question)
        finally:
            with self._request_lock:
                self._threads.pop(thread_id, None)

            self.assistant.tts.unmute_thread(thread_id)

    # Other speech must not change the HUD
    def _on_tts(self, speaking, text):
        with self._request_lock:
            request_id = self._threads.get(threading.get_ident())

        if request_id is not None:
            self._posted.emit(
                lambda: self.on_speech(request_id, speaking, text)
            )

    @Slot(object)
    # Widgets are safe only in the UI thread
    def _run(self, callback):
        callback()

    def on_speech(self, request_id, speaking, text):
        with self._request_lock:
            is_current = request_id == self._request_id

        if not is_current:
            return

        if speaking:
            self.show_answer(text)

        self.set_state("speaking" if speaking else "thinking")

    # Keep the real answer on screen
    def on_reply(self, request_id, response):
        with self._request_lock:
            is_current = request_id == self._request_id

        if not is_current:
            return

        spoken_results = (
            None,
            "Команда выполнена",
            "Напоминание обработано",
            "Напоминание отменено",
        )

        if not (response in spoken_results and self.full_answer):
            self.show_answer(
                response or "Не удалось выполнить команду."
            )

        self.set_state("idle")
        self.start_cap_timer()

    def show_cap(self, question):
        self.cap_timer.stop()
        self.full_question = f"Вы: {question}"
        self.full_answer = ""

        self.you.setText(shorten(self.full_question, 60))
        self.bot.clear()

        self.cap_waiting = True
        self.cap_visible = True
        self.update_layout()

    def show_answer(self, text):
        self.cap_waiting = False
        self.full_answer = text
        self.bot.setText(shorten(text, 140))

    # Long answers need more reading time
    def start_cap_timer(self):
        self.cap_timer.start(max(6000, len(self.full_answer) * 60))

    def hide_cap(self):
        self.cap_visible = False
        self.update_layout()

    def update_layout(self):
        self.cap.setVisible(self.cap_visible)
        self.ask.setVisible(self.ask_open)

        busy = self.cap_visible or self.ask_open
        size = self.BALL_SMALL if busy else self.BALL_BIG

        self.ball.setFixedSize(size, size)

    # Do not hide while the user is reading
    def open_reader(self):
        self.cap_timer.stop()
        Reader(self, self.full_question, self.full_answer).exec()

        if self.mood == "idle" and self.cap_visible:
            self.start_cap_timer()

    def to_tray(self):
        self.hide()
        QTimer.singleShot(2500, self.show)

    def hover_poll(self):
        inside = self.rect().contains(
            self.mapFromGlobal(self.cursor().pos())
        )

        if inside == self.corners_shown:
            return

        self.corners_shown = inside

        for button in self.corner_buttons:
            button.setVisible(inside)

    # Closing must shut down the whole app
    def closeEvent(self, event):
        event.ignore()
        self._on_quit()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_pos = (
                event.globalPosition().toPoint()
                - self.frameGeometry().topLeft()
            )

    def mouseMoveEvent(self, event):
        if (
            self.drag_pos is not None
            and event.buttons() & Qt.MouseButton.LeftButton
        ):
            self.move(
                event.globalPosition().toPoint() - self.drag_pos
            )

    def mouseReleaseEvent(self, event):
        self.drag_pos = None
        super().mouseReleaseEvent(event)