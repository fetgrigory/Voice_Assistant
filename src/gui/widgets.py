from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QButtonGroup, QFrame, QGridLayout, QHBoxLayout, QLabel,
                               QPushButton, QSlider, QVBoxLayout, QWidget)

from src.gui import palette
from src.gui.icons import icon
from src.gui.theme import color


def create_button(text, command=None, kind="secondary"):
    button = QPushButton(text)
    button.setProperty("kind", kind)
    if command:
        button.clicked.connect(lambda _=False: command())
    return button


def create_label(text, name="caption"):
    label = QLabel(text)
    label.setObjectName(name)
    return label


def create_card():
    card = QFrame()
    card.setObjectName("card")
    return card


def create_section_title(title, description=None):
    frame = QWidget()
    layout = QVBoxLayout(frame)
    layout.addWidget(create_label(title, "title"))
    if description:
        layout.addWidget(create_label(description, "description"))
    return frame


def divider():
    line = QFrame()
    line.setObjectName("line")
    line.setFixedHeight(1)
    return line


class SettingRow(QWidget):
    def __init__(self, title, hint="", stacked=False):
        super().__init__()
        grid = QGridLayout(self)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setColumnStretch(0, 1)

        texts = QVBoxLayout()
        texts.addWidget(create_label(title, "rowTitle"))
        if hint:
            label = create_label(hint)
            label.setWordWrap(True)
            label.setMinimumWidth(340)
            texts.addWidget(label)
        grid.addLayout(texts, 0, 0)

        self.control = QWidget()
        self.control_layout = QHBoxLayout(self.control)
        self.control_layout.setContentsMargins(0, 0, 0, 0)
        if stacked:
            grid.addWidget(self.control, 1, 0, Qt.AlignmentFlag.AlignLeft)
        else:
            grid.addWidget(self.control, 0, 1, Qt.AlignmentFlag.AlignRight)


class Segmented(QWidget):
    changed = Signal(str)

    def __init__(self, options, value):
        super().__init__()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        self.group = QButtonGroup(self)
        self.buttons = {}
        for key, caption in options:
            button = QPushButton(caption)
            button.setObjectName("segment")
            button.setCheckable(True)
            button.clicked.connect(lambda _=False, k=key: self.choose(k))
            self.group.addButton(button)
            layout.addWidget(button)
            self.buttons[key] = button
        self.set(value)

    def set(self, key):
        self.value = key
        self.buttons[key].setChecked(True)

    def choose(self, key):
        if key != self.value:
            self.value = key
            self.changed.emit(key)


class Swatch(QPushButton):
    def __init__(self, accent, selected, command, tooltip="", size=34):
        super().__init__()
        self.setObjectName("swatch")
        self.setFixedSize(size, size)
        self.setIconSize(QSize(16, 16))
        self.setToolTip(tooltip)
        self.clicked.connect(lambda _=False: command())

        dark = QColor(color("BG")).lightness() < 128
        vivid = palette.build_scheme(palette.accent_family(accent))["ACCENT_VIVID"][dark]
        border = f"3px solid {color('TEXT')}" if selected else "none"
        # The color is data, so it cannot live in a static .qss file
        self.setStyleSheet(
            f"QPushButton#swatch {{ background: {vivid}; border: {border}; "
            f"border-radius: {size // 2}px; min-height: 0; padding: 0; }}"
        )
        if selected:
            self.setIcon(icon("check", "#101010" if dark else "#FFFFFF", 16))


class ValueSlider(QSlider):
    moved = Signal(float)
    released = Signal(float)

    def __init__(self, bounds, value, steps=None):
        super().__init__(Qt.Orientation.Horizontal)
        self.low, self.high = bounds
        self.setRange(0, steps or 1000)
        self.set_number(value)
        self.valueChanged.connect(self._changed)
        self.sliderReleased.connect(lambda: self.released.emit(self.number()))

    def number(self):
        return self.low + (self.high - self.low) * self.value() / self.maximum()

    # Signals are blocked so that syncing the handle is not taken as a user change
    def set_number(self, value):
        self.blockSignals(True)
        self.setValue(round((value - self.low) / (self.high - self.low) * self.maximum()))
        self.blockSignals(False)

    def _changed(self, _):
        self.moved.emit(self.number())
        if not self.isSliderDown():  # no release signal for keys or groove clicks
            self.released.emit(self.number())
