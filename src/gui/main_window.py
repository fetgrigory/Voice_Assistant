from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtWidgets import QApplication, QHBoxLayout, QMainWindow, QStackedWidget, QWidget

from src.gui.hud.hud_window import Hud
from src.gui.sidebar import Sidebar
from src.gui.tabs.ai_tab import AITab
from src.gui.tabs.chat.chat_tab import ChatTab
from src.gui.tabs.command_editor.commands_tab import CommandsTab
from src.gui.tabs.log_tab import LogTab
from src.gui.tabs.mic_tab import MicrophoneTab
from src.gui.tabs.settings.settings_tab import SettingsTab
from src.gui.theme import apply_theme


# The assistant has to shut down first, so it decides when the window closes
class MainWindow(QMainWindow):
    def __init__(self, on_close):
        super().__init__()
        self._on_close = on_close

    def closeEvent(self, event):
        event.ignore()
        self._on_close()


class VoiceAssistantApp(QObject):
    close_requested = Signal()

    def __init__(self, assistant):
        app = QApplication.instance() or QApplication([])
        super().__init__()
        self.app = app
        self.app.setStyle("Fusion")
        self.assistant = assistant
        self.close_requested.connect(self._close, Qt.ConnectionType.QueuedConnection)

        self.window = MainWindow(assistant.finish)
        self.window.setWindowTitle("Голосовой помощник")
        self.window.resize(1200, 760)
        self.window.setMinimumSize(900, 680)

        self.apply_theme()
        self.create_widgets()
        self.app.styleHints().colorSchemeChanged.connect(lambda _: self.apply_theme())

        # Created after the theme, because it asks the theme for colors
        self.hud = Hud(
            on_open_chat=self.open_chat,
            on_quit=assistant.finish,
            assistant=assistant,
        )

    def create_widgets(self):
        central = QWidget()
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.sidebar = Sidebar(on_navigate=self.show_tab, active="mic")
        self.stack = QStackedWidget()
        self.stack.setContentsMargins(20, 20, 20, 20)

        self.log_tab = LogTab()
        self.tabs = {
            "mic": MicrophoneTab(self.assistant),
            "ai": AITab(),
            "commands": CommandsTab(self.assistant),
            "home_tab": ChatTab(self.assistant),
            "log": self.log_tab,
            "settings": SettingsTab(self.assistant, self.apply_theme),
        }
        for tab in self.tabs.values():
            self.stack.addWidget(tab)

        layout.addWidget(self.sidebar)
        layout.addWidget(self.stack, 1)
        self.window.setCentralWidget(central)

    def apply_theme(self):
        apply_theme(self.app)
        if hasattr(self, "sidebar"):
            self.sidebar.refresh_icons()
        if hasattr(self, "log_tab"):
            self.log_tab.refresh()

    def show_tab(self, name):
        self.stack.setCurrentWidget(self.tabs[name])
        self.sidebar.set_active(name)

    # The small window gives way to the main one with the chat page
    def open_chat(self):
        self.hud.hide()
        self.show_tab("home_tab")
        self.window.show()
        self.window.raise_()
        self.window.activateWindow()

    # A signal, because widgets may only be touched from the GUI thread
    def close_interface(self):
        self.close_requested.emit()

    def _close(self):
        self.hud.animator.timer.stop()
        self.hud.hover_timer.stop()
        self.hud.hide()
        self.window.hide()
        self.app.processEvents()
        self.log_tab.stop()
        self.app.exit(0)

    def start_interface(self):
        self.hud.show()
        self.app.exec()
