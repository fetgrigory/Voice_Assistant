import customtkinter as ctk

from src.gui import palette
from src.gui.icons import icon
from src.gui.styles import COLORS, FONT, create_button


# Small hint that appears when the pointer rests on a widget
class Tooltip:
    DELAY_MS = 450

    def __init__(self, widget, text):
        self.widget = widget
        self.text = text
        self.window = None
        self._job = None
        widget.bind("<Enter>", self._schedule, add="+")
        widget.bind("<Leave>", self.hide, add="+")
        widget.bind("<ButtonPress>", self.hide, add="+")
        widget.bind("<Destroy>", self.hide, add="+")

    def _schedule(self, _event=None):
        self.hide()
        self._job = self.widget.after(self.DELAY_MS, self.show)

    def show(self):
        self._job = None
        if not self.text or not self.widget.winfo_exists():
            return
        window = ctk.CTkToplevel(self.widget, fg_color=COLORS["border"])
        window.withdraw()
        window.overrideredirect(True)
        try:
            window.attributes("-topmost", True)
        except Exception:
            pass
        ctk.CTkLabel(
            window,
            text=self.text,
            font=(FONT, 12),
            text_color=COLORS["text"],
            fg_color=COLORS["surface"],
            corner_radius=8,
            padx=10,
            pady=5
        ).pack(padx=1, pady=1)
        window.update_idletasks()
        x = self.widget.winfo_rootx() + self.widget.winfo_width() // 2 - window.winfo_reqwidth() // 2
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 8
        screen_w, screen_h = self.widget.winfo_screenwidth(), self.widget.winfo_screenheight()
        x = max(4, min(x, screen_w - window.winfo_reqwidth() - 4))
        if y + window.winfo_reqheight() > screen_h - 4:
            y = self.widget.winfo_rooty() - window.winfo_reqheight() - 8
        window.geometry(f"+{x}+{y}")
        window.deiconify()
        self.window = window

    def hide(self, _event=None):
        if self._job is not None:
            try:
                self.widget.after_cancel(self._job)
            except Exception:
                pass
            self._job = None
        if self.window is not None:
            try:
                self.window.destroy()
            except Exception:
                pass
            self.window = None


# Thin line between the rows of a card
def divider(master, pady=(12, 12)):
    line = ctk.CTkFrame(master, height=1, fg_color=COLORS["border"])
    line.pack(fill="x", pady=pady)
    return line


# A line of the settings: the name and a hint on the left, the control on the right (or under them)
class SettingRow(ctk.CTkFrame):
    def __init__(self, master, title, hint="", stacked=False):
        super().__init__(master, fg_color="transparent")
        self.grid_columnconfigure(0, weight=1)

        texts = ctk.CTkFrame(self, fg_color="transparent")
        texts.grid(row=0, column=0, sticky="w")

        ctk.CTkLabel(
            texts,
            text=title,
            font=(FONT, 14, "bold"),
            text_color=COLORS["text"],
            anchor="w"
        ).pack(anchor="w")

        if hint:
            ctk.CTkLabel(
                texts,
                text=hint,
                font=(FONT, 12),
                text_color=COLORS["muted"],
                anchor="w",
                justify="left",
                wraplength=560 if stacked else 340
            ).pack(anchor="w")

        self.control = ctk.CTkFrame(self, fg_color="transparent")
        if stacked:
            self.control.grid(row=1, column=0, sticky="w", pady=(10, 0))
        else:
            self.control.grid(row=0, column=1, sticky="e", padx=(16, 0))


# A row of buttons of which one is chosen: options are (key, caption) pairs, command gets the key
class Segmented(ctk.CTkFrame):
    def __init__(self, master, options, value, command=None, button_width=None, height=34):
        super().__init__(master, fg_color="transparent")
        self.command = command
        self.value = value
        self.buttons = {}

        for column, (key, caption) in enumerate(options):
            width = button_width or max(70, 14 + 8 * len(caption))
            button = create_button(self, caption, lambda k=key: self.choose(k), width, "secondary")
            button.configure(height=height, corner_radius=height // 2, font=(FONT, 12))
            button.grid(row=0, column=column, padx=(0 if column == 0 else 6, 0))
            self.buttons[key] = button

        self.paint()

    # The chosen button is filled with the accent, the others are outlined
    def paint(self):
        for key, button in self.buttons.items():
            if key == self.value:
                button.configure(
                    fg_color=COLORS["accent"],
                    hover_color=COLORS["accent_hover"],
                    text_color=COLORS["accent_text"],
                    border_width=0
                )
            else:
                button.configure(
                    fg_color="transparent",
                    hover_color=COLORS["hover"],
                    text_color=COLORS["text"],
                    border_width=1
                )

    def set(self, key):
        self.value = key
        self.paint()

    def choose(self, key):
        changed = key != self.value
        self.set(key)
        if changed and self.command:
            self.command(key)


# A round button filled with the color of an accent; the chosen one has a ring and a check mark
class Swatch(ctk.CTkButton):
    def __init__(self, master, accent, selected, command, tooltip=None, size=34):
        family = palette.accent_family(accent)
        vivid = palette.build_scheme(family)["ACCENT_VIVID"]
        self.accent = accent
        super().__init__(
            master,
            text="",
            width=size,
            height=size,
            corner_radius=size // 2,
            fg_color=vivid,
            hover_color=vivid,
            border_width=3 if selected else 0,
            border_color=COLORS["text"],
            command=command,
            image=icon("check", ("#FFFFFF", "#101010"), 16) if selected else None
        )
        if tooltip:
            self.tooltip = Tooltip(self, tooltip)


# A slider in the color of the accent: command(value) runs while it moves, release(value) when it is let go
def create_slider(master, bounds, value, command=None, steps=None, release=None, **kwargs):
    slider = ctk.CTkSlider(
        master,
        from_=bounds[0],
        to=bounds[1],
        number_of_steps=steps,
        progress_color=COLORS["accent_vivid"],
        button_color=COLORS["accent_vivid"],
        button_hover_color=COLORS["accent_vivid"],
        fg_color=COLORS["border"],
        command=command,
        **kwargs
    )
    slider.set(value)
    if release is not None:
        slider.bind("<ButtonRelease-1>", lambda _e: release(slider.get()), add="+")
        slider.bind("<KeyRelease>", lambda _e: release(slider.get()), add="+")
    return slider
