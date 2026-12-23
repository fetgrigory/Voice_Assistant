from PySide6.QtCore import QSize
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QColorDialog, QHBoxLayout, QPushButton, QVBoxLayout, QWidget

from src.gui import appearance, palette
from src.gui.icons import icon
from src.gui.theme import color
from src.gui.widgets import (Segmented, SettingRow, Swatch, ValueSlider,
                             create_button, create_label, divider)


class AppearanceSettings(QWidget):
    MODES = (("Dark", "Тёмная"), ("Light", "Светлая"), ("System", "Системная"))

    def __init__(self, on_change=None):
        super().__init__()
        self.on_change = on_change
        self.sliders = {}
        self._create_widgets()
        self._refresh()

    def _create_widgets(self):
        values = appearance.load()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        layout.addWidget(create_label("Цвета", "heading"))
        layout.addWidget(create_label(
            "Один акцентный цвет окрашивает кнопки и выделение. Остальное подберётся под него."
        ))

        mode_row = SettingRow("Тема", "Тёмная, светлая или как в Windows")
        self.mode = Segmented(self.MODES, values["mode"])
        self.mode.changed.connect(lambda key: self._change(mode=key))
        mode_row.control_layout.addWidget(self.mode)

        accent_row = SettingRow(
            "Акцентный цвет", "Выберите готовый или нажмите «+», чтобы взять любой", stacked=True
        )
        self.swatches = accent_row.control_layout
        self.swatches.setSpacing(8)

        rows = [
            mode_row,
            accent_row,
            self._create_slider_row(
                "Оттенок фона", "Насколько фон и панели окрашены в цвет акцента",
                palette.TINT_RANGE, "tint", lambda v: f"{round(v * 100)}%"
            ),
            self._create_slider_row(
                "Глубина тёмной темы", "Левее — мягче и светлее, правее — глубже и контрастнее",
                palette.DEPTH_RANGE, "depth", lambda v: f"{round(v * 100):+d}"
            ),
        ]
        for index, row in enumerate(rows):
            if index:
                layout.addWidget(divider())
            layout.addWidget(row)

        row = QHBoxLayout()
        row.addWidget(create_button("Сбросить цвета", self._reset))
        row.addStretch()
        layout.addLayout(row)

    def _create_slider_row(self, title, hint, bounds, key, show):
        row = SettingRow(title, hint)
        value = appearance.load()[key]

        label = create_label(show(value), "description")
        label.setFixedWidth(50)
        slider = ValueSlider(bounds, value, steps=20)
        slider.setFixedWidth(160)
        slider.moved.connect(lambda raw: label.setText(show(raw)))
        slider.released.connect(lambda raw: self._change(**{key: raw}))

        row.control_layout.addWidget(slider)
        row.control_layout.addWidget(label)
        self.sliders[key] = (slider, label, show)
        return row

    def _fill_swatches(self, accent):
        while self.swatches.count():
            widget = self.swatches.takeAt(0).widget()
            widget.hide()
            widget.deleteLater()

        for key, title, _, _ in palette.PRESETS:
            self.swatches.addWidget(Swatch(
                key, accent == key, lambda value=key: self._change(accent=value), title
            ))

        if palette.is_hex_color(accent):
            custom = Swatch(accent, True, self._pick_color,
                            f"Свой цвет {accent}. Нажмите, чтобы изменить")
        else:
            custom = QPushButton()
            custom.setObjectName("addColor")
            custom.setFixedSize(34, 34)
            custom.setIconSize(QSize(16, 16))
            custom.setIcon(icon("plus", color("MUTED"), 16))
            custom.clicked.connect(lambda _=False: self._pick_color())
        self.swatches.addWidget(custom)

    def _refresh(self):
        values = appearance.load()
        self.mode.set(values["mode"])
        self._fill_swatches(values["accent"])
        for key, (slider, label, show) in self.sliders.items():
            slider.set_number(values[key])
            label.setText(show(values[key]))

    def _pick_color(self):
        current = appearance.load()["accent"]
        start = current if palette.is_hex_color(current) else palette.accent_swatch(current)
        chosen = QColorDialog.getColor(QColor(start), self, "Свой акцентный цвет")
        if chosen.isValid():
            self._change(accent=chosen.name())

    def _change(self, **changes):
        values = appearance.load()
        if all(values.get(key) == value for key, value in changes.items()):
            return

        values.update(changes)
        appearance.save(values)
        if self.on_change:
            self.on_change()
        self._refresh()

    def _reset(self):
        self._change(**appearance.DEFAULTS)
