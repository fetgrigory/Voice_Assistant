from PySide6.QtWidgets import QFrame, QScrollArea, QVBoxLayout, QWidget

from src.gui.tabs.settings.ai_settings import AISettings
from src.gui.tabs.settings.appearance_settings import AppearanceSettings
from src.gui.widgets import create_card, create_section_title


class SettingsTab(QWidget):
    def __init__(self, assistant=None, on_appearance_change=None):
        super().__init__()
        self.assistant = assistant

        content = QWidget()
        content.setObjectName("pageContent")
        self.page_layout = QVBoxLayout(content)
        self.page_layout.setContentsMargins(20, 10, 20, 14)

        self._add_section("Настройки облачной модели",
                          "Управление моделью ИИ и её ключом доступа", AISettings())
        self._add_section("Оформление", "Тема и цвета приложения меняются сразу",
                          AppearanceSettings(on_appearance_change))
        self.page_layout.addStretch()

        scroll = QScrollArea()
        scroll.setObjectName("page")
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidgetResizable(True)
        scroll.setWidget(content)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(scroll)

    def _add_section(self, title, subtitle, widget):
        self.page_layout.addWidget(create_section_title(title, subtitle))
        card = create_card()
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(20, 12, 20, 12)
        card_layout.addWidget(widget)
        self.page_layout.addWidget(card)
