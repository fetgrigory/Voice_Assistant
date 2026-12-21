import customtkinter as ctk

from src.gui.styles import COLORS, FONT
from src.gui.tabs.chat.input_bar import InputBar


# Built on call, not on import, so the current theme colors are used
def _chip_style():
    return {
        "font": (FONT, 13),
        "fg_color": "transparent",
        "hover_color": COLORS["hover"],
        "text_color": COLORS["text"],
        "height": 36,
        "corner_radius": 18,
        "border_width": 1,
        "border_color": COLORS["border"]
    }


def _add_chip(parent, text, command):
    button = ctk.CTkButton(parent, text=text, command=command, **_chip_style())
    button.pack(side="left", padx=5)
    return button


class WelcomeScreen(ctk.CTkFrame):

    def __init__(self, parent, on_send, on_toggle_mic, on_show_page):
        super().__init__(parent, fg_color="transparent")

        ctk.CTkLabel(
            self,
            text="Здравствуйте",
            font=(FONT, 30, "bold"),
            text_color=COLORS["text"]
        ).place(relx=0.5, rely=0.35, anchor="center")

        self.input_bar = InputBar(self, on_send)
        self.input_bar.place(relx=0.5, rely=0.5, anchor="center", relwidth=0.6)

        chips = ctk.CTkFrame(self, fg_color="transparent")
        chips.place(relx=0.5, rely=0.6, anchor="n")

        self.mic_button = _add_chip(chips, "Включить микрофон", on_toggle_mic)
        _add_chip(chips, "Что ты умеешь?", lambda: on_send("Что ты умеешь?"))
        _add_chip(chips, "Дела", lambda: on_show_page("planner"))
        _add_chip(chips, "Команды", lambda: on_show_page("commands"))
