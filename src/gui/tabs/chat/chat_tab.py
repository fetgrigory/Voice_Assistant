
from datetime import datetime

from src.gui.styles import COLORS
from src.gui.tabs.chat.assistant_worker import AssistantWorker
from src.gui.tabs.chat.chat_screen import ChatScreen
from src.gui.tabs.chat.welcome_screen import WelcomeScreen


# Message sender identifiers stored in chat history
SENDER_USER = "You"
SENDER_BOT = "Bot"
SENDER_SYSTEM = "System"

# Shared size settings for both chat screens
_FULL_SIZE = {"relx": 0, "rely": 0, "relwidth": 1, "relheight": 1}


class ChatTab:
    def __init__(self, parent, assistant=None, history=None):
        self.tab = parent

        # Page background follows the window theme
        self.tab.configure(fg_color=COLORS["bg"], corner_radius=0)

        self.root = parent.winfo_toplevel()
        self.welcome_mode = True
        self.history = list(history or [])

        # Create the background worker only when an assistant is available
        self.worker = None
        if assistant:
            self.worker = AssistantWorker(
                process=assistant.process_command,
                post_to_ui=lambda callback: self.root.after(0, callback)
            )

        # Create the welcome screen and connect its actions
        self.welcome_screen = WelcomeScreen(
            self.tab,
            on_send=self.send_message,
            on_toggle_mic=self.toggle_mic,
            on_show_page=self.show_page
        )

        # Create the main chat screen
        self.chat_screen = ChatScreen(
            self.tab,
            on_send=self.send_message
        )

        # Show the welcome screen initially
        self.welcome_screen.place(**_FULL_SIZE)

        # Restore messages from the previous chat history
        for sender, text, timestamp in self.history:
            self.show_message(sender, text, timestamp)

    # Switch from the welcome screen to the main chat screen
    def switch_to_chat_mode(self):
        if not self.welcome_mode:
            return

        self.welcome_mode = False
        self.welcome_screen.place_forget()
        self.chat_screen.place(**_FULL_SIZE)

    # Add a new message to the history and display it
    def add_message(self, sender, text):
        timestamp = datetime.now().strftime("%H:%M")
        self.history.append((sender, text, timestamp))
        self.show_message(sender, text, timestamp)

    # Display a message in the chat screen
    def show_message(self, sender, text, timestamp):
        self.switch_to_chat_mode()
        self.chat_screen.add_message(sender, text, timestamp)

    # Send a user message and process it through the assistant
    def send_message(self, text):
        self.add_message(SENDER_USER, text)

        # Show a fallback response when no assistant is connected
        if not self.worker:
            self.add_message(
                SENDER_BOT,
                "Извините, произошла ошибка при обработке сообщения."
            )
            return

        # Process the message in a background thread
        self.worker.submit(
            text,
            on_result=lambda response: self.add_message(SENDER_BOT, response),
            on_error=lambda error: self.add_message(
                SENDER_BOT,
                f"Ошибка: {error}"
            )
        )

    # Placeholder until the microphone is connected
    def toggle_mic(self):
        self.add_message(
            SENDER_SYSTEM,
            "Функция микрофона пока в разработке."
        )

    # Placeholder until navigation is connected
    def show_page(self, page_name):
        self.add_message(
            SENDER_SYSTEM,
            f"Переход на страницу: {page_name}"
        )
