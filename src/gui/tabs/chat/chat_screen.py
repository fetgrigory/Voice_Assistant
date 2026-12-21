import customtkinter as ctk

from src.gui.styles import COLORS, FONT
from src.gui.tabs.chat.input_bar import InputBar


# Check whether the message belongs to the user
def is_user(sender):
    return sender.lower() in {"you", "вы"}


# Create and display a single chat message
def create_message_bubble(parent, sender, text, timestamp):
    msg_frame = ctk.CTkFrame(parent, fg_color="transparent")
    msg_frame.pack(fill="x", pady=(0, 12))

    user = is_user(sender)
    side = "e" if user else "w"

    bubble = ctk.CTkFrame(
        msg_frame,
        corner_radius=20,
        fg_color=COLORS["bubble_user"] if user else COLORS["bubble_bot"]
    )
    bubble.pack(anchor=side, padx=10)

    ctk.CTkLabel(
        bubble,
        text=text,
        font=(FONT, 14),
        text_color=COLORS["bubble_user_text"] if user else COLORS["text"],
        wraplength=600,
        justify="left",
        anchor="w"
    ).pack(padx=16, pady=11)

    author = "Вы" if user else "Ассистент"

    ctk.CTkLabel(
        msg_frame,
        text=f"{author} · {timestamp}",
        font=(FONT, 11),
        text_color=COLORS["muted"]
    ).pack(anchor=side, padx=10, pady=(3, 0))


class ChatScreen(ctk.CTkFrame):

    def __init__(self, parent, on_send):
        super().__init__(parent, fg_color="transparent")

        # Scrollable area for chat messages
        self.scroll = ctk.CTkScrollableFrame(
            self,
            fg_color="transparent",
            corner_radius=0
        )
        self.scroll.pack(fill="both", expand=True, padx=20, pady=(20, 10))

        # Input field for sending messages
        self.input_bar = InputBar(self, on_send)
        self.input_bar.pack(fill="x", padx=20, pady=(0, 20))

    # Add a new message to the chat
    def add_message(self, sender, text, timestamp):
        create_message_bubble(self.scroll, sender, text, timestamp)
        self._scroll_to_end()

    # customtkinter has no public way to scroll to the end
    def _scroll_to_end(self):
        self.scroll._parent_canvas.yview_moveto(1.0)
