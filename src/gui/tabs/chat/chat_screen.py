from PySide6.QtCore import QRect, Qt
from PySide6.QtWidgets import QFrame, QLabel, QScrollArea, QVBoxLayout, QWidget

from src.gui.tabs.chat.input_bar import InputBar

MAX_TEXT_WIDTH = 600


def is_user(sender):
    return sender.lower() in {"you", "вы"}


def create_message_bubble(sender, text, timestamp):
    text = str(text)
    user = is_user(sender)
    side = Qt.AlignmentFlag.AlignRight if user else Qt.AlignmentFlag.AlignLeft

    message = QWidget()
    layout = QVBoxLayout(message)
    layout.setContentsMargins(10, 0, 10, 0)
    layout.setSpacing(3)

    bubble = QFrame()
    bubble.setObjectName("userBubble" if user else "botBubble")
    bubble_layout = QVBoxLayout(bubble)
    bubble_layout.setContentsMargins(16, 11, 16, 11)

    label = QLabel()
    label.setObjectName("userText" if user else "botText")
    label.setTextFormat(Qt.TextFormat.PlainText)
    label.setText(text)
    label.setWordWrap(True)
    label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)

    # A wrapped QLabel collapses into a narrow column unless its width is set
    label.ensurePolished()
    needed = label.fontMetrics().boundingRect(
        QRect(0, 0, MAX_TEXT_WIDTH, 100000), Qt.TextFlag.TextWordWrap, text
    ).width() + 4
    label.setFixedWidth(min(needed, MAX_TEXT_WIDTH))
    bubble_layout.addWidget(label)

    author = QLabel(f"{'Вы' if user else 'Ассистент'} · {timestamp}")
    author.setObjectName("author")

    layout.addWidget(bubble, alignment=side)
    layout.addWidget(author, alignment=side)
    return message


class ChatScreen(QWidget):
    def __init__(self, on_send):
        super().__init__()

        content = QWidget()
        content.setObjectName("pageContent")
        self.messages = QVBoxLayout(content)
        self.messages.setSpacing(12)
        self.messages.addStretch()

        scroll = QScrollArea()
        scroll.setObjectName("page")
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidgetResizable(True)
        scroll.setWidget(content)

        # The new height is unknown until Qt recalculates the layout
        bar = scroll.verticalScrollBar()
        bar.rangeChanged.connect(lambda _low, high: bar.setValue(high))

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(10)
        layout.addWidget(scroll, 1)
        layout.addWidget(InputBar(on_send))

    # The stretch stays last, otherwise messages would spread over the height
    def add_message(self, sender, text, timestamp):
        self.messages.insertWidget(
            self.messages.count() - 1, create_message_bubble(sender, text, timestamp)
        )
