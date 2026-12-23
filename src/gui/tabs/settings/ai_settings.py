import logging

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox, QMessageBox, QVBoxLayout, QWidget

from src.db.crud import get_api_key, save_api_key
from src.gui.tabs.settings.api_key_input import ApiKeyInput
from src.gui.widgets import create_button, create_label

logger = logging.getLogger(__name__)

PROVIDER = "z.ai"
MODELS = ("glm-4.5-flash",)


class AISettings(QWidget):
    def __init__(self):
        super().__init__()
        self._create_widgets()
        self._load_api_key()

    def _create_widgets(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        layout.addWidget(create_label("Настройки облачной модели", "heading"))
        layout.addWidget(create_label("Облачная модель:", "rowTitle"))

        self.model_combobox = QComboBox()
        self.model_combobox.addItems(MODELS)
        layout.addWidget(self.model_combobox)

        layout.addWidget(create_label("API-ключ:", "rowTitle"))
        self.api_key_input = ApiKeyInput(placeholder=f"Введите ваш API-ключ {PROVIDER}")
        layout.addWidget(self.api_key_input)

        layout.addSpacing(12)
        save_button = create_button("Сохранить изменения", self._save, "primary")
        layout.addWidget(save_button, alignment=Qt.AlignmentFlag.AlignLeft)

    def _load_api_key(self):
        api_key = get_api_key(PROVIDER)
        if api_key:
            self.api_key_input.set(api_key)

    def _save(self):
        if not save_api_key(PROVIDER, self.api_key_input.get()):
            logger.error("Ошибка при сохранении API-ключа для %s.", PROVIDER)
            QMessageBox.critical(self, "Ошибка", "Не удалось сохранить API-ключ.")
            return

        logger.info("API-ключ для %s сохранен.", PROVIDER)
        logger.info("Сохранение настроек: Модель - %s", self.model_combobox.currentText())
        QMessageBox.information(self, "Сохранено", "Настройки успешно сохранены!")
