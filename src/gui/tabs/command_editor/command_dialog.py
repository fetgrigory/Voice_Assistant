from PySide6.QtWidgets import QComboBox, QDialog, QHBoxLayout, QLineEdit, QMessageBox, QVBoxLayout

from src.gui.tabs.command_editor.command_manager import CommandManager
from src.gui.widgets import create_button, create_card, create_label


# on_submit returns an error text, so the dialog can stay open for a fix
class CommandDialog(QDialog):
    def __init__(self, parent, title, on_submit, command=None):
        super().__init__(parent)
        self._on_submit = on_submit
        self.setWindowTitle(title)
        self.setFixedWidth(480)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 22, 20, 10)
        layout.addWidget(create_label(title, "dialogTitle"))
        layout.addWidget(create_label("Настройте параметры голосовой команды"))

        card = create_card()
        content = QVBoxLayout(card)
        content.setContentsMargins(20, 15, 20, 15)
        layout.addWidget(card, 1)

        self._form = self._build_form(content, command)
        self._build_buttons(content)

    def _build_form(self, content, command):
        editing = command is not None
        command = command or {}

        def field(label, placeholder, key, is_list=False):
            entry = QLineEdit()
            if editing:
                value = command.get(key, [] if is_list else "")
                entry.setText(", ".join(map(str, value)) if is_list else str(value))
            else:
                entry.setPlaceholderText(placeholder)
            content.addWidget(create_label(label))
            content.addWidget(entry)
            return entry

        form = {
            "command": field("Название команды:", "Например: открыть браузер", "command"),
            "triggers": field("Триггеры (через запятую):", "Например: браузер, открой браузер",
                              "triggers", is_list=True),
            "make": field("Действие:", "Название метода", "make"),
        }

        handler = QComboBox()
        handler.setEditable(True)
        handler.addItems(CommandManager.VALID_HANDLERS)
        handler.setCurrentText(command.get("handler", "self"))
        content.addWidget(create_label("Обработчик:"))
        content.addWidget(handler)
        form["handler"] = handler

        form["parameters"] = field("Параметры (через запятую):", "Параметры метода",
                                   "parameters", is_list=True)
        form["say"] = field("Голосовой ответ:", "Ответ ассистента", "say")
        return form

    def _build_buttons(self, content):
        content.addSpacing(15)
        buttons = QHBoxLayout()
        buttons.addStretch()
        for button in (
            create_button("Сохранить", self._submit, "primary"),
            create_button("Отмена", self.reject),
        ):
            # Enter in a field must not press a button by accident
            button.setAutoDefault(False)
            buttons.addWidget(button)
        content.addLayout(buttons)

    def _read_form(self):
        form = self._form
        return {
            "command": form["command"].text().strip(),
            "make": form["make"].text().strip(),
            "handler": form["handler"].currentText(),
            "parameters": [self._parse_param(p) for p in self._split_csv(form["parameters"].text())],
            "say": form["say"].text().strip(),
            "triggers": self._split_csv(form["triggers"].text()),
        }

    def _submit(self):
        try:
            error = self._on_submit(self._read_form())
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Ошибка сохранения команды: {e}")
            return

        if error:
            QMessageBox.critical(self, "Ошибка", error)
        else:
            self.accept()

    # Otherwise JSON would store the strings "true" and "false"
    @staticmethod
    def _parse_param(value):
        return {"true": True, "false": False}.get(value.lower(), value)

    @staticmethod
    def _split_csv(text):
        return [item.strip() for item in text.split(",") if item.strip()]
