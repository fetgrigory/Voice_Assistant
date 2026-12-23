from PySide6.QtCore import QEvent, QSize
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLineEdit, QPushButton

from src.gui.icons import icon
from src.gui.theme import color


class InputBar(QFrame):
    def __init__(self, on_send):
        super().__init__()
        self.on_send = on_send
        self.setObjectName("inputBar")
        self.setFixedHeight(58)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(18, 0, 9, 0)

        self.entry = QLineEdit()
        self.entry.setObjectName("chatEntry")
        self.entry.setPlaceholderText("Спросите о чём угодно...")
        layout.addWidget(self.entry, 1)

        self.send_button = QPushButton()
        self.send_button.setObjectName("send")
        self.send_button.setFixedSize(40, 40)
        self.send_button.setIconSize(QSize(20, 20))
        layout.addWidget(self.send_button)

        self.entry.returnPressed.connect(self.submit)
        self.entry.textChanged.connect(self.update_send_button)
        self.send_button.clicked.connect(self.submit)
        self.update_send_button()

    def submit(self):
        text = self.entry.text().strip()
        if not text:
            return
        self.entry.clear()
        self.on_send(text)

    def update_send_button(self):
        has_text = bool(self.entry.text().strip())
        self.send_button.setIcon(icon("send", color("ACCENT_TEXT" if has_text else "MUTED"), 20))
        self.send_button.setProperty("active", has_text)
        # Qt does not reapply the stylesheet by itself after a property change
        self.send_button.style().unpolish(self.send_button)
        self.send_button.style().polish(self.send_button)

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.Type.StyleChange and hasattr(self, "send_button"):
            self.update_send_button()
