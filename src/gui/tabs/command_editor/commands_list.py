from PySide6.QtCore import Qt
from PySide6.QtWidgets import QAbstractItemView, QListView, QListWidget, QListWidgetItem


class CommandsList(QListWidget):
    def __init__(self):
        super().__init__()
        self.setObjectName("commandsList")
        self.setWordWrap(True)
        self.setResizeMode(QListView.ResizeMode.Adjust)
        self.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)

    @property
    def selected_name(self):
        items = self.selectedItems()
        return items[0].data(Qt.ItemDataRole.UserRole) if items else None

    def show_commands(self, commands):
        self.clear()

        if not commands:
            item = QListWidgetItem(
                "Команды пока не добавлены.\nНажмите «Добавить команду», чтобы создать первую."
            )
            item.setFlags(Qt.ItemFlag.NoItemFlags)
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.addItem(item)
            return

        for cmd in commands:
            triggers = ", ".join(str(t) for t in cmd.get("triggers", []))
            parameters = ", ".join(str(p) for p in cmd.get("parameters", []))
            item = QListWidgetItem(
                f"Команда: {cmd.get('command', '')}\n"
                f"Триггеры: {triggers}\n"
                f"Действие: {cmd.get('make', '')}\n"
                f"Обработчик: {cmd.get('handler', '')}\n"
                f"Параметры: {parameters}\n"
                f"Ответ: {cmd.get('say', '')}"
            )
            item.setData(Qt.ItemDataRole.UserRole, cmd.get("command"))
            self.addItem(item)
