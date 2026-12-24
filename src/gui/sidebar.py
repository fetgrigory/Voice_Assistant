from PySide6.QtCore import QSize
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from src.gui.icons import icon
from src.gui.theme import color
from src.gui.widgets import divider

WIDTH = 250
FOLDED_WIDTH = 78
ICON_SIZE = 20


class Sidebar(QFrame):
    GROUPS = [
        [("Чат", "home_tab", "chat"), ("Команды", "commands", "terminal"),
         ("Микрофон", "mic", "mic"), ("Мозг", "ai", "brain")],
        [("Журнал", "log", "document"), ("Настройки", "settings", "sliders")],
    ]

    def __init__(self, on_navigate=None, active="home_tab", hidden_items=None, folded=False):
        super().__init__()
        self.setObjectName("sidebar")
        self.on_navigate = on_navigate
        self.active = active
        self.folded = folded
        self.hidden_items = set(hidden_items or [])
        self.extra_items = []
        self.badge_keys = set()
        self.content = None

        self.root_layout = QVBoxLayout(self)
        self.root_layout.setContentsMargins(0, 16, 1, 12)
        self.rebuild_menu()

    def rebuild_menu(self):
        if self.content:
            self.root_layout.removeWidget(self.content)
            self.content.hide()
            self.content.deleteLater()

        self.setFixedWidth(FOLDED_WIDTH if self.folded else WIDTH)
        self.buttons, self.icons, self.badges = {}, {}, {}
        self.content = QWidget()
        layout = QVBoxLayout(self.content)
        layout.setContentsMargins(11, 0, 11, 0)
        layout.setSpacing(4)

        groups = [list(group) for group in self.GROUPS]
        groups[0] += self.extra_items
        for index, group in enumerate(groups):
            if index == len(groups) - 1:
                layout.addStretch()
            elif index > 0:
                layout.addWidget(divider())
            for label, key, icon_name in group:
                if key not in self.hidden_items:
                    layout.addWidget(self.create_item(label, key, icon_name))

        layout.addWidget(divider())
        self.fold_button = self.create_button("Свернуть меню", "fold")
        self.fold_button.setToolTip("Развернуть меню" if self.folded else "Свернуть меню")
        self.fold_button.clicked.connect(self.toggle_fold)
        layout.addWidget(self.fold_button)

        self.root_layout.addWidget(self.content)
        self.set_active(self.active)

    def create_button(self, label, name):
        button = QPushButton("" if self.folded else label)
        button.setObjectName(name)
        button.setProperty("folded", self.folded)
        button.setIconSize(QSize(ICON_SIZE, ICON_SIZE))
        return button

    def create_item(self, label, key, icon_name):
        row = QWidget()
        layout = QHBoxLayout(row)
        layout.setContentsMargins(0, 0, 0, 0)

        button = self.create_button(label, "item")
        button.setCheckable(True)
        button.clicked.connect(lambda _=False, k=key: self.navigate(k))
        if self.folded:
            button.setToolTip(label)

        badge = QLabel("●")
        badge.setObjectName("badge")

        layout.addWidget(button, 1)
        layout.addWidget(badge)
        badge.setVisible(key in self.badge_keys)
        self.buttons[key], self.icons[key], self.badges[key] = button, icon_name, badge
        return row

    def refresh_icons(self):
        for key, button in self.buttons.items():
            shade = "ACCENT_VIVID" if key == self.active else "MUTED"
            button.setIcon(icon(self.icons[key], color(shade), ICON_SIZE))
        self.fold_button.setIcon(icon("sidebar", color("MUTED"), ICON_SIZE))

    def set_active(self, key):
        self.active = key
        for item_key, button in self.buttons.items():
            button.setChecked(item_key == key)
        self.refresh_icons()

    def navigate(self, key):
        self.set_active(key)
        if self.on_navigate:
            self.on_navigate(key)

    def toggle_fold(self):
        self.folded = not self.folded
        self.rebuild_menu()

    def set_badge(self, key, enabled=True):
        if enabled:
            self.badge_keys.add(key)
        else:
            self.badge_keys.discard(key)
        if key in self.badges:
            self.badges[key].setVisible(enabled)

    def add_plugin(self, label, key, icon_name="grid"):
        if key not in self.buttons:
            self.extra_items.append((label, key, icon_name))
            self.rebuild_menu()

    def remove_item(self, key):
        self.extra_items = [item for item in self.extra_items if item[1] != key]
        self.hidden_items.add(key)
        self.rebuild_menu()