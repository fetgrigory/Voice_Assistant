from tkinter import messagebox

import customtkinter as ctk

from src.gui.styles import COLORS, create_button, create_card, create_section_title
from src.gui.tabs.command_editor.command_dialog import CommandDialog
from src.gui.tabs.command_editor.command_manager import CommandManager
from src.gui.tabs.command_editor.commands_list import CommandsList


# "Команды" tab: wires the list, the dialogs and the manager together
class CommandsTab:
    def __init__(self, parent, root, assistant):
        self.tab = parent
        self.tab.configure(fg_color=COLORS["bg"], corner_radius=0)
        self.root = root
        self.assistant = assistant
        self.manager = CommandManager(assistant)
        self.commands_list = None

        self.create_widgets()
        self.load_commands()

    def create_widgets(self):
        create_section_title(
            self.tab,
            "Управление командами",
            "Создавайте, редактируйте и удаляйте голосовые команды"
        )

        commands_frame = create_card(self.tab)
        commands_frame.pack(fill="both", expand=True, padx=20, pady=(5, 10))
        self.commands_list = CommandsList(commands_frame)

        buttons_frame = ctk.CTkFrame(self.tab, fg_color="transparent")
        buttons_frame.pack(fill="x", padx=20, pady=(5, 15))

        create_button(
            buttons_frame, "+  Добавить команду", self.open_add_command_window, 175, "primary"
        ).pack(side="left", padx=(0, 8))
        create_button(
            buttons_frame, "Редактировать", self.edit_command, 145, "secondary"
        ).pack(side="left", padx=8)
        create_button(
            buttons_frame, "Удалить", self.delete_command, 110, "danger"
        ).pack(side="left", padx=8)

    def load_commands(self):
        self.commands_list.show(self.manager.load())

    def open_add_command_window(self):
        def submit(command):
            error = self.manager.validate(command)
            if error:
                return error

            self.manager.add(command)
            self.load_commands()
            return None

        CommandDialog(self.root, "Добавление команды", submit)

    def edit_command(self):
        name = self.commands_list.selected_name
        if not name:
            messagebox.showwarning("Предупреждение", "Сначала выберите команду для редактирования")
            return

        try:
            command = self.manager.get(name)
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка редактирования: {e}")
            return

        if command is None:
            messagebox.showerror("Ошибка", f"Команда '{name}' не найдена")
            return

        def submit(updated):
            error = self.manager.validate(updated, exclude_command=name)
            if error:
                return error

            self.manager.update(name, updated)
            self.load_commands()
            return None

        CommandDialog(self.root, f"Редактирование: {name}", submit, command)

    def delete_command(self):
        name = self.commands_list.selected_name
        if not name:
            messagebox.showwarning("Предупреждение", "Сначала выберите команду для удаления")
            return

        if not messagebox.askyesno("Подтверждение", f"Удалить команду '{name}'?"):
            return

        try:
            self.manager.delete(name)
            self.load_commands()
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка удаления: {e}")
