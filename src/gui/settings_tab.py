import logging
from tkinter import colorchooser, messagebox
import tkinter as tk

import customtkinter as ctk

from src.db.crud import get_api_key, save_api_key
from src.gui import appearance, palette
from src.gui.icons import icon
from src.gui.styles import (COLORS, FONT, apply_appearance, create_button,
                            create_card, create_combobox, create_section_title)
from src.gui.widgets import Segmented, SettingRow, Swatch, create_slider, divider

logger = logging.getLogger(__name__)


class SettingsTab:
    # Modes of the theme as they are shown to the user
    MODES = (("Dark", "Тёмная"), ("Light", "Светлая"), ("System", "Системная"))

    def __init__(self, parent, assistant=None, on_appearance_change=None, api_key_draft=""):
        self.tab = parent
        # Page background follows the window theme
        self.tab.configure(fg_color=COLORS["bg"], corner_radius=0)
        self.assistant = assistant
        self.on_appearance_change = on_appearance_change
        self.api_key_draft = api_key_draft
        self.ai_model_combobox = None
        self.api_key_entry = None
        self.create_widgets()
        self.load_ai_settings()

    def create_widgets(self):
        # Both cards do not fit into a small window, so they live in a scrollable area
        self.scroll = ctk.CTkScrollableFrame(self.tab, fg_color="transparent", corner_radius=0)
        self.scroll.pack(fill="both", expand=True)
        self.scroll.grid_columnconfigure(0, weight=1)

        create_section_title(
            self.scroll,
            "Настройки облачной модели",
            "Управление моделью ИИ и её ключом доступа",
            grid_kw={"row": 0, "column": 0, "sticky": "ew", "padx": 20, "pady": (10, 6)}
        )

        settings_frame = create_card(self.scroll)
        settings_frame.grid(row=1, column=0, sticky="ew", padx=20, pady=6)

        content = ctk.CTkFrame(settings_frame, fg_color="transparent")
        content.pack(fill="x", padx=20, pady=12)

        self.create_ai_section(content)

        save_button = create_button(content, "Сохранить изменения", self.save_changes, 190, "primary")
        save_button.pack(anchor="w", pady=(18, 0))

        create_section_title(
            self.scroll,
            "Оформление",
            "Тема и цвета приложения меняются сразу",
            grid_kw={"row": 2, "column": 0, "sticky": "ew", "padx": 20, "pady": (10, 6)}
        )

        colors_frame = create_card(self.scroll)
        colors_frame.grid(row=3, column=0, sticky="ew", padx=20, pady=(6, 14))

        colors_content = ctk.CTkFrame(colors_frame, fg_color="transparent")
        colors_content.pack(fill="x", padx=20, pady=12)

        self.create_colors_section(colors_content)

    # Load API key from DB
    def load_ai_settings(self):
        # A key that was typed but not saved yet comes first (the interface may have been built again)
        api_key_value = self.api_key_draft or get_api_key("z.ai")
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
            font=(FONT, 16, "bold"),
            text_color=COLORS["text"]
        ).pack(anchor="w", padx=(0, 10), pady=(0, 10))

        # Model selection
        model_label = ctk.CTkLabel(
            ai_frame,
            text="Облачная модель:",
            font=(FONT, 14, "bold"),
            text_color=COLORS["text"]
        )
        model_label.pack(anchor="w", padx=(0, 10), pady=(0, 5))

        self.ai_model_combobox = create_combobox(
            ai_frame,
            ["glm-4.5-flash"],
            width=300,
            height=36,
            state="readonly"
        )
        self.ai_model_combobox.set("glm-4.5-flash")
        self.ai_model_combobox.pack(fill="x")

        # API key input
        key_label = ctk.CTkLabel(
            ai_frame,
            text="API-ключ:",
            font=(FONT, 14, "bold"),
            text_color=COLORS["text"]
        )
        key_label.pack(anchor="w", padx=(0, 10), pady=(10, 5))

        entry_frame = ctk.CTkFrame(ai_frame, fg_color="transparent")
        entry_frame.pack(fill="x")

        self.api_key_entry = ctk.CTkEntry(
            entry_frame,
            placeholder_text="Введите ваш API-ключ z.ai",
            placeholder_text_color=COLORS["muted"],
            font=(FONT, 13),
            text_color=COLORS["text"],
            fg_color=COLORS["surface_alt"],
            border_color=COLORS["border"],
            border_width=2,
            corner_radius=18,
            width=300,
            height=36,
            show="*"
        )
        self.api_key_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))

        paste_btn = create_button(entry_frame, "Вставить", self.paste_api_key, 90, "primary")
        paste_btn.pack(side="right")

    # Frame for the theme and the colors
    def create_colors_section(self, parent):
        values = appearance.load()

        # Section title
        ctk.CTkLabel(
            parent,
            text="Цвета",
            font=(FONT, 16, "bold"),
            text_color=COLORS["text"]
        ).pack(anchor="w")

        ctk.CTkLabel(
            parent,
            text="Один акцентный цвет окрашивает кнопки и выделение. Остальное подберётся под него.",
            font=(FONT, 12),
            text_color=COLORS["muted"],
            anchor="w",
            justify="left",
            wraplength=560
        ).pack(anchor="w", pady=(3, 14))

        rows = [
            self.create_mode_row(parent, values),
            self.create_accent_row(parent, values),
            self.create_slider_row(
                parent,
                "Оттенок фона",
                "Насколько фон и панели окрашены в цвет акцента",
                palette.TINT_RANGE,
                values["tint"],
                20,
                lambda v: f"{round(v * 100)}%",
                "tint"
            ),
            self.create_slider_row(
                parent,
                "Глубина тёмной темы",
                "Левее — мягче и светлее, правее — глубже и контрастнее",
                palette.DEPTH_RANGE,
                values["depth"],
                20,
                lambda v: f"{round(v * 100):+d}",
                "depth"
            ),
        ]

        for index, row in enumerate(rows):
            row.pack(fill="x")
            if index < len(rows) - 1:
                divider(parent)

        reset_button = create_button(parent, "Сбросить цвета", self.reset_appearance, 170, "secondary")
        reset_button.pack(anchor="w", pady=(18, 0))

    # Theme: dark, light or as in the system
    def create_mode_row(self, parent, values):
        row = SettingRow(parent, "Тема", "Тёмная, светлая или как в Windows")
        Segmented(
            row.control,
            self.MODES,
            values["mode"],
            lambda key: self.change_appearance(mode=key)
        ).pack()
        return row

    # Ready accents in a row and a button to take any color
    def create_accent_row(self, parent, values):
        row = SettingRow(
            parent,
            "Акцентный цвет",
            "Выберите готовый или нажмите «+», чтобы взять любой",
            stacked=True
        )

        for index, (key, title, _, _) in enumerate(palette.PRESETS):
            Swatch(
                row.control,
                key,
                values["accent"] == key,
                lambda value=key: self.change_appearance(accent=value),
                tooltip=title
            ).grid(row=0, column=index, padx=(0, 8))

        column = len(palette.PRESETS)
        if palette.is_hex_color(values["accent"]):
            Swatch(
                row.control,
                values["accent"],
                True,
                self.pick_color,
                tooltip=f"Свой цвет {values['accent']}. Нажмите, чтобы изменить"
            ).grid(row=0, column=column)
        else:
            ctk.CTkButton(
                row.control,
                text="",
                image=icon("plus", COLORS["muted"], 16),
                width=34,
                height=34,
                corner_radius=17,
                fg_color="transparent",
                hover_color=COLORS["hover"],
                border_width=2,
                border_color=COLORS["border"],
                command=self.pick_color
            ).grid(row=0, column=column)

        return row

    # A slider with its value: the setting is changed when the slider is let go
    def create_slider_row(self, parent, title, hint, bounds, value, steps, show, key):
        row = SettingRow(parent, title, hint)

        label = ctk.CTkLabel(
            row.control,
            text=show(value),
            width=70,
            font=(FONT, 13),
            text_color=COLORS["muted"],
            anchor="e"
        )

        slider = create_slider(
            row.control,
            bounds,
            value,
            command=lambda raw: label.configure(text=show(raw)),
            steps=steps,
            release=lambda raw: self.change_appearance(**{key: raw}),
            width=190
        )
        slider.pack(side="left")
        label.pack(side="left", padx=(10, 0))

        return row

    # Ask for any color and use it as the accent
    def pick_color(self):
        current = appearance.load()["accent"]
        start = current if palette.is_hex_color(current) else palette.accent_swatch(current)
        chosen = colorchooser.askcolor(
            color=start,
            parent=self.tab.winfo_toplevel(),
            title="Свой акцентный цвет"
        )
        if chosen and chosen[1]:
            self.change_appearance(accent=chosen[1])

    # Save the new look and ask the window to build the interface again, so every widget gets it
    def change_appearance(self, **changes):
        values = appearance.load()
        if all(values.get(key) == value for key, value in changes.items()):
            return

        values.update(changes)
        appearance.save(values)
        apply_appearance(appearance.load())

        if self.on_appearance_change:
            self.on_appearance_change()

    def reset_appearance(self):
        self.change_appearance(**appearance.DEFAULTS)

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