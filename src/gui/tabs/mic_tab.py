import logging
from tkinter import messagebox

import customtkinter as ctk
import sounddevice as sd

from ..styles import (COLORS, FONT, create_button, create_card,
                     create_combobox, create_section_title)


# "Микрофон" tab: input device and assistant name (also the activation word)
class MicrophoneTab:
    def __init__(self, parent, assistant):
        self.tab = parent
        # Page background follows the window theme
        self.tab.configure(fg_color=COLORS["bg"], corner_radius=0)
        self.assistant = assistant
        self.device_combobox = None
        self.assistant_name_var = None
        self.assistant_name_entry = None

        self.create_widgets()

    def create_widgets(self):
        self.tab.grid_columnconfigure(0, weight=1)
        self.tab.grid_rowconfigure(0, weight=0)
        self.tab.grid_rowconfigure(1, weight=0)

        create_section_title(
            self.tab,
            "Настройки микрофона",
            "Управление устройством голосового ввода",
            grid_kw={"row": 0, "column": 0, "sticky": "ew", "padx": 20, "pady": (10, 6)}
        )

        settings_frame = create_card(self.tab)
        settings_frame.grid(row=1, column=0, sticky="ew", padx=20, pady=6)

        content = ctk.CTkFrame(settings_frame, fg_color="transparent")
        content.pack(fill="x", padx=20, pady=12)

        self.create_device_section(content)
        self.create_name_section(content)

        save_button = create_button(content, "Сохранить изменения", self.save_changes, 190, "primary")
        save_button.pack(anchor="w", pady=(18, 0))

    def create_device_section(self, content):
        ctk.CTkLabel(
            content,
            text="Входное устройство",
            font=(FONT, 16, "bold"),
            text_color=COLORS["text"]
        ).pack(anchor="w")

        ctk.CTkLabel(
            content,
            text="Выберите микрофон, который будет использовать ассистент.",
            font=(FONT, 12),
            text_color=COLORS["muted"]
        ).pack(anchor="w", pady=(5, 14))

        saved_device = self.get_device_by_index(self.assistant.settings_manager.input_device)
        self.device_combobox = create_combobox(content, self.get_input_devices(), width=400, height=38)
        self.device_combobox.set(saved_device if saved_device else self.get_default_input_device())
        self.device_combobox.pack(anchor="w")

    def create_name_section(self, content):
        ctk.CTkLabel(
            content,
            text="Имя ассистента",
            font=(FONT, 16, "bold"),
            text_color=COLORS["text"]
        ).pack(anchor="w", pady=(22, 0))

        ctk.CTkLabel(
            content,
            text="Это имя также служит активационным словом. Вводите его так, как оно распознаётся речью.",
            font=(FONT, 12),
            text_color=COLORS["muted"]
        ).pack(anchor="w", pady=(5, 14))

        self.assistant_name_var = ctk.StringVar(value=self.assistant.settings_manager.assistant_name)

        self.assistant_name_entry = ctk.CTkEntry(
            content,
            textvariable=self.assistant_name_var,
            font=(FONT, 13),
            text_color=COLORS["text"],
            fg_color=COLORS["surface_alt"],
            border_color=COLORS["border"],
            border_width=2,
            corner_radius=20,
            width=200,
            height=40
        )
        self.assistant_name_entry.pack(anchor="w")

    def get_device_by_index(self, index):
        devices = sd.query_devices()
        if 0 <= index < len(devices):
            return f"{index}: {devices[index]['name']}"
        return None

    def get_input_devices(self):
        devices = sd.query_devices()
        input_devices = []
        for i, device in enumerate(devices):
            if device["max_input_channels"] > 0:
                input_devices.append(f"{i}: {device['name']}")
        return input_devices if input_devices else ["Нет доступных устройств ввода"]

    def get_default_input_device(self):
        default_input_device = sd.default.device[0]
        devices = sd.query_devices()
        if 0 <= default_input_device < len(devices):
            return f"{default_input_device}: {devices[default_input_device]['name']}"
        return "Выберите устройство ввода"

    # Single handler for the shared save button: applies both the device and the name
    def save_changes(self):
        self.save_device()
        self.save_assistant_name()

    # Saves the selected device and updates it in Assistant
    def save_device(self):
        selected = self.device_combobox.get()
        # Real devices look like "3: Name"; placeholder texts have no index
        try:
            device_index = int(selected.split(":")[0])
        except ValueError:
            logging.info("Устройство не выбрано.")
            return

        try:
            self.assistant.set_input_device(device_index)
            logging.info("Выбрано устройство: %s", selected)
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось сохранить устройство: {e}")

    # Updates the name and the activation word in Assistant
    def save_assistant_name(self):
        try:
            self.assistant.set_assistant_name(self.assistant_name_var.get())
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось сохранить имя: {e}")