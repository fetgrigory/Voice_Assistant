import json
import logging
import os
from pathlib import Path

from src.gui import palette

APPEARANCE_FILE = str(Path(__file__).resolve().parents[1] / "config" / "appearance.json")
MODES = ("Dark", "Light", "System")

DEFAULTS = {
    "mode": "System",
    "accent": palette.DEFAULT_PRESET,
    "tint": palette.DEFAULT_TINT,
    "depth": 0.0,
}


# The file can be edited by hand, so no value from it is trusted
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


# A crash in the middle of writing must not corrupt the saved file
def save(values):
    try:
        os.makedirs(os.path.dirname(APPEARANCE_FILE), exist_ok=True)
        temp_file = APPEARANCE_FILE + ".tmp"
        with open(temp_file, "w", encoding="utf-8") as file:
            json.dump(validate(values), file, ensure_ascii=False, indent=4)
        os.replace(temp_file, APPEARANCE_FILE)
    except Exception as e:
        logging.error("Ошибка сохранения оформления: %s", e)
