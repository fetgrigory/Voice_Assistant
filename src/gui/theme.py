import re
from pathlib import Path

from PySide6.QtCore import Qt

from src.gui import appearance, palette

STYLES_DIR = Path(__file__).parent / "styles"
_current = {}


# QPainter and text formats cannot read QSS, so they ask for colors here
def color(name):
    return _current[name]


def apply_theme(app):
    values = appearance.load()
    mode = values["mode"].lower()
    if mode == "system":
        dark = app.styleHints().colorScheme() == Qt.ColorScheme.Dark
    else:
        dark = mode == "dark"

    scheme = palette.build_scheme(
        palette.accent_family(values["accent"]), values["tint"], values["depth"]
    )
    colors = {**scheme, **palette.STATUS_COLORS}
    colors["DANGER_BG"] = ("#FEE2E2", "#3A1F25")
    colors["DANGER_HOVER"] = ("#FECACA", "#4A2530")
    _current.update({name: pair[int(dark)] for name, pair in colors.items()})

    # QSS has no variables, so @NAME marks are replaced before Qt reads it
    qss = "\n".join(
        path.read_text(encoding="utf-8") for path in sorted(STYLES_DIR.glob("*.qss"))
    )
    app.setStyleSheet(re.sub(r"@(\w+)", lambda m: _current[m[1]], qss))
