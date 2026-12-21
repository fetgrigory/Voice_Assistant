from tkinter import messagebox

import customtkinter as ctk

from src.gui.styles import (COLORS, FONT, create_button, create_card, create_combobox,
                            create_entry, create_label)
from src.gui.tabs.command_editor.command_manager import CommandManager


# Modal add/edit form; saving goes to on_submit, which returns an error text or None
class CommandDialog:
    def __init__(self, root, title, on_submit, command=None):
        self._on_submit = on_submit

        self.window = ctk.CTkToplevel(root)
        self.window.title(title)
        self.window.geometry("480x740")
        self.window.resizable(False, False)
        self.window.configure(fg_color=COLORS["bg"])
        self.window.transient(root)
        self.window.grab_set()

        content = self._build_layout(title)
        self._form = self._build_form(content, command)
        self._build_buttons(content)

    def _build_layout(self, title):
        header = ctk.CTkFrame(self.window, fg_color="transparent")
        header.pack(fill="x", padx=25, pady=(22, 10))
        ctk.CTkLabel(header, text=title, font=(FONT, 21, "bold"), text_color=COLORS["text"]).pack(anchor="w")
        ctk.CTkLabel(header, text="Настройте параметры голосовой команды", font=(FONT, 12), text_color=COLORS["muted"]).pack(anchor="w", pady=(5, 0))

        card = create_card(self.window)
        card.pack(fill="both", expand=True, padx=20, pady=10)

        content = ctk.CTkFrame(card, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=20, pady=15)
        return content

    # Placeholders for a new command, current values when editing
    def _build_form(self, content, command):
        editing = command is not None
        command = command or {}

        def field(label, placeholder, key, is_list=False):
            value = None
            if editing:
                value = command.get(key, [] if is_list else "")
                if is_list:
                    value = ", ".join(str(v) for v in value)
            return self._add_field(content, label, "" if editing else placeholder, value)

        return {
            "command": field("Название команды:", "Например: открыть браузер", "command"),
            "triggers": field("Триггеры (через запятую):", "Например: браузер, открой браузер", "triggers", is_list=True),
            "make": field("Действие:", "Название метода", "make"),
            "handler": self._add_handler_field(content, command.get("handler", "self")),
            "parameters": field("Параметры (через запятую):", "Параметры метода", "parameters", is_list=True),
            "say": field("Голосовой ответ:", "Ответ ассистента", "say"),
        }

    def _add_field(self, parent, label, placeholder, value):
        field_frame = ctk.CTkFrame(parent, fg_color="transparent")
        field_frame.pack(fill="x", pady=6)

        create_label(field_frame, label).pack(anchor="w", pady=(0, 5))
        entry = create_entry(field_frame, placeholder=placeholder, width=400)
        if value is not None:
            entry.insert(0, str(value))
        entry.pack(fill="x")
        return entry

    # Returns the StringVar, not the widget: the selected value is read from it
    def _add_handler_field(self, parent, value):
        field_frame = ctk.CTkFrame(parent, fg_color="transparent")
        field_frame.pack(fill="x", pady=6)

        create_label(field_frame, "Обработчик:").pack(anchor="w", pady=(0, 5))
        handler_var = ctk.StringVar(value=value)
        create_combobox(field_frame, CommandManager.VALID_HANDLERS, width=400, height=40, variable=handler_var).pack(fill="x")
        return handler_var

    def _build_buttons(self, parent):
        buttons = ctk.CTkFrame(parent, fg_color="transparent")
        buttons.pack(fill="x", pady=(15, 5))

        create_button(buttons, "Отмена", self.window.destroy, 130, "secondary").pack(side="right", padx=(8, 0))
        create_button(buttons, "Сохранить", self._submit, 130, "primary").pack(side="right")

    def _read_form(self):
        form = self._form
        return {
            "command": form["command"].get().strip(),
            "make": form["make"].get().strip(),
            "handler": form["handler"].get(),
            "parameters": [self._parse_param(p) for p in self._split_csv(form["parameters"].get())],
            "say": form["say"].get().strip(),
            "triggers": self._split_csv(form["triggers"].get()),
        }

    # The dialog stays open on any error so the user can fix the input
    def _submit(self):
        try:
            error = self._on_submit(self._read_form())
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка сохранения команды: {e}", parent=self.window)
            return

        if error:
            messagebox.showerror("Ошибка", error, parent=self.window)
        else:
            self.window.destroy()

    # Keeps true/false as bool so JSON stores real booleans, not strings
    @staticmethod
    def _parse_param(value):
        return {"true": True, "false": False}.get(value.lower(), value)

    @staticmethod
    def _split_csv(text):
        return [item.strip() for item in text.split(",") if item.strip()]
