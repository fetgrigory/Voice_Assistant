import logging
from tkinter import messagebox

import customtkinter as ctk

from src.db.crud import get_api_key, save_api_key
from src.gui.styles import COLORS, FONT, create_button, create_combobox
from src.gui.tabs.settings.api_key_input import ApiKeyInput

logger = logging.getLogger(__name__)

PROVIDER = "z.ai"
MODELS = ("glm-4.5-flash",)


class AISettings(ctk.CTkFrame):
    def __init__(self, parent, api_key_draft=""):
        super().__init__(parent, fg_color="transparent")
        self._create_widgets()
        self._load_api_key(api_key_draft)

    def _create_widgets(self):
        fields = ctk.CTkFrame(self, fg_color="transparent")
        fields.pack(fill="x", pady=(0, 12))

        self._create_label(fields, "Настройки облачной модели", size=16, pady=(0, 10))
        self._create_label(fields, "Облачная модель:", size=14, pady=(0, 5))

        self.model_combobox = create_combobox(
            fields, list(MODELS), width=300, height=36, state="readonly"
        )
        self.model_combobox.set(MODELS[0])
        self.model_combobox.pack(fill="x")

        self._create_label(fields, "API-ключ:", size=14, pady=(10, 5))

        self.api_key_input = ApiKeyInput(fields, placeholder=f"Введите ваш API-ключ {PROVIDER}")
        self.api_key_input.pack(fill="x")

        save_button = create_button(self, "Сохранить изменения", self._save, 190, "primary")
        save_button.pack(anchor="w", pady=(18, 0))

    def _create_label(self, parent, text, size, pady):
        ctk.CTkLabel(
            parent, text=text, font=(FONT, size, "bold"), text_color=COLORS["text"]
        ).pack(anchor="w", padx=(0, 10), pady=pady)

    # Keep the unsaved key on rebuild
    def _load_api_key(self, draft):
        api_key = draft or get_api_key(PROVIDER)
        if api_key:
            self.api_key_input.set(api_key)

    def _save(self):
        if not save_api_key(PROVIDER, self.api_key_input.get()):
            logger.error("Ошибка при сохранении API-ключа для %s.", PROVIDER)
            messagebox.showerror("Ошибка", "Не удалось сохранить API-ключ.")
            return

        logger.info("API-ключ для %s сохранен.", PROVIDER)
        logger.info("Сохранение настроек: Модель - %s", self.model_combobox.get())
        messagebox.showinfo("Сохранено", "Настройки успешно сохранены!")
