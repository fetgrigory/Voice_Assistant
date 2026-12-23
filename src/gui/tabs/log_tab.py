import logging
from collections import deque
from datetime import datetime

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtGui import QColor, QTextCharFormat, QTextCursor
from PySide6.QtWidgets import QHBoxLayout, QPlainTextEdit, QVBoxLayout, QWidget

from src.gui.theme import color
from src.gui.widgets import create_button, create_card, create_section_title

LOG_LINES_LIMIT = 500


class LogSignals(QObject):
    record = Signal(int, str, str)


# Records come from any thread; a signal hands them over to the GUI thread
class LogTabHandler(logging.Handler):
    def __init__(self, signals):
        super().__init__()
        self.signals = signals

    def emit(self, record):
        try:
            time_text = datetime.fromtimestamp(record.created).strftime("%H:%M:%S")
            self.signals.record.emit(record.levelno, time_text, record.getMessage())
        except Exception:
            self.handleError(record)


class LogTab(QWidget):
    def __init__(self):
        super().__init__()
        self.lines = deque(maxlen=LOG_LINES_LIMIT)
        self._create_widgets()

        self.signals = LogSignals()
        self.signals.record.connect(self.append, Qt.ConnectionType.QueuedConnection)
        self.log_handler = LogTabHandler(self.signals)
        root_logger = logging.getLogger()
        root_logger.addHandler(self.log_handler)
        root_logger.setLevel(logging.INFO)

    def _create_widgets(self):
        layout = QVBoxLayout(self)
        header = QHBoxLayout()
        header.addWidget(create_section_title("Журнал", "Что происходит внутри ассистента"), 1)
        header.addWidget(create_button("Очистить", self.clear))
        layout.addLayout(header)

        card = create_card()
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(8, 8, 8, 8)
        self.textbox = QPlainTextEdit()
        self.textbox.setObjectName("log")
        self.textbox.setReadOnly(True)
        self.textbox.setMaximumBlockCount(LOG_LINES_LIMIT)
        card_layout.addWidget(self.textbox)
        layout.addWidget(card, 1)

    def _insert(self, level, time_text, message):
        cursor = self.textbox.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        if not self.textbox.document().isEmpty():
            cursor.insertBlock()

        style = QTextCharFormat()
        style.setForeground(QColor(color("MUTED")))
        cursor.insertText(time_text + "  ", style)

        name = "ERROR" if level >= logging.ERROR else "WARN" if level >= logging.WARNING else "TEXT"
        style.setForeground(QColor(color(name)))
        cursor.insertText(message, style)

        bar = self.textbox.verticalScrollBar()
        bar.setValue(bar.maximum())

    def append(self, level, time_text, message):
        self.lines.append((level, time_text, message))
        self._insert(level, time_text, message)

    # Colors are stored in the text itself, so a new theme needs a redraw
    def refresh(self):
        self.textbox.clear()
        for line in self.lines:
            self._insert(*line)

    def clear(self):
        self.lines.clear()
        self.textbox.clear()

    def stop(self):
        logging.getLogger().removeHandler(self.log_handler)
