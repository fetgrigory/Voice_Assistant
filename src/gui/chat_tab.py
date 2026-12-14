import threading
from datetime import datetime

import customtkinter as ctk

from src.gui.icons import icon
from src.gui.styles import COLORS, FONT


class ChatTab:

    def __init__(self, parent, assistant=None, history=None):
        self.tab = parent
        # Page background follows the window theme
        self.tab.configure(fg_color=COLORS["bg"], corner_radius=0)
        self.assistant = assistant
        self.root = parent.winfo_toplevel()
        self.welcome_mode = True
        self.message_labels = []
        self.history = list(history or [])
        self.create_widgets()

        # Put back the messages that were shown before the interface was built again
        for sender, text, timestamp in self.history:
            self.show_message(sender, text, timestamp)

    # Build the welcome screen and the initially hidden chat screen
    def create_widgets(self):
        self.welcome_frame = ctk.CTkFrame(self.tab, fg_color="transparent")
        self.welcome_frame.place(relx=0, rely=0, relwidth=1, relheight=1)

        self.greeting_label = ctk.CTkLabel(
            self.welcome_frame,
            text="Здравствуйте",
            font=(FONT, 30, "bold"),
            text_color=COLORS["text"]
        )
        self.greeting_label.place(relx=0.5, rely=0.35, anchor="center")

        welcome_bar, self.entry_welcome, self.send_welcome = self.create_input_bar(self.welcome_frame)
        welcome_bar.place(relx=0.5, rely=0.5, anchor="center", relwidth=0.6)

        chips_frame = ctk.CTkFrame(self.welcome_frame, fg_color="transparent")
        chips_frame.place(relx=0.5, rely=0.6, anchor="n")

        chip_style = {
            "font": (FONT, 13),
            "fg_color": "transparent",
            "hover_color": COLORS["hover"],
            "text_color": COLORS["text"],
            "height": 36,
            "corner_radius": 18,
            "border_width": 1,
            "border_color": COLORS["border"]
        }

        self.mic_button = ctk.CTkButton(
            chips_frame,
            text="Включить микрофон",
            command=self.toggle_mic,
            **chip_style
        )
        self.mic_button.pack(side="left", padx=5)

        ctk.CTkButton(
            chips_frame,
            text="Что ты умеешь?",
            command=lambda: self.send_text("Что ты умеешь?"),
            **chip_style
        ).pack(side="left", padx=5)

        ctk.CTkButton(
            chips_frame,
            text="Дела",
            command=lambda: self.show_page("planner"),
            **chip_style
        ).pack(side="left", padx=5)

        ctk.CTkButton(
            chips_frame,
            text="Команды",
            command=lambda: self.show_page("commands"),
            **chip_style
        ).pack(side="left", padx=5)

        self.chat_frame = ctk.CTkFrame(self.tab, fg_color="transparent")

        self.chat_scroll = ctk.CTkScrollableFrame(
            self.chat_frame,
            fg_color="transparent",
            corner_radius=0
        )
        self.chat_scroll.pack(fill="both", expand=True, padx=20, pady=(20, 10))

        input_frame = ctk.CTkFrame(self.chat_frame, fg_color="transparent")
        input_frame.pack(fill="x", padx=20, pady=(0, 20))

        chat_bar, self.entry_chat, self.send_chat = self.create_input_bar(input_frame)
        chat_bar.pack(fill="x")

    # Input field with the round send button inside it; the bar gives the shape, the field itself has no border
    def create_input_bar(self, parent):
        bar = ctk.CTkFrame(
            parent,
            height=58,
            corner_radius=29,
            fg_color=COLORS["surface"],
            border_width=1,
            border_color=COLORS["border"]
        )
        bar.grid_columnconfigure(0, weight=1)
        bar.grid_rowconfigure(0, weight=1)
        bar.grid_propagate(False)

        entry = ctk.CTkEntry(
            bar,
            font=(FONT, 15),
            placeholder_text="Спросите о чём угодно...",
            placeholder_text_color=COLORS["muted"],
            text_color=COLORS["text"],
            fg_color="transparent",
            border_width=0,
            height=40
        )
        entry.grid(row=0, column=0, sticky="ew", padx=(18, 6))
        entry.bind("<Return>", lambda event: self.send_message())

        send_button = ctk.CTkButton(
            bar,
            text="",
            image=icon("send", COLORS["muted"], 20),
            width=40,
            height=40,
            corner_radius=20,
            fg_color=COLORS["surface_alt"],
            hover_color=COLORS["surface_alt"],
            command=self.send_message
        )
        send_button.grid(row=0, column=1, padx=(0, 9))

        entry.bind("<KeyRelease>", lambda event: self.update_send_button(entry, send_button), add="+")

        return bar, entry, send_button

    # The arrow gets the accent color while there is text to send and stays quiet otherwise
    def update_send_button(self, entry, button):
        has_text = bool(entry.get().strip())
        button.configure(
            image=icon("send", COLORS["accent_text"] if has_text else COLORS["muted"], 20),
            fg_color=COLORS["accent"] if has_text else COLORS["surface_alt"],
            hover_color=COLORS["accent_hover"] if has_text else COLORS["surface_alt"]
        )

    # Switch from the welcome screen to chat mode
    def switch_to_chat_mode(self):
        if not self.welcome_mode:
            return

        self.welcome_mode = False
        self.welcome_frame.place_forget()
        self.chat_frame.place(relx=0, rely=0, relwidth=1, relheight=1)

    # Add a message to the chat and remember it
    def add_message(self, sender, text):
        timestamp = datetime.now().strftime("%H:%M")
        self.history.append((sender, text, timestamp))
        self.show_message(sender, text, timestamp)

    # Draw a message in the chat
    def show_message(self, sender, text, timestamp):
        if self.welcome_mode:
            self.switch_to_chat_mode()

        msg_frame = ctk.CTkFrame(self.chat_scroll, fg_color="transparent")
        msg_frame.pack(fill="x", pady=(0, 12))

        is_user = sender.lower() in ["you", "вы"]
        side = "e" if is_user else "w"
        text_color = COLORS["bubble_user_text"] if is_user else COLORS["text"]

        bubble = ctk.CTkFrame(
            msg_frame,
            corner_radius=20,
            fg_color=COLORS["bubble_user"] if is_user else COLORS["bubble_bot"]
        )
        bubble.pack(anchor=side, padx=10)

        msg_label = ctk.CTkLabel(
            bubble,
            text=text,
            font=(FONT, 14),
            text_color=text_color,
            wraplength=600,
            justify="left",
            anchor="w"
        )
        msg_label.pack(padx=16, pady=11)

        author = "Вы" if is_user else "Ассистент"
        footer_label = ctk.CTkLabel(
            msg_frame,
            text=f"{author} · {timestamp}",
            font=(FONT, 11),
            text_color=COLORS["muted"] if "muted" in COLORS else COLORS["text"]
        )
        footer_label.pack(anchor=side, padx=10, pady=(3, 0))

        self.message_labels.append(msg_label)

        self.chat_scroll._parent_canvas.yview_moveto(1.0)

    # Send the message from the active input; the assistant runs in a background thread
    def send_message(self):
        entry = self.entry_welcome if self.welcome_mode else self.entry_chat
        message = entry.get().strip()

        if not message:
            return

        self.add_message("You", message)
        entry.delete(0, "end")
        self.update_send_button(self.entry_welcome, self.send_welcome)
        self.update_send_button(self.entry_chat, self.send_chat)

        if self.assistant:
            threading.Thread(
                target=self._process_message_with_assistant,
                args=(message,),
                daemon=True
            ).start()
        else:
            self.process_response()

    # Fill the active input field and send immediately (used by chips)
    def send_text(self, text):
        entry = self.entry_welcome if self.welcome_mode else self.entry_chat
        entry.delete(0, "end")
        entry.insert(0, text)
        self.send_message()

    # Placeholder for the microphone button
    def toggle_mic(self):
        self.add_message("System", "Функция микрофона пока в разработке.")

    # Placeholder for navigation to other pages
    def show_page(self, page_name):
        self.add_message("System", f"Переход на страницу: {page_name}")

    # Runs in a background thread; results are posted to the UI thread via root.after
    def _process_message_with_assistant(self, message):
        try:
            response = self.assistant.process_command(message)
            self.root.after(0, lambda: self.add_message("Bot", response))
        except Exception as e:
            error_msg = f"Ошибка: {e}"
            self.root.after(0, lambda: self.add_message("Bot", error_msg))

    # Fallback reply used when no assistant is connected
    def process_response(self):
        self.add_message("Bot", "Извините, произошла ошибка при обработке сообщения.")