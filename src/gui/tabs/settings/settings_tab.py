import customtkinter as ctk

from src.gui.styles import COLORS, create_card, create_section_title
from src.gui.tabs.settings.ai_settings import AISettings
from src.gui.tabs.settings.appearance_settings import AppearanceSettings


class SettingsTab:
    # Follow the theme and fit small windows
    def __init__(self, parent, assistant=None, on_appearance_change=None, api_key_draft=""):
        self.tab = parent
        self.tab.configure(fg_color=COLORS["bg"], corner_radius=0)
        self.assistant = assistant

        self.scroll = ctk.CTkScrollableFrame(self.tab, fg_color="transparent", corner_radius=0)
        self.scroll.pack(fill="both", expand=True)
        self.scroll.grid_columnconfigure(0, weight=1)

        ai_card = self._create_card(
            0, "Настройки облачной модели", "Управление моделью ИИ и её ключом доступа", pady=6
        )
        self.ai_settings = AISettings(ai_card, api_key_draft)
        self.ai_settings.pack(fill="x", padx=20, pady=12)

        appearance_card = self._create_card(
            2, "Оформление", "Тема и цвета приложения меняются сразу", pady=(6, 14)
        )
        self.appearance_settings = AppearanceSettings(appearance_card, on_appearance_change)
        self.appearance_settings.pack(fill="x", padx=20, pady=12)

    # For callers outside this package
    @property
    def api_key_entry(self):
        return self.ai_settings.api_key_input.entry

    def _create_card(self, row, title, subtitle, pady):
        create_section_title(
            self.scroll,
            title,
            subtitle,
            grid_kw={"row": row, "column": 0, "sticky": "ew", "padx": 20, "pady": (10, 6)}
        )
        card = create_card(self.scroll)
        card.grid(row=row + 1, column=0, sticky="ew", padx=20, pady=pady)
        return card
