from typing import Callable, Optional

import customtkinter as ctk

from src.gui.icons import icon
from src.gui.styles import COLORS, FONT
from src.gui.widgets import Tooltip

FOLDED_WIDTH = 78
ICON_SIZE = 20


# Thin line of the color of the borders
def hline(master):
    return ctk.CTkFrame(master, height=1, corner_radius=0, fg_color=COLORS["border"])


class Sidebar(ctk.CTkFrame):

    # Menu structure: groups are divided by thin lines, the last group sits at the bottom
    GROUPS = [
        [
            ("Чат", "home_tab", "chat"),
            ("Команды", "commands", "terminal"),
        ],
        [
            ("Микрофон", "mic", "mic"),
        ],
        [
            ("Журнал", "log", "document"),
            ("Настройки", "settings", "sliders"),
        ],
    ]

    def __init__(
        self,
        master,
        on_navigate: Optional[Callable[[str], None]] = None,
        width=250,
        active="home_tab",
        hidden_items=None,
        folded=False,
        **kwargs
    ):
        super().__init__(
            master,
            width=FOLDED_WIDTH if folded else width,
            corner_radius=0,
            fg_color=COLORS["surface"],
            **kwargs
        )

        self.pack_propagate(False)

        self.full_width = width
        self.folded = folded
        self.on_navigate = on_navigate
        self.active = active

        self.buttons = {}
        self.icons = {}
        self.badges = {}
        self.badge_keys = set()
        self.extra_items = []

        self.hidden_items = set(hidden_items or [])

        self.build_menu()
        self.set_active(active)

        # The line along the right edge separates the menu from the page
        self.edge = ctk.CTkFrame(self, width=1, corner_radius=0, fg_color=COLORS["border"])
        self.edge.place(relx=1.0, rely=0, relheight=1.0, anchor="ne")

    # Build menu groups and the fold button
    def build_menu(self):
        self.content = ctk.CTkFrame(self, fg_color="transparent", corner_radius=0)
        self.content.pack(fill="both", expand=True, pady=(16, 0))

        side = 10 if self.folded else 12

        groups = [list(group) for group in self.GROUPS]
        groups[0] += self.extra_items
        last = len(groups) - 1

        for index, group in enumerate(groups):
            if index == last:
                # What is left of the height goes here, so the last group sits at the bottom
                ctk.CTkFrame(self.content, fg_color="transparent", width=1, height=1).pack(fill="both", expand=True)
            elif index > 0:
                hline(self.content).pack(fill="x", padx=side + 6, pady=8)

            for label, key, icon_name in group:
                if key in self.hidden_items:
                    continue
                self.add_item(label, key, icon_name, side)

        hline(self.content).pack(fill="x", padx=side + 6, pady=(8, 10))

        fold = ctk.CTkButton(
            self.content,
            text="" if self.folded else "Свернуть меню",
            image=icon("sidebar", COLORS["muted"], 18),
            compound="left",
            anchor="center" if self.folded else "w",
            height=36,
            corner_radius=12,
            font=(FONT, 12),
            fg_color="transparent",
            hover_color=COLORS["hover"],
            text_color=COLORS["muted"],
            command=self.toggle_fold,
            border_spacing=10
        )
        fold.pack(fill="x", padx=side, pady=(0, 12))
        fold.tooltip = Tooltip(fold, "Развернуть меню" if self.folded else "Свернуть меню")

    # Add a single menu item with badge
    def add_item(self, label, key, icon_name, side):
        row = ctk.CTkFrame(self.content, fg_color="transparent")
        row.pack(fill="x", padx=side, pady=2)

        button = ctk.CTkButton(
            row,
            text="" if self.folded else label,
            image=icon(icon_name, COLORS["muted"], ICON_SIZE),
            compound="left",
            anchor="center" if self.folded else "w",
            height=42,
            corner_radius=12,
            font=(FONT, 14),
            fg_color="transparent",
            hover_color=COLORS["hover"],
            text_color=COLORS["muted"],
            command=lambda k=key: self.navigate(k),
            border_spacing=12
        )
        button.pack(side="left", fill="x", expand=True)

        # Only the icons are visible when the menu is folded, so the name is shown as a hint
        if self.folded:
            button.tooltip = Tooltip(button, label)

        badge = ctk.CTkLabel(
            row,
            text="●",
            width=0,
            font=(FONT, 13, "bold"),
            text_color=COLORS["danger_text"]
        )

        self.buttons[key] = button
        self.icons[key] = icon_name
        self.badges[key] = badge

        if key in self.badge_keys:
            badge.pack(side="right", padx=10)

    # Fold the menu to icons or unfold it back
    def toggle_fold(self):
        self.folded = not self.folded
        self.configure(width=FOLDED_WIDTH if self.folded else self.full_width)
        self.rebuild_menu()

    # Build the menu content again after the structure or the width has changed
    def rebuild_menu(self):
        self.content.destroy()
        self.buttons = {}
        self.icons = {}
        self.badges = {}
        self.build_menu()
        self.set_active(self.active)
        self.edge.lift()

    # Handle navigation and notify listener
    def navigate(self, key):
        self.set_active(key)
        if self.on_navigate:
            self.on_navigate(key)

    # Highlight the active menu item
    def set_active(self, key):
        self.active = key
        for item_key, button in self.buttons.items():
            selected = item_key == key
            button.configure(
                fg_color=COLORS["accent_soft"] if selected else "transparent",
                hover_color=COLORS["accent_soft"] if selected else COLORS["hover"],
                text_color=COLORS["text"] if selected else COLORS["muted"],
                font=(FONT, 14, "bold") if selected else (FONT, 14),
                image=icon(
                    self.icons[item_key],
                    COLORS["accent_vivid"] if selected else COLORS["muted"],
                    ICON_SIZE
                )
            )

    # Toggle badge indicator for an item
    def set_badge(self, key, enabled=True):
        if enabled:
            self.badge_keys.add(key)
        else:
            self.badge_keys.discard(key)

        badge = self.badges.get(key)
        if badge:
            if enabled:
                badge.pack(side="right", padx=10)
            else:
                badge.pack_forget()

    # Add a new menu item dynamically
    def add_plugin(self, label, key, icon_name="grid"):
        if key in self.buttons:
            return
        self.extra_items.append((label, key, icon_name))
        self.rebuild_menu()

    # Remove a menu item by key
    def remove_item(self, key):
        self.extra_items = [item for item in self.extra_items if item[1] != key]
        self.hidden_items.add(key)
        self.rebuild_menu()