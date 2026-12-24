from PySide6.QtWidgets import QVBoxLayout, QWidget

from src.gui.tabs.settings.ai_settings import AISettings
from src.gui.widgets import create_card, create_section_title


class AITab(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.addWidget(create_section_title(
            "Облачная модель", "Управление моделью ИИ и её ключом доступа"
        ))

        card = create_card()
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(20, 12, 20, 12)
        card_layout.addWidget(AISettings())

        layout.addWidget(card)
        layout.addStretch()
