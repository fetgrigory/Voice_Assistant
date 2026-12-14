import json
import logging
import os

from src.gui import palette

APPEARANCE_FILE = "src/config/appearance.json"
MODES = ("Dark", "Light", "System")

# The look that is used until the user changes it
DEFAULTS = {
    "mode": "System",
    "accent": palette.DEFAULT_PRESET,
    "tint": palette.DEFAULT_TINT,
    "depth": 0.0,
}


# Keeps only valid values: a wrong or a missing one is replaced with the default
def validate(data):
    values = dict(DEFAULTS)
    if not isinstance(data, dict):
        return values

    if data.get("mode") in MODES:
        values["mode"] = data["mode"]

    accent = data.get("accent")
    if accent in palette.PRESET_FAMILIES:
        values["accent"] = accent
    elif palette.is_hex_color(accent):
        values["accent"] = palette.normalize_hex(accent)

    for key, bounds in (("tint", palette.TINT_RANGE), ("depth", palette.DEPTH_RANGE)):
        try:
            values[key] = max(bounds[0], min(bounds[1], float(data[key])))
        except (KeyError, TypeError, ValueError):
            pass

    return values


def load():
    try:
        if os.path.exists(APPEARANCE_FILE):
            with open(APPEARANCE_FILE, "r", encoding="utf-8") as file:
                return validate(json.load(file))
    except Exception as e:
        logging.error("Ошибка загрузки оформления: %s", e)
    return dict(DEFAULTS)


# Writes to a temp file first, then atomically replaces the original
def save(values):
    try:
        directory = os.path.dirname(APPEARANCE_FILE)
        if directory:
            os.makedirs(directory, exist_ok=True)

        temp_file = APPEARANCE_FILE + ".tmp"
        with open(temp_file, "w", encoding="utf-8") as file:
            json.dump(validate(values), file, ensure_ascii=False, indent=4)
        os.replace(temp_file, APPEARANCE_FILE)
    except Exception as e:
        logging.error("Ошибка сохранения оформления: %s", e)