from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget

from src.gui.tabs.chat.input_bar import InputBar
from src.gui.widgets import create_button, create_label


class WelcomeScreen(QWidget):
    def __init__(self, on_send, on_toggle_mic, on_show_page):
        super().__init__()

        layout = QVBoxLayout(self)
        layout.setSpacing(24)
        layout.addStretch(3)
        layout.addWidget(
            create_label("Здравствуйте", "greeting"), alignment=Qt.AlignmentFlag.AlignHCenter
        )

        input_row = QHBoxLayout()
        input_row.addStretch(1)
        input_row.addWidget(InputBar(on_send), 3)
        input_row.addStretch(1)
        layout.addLayout(input_row)

        chips = QHBoxLayout()
        chips.setSpacing(10)
        chips.addStretch()
        self.mic_button = create_button("Включить микрофон", on_toggle_mic)
        chips.addWidget(self.mic_button)
        for text, command in (
            ("Что ты умеешь?", lambda: on_send("Что ты умеешь?")),
            ("Дела", lambda: on_show_page("planner")),
            ("Команды", lambda: on_show_page("commands")),
        ):
            chips.addWidget(create_button(text, command))
        chips.addStretch()
        layout.addLayout(chips)

        layout.addStretch(4)
