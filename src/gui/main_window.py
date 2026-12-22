import threading

import customtkinter as ctk

from src.gui.sidebar import Sidebar
from src.gui.tabs.mic_tab import MicrophoneTab
from src.gui.tabs.command_editor.commands_tab import CommandsTab
from src.gui.tabs.chat.chat_tab import ChatTab
from src.gui.tabs.log_tab import LogTab
from src.gui.tabs.settings.settings_tab import SettingsTab
from src.gui.styles import COLORS, apply_theme


# Graphical interface of the voice assistant
class VoiceAssistantApp:
    def __init__(self, assistant):
        self.assistant = assistant
        self._close_requested = threading.Event()

        self.root = ctk.CTk()
        self.root.title("Голосовой помощник")
        self.root.geometry("1200x760")
        self.root.minsize(900, 680)
        self.root.resizable(True, True)
        self.root.protocol("WM_DELETE_WINDOW", self.assistant.finish)

        apply_theme()
        self.root.configure(fg_color=COLORS["bg"])

        self.rebuild_job = None
        self.create_widgets()

    # Create all UI widgets; state holds what has to be put back when the interface is built again
    def create_widgets(self, state=None):
        state = state or {}
        tab_name = state.get("tab", "mic")

        # Main container for sidebar and content area
        self.main_frame = ctk.CTkFrame(self.root, fg_color=COLORS["bg"], corner_radius=0)
        self.main_frame.pack(fill="both", expand=True)

        # Sidebar navigation
        self.sidebar = Sidebar(
            self.main_frame,
            on_navigate=self.on_navigate,
            width=250,
            active="home_tab" if tab_name == "home" else tab_name,
            folded=state.get("folded", False)
        )
        self.sidebar.pack(side="left", fill="y")

        # Content area for tabs
        self.content_frame = ctk.CTkFrame(self.main_frame, fg_color=COLORS["bg"], corner_radius=0)
        self.content_frame.pack(side="right", fill="both", expand=True)

        # Initialize tabs without displaying them yet
        self.mic_tab = MicrophoneTab(ctk.CTkFrame(self.content_frame), self.assistant)
        self.commands_tab = CommandsTab(ctk.CTkFrame(self.content_frame), self.root, self.assistant)
        self.chat_tab = ChatTab(ctk.CTkFrame(self.content_frame), self.assistant, state.get("chat"))
        self.log_tab = LogTab(ctk.CTkFrame(self.content_frame), state.get("log_lines"))
        self.settings_tab = SettingsTab(
            ctk.CTkFrame(self.content_frame),
            self.assistant,
            self.schedule_rebuild,
            state.get("api_key", "")
        )

        # Show microphone tab by default
        self.current_tab = tab_name
        self.show_tab(tab_name)

    # A widget cannot repaint itself with new colors, so the interface is built again a moment later
    def schedule_rebuild(self):
        if self.rebuild_job is None:
            self.rebuild_job = self.root.after(40, self.rebuild_interface)

    # Build the interface again with the new look and put back the open tab, the chat, the log and the typed key
    def rebuild_interface(self):
        self.rebuild_job = None

        state = {
            "tab": self.current_tab,
            "folded": self.sidebar.folded,
            "chat": self.chat_tab.history,
            "log_lines": list(self.log_tab.lines),
            "api_key": self.settings_tab.api_key_entry.get(),
        }

        self.log_tab.close()
        self.main_frame.destroy()
        self.root.configure(fg_color=COLORS["bg"])
        self.create_widgets(state)

    # Hide all tabs and display the selected one
    def show_tab(self, tab_name):
        self.mic_tab.tab.pack_forget()
        self.commands_tab.tab.pack_forget()
        self.chat_tab.tab.pack_forget()
        self.log_tab.tab.pack_forget()
        self.settings_tab.tab.pack_forget()

        if tab_name == "mic":
            self.mic_tab.tab.pack(fill="both", expand=True, padx=20, pady=20)
        elif tab_name == "commands":
            self.commands_tab.tab.pack(fill="both", expand=True, padx=20, pady=20)
        elif tab_name == "home":
            self.chat_tab.tab.pack(fill="both", expand=True, padx=20, pady=20)
        elif tab_name == "log":
            self.log_tab.tab.pack(fill="both", expand=True, padx=20, pady=20)
        elif tab_name == "settings":
            self.settings_tab.tab.pack(fill="both", expand=True, padx=20, pady=20)

        self.current_tab = tab_name

    # Handle sidebar navigation events
    def on_navigate(self, page):
        if page == "mic":
            self.show_tab("mic")
            self.sidebar.set_active("mic")
        elif page == "commands":
            self.show_tab("commands")
            self.sidebar.set_active("commands")
        elif page == "home_tab":
            self.show_tab("home")
            self.sidebar.set_active("home_tab")
        elif page == "log":
            self.show_tab("log")
            self.sidebar.set_active("log")
        elif page == "settings":
            self.show_tab("settings")
            self.sidebar.set_active("settings")
        else:
            print(f"Opened section: {page}")

    # Ask the interface to close
    def close_interface(self):
        self._close_requested.set()

    # Close the window if requested
    def _check_close_request(self):
        if not self._close_requested.is_set():
            self.root.after(100, self._check_close_request)
            return

        if self.rebuild_job is not None:
            self.root.after_cancel(self.rebuild_job)
            self.rebuild_job = None
        self.log_tab.close()
        self.root.destroy()

    # Launch the main event loop
    def start_interface(self):
        self._check_close_request()
        self.root.mainloop()
