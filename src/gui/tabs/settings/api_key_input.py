import logging

from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QHBoxLayout, QLineEdit, QWidget

from src.gui.widgets import create_button

logger = logging.getLogger(__name__)


# Hidden input: the key must not be read over a shoulder or in a screenshot
class ApiKeyInput(QWidget):
    def __init__(self, placeholder):
        super().__init__()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        self.entry = QLineEdit()
        self.entry.setPlaceholderText(placeholder)
        self.entry.setEchoMode(QLineEdit.EchoMode.Password)
        layout.addWidget(self.entry, 1)
        layout.addWidget(create_button("Вставить", self._paste, "primary"))

    def get(self):
        return self.entry.text()

    def set(self, value):
        self.entry.setText(value)

    def _paste(self):
        text = QGuiApplication.clipboard().text()
        if text:
            self.set(text.strip())
        else:
            logger.debug("Clipboard is empty or does not contain text")
