import logging
import tkinter as tk

import customtkinter as ctk

from src.gui.styles import COLORS, FONT, create_button

logger = logging.getLogger(__name__)


# The secret key must not be readable
class ApiKeyInput(ctk.CTkFrame):
    def __init__(self, parent, placeholder):
        super().__init__(parent, fg_color="transparent")

        self.entry = ctk.CTkEntry(
            self,
            placeholder_text=placeholder,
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
        self.entry.pack(side="left", fill="x", expand=True, padx=(0, 10))

        paste_button = create_button(self, "Вставить", self._paste, 90, "primary")
        paste_button.pack(side="right")

    def get(self):
        return self.entry.get()

    def set(self, value):
        self.entry.delete(0, "end")
        self.entry.insert(0, value)

    # Tk raises if there is no text
    def _paste(self):
        try:
            text = self.clipboard_get()
        except tk.TclError:
            logger.debug("Clipboard is empty or does not contain text")
            return

        if text:
            self.set(text)