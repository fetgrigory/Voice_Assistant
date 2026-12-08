import logging
from tkinter import messagebox
import tkinter as tk

import customtkinter as ctk

from src.db.crud import get_api_key, save_api_key
from src.gui.styles import (COLORS, FONT, create_button, create_card,
                            create_section_title)

logger = logging.getLogger(__name__)


class SettingsTab:
    def __init__(self, parent, assistant=None):
        self.tab = parent
        self.assistant = assistant
        self.ai_model_combobox = None
        self.api_key_entry = None
        self.create_widgets()
        self.load_ai_settings()

    def create_widgets(self):
        self.tab.grid_columnconfigure(0, weight=1)
        self.tab.grid_rowconfigure(0, weight=0)
        self.tab.grid_rowconfigure(1, weight=1, minsize=240)

        create_section_title(
            self.tab,
            "Настройки облачной модели",
            "Управление моделью ИИ и её ключом доступа",
            grid_kw={"row": 0, "column": 0, "sticky": "ew", "padx": 20, "pady": (10, 6)}
        )

        settings_frame = create_card(self.tab)
        settings_frame.grid(row=1, column=0, sticky="ew", padx=20, pady=6)

        content = ctk.CTkFrame(settings_frame, fg_color="transparent")
        content.pack(fill="x", padx=20, pady=12)

        self.create_ai_section(content)

        save_button = create_button(content, "Сохранить изменения", self.save_changes, 190, "primary")
        save_button.pack(anchor="w", pady=(18, 0))

    # Load API key from DB
    def load_ai_settings(self):
        api_key_value = get_api_key("z.ai")
        if self.api_key_entry and api_key_value:
            self.api_key_entry.delete(0, "end")
            self.api_key_entry.insert(0, api_key_value)

    # Frame for AI settings
    def create_ai_section(self, parent):
        ai_frame = ctk.CTkFrame(parent, fg_color="transparent")
        ai_frame.pack(fill="x", pady=(0, 12))

        # Section title
        ctk.CTkLabel(
            ai_frame,
            text="Настройки облачной модели",
            font=(FONT, 13, "bold"),
            text_color=COLORS["text"]
        ).pack(anchor="w", padx=(0, 10), pady=(0, 10))

        # Model selection
        model_label = ctk.CTkLabel(
            ai_frame,
            text="Облачная модель:",
            font=(FONT, 12),
            text_color=COLORS["text"]
        )
        model_label.pack(anchor="w", padx=(0, 10), pady=(0, 5))

        self.ai_model_combobox = ctk.CTkComboBox(
            ai_frame,
            values=["glm-4.5-flash"],
            width=300,
            height=38,
            state="readonly"
        )
        self.ai_model_combobox.set("glm-4.5-flash")
        self.ai_model_combobox.pack(fill="x")

        # API key input
        key_label = ctk.CTkLabel(
            ai_frame,
            text="API-ключ:",
            font=(FONT, 12),
            text_color=COLORS["text"]
        )
        key_label.pack(anchor="w", padx=(0, 10), pady=(10, 5))

        entry_frame = ctk.CTkFrame(ai_frame, fg_color="transparent")
        entry_frame.pack(fill="x")

        self.api_key_entry = ctk.CTkEntry(
            entry_frame,
            placeholder_text="Введите ваш API-ключ z.ai",
            width=300,
            height=38,
            show="*"
        )
        self.api_key_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))

        paste_btn = ctk.CTkButton(
            entry_frame,
            text="Вставить",
            command=self.paste_api_key,
            width=90,
            height=38
        )
        paste_btn.pack(side="right")

    def paste_api_key(self):
        try:
            clipboard_text = self.tab.master.clipboard_get()
            if clipboard_text:
                self.api_key_entry.delete(0, "end")
                self.api_key_entry.insert(0, clipboard_text)
        except tk.TclError:
            logger.debug("Clipboard is empty or does not contain text")

    # Get values from UI
    def save_changes(self):
        selected_model = self.ai_model_combobox.get()
        api_key_value = self.api_key_entry.get()

        # Save API key
        if save_api_key("z.ai", api_key_value):
            logger.info("API-ключ для z.ai сохранен.")
        else:
            logger.error("Ошибка при сохранении API-ключа для z.ai.")
            messagebox.showerror("Ошибка", "Не удалось сохранить API-ключ.")
            return

        logger.info("Сохранение настроек: Модель - %s", selected_model)
        messagebox.showinfo("Сохранено", "Настройки успешно сохранены!")
