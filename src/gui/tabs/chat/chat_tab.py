from datetime import datetime

from PySide6.QtCore import Qt, Signal, Slot
from PySide6.QtWidgets import QStackedWidget, QVBoxLayout, QWidget

from src.gui.tabs.chat.assistant_worker import AssistantWorker
from src.gui.tabs.chat.chat_screen import ChatScreen
from src.gui.tabs.chat.welcome_screen import WelcomeScreen

SENDER_USER = "You"
SENDER_BOT = "Bot"
SENDER_SYSTEM = "System"


class ChatTab(QWidget):
    # The worker thread must not touch widgets, so it sends callbacks here
    _posted = Signal(object)

    def __init__(self, assistant=None):
        super().__init__()
        self.history = []
        self._posted.connect(self._run, Qt.ConnectionType.QueuedConnection)

        self.worker = None
        if assistant:
            self.worker = AssistantWorker(
                process=assistant.process_command,
                post_to_ui=self._posted.emit,
            )

        self.welcome_screen = WelcomeScreen(
            on_send=self.send_message,
            on_toggle_mic=self.toggle_mic,
            on_show_page=self.show_page,
        )
        self.chat_screen = ChatScreen(on_send=self.send_message)

        self.screens = QStackedWidget()
        self.screens.addWidget(self.welcome_screen)
        self.screens.addWidget(self.chat_screen)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.screens)

    @Slot(object)
    def _run(self, callback):
        callback()

    def add_message(self, sender, text):
        timestamp = datetime.now().strftime("%H:%M")
        self.history.append((sender, text, timestamp))
        self.screens.setCurrentWidget(self.chat_screen)
        self.chat_screen.add_message(sender, text, timestamp)

    def send_message(self, text):
        self.add_message(SENDER_USER, text)

        if not self.worker:
            self.add_message(SENDER_BOT, "Извините, произошла ошибка при обработке сообщения.")
            return

        self.worker.submit(
            text,
            on_result=lambda response: self.add_message(SENDER_BOT, response),
            on_error=lambda error: self.add_message(SENDER_BOT, f"Ошибка: {error}"),
        )

    def toggle_mic(self):
        self.add_message(SENDER_SYSTEM, "Функция микрофона пока в разработке.")

    def show_page(self, page_name):
        self.add_message(SENDER_SYSTEM, f"Переход на страницу: {page_name}")
