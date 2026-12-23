from PySide6.QtWidgets import QHBoxLayout, QMessageBox, QVBoxLayout, QWidget

from src.gui.tabs.command_editor.command_dialog import CommandDialog
from src.gui.tabs.command_editor.command_manager import CommandManager
from src.gui.tabs.command_editor.commands_list import CommandsList
from src.gui.widgets import create_button, create_card, create_section_title


class CommandsTab(QWidget):
    def __init__(self, assistant):
        super().__init__()
        self.assistant = assistant
        self.manager = CommandManager(assistant)
        self._create_widgets()
        self.load_commands()

    def _create_widgets(self):
        layout = QVBoxLayout(self)
        layout.addWidget(create_section_title(
            "Управление командами",
            "Создавайте, редактируйте и удаляйте голосовые команды",
        ))

        card = create_card()
        card_layout = QVBoxLayout(card)
        self.commands_list = CommandsList()
        card_layout.addWidget(self.commands_list)
        layout.addWidget(card, 1)

        buttons = QHBoxLayout()
        buttons.setSpacing(16)
        buttons.addWidget(create_button("+  Добавить команду", self.open_add_command_window, "primary"))
        buttons.addWidget(create_button("Редактировать", self.edit_command))
        buttons.addWidget(create_button("Удалить", self.delete_command, "danger"))
        buttons.addStretch()
        layout.addLayout(buttons)

    def load_commands(self):
        self.commands_list.show_commands(self.manager.load())

    def open_add_command_window(self):
        def submit(command):
            error = self.manager.validate(command)
            if error:
                return error
            self.manager.add(command)
            self.load_commands()
            return None

        CommandDialog(self, "Добавление команды", submit).exec()

    def edit_command(self):
        name = self.commands_list.selected_name
        if not name:
            QMessageBox.warning(self, "Предупреждение", "Сначала выберите команду для редактирования")
            return

        try:
            command = self.manager.get(name)
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Ошибка редактирования: {e}")
            return

        if command is None:
            QMessageBox.critical(self, "Ошибка", f"Команда '{name}' не найдена")
            return

        def submit(updated):
            error = self.manager.validate(updated, exclude_command=name)
            if error:
                return error
            self.manager.update(name, updated)
            self.load_commands()
            return None

        CommandDialog(self, f"Редактирование: {name}", submit, command).exec()

    def delete_command(self):
        name = self.commands_list.selected_name
        if not name:
            QMessageBox.warning(self, "Предупреждение", "Сначала выберите команду для удаления")
            return

        box = QMessageBox(
            QMessageBox.Icon.Question, "Подтверждение", f"Удалить команду '{name}'?", parent=self
        )
        yes = box.addButton("Да", QMessageBox.ButtonRole.YesRole)
        box.addButton("Нет", QMessageBox.ButtonRole.NoRole)
        box.exec()
        if box.clickedButton() is not yes:
            return

        try:
            self.manager.delete(name)
            self.load_commands()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Ошибка удаления: {e}")
