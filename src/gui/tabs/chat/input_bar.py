import customtkinter as ctk

from src.gui.icons import icon
from src.gui.styles import COLORS, FONT


class InputBar(ctk.CTkFrame):
    def __init__(self, parent, on_send):
        super().__init__(
            parent,
            height=58,
            corner_radius=29,
            fg_color=COLORS["surface"],
            border_width=1,
            border_color=COLORS["border"]
        )
        self.on_send = on_send

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.grid_propagate(False)

        self.entry = ctk.CTkEntry(
            self,
            font=(FONT, 15),
            placeholder_text="Спросите о чём угодно...",
            placeholder_text_color=COLORS["muted"],
            text_color=COLORS["text"],
            fg_color="transparent",
            border_width=0,
            height=40
        )
        self.entry.grid(row=0, column=0, sticky="ew", padx=(18, 6))
        self.entry.bind("<Return>", lambda event: self.submit())
        self.entry.bind("<KeyRelease>", lambda event: self.update_send_button(), add="+")

        self.send_button = ctk.CTkButton(
            self,
            text="",
            image=icon("send", COLORS["muted"], 20),
            width=40,
            height=40,
            corner_radius=20,
            fg_color=COLORS["surface_alt"],
            hover_color=COLORS["surface_alt"],
            command=self.submit
        )
        self.send_button.grid(row=0, column=1, padx=(0, 9))

    def submit(self):
        text = self.entry.get().strip()
        if not text:
            return

        self.entry.delete(0, "end")
        self.update_send_button()
        self.on_send(text)

    # The arrow gets the accent color while there is text to send
    def update_send_button(self):
        has_text = bool(self.entry.get().strip())
        self.send_button.configure(
            image=icon("send", COLORS["accent_text"] if has_text else COLORS["muted"], 20),
            fg_color=COLORS["accent"] if has_text else COLORS["surface_alt"],
            hover_color=COLORS["accent_hover"] if has_text else COLORS["surface_alt"]
        )
