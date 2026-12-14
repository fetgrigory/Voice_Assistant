import customtkinter as ctk

from src.gui import appearance, palette

COLORS = {
    "bg": ("#F7F0EF", "#1C1211"),
    "surface": ("#FFFFFF", "#2A1C1B"),
    "surface_alt": ("#F1E6E4", "#352725"),
    "border": ("#E6D8D6", "#4A3532"),
    "hover": ("#F0E3E1", "#352523"),
    "text": ("#2B1A18", "#F6EEED"),
    "muted": ("#75605D", "#B39E9B"),
    "accent": ("#7D3B35", "#F2DCD9"),
    "accent_hover": ("#662F2A", "#E3C8C4"),
    "accent_text": ("#FFFFFF", "#2A1715"),
    "accent_soft": ("#F5DCD9", "#442320"),
    "accent_vivid": ("#A85B53", "#D4867D"),
    "bubble_user": ("#7D3B35", "#F2DCD9"),
    "bubble_user_text": ("#FFFFFF", "#2A1715"),
    "bubble_bot": ("#EFE2E1", "#2E201E"),
    "danger": ("#FEE2E2", "#3A1F25"),
    "danger_hover": ("#FECACA", "#4A2530"),
    "danger_text": ("#C0392B", "#F2677A"),
    "success": ("#1E9E68", "#3DDC97"),
    "warning": ("#C98A12", "#F5B63D"),
    "off": ("#A99793", "#7B6764"),
    "violet": ("#6D4FD0", "#A58BFF"),
    "panel": ("#FFFFFF", "#2A1C1B"),
}

FONT = "Segoe UI"
MONO_FONT = "Consolas"

BUTTON_STYLES = {}


# Button colors are read from the palette, so they are made again every time the palette changes
def refresh_button_styles():
    BUTTON_STYLES.update({
        "primary": {
            "fg_color": COLORS["accent"],
            "hover_color": COLORS["accent_hover"],
            "text_color": COLORS["accent_text"],
            "border_width": 0,
        },
        "secondary": {
            "fg_color": "transparent",
            "hover_color": COLORS["hover"],
            "text_color": COLORS["text"],
            "border_width": 1,
            "border_color": COLORS["border"],
        },
        "danger": {
            "fg_color": COLORS["danger"],
            "hover_color": COLORS["danger_hover"],
            "text_color": COLORS["danger_text"],
            "border_width": 0,
        },
    })


refresh_button_styles()


# Make the colors of the interface from the accent, the tint of the backgrounds and the depth of the dark theme
def apply_palette(accent=palette.DEFAULT_PRESET, tint=palette.DEFAULT_TINT, depth=0.0):
    scheme = palette.build_scheme(palette.accent_family(accent), tint, depth)
    COLORS.update({
        "bg": scheme["BG"],
        "surface": scheme["SURFACE"],
        "surface_alt": scheme["SURFACE_ALT"],
        "border": scheme["BORDER"],
        "hover": scheme["HOVER"],
        "text": scheme["TEXT"],
        "muted": scheme["MUTED"],
        "accent": scheme["ACCENT"],
        "accent_hover": scheme["ACCENT_HOVER"],
        "accent_text": scheme["ACCENT_TEXT"],
        "accent_soft": scheme["ACCENT_SOFT"],
        "accent_vivid": scheme["ACCENT_VIVID"],
        "bubble_user": scheme["BUBBLE_USER"],
        "bubble_user_text": scheme["BUBBLE_USER_TEXT"],
        "bubble_bot": scheme["BUBBLE_BOT"],
        "danger_text": palette.STATUS_COLORS["ERROR"],
        "success": palette.STATUS_COLORS["OK"],
        "warning": palette.STATUS_COLORS["WARN"],
        "off": palette.STATUS_COLORS["OFF"],
        "violet": palette.STATUS_COLORS["VIOLET"],
        "panel": scheme["SURFACE"],
    })
    refresh_button_styles()


# Apply the mode (dark, light or system) and the colors from the saved values
def apply_appearance(values):
    ctk.set_appearance_mode(values["mode"])
    apply_palette(values["accent"], values["tint"], values["depth"])


# Plain color of a (light, dark) pair for widgets that cannot take pairs, such as text tags
def pick_color(color):
    return color[1] if ctk.get_appearance_mode() == "Dark" else color[0]


# Apply appearance settings
def apply_theme():
    ctk.set_default_color_theme("blue")
    apply_appearance(appearance.load())


def style_button(button, kind="secondary"):
    button.configure(
        **BUTTON_STYLES[kind],
        corner_radius=18,
        font=(FONT, 13),
        height=36,
    )


def create_button(parent, text, command, width, kind="secondary"):
    button = ctk.CTkButton(
        parent,
        text=text,
        command=command,
        width=width
    )
    style_button(button, kind)
    return button


def create_section_title(parent, title, description=None, grid_kw=None):
    frame = ctk.CTkFrame(parent, fg_color="transparent")

    if grid_kw is not None:
        frame.grid(**grid_kw)
    else:
        frame.pack(fill="x", padx=20, pady=(10, 6))

    ctk.CTkLabel(
        frame,
        text=title,
        font=(FONT, 26, "bold"),
        text_color=COLORS["text"],
        anchor="w"
    ).pack(anchor="w")

    if description:
        ctk.CTkLabel(
            frame,
            text=description,
            font=(FONT, 13),
            text_color=COLORS["muted"],
            anchor="w"
        ).pack(anchor="w", pady=(4, 0))

    return frame


def create_card(parent, **kwargs):
    return ctk.CTkFrame(
        parent,
        fg_color=COLORS["surface"],
        corner_radius=18,
        border_width=1,
        border_color=COLORS["border"],
        **kwargs
    )


def create_label(parent, text):
    return ctk.CTkLabel(
        parent,
        text=text,
        font=(FONT, 12),
        text_color=COLORS["muted"],
        anchor="w"
    )


def create_entry(parent, placeholder="", width=300):
    return ctk.CTkEntry(
        parent,
        width=width,
        height=40,
        placeholder_text=placeholder,
        corner_radius=20,
        border_width=2,
        border_color=COLORS["border"],
        fg_color=COLORS["surface_alt"],
        text_color=COLORS["text"],
        placeholder_text_color=COLORS["muted"],
        font=(FONT, 13)
    )


def create_combobox(parent, values, width, height, **kwargs):
    return ctk.CTkComboBox(
        parent,
        values=values,
        width=width,
        height=height,
        corner_radius=height // 2,
        border_width=2,
        border_color=COLORS["border"],
        fg_color=COLORS["surface_alt"],
        button_color=COLORS["surface_alt"],
        button_hover_color=COLORS["hover"],
        text_color=COLORS["text"],
        dropdown_fg_color=COLORS["surface"],
        dropdown_text_color=COLORS["text"],
        dropdown_hover_color=COLORS["accent_soft"],
        font=(FONT, 13),
        dropdown_font=(FONT, 13),
        **kwargs
    )