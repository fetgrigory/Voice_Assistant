import logging

import sounddevice as sd
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox, QLineEdit, QMessageBox, QVBoxLayout, QWidget

from src.gui.widgets import create_button, create_card, create_label, create_section_title


class MicrophoneTab(QWidget):
    def __init__(self, assistant):
        super().__init__()
        self.assistant = assistant
        self._create_widgets()

    def _create_widgets(self):
        layout = QVBoxLayout(self)
        layout.addWidget(create_section_title(
            "Настройки микрофона", "Управление устройством голосового ввода"
        ))

        card = create_card()
        content = QVBoxLayout(card)
        content.setContentsMargins(20, 12, 20, 12)

        content.addWidget(create_label("Входное устройство", "heading"))
        content.addWidget(create_label("Выберите микрофон, который будет использовать ассистент."))
        self.device_combobox = QComboBox()
        self.device_combobox.setFixedWidth(400)
        self._fill_devices()
        content.addWidget(self.device_combobox)

        content.addSpacing(22)
        content.addWidget(create_label("Имя ассистента", "heading"))
        content.addWidget(create_label(
            "Это имя также служит активационным словом. Вводите его так, как оно распознаётся речью."
        ))
        self.name_entry = QLineEdit(self.assistant.settings_manager.assistant_name)
        self.name_entry.setFixedWidth(200)
        content.addWidget(self.name_entry)

        content.addSpacing(18)
        content.addWidget(
            create_button("Сохранить изменения", self.save_changes, "primary"),
            alignment=Qt.AlignmentFlag.AlignLeft,
        )

        layout.addWidget(card)
        layout.addStretch()

    def _fill_devices(self):
        for index, device in enumerate(sd.query_devices()):
            if device["max_input_channels"] > 0:
                self.device_combobox.addItem(f"{index}: {device['name']}", index)

        if not self.device_combobox.count():
            self.device_combobox.addItem("Нет доступных устройств ввода")
            return

        position = self.device_combobox.findData(self.assistant.settings_manager.input_device)
        if position < 0:
            position = self.device_combobox.findData(sd.default.device[0])
        self.device_combobox.setPlaceholderText("Выберите устройство ввода")
        self.device_combobox.setCurrentIndex(position)

    def save_changes(self):
        self.save_device()
        self.save_assistant_name()

    def save_device(self):
        index = self.device_combobox.currentData()
        if index is None:
            logging.info("Устройство не выбрано.")
            return

        try:
            self.assistant.set_input_device(index)
            logging.info("Выбрано устройство: %s", self.device_combobox.currentText())
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось сохранить устройство: {e}")

    def save_assistant_name(self):
        try:
            self.assistant.set_assistant_name(self.name_entry.text())
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось сохранить имя: {e}")
