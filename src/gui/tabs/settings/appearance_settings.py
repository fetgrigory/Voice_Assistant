from tkinter import colorchooser

import customtkinter as ctk

from src.gui import appearance, palette
from src.gui.icons import icon
from src.gui.styles import COLORS, FONT, apply_appearance, create_button
from src.gui.widgets import Segmented, SettingRow, Swatch, create_slider, divider


class AppearanceSettings(ctk.CTkFrame):
    MODES = (("Dark", "Тёмная"), ("Light", "Светлая"), ("System", "Системная"))

    def __init__(self, parent, on_change=None):
        super().__init__(parent, fg_color="transparent")
        self.on_change = on_change
        self._create_widgets()

    def _create_widgets(self):
        values = appearance.load()

        ctk.CTkLabel(
            self, text="Цвета", font=(FONT, 16, "bold"), text_color=COLORS["text"]
        ).pack(anchor="w")

        ctk.CTkLabel(
            self,
            text="Один акцентный цвет окрашивает кнопки и выделение. Остальное подберётся под него.",
            font=(FONT, 12),
            text_color=COLORS["muted"],
            anchor="w",
            justify="left",
            wraplength=560
        ).pack(anchor="w", pady=(3, 14))

        rows = [
            self._create_mode_row(values),
            self._create_accent_row(values),
            self._create_slider_row(
                "Оттенок фона",
                "Насколько фон и панели окрашены в цвет акцента",
                palette.TINT_RANGE,
                values["tint"],
                steps=20,
                show=lambda v: f"{round(v * 100)}%",
                key="tint"
            ),
            self._create_slider_row(
                "Глубина тёмной темы",
                "Левее — мягче и светлее, правее — глубже и контрастнее",
                palette.DEPTH_RANGE,
                values["depth"],
                steps=20,
                show=lambda v: f"{round(v * 100):+d}",
                key="depth"
            ),
        ]

        for index, row in enumerate(rows):
            row.pack(fill="x")
            if index < len(rows) - 1:
                divider(self)

        reset_button = create_button(self, "Сбросить цвета", self._reset, 170, "secondary")
        reset_button.pack(anchor="w", pady=(18, 0))

    def _create_mode_row(self, values):
        row = SettingRow(self, "Тема", "Тёмная, светлая или как в Windows")
        Segmented(
            row.control, self.MODES, values["mode"], lambda key: self._change(mode=key)
        ).pack()
        return row

    # Keep custom color visible; default arg avoids late binding
    def _create_accent_row(self, values):
        row = SettingRow(
            self,
            "Акцентный цвет",
            "Выберите готовый или нажмите «+», чтобы взять любой",
            stacked=True
        )

        for index, (key, title, _, _) in enumerate(palette.PRESETS):
            Swatch(
                row.control,
                key,
                values["accent"] == key,
                lambda value=key: self._change(accent=value),
                tooltip=title
            ).grid(row=0, column=index, padx=(0, 8))

        column = len(palette.PRESETS)
        if palette.is_hex_color(values["accent"]):
            Swatch(
                row.control,
                values["accent"],
                True,
                self._pick_color,
                tooltip=f"Свой цвет {values['accent']}. Нажмите, чтобы изменить"
            ).grid(row=0, column=column)
        else:
            ctk.CTkButton(
                row.control,
                text="",
                image=icon("plus", COLORS["muted"], 16),
                width=34,
                height=34,
                corner_radius=17,
                fg_color="transparent",
                hover_color=COLORS["hover"],
                border_width=2,
                border_color=COLORS["border"],
                command=self._pick_color
            ).grid(row=0, column=column)

        return row

    # Apply on release: each change rebuilds the UI
    def _create_slider_row(self, title, hint, bounds, value, steps, show, key):
        row = SettingRow(self, title, hint)

        label = ctk.CTkLabel(
            row.control,
            text=show(value),
            width=70,
            font=(FONT, 13),
            text_color=COLORS["muted"],
            anchor="e"
        )

        slider = create_slider(
            row.control,
            bounds,
            value,
            command=lambda raw: label.configure(text=show(raw)),
            steps=steps,
            release=lambda raw: self._change(**{key: raw}),
            width=190
        )
        slider.pack(side="left")
        label.pack(side="left", padx=(10, 0))

        return row

    # Dialog needs hex, presets are names
    def _pick_color(self):
        current = appearance.load()["accent"]
        start = current if palette.is_hex_color(current) else palette.accent_swatch(current)
        chosen = colorchooser.askcolor(
            color=start,
            parent=self.winfo_toplevel(),
            title="Свой акцентный цвет"
        )
        if chosen and chosen[1]:
            self._change(accent=chosen[1])

    # Rebuild only on change: old widgets keep old colors
    def _change(self, **changes):
        values = appearance.load()
        if all(values.get(key) == value for key, value in changes.items()):
            return

        values.update(changes)
        appearance.save(values)
        apply_appearance(appearance.load())

        if self.on_change:
            self.on_change()

    def _reset(self):
        self._change(**appearance.DEFAULTS)